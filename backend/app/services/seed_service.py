"""Reusable demo data seeder for BloodLink CLI and first-start initialization."""

from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app import models  # noqa: F401
from app.core.config import settings
from app.core.security import hash_password
from app.database.session import SessionLocal, ensure_schema
from app.models.donation import DonationRecord
from app.models.donor import DonorProfile
from app.models.emergency import EmergencyRequest, RequestEvent, RequestResponse
from app.models.feedback import DonorFeedback
from app.models.hospital import HospitalProfile
from app.models.inventory import BloodInventory, BloodInventoryLog
from app.models.notification import Notification
from app.models.outbox import OutboxMessage
from app.models.user import User
from app.services.donation_service import (
    ensure_achievements,
    issue_certificate_for_donation,
    sync_donor_achievements,
)
from app.services.notification_service import notify_user

DEMO_PASSWORD_ADMIN = "DemoAdmin#2026"
DEMO_PASSWORD_HOSPITAL = "DemoHospital#2026"
DEMO_PASSWORD_DONOR = "DemoDonor#2026"

DONORS = [
    ("Aarav Shah", "donor01@bloodlink.demo", "9000000001", "O+", "Mumbai", "Andheri", 19.119, 72.846, True, date(2025, 11, 2)),
    ("Meera Iyer", "donor02@bloodlink.demo", "9000000002", "O+", "Mumbai", "Bandra", 19.055, 72.840, True, date(2026, 1, 18)),
    ("Rohan Das", "donor03@bloodlink.demo", "9000000003", "A+", "Bengaluru", "Indiranagar", 12.978, 77.640, True, date(2025, 9, 12)),
    ("Priya Nair", "donor04@bloodlink.demo", "9000000004", "A+", "Bengaluru", "Koramangala", 12.935, 77.624, False, date(2026, 3, 4)),
    ("Kabir Khan", "donor05@bloodlink.demo", "9000000005", "B+", "Delhi", "Connaught Place", 28.632, 77.220, True, None),
    ("Ananya Rao", "donor06@bloodlink.demo", "9000000006", "B-", "Hyderabad", "Banjara Hills", 17.415, 78.434, True, date(2025, 8, 21)),
    ("Vikram Singh", "donor07@bloodlink.demo", "9000000007", "AB+", "Chennai", "T Nagar", 13.041, 80.234, True, date(2026, 2, 9)),
    ("Sara Ali", "donor08@bloodlink.demo", "9000000008", "AB-", "Delhi", "Saket", 28.524, 77.207, True, None),
    ("Neha Gupta", "donor09@bloodlink.demo", "9000000009", "A-", "Mumbai", "Powai", 19.117, 72.905, True, date(2025, 12, 1)),
    ("Arjun Menon", "donor10@bloodlink.demo", "9000000010", "O-", "Bengaluru", "Whitefield", 12.969, 77.750, True, date(2025, 7, 15)),
]


