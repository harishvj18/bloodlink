from sqlalchemy.orm import Session

from app.models.inventory import BloodInventory, BloodInventoryLog
from app.models.user import User, utcnow
from app.schemas.hospital import InventoryItemIn
from app.services.hospital_service import _hospital_profile, require_verified
from app.services.notification_service import notify_user

ALL_BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")


def stock_status(units: int, low_threshold: int) -> tuple[str, str]:
    if units <= 0:
        return "out", "Out"
    if units <= low_threshold:
        return "low", "Low"
    return "in_stock", "In stock"


def get_hospital_inventory(db: Session, user: User) -> list[dict]:
    _hospital_profile(user)
    rows = {
        row.blood_group: row
        for row in db.query(BloodInventory).filter(BloodInventory.hospital_id == user.id).all()
    }
    items = []
    for bg in ALL_BLOOD_GROUPS:
        row = rows.get(bg)
        units = row.units if row else 0
        threshold = row.low_threshold if row else 5
        status_code, status_label = stock_status(units, threshold)
        items.append(
            {
                "blood_group": bg,
                "units": units,
                "low_threshold": threshold,
                "status": status_code,
                "status_label": status_label,
                "updated_at": row.updated_at if row else None,
            }
        )
    return items


def update_hospital_inventory(db: Session, user: User, items: list[InventoryItemIn]) -> list[dict]:
    profile = require_verified(user)
    existing = {
        row.blood_group: row
        for row in db.query(BloodInventory).filter(BloodInventory.hospital_id == user.id).all()
    }
    admins = db.query(User).filter(User.role == "admin", User.status == "active").all()
    now = utcnow()

    for item in items:
        row = existing.get(item.blood_group)
        prev_units = row.units if row else 0
        prev_threshold = row.low_threshold if row else item.low_threshold
        prev_status, _ = stock_status(prev_units, prev_threshold)
        new_status, new_label = stock_status(item.units, item.low_threshold)

        is_new = row is None
        changed = is_new or prev_units != item.units or prev_threshold != item.low_threshold
        if row is None:
            row = BloodInventory(
                hospital_id=user.id,
                blood_group=item.blood_group,
                units=item.units,
                low_threshold=item.low_threshold,
                updated_at=now,
            )
            db.add(row)
            existing[item.blood_group] = row
        else:
            row.units = item.units
            row.low_threshold = item.low_threshold
            row.updated_at = now

        if changed:
            log = BloodInventoryLog(
                hospital_id=user.id,
                actor_id=user.id,
                blood_group=item.blood_group,
                previous_units=prev_units,
                new_units=item.units,
                low_threshold=item.low_threshold,
                note=item.note.strip() if item.note else None,
            )
            db.add(log)
            db.flush()

            if new_status in ("low", "out") and (is_new or prev_status != new_status or prev_units != item.units):
                alert_title = f"Low stock alert: {item.blood_group} ({new_label})"
                hosp_msg = (
                    f"{item.blood_group} stock at {profile.hospital_name} is {new_label.lower()} "
                    f"({item.units} unit(s), threshold {item.low_threshold})."
                )
                admin_msg = (
                    f"{profile.hospital_name} ({profile.city}) reported {new_label.lower()} {item.blood_group} stock."
                )
                notify_user(
                    db,
                    user.id,
                    "low_stock_alert",
                    alert_title,
                    hosp_msg,
                    "/hospital/inventory",
                    urgency="critical" if new_status == "out" else "urgent",
                    event_key=f"inv_hosp:{log.id}",
                    message_key="notif.low_stock_alert",
                    message_params={
                        "blood_group": item.blood_group,
                        "status": new_label,
                        "units": item.units,
                        "hospital": profile.hospital_name,
                    },
                )
                for admin in admins:
                    notify_user(
                        db,
                        admin.id,
                        "low_stock_alert",
                        alert_title,
                        admin_msg,
                        "/admin",
                        urgency="critical" if new_status == "out" else "urgent",
                        event_key=f"inv_admin:{log.id}",
                    )

    db.commit()
    return get_hospital_inventory(db, user)


def get_inventory_history(db: Session, user: User, limit: int = 50) -> list[dict]:
    _hospital_profile(user)
    rows = (
        db.query(BloodInventoryLog)
        .filter(BloodInventoryLog.hospital_id == user.id)
        .order_by(BloodInventoryLog.created_at.desc(), BloodInventoryLog.id.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": row.id,
            "blood_group": row.blood_group,
            "previous_units": row.previous_units,
            "new_units": row.new_units,
            "low_threshold": row.low_threshold,
            "note": row.note,
            "created_at": row.created_at,
        }
        for row in rows
    ]
