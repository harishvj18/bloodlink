from abc import ABC, abstractmethod
from datetime import timedelta
from email.message import EmailMessage
import logging
import smtplib

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.emergency import EmergencyRequest
from app.models.outbox import OutboxMessage
from app.models.user import User, utcnow

logger = logging.getLogger("bloodlink.alerts")


class AlertChannel(ABC):
    channel_name: str = ""

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if live provider credentials are configured."""

    @abstractmethod
    def send_live(self, donor: User, subject: str, body: str) -> None:
        """Send via the live external provider."""


class EmailAlertChannel(AlertChannel):
    channel_name = "email"

    def is_configured(self) -> bool:
        return bool(settings.SMTP_HOST and settings.SMTP_FROM)

    def send_live(self, donor: User, subject: str, body: str) -> None:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM
        msg["To"] = donor.email
        msg.set_content(body)
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)


class SmsAlertChannel(AlertChannel):
    channel_name = "sms"

    def is_configured(self) -> bool:
        return bool(
            settings.TWILIO_ACCOUNT_SID
            and settings.TWILIO_AUTH_TOKEN
            and settings.TWILIO_FROM_NUMBER
        )

    def send_live(self, donor: User, subject: str, body: str) -> None:
        url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
        res = httpx.post(
            url,
            auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
            data={"From": settings.TWILIO_FROM_NUMBER, "To": donor.phone, "Body": f"{subject}\n{body}"},
            timeout=10.0,
        )
        res.raise_for_status()


class WhatsAppAlertChannel(AlertChannel):
    channel_name = "whatsapp"

    def is_configured(self) -> bool:
        return bool(
            settings.TWILIO_ACCOUNT_SID
            and settings.TWILIO_AUTH_TOKEN
            and settings.TWILIO_WHATSAPP_FROM
        )

    def send_live(self, donor: User, subject: str, body: str) -> None:
        url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
        from_wa = (
            settings.TWILIO_WHATSAPP_FROM
            if settings.TWILIO_WHATSAPP_FROM.startswith("whatsapp:")
            else f"whatsapp:{settings.TWILIO_WHATSAPP_FROM}"
        )
        to_wa = donor.phone if donor.phone.startswith("whatsapp:") else f"whatsapp:{donor.phone}"
        res = httpx.post(
            url,
            auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
            data={"From": from_wa, "To": to_wa, "Body": f"{subject}\n{body}"},
            timeout=10.0,
        )
        res.raise_for_status()


EXTERNAL_CHANNELS: dict[str, AlertChannel] = {
    "email": EmailAlertChannel(),
    "sms": SmsAlertChannel(),
    "whatsapp": WhatsAppAlertChannel(),
}


def build_request_alert_content(request: EmergencyRequest, hospital_name: str) -> tuple[str, str]:
    link = f"{settings.FRONTEND_URL.rstrip('/')}/donor/requests/{request.id}"
    subject = f"[{request.urgency.upper()}] {request.blood_group} blood request in {request.city}"
    body = (
        f"Urgency: {request.urgency.capitalize()} | "
        f"Blood Group: {request.blood_group} | "
        f"Hospital: {hospital_name} | "
        f"City: {request.city} | "
        f"Respond here: {link}"
    )
    return subject, body


def recent_alert_count(db: Session, donor_id: int) -> int:
    one_hour_ago = utcnow() - timedelta(hours=1)
    db_count = (
        db.query(OutboxMessage)
        .filter(
            OutboxMessage.donor_id == donor_id,
            OutboxMessage.status.in_(["demo", "sent"]),
            OutboxMessage.created_at >= one_hour_ago,
        )
        .count()
    )
    pending_count = sum(
        1
        for obj in db.new
        if isinstance(obj, OutboxMessage)
        and obj.donor_id == donor_id
        and obj.status in ("demo", "sent")
    )
    return db_count + pending_count


def dispatch_request_alerts(
    db: Session,
    donor: User,
    request: EmergencyRequest,
    hospital_name: str,
) -> list[OutboxMessage]:
    """Dispatch opt-in external channel alerts for a request with hourly rate limiting and demo fallback."""
    profile = donor.donor_profile
    if profile is None:
        return []

    enabled = []
    if profile.alert_email:
        enabled.append("email")
    if profile.alert_sms:
        enabled.append("sms")
    if profile.alert_whatsapp:
        enabled.append("whatsapp")

    if not enabled:
        return []

    subject, body = build_request_alert_content(request, hospital_name)
    sent_items: list[OutboxMessage] = []
    max_per_hour = max(1, settings.ALERT_MAX_PER_HOUR)

    for channel_name in enabled:
        if recent_alert_count(db, donor.id) >= max_per_hour:
            logger.warning("Alert rate limit reached for donor_id=%s (%s/hr)", donor.id, max_per_hour)
            break

        channel = EXTERNAL_CHANNELS[channel_name]
        if channel.is_configured():
            try:
                channel.send_live(donor, subject, body)
                status = "sent"
                is_demo = False
            except Exception:
                logger.exception("Live %s alert failed for donor_id=%s; storing failed entry", channel_name, donor.id)
                status = "failed"
                is_demo = False
        else:
            logger.info("[DEMO %s] donor_id=%s subject=%s body=%s", channel_name.upper(), donor.id, subject, body)
            status = "demo"
            is_demo = True

        entry = OutboxMessage(
            donor_id=donor.id,
            request_id=request.id,
            channel=channel_name,
            subject=subject[:160],
            body=body,
            status=status,
            is_demo=is_demo,
        )
        db.add(entry)
        sent_items.append(entry)

    return sent_items