def seed_demo_data(db: Session | None = None, *, print_output: bool = False) -> None:
    """Populate demo users, requests, donations, inventory, feedback, and alerts idempotently."""
    owns_session = db is None
    if owns_session:
        ensure_schema()
        db = SessionLocal()

    try:
        ensure_achievements(db)
        existing = db.query(User).filter(User.email == "admin@bloodlink.demo").first()
        if existing is None:
            admin = User(
                name="Platform Admin",
                email="admin@bloodlink.demo",
                phone="9000000100",
                password_hash=hash_password(DEMO_PASSWORD_ADMIN),
                role="admin",
                status="active",
            )
            verified_user = User(
                name="Anil Mehta",
                email="citygeneral@bloodlink.demo",
                phone="9000000101",
                password_hash=hash_password(DEMO_PASSWORD_HOSPITAL),
                role="hospital",
                status="active",
            )
            pending_user = User(
                name="Neha Kulkarni",
                email="riverside@bloodlink.demo",
                phone="9000000102",
                password_hash=hash_password(DEMO_PASSWORD_HOSPITAL),
                role="hospital",
                status="active",
            )
            db.add_all([admin, verified_user, pending_user])
            db.flush()

            db.add(
                HospitalProfile(
                    user_id=verified_user.id,
                    hospital_name="City General Hospital (demo)",
                    license_no="LIC-DEMO-1001",
                    address="12 Residency Road",
                    city="Bengaluru",
                    lat=12.9716,
                    lng=77.5946,
                    contact_person="Dr. Anil Mehta",
                    verification_status="verified",
                )
            )
            db.add(
                HospitalProfile(
                    user_id=pending_user.id,
                    hospital_name="Riverside Community Hospital (demo)",
                    license_no="LIC-DEMO-1002",
                    address="88 Lake View",
                    city="Mumbai",
                    lat=19.0760,
                    lng=72.8777,
                    contact_person="Neha Kulkarni",
                    verification_status="pending",
                )
            )

            donor_users = []
            for name, email, phone, group, city, area, lat, lng, available, last in DONORS:
                donor = User(
                    name=name,
                    email=email,
                    phone=phone,
                    password_hash=hash_password(DEMO_PASSWORD_DONOR),
                    role="donor",
                    status="active",
                )
                db.add(donor)
                db.flush()
                db.add(
                    DonorProfile(
                        user_id=donor.id,
                        blood_group=group,
                        city=city,
                        area=area,
                        lat=lat,
                        lng=lng,
                        available=available,
                        last_donation_date=last,
                    )
                )
                donor_users.append(donor)

            request_one = EmergencyRequest(
                hospital_id=verified_user.id,
                title="Demo: O+ support in Mumbai",
                blood_group="O+",
                units=3,
                urgency="critical",
                city="Mumbai",
                area="Andheri",
                description="Demo request. City General is coordinating an O+ need in Mumbai. This is sample data, not a live emergency.",
                status="responses_received",
            )
            request_two = EmergencyRequest(
                hospital_id=verified_user.id,
                title="Demo: A+ support in Bengaluru",
                blood_group="A+",
                units=2,
                urgency="urgent",
                city="Bengaluru",
                area="Indiranagar",
                description="Demo request. City General is coordinating an A+ need in Bengaluru. This is sample data, not a live emergency.",
                status="open",
            )
            db.add_all([request_one, request_two])
            db.flush()

            db.add(
                RequestResponse(
                    request_id=request_one.id,
                    donor_id=donor_users[0].id,
                    status="accepted",
                )
            )
            db.commit()
            if print_output:
                print("Demo base data created.")
        elif print_output:
            print("Demo base users already exist.")

        _seed_phase2_demo(db)
        if print_output:
            _print_logins()
    finally:
        if owns_session:
            db.close()


def seed_if_empty(db: Session | None = None) -> bool:
    """Seed demo data only on first start when no user records exist yet."""
    owns_session = db is None
    session = db or SessionLocal()
    try:
        if session.query(User.id).first() is not None:
            ensure_achievements(session)
            return False
        seed_demo_data(session, print_output=False)
        return True
    finally:
        if owns_session:
            session.close()


