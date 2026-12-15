from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.core.rate_limit import extract_client_ip
from app.database.session import get_db
from app.models.user import User
from app.schemas.admin import (
    AdminAnalyticsOut,
    AdminHospitalOut,
    AdminRequestOut,
    AdminRequestStatusIn,
    AdminStatsOut,
    AdminUserOut,
    AnnouncementIn,
    AuditLogOut,
    EscalationRunOut,
    OutboxItemOut,
    PlatformSettingsOut,
    PlatformSettingsUpdate,
    UserStatusIn,
    VerifyIn,
)
from app.schemas.donor import DonationOut
from app.schemas.hospital import DonationVerifyIn
from app.services.admin_service import (
    analytics,
    list_all_donations,
    list_all_requests,
    list_hospitals,
    list_outbox,
    list_users,
    send_announcement,
    set_user_status,
    stats,
    update_request_status,
    verify_donation,
    verify_hospital,
)
from app.services.audit_service import list_audit_logs, log_audit
from app.services.escalation_service import run_escalation_check
from app.services.settings_service import get_platform_settings, update_platform_settings

router = APIRouter()


@router.get("/hospitals", response_model=list[AdminHospitalOut])
def hospitals(db: Session = Depends(get_db), _user=Depends(require_roles("admin"))):
    return list_hospitals(db)


@router.patch("/hospitals/{hospital_id}/verify", response_model=AdminHospitalOut)
def verify(
    hospital_id: int,
    data: VerifyIn,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_roles("admin")),
):
    return verify_hospital(db, admin_user, hospital_id, data.action, client_ip=extract_client_ip(request))


@router.get("/stats", response_model=AdminStatsOut)
def admin_stats(db: Session = Depends(get_db), _user=Depends(require_roles("admin"))):
    return stats(db)


@router.get("/users", response_model=list[AdminUserOut])
def users(
    role: str | None = Query(default=None),
    status: str | None = Query(default=None),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("admin")),
):
    return list_users(db, role=role, status=status, q=q)


@router.patch("/users/{user_id}/status", response_model=AdminUserOut)
def patch_user_status(
    user_id: int,
    data: UserStatusIn,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_roles("admin")),
):
    return set_user_status(db, admin_user, user_id, data.status, client_ip=extract_client_ip(request))


@router.get("/requests", response_model=list[AdminRequestOut])
def requests_list(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("admin")),
):
    return list_all_requests(db, status=status)


@router.patch("/requests/{request_id}/status", response_model=AdminRequestOut)
def patch_request_status(
    request_id: int,
    data: AdminRequestStatusIn,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_roles("admin")),
):
    return update_request_status(db, admin_user, request_id, data)


@router.get("/donations", response_model=list[DonationOut])
def donations_list(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("admin")),
):
    return list_all_donations(db, status=status)


@router.patch("/donations/{donation_id}/verify", response_model=DonationOut)
def patch_donation_verify(
    donation_id: int,
    data: DonationVerifyIn,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_roles("admin")),
):
    return verify_donation(db, admin_user, donation_id, data, client_ip=extract_client_ip(request))


@router.get("/analytics", response_model=AdminAnalyticsOut)
def admin_analytics(db: Session = Depends(get_db), _user=Depends(require_roles("admin"))):
    return analytics(db)


@router.post("/announcements")
def post_announcement(
    data: AnnouncementIn,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_roles("admin")),
):
    return send_announcement(db, admin_user, data)


@router.get("/settings", response_model=PlatformSettingsOut)
def get_settings(db: Session = Depends(get_db), _admin_user: User = Depends(require_roles("admin"))):
    return get_platform_settings(db)


@router.patch("/settings", response_model=PlatformSettingsOut)
def patch_settings(
    data: PlatformSettingsUpdate,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_roles("admin")),
):
    updated = update_platform_settings(
        db,
        admin_user,
        cooldown_days=data.cooldown_days,
        escalation_minutes=data.escalation_minutes,
    )
    log_audit(
        db,
        actor_id=admin_user.id,
        action="settings_updated",
        target_type="settings",
        target_id=None,
        ip=extract_client_ip(request),
        detail=f"cooldown_days={updated['cooldown_days']}, escalation_minutes={updated['escalation_minutes']}",
    )
    db.commit()
    return updated


@router.get("/audit", response_model=list[AuditLogOut])
def admin_audit(
    action: str | None = Query(default=None),
    target_type: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _admin_user: User = Depends(require_roles("admin")),
):
    return list_audit_logs(db, action=action, target_type=target_type, limit=limit, offset=offset)


@router.post("/escalations/run", response_model=EscalationRunOut)
def trigger_escalation_check(
    force: bool = Query(default=False),
    db: Session = Depends(get_db),
    _admin_user: User = Depends(require_roles("admin")),
):
    return run_escalation_check(db, force=force)


@router.get("/outbox", response_model=list[OutboxItemOut])
def admin_outbox(
    channel: str | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
    _admin_user: User = Depends(require_roles("admin")),
):
    return list_outbox(db, channel=channel, status=status, limit=limit)