def _seed_phase2_demo(db: Session) -> None:
    admin = db.query(User).filter(User.email == "admin@bloodlink.demo").first()
    city_general = db.query(User).filter(User.email == "citygeneral@bloodlink.demo").first()
    donor_one = db.query(User).filter(User.email == "donor01@bloodlink.demo").first()
    donor_two = db.query(User).filter(User.email == "donor02@bloodlink.demo").first()
    donor_three = db.query(User).filter(User.email == "donor03@bloodlink.demo").first()
    if not (admin and city_general and donor_one and donor_three):
        return

    if city_general.hospital_profile and city_general.hospital_profile.lat is None:
        city_general.hospital_profile.lat = 12.9716
        city_general.hospital_profile.lng = 77.5946

    req_one = db.query(EmergencyRequest).order_by(EmergencyRequest.id.asc()).first()
    if req_one and db.query(RequestEvent).filter(RequestEvent.request_id == req_one.id).count() == 0:
        db.add_all(
            [
                RequestEvent(
                    request_id=req_one.id,
                    actor_id=city_general.id,
                    event_type="created",
                    status_value="open",
                    description="Demo request created by City General Hospital.",
                ),
                RequestEvent(
                    request_id=req_one.id,
                    actor_id=donor_one.id,
                    event_type="donor_response",
                    status_value="accepted",
                    description="Aarav Shah responded: accepted.",
                ),
            ]
        )

    if db.query(DonationRecord).count() == 0:
        verified_demo = DonationRecord(
            donor_id=donor_one.id,
            hospital_id=city_general.id,
            request_id=req_one.id if req_one else None,
            blood_group="O+",
            units=1,
            donation_date=date(2025, 11, 2),
            verification_status="verified",
            reference_code="DON-DEMO-0001",
            notes="Sample verified donation record (demo data).",
            verified_by=admin.id,
            is_demo=True,
        )
        pending_demo = DonationRecord(
            donor_id=donor_three.id,
            hospital_id=city_general.id,
            request_id=None,
            blood_group="A+",
            units=1,
            donation_date=date(2026, 2, 14),
            verification_status="pending",
            reference_code="DON-DEMO-0002",
            notes="Sample pending verification donation record (demo data).",
            is_demo=True,
        )
        db.add_all([verified_demo, pending_demo])
        db.flush()
        issue_certificate_for_donation(db, verified_demo)
        sync_donor_achievements(db, donor_one.id)

    if donor_two and db.query(DonationRecord).filter(DonationRecord.reference_code == "DON-DEMO-0003").first() is None:
        recent_date = date.today() - timedelta(days=20)
        recent_demo = DonationRecord(
            donor_id=donor_two.id,
            hospital_id=city_general.id,
            request_id=None,
            blood_group="O+",
            units=1,
            donation_date=recent_date,
            verification_status="verified",
            reference_code="DON-DEMO-0003",
            notes="Sample recent verified donation within cooldown window (demo data).",
            verified_by=admin.id,
            is_demo=True,
        )
        db.add(recent_demo)
        db.flush()
        if donor_two.donor_profile:
            donor_two.donor_profile.last_donation_date = recent_date
        issue_certificate_for_donation(db, recent_demo)
        sync_donor_achievements(db, donor_two.id)

    if db.query(Notification).filter(Notification.is_demo.is_(True)).count() == 0:
        notify_user(
            db,
            donor_one.id,
            "emergency_request",
            "Demo: Critical O+ request in Mumbai",
            "City General Hospital (demo) in Mumbai posted a critical O+ blood request.",
            f"/donor/requests/{req_one.id}" if req_one else "/donor/requests",
            request_id=req_one.id if req_one else None,
            urgency="critical",
            event_key="demo:donor01:crit",
            is_demo=True,
        )
        notify_user(
            db,
            donor_one.id,
            "certificate_ready",
            "Demo: Donation certificate ready",
            "Your sample verified donation certificate is ready to download.",
            "/donor/certificates",
            event_key="demo:donor01:cert",
            is_demo=True,
        )
        notify_user(
            db,
            city_general.id,
            "request_response",
            "Demo: Donor accepted request",
            "Aarav Shah accepted your emergency request 'Demo: O+ support in Mumbai'.",
            f"/hospital/requests/{req_one.id}" if req_one else "/hospital/requests",
            request_id=req_one.id if req_one else None,
            urgency="critical",
            event_key="demo:citygeneral:resp",
            is_demo=True,
        )
        notify_user(
            db,
            city_general.id,
            "hospital_verification",
            "Demo: Hospital verified",
            "City General Hospital (demo) is verified for donor search and requests.",
            "/hospital/verification",
            event_key="demo:citygeneral:verif",
            is_demo=True,
        )
        notify_user(
            db,
            admin.id,
            "hospital_registered",
            "Demo: Hospital awaiting review",
            "Riverside Community Hospital (demo) is pending verification.",
            "/admin/hospitals",
            event_key="demo:admin:hosp",
            is_demo=True,
        )

    if db.query(OutboxMessage).count() == 0:
        frontend_url = settings.FRONTEND_URL.rstrip("/")
        req_link = f"{frontend_url}/donor/requests/{req_one.id}" if req_one else f"{frontend_url}/donor/requests"
        db.add(
            OutboxMessage(
                donor_id=donor_one.id,
                request_id=req_one.id if req_one else None,
                channel="email",
                subject="[CRITICAL] O+ blood request in Mumbai",
                body=f"Urgency: Critical | Blood Group: O+ | Hospital: City General Hospital (demo) | City: Mumbai | Respond here: {req_link}",
                status="demo",
                is_demo=True,
            )
        )

    if db.query(EmergencyRequest).count() < 3:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        req_three = EmergencyRequest(
            hospital_id=city_general.id,
            title="Demo: O+ fulfilled request in Bengaluru",
            blood_group="O+",
            units=2,
            urgency="urgent",
            city="Bengaluru",
            area="Residency Road",
            description="Sample fulfilled request for analytics demo.",
            status="fulfilled",
            created_at=now - timedelta(hours=3),
            updated_at=now - timedelta(hours=1),
        )
        db.add(req_three)
        db.flush()
        db.add(
            RequestResponse(
                request_id=req_three.id,
                donor_id=donor_one.id,
                status="donation_confirmed",
                created_at=now - timedelta(hours=2, minutes=30),
                updated_at=now - timedelta(hours=1),
            )
        )
        db.add(
            RequestEvent(
                request_id=req_three.id,
                actor_id=city_general.id,
                event_type="status_changed",
                status_value="fulfilled",
                description="Demo request marked fulfilled.",
                created_at=now - timedelta(hours=1),
            )
        )

    if db.query(BloodInventory).count() == 0:
        demo_stock = [
            ("A+", 14, 5),
            ("A-", 3, 5),
            ("B+", 10, 5),
            ("B-", 0, 4),
            ("AB+", 6, 4),
            ("AB-", 2, 3),
            ("O+", 18, 6),
            ("O-", 4, 5),
        ]
        for bg, units, threshold in demo_stock:
            db.add(
                BloodInventory(
                    hospital_id=city_general.id,
                    blood_group=bg,
                    units=units,
                    low_threshold=threshold,
                )
            )
            db.add(
                BloodInventoryLog(
                    hospital_id=city_general.id,
                    actor_id=city_general.id,
                    blood_group=bg,
                    previous_units=0,
                    new_units=units,
                    low_threshold=threshold,
                    note="Initial demo stock seed",
                )
            )

    if db.query(DonorFeedback).count() == 0:
        d1_verified = (
            db.query(DonationRecord)
            .filter(DonationRecord.donor_id == donor_one.id, DonationRecord.verification_status == "verified")
            .first()
        )
        if d1_verified:
            db.add(
                DonorFeedback(
                    donation_id=d1_verified.id,
                    request_id=d1_verified.request_id,
                    hospital_id=city_general.id,
                    donor_id=donor_one.id,
                    punctuality=5,
                    communication=5,
                    comment="Demo feedback: arrived promptly and communicated clearly.",
                    is_demo=True,
                )
            )

    db.commit()


def _print_logins() -> None:
    print("")
    print("DEMO LOGINS (sample data, not real people)")
    print("Admin     admin@bloodlink.demo          " + DEMO_PASSWORD_ADMIN)
    print("Hospital  citygeneral@bloodlink.demo    " + DEMO_PASSWORD_HOSPITAL + "  (verified)")
    print("Hospital  riverside@bloodlink.demo      " + DEMO_PASSWORD_HOSPITAL + "  (pending)")
    print("Donors    donor01@bloodlink.demo ... donor10@bloodlink.demo")
    print("          password for every donor:     " + DEMO_PASSWORD_DONOR)
    print("donor01 and donor02 are O+ in Mumbai. donor03 and donor04 are A+ in Bengaluru.")
    print("")
