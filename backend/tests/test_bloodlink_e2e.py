from datetime import date, timedelta
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_bloodlink_unused.db")

from app.core.rate_limit import reset_rate_limiter  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.database.session import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.donation_service import ensure_achievements  # noqa: E402


@pytest.fixture()
def client(tmp_path):
    reset_rate_limiter()
    db_file = tmp_path / "test_bloodlink.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as db:
        ensure_achievements(db)
        admin = User(
            name="Test Admin",
            email="admin@example.com",
            phone="9999999999",
            password_hash=hash_password("AdminPass#123"),
            role="admin",
            status="active",
        )
        db.add(admin)
        db.commit()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_full_bloodlink_workflows(client: TestClient):
    # 1. Health & QR & Public stats
    assert client.get("/health").status_code == 200
    qr_res = client.get("/public/qr?target=/hospital/search")
    assert qr_res.status_code == 200
    assert qr_res.content[:4] == b"\x89PNG"

    # 2. Register donor and hospital
    donor_res = client.post(
        "/auth/register/donor",
        json={
            "name": "Ravi Kumar",
            "email": "ravi@example.com",
            "phone": "9876543210",
            "password": "DonorPassword#1",
            "blood_group": "O+",
            "city": "Mumbai",
            "area": "Andheri",
            "address": "101 Secret Street",
            "lat": 19.119,
            "lng": 72.846,
            "available": True,
        },
    )
    assert donor_res.status_code == 201, donor_res.text
    donor_token = donor_res.json()["access_token"]
    donor_id = donor_res.json()["user"]["id"]

    hosp_res = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. Rao",
            "email": "care@example.com",
            "phone": "9123456789",
            "password": "HospPassword#1",
            "hospital_name": "Care Medical Center",
            "license_no": "LIC-9001",
            "address": "45 Marine Drive",
            "city": "Mumbai",
            "lat": 19.076,
            "lng": 72.877,
            "contact_person": "Dr. Rao",
        },
    )
    assert hosp_res.status_code == 201, hosp_res.text
    hosp_token = hosp_res.json()["access_token"]
    hosp_profile_id = hosp_res.json()["user"]["hospital_profile"]["id"]

    # 3. Unverified hospital cannot search donors or create requests
    assert client.get("/hospital/donors/search", headers=_auth_headers(hosp_token)).status_code == 403
    assert (
        client.post(
            "/hospital/requests",
            headers=_auth_headers(hosp_token),
            json={
                "title": "Urgent O+ needed",
                "blood_group": "O+",
                "units": 2,
                "urgency": "critical",
                "city": "Mumbai",
                "description": "Emergency surgical support needed.",
            },
        ).status_code
        == 403
    )

    # 4. Admin login and hospital approval
    admin_login = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#123"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]

    # Non-admin blocked from admin endpoints
    assert client.get("/admin/stats", headers=_auth_headers(donor_token)).status_code == 403

    verify_res = client.patch(
        f"/admin/hospitals/{hosp_profile_id}/verify",
        headers=_auth_headers(admin_token),
        json={"action": "approve"},
    )
    assert verify_res.status_code == 200
    assert verify_res.json()["verification_status"] == "verified"

    # 5. Verified hospital donor search with distance & privacy check
    search_res = client.get(
        "/hospital/donors/search?blood_group=O%2B&city=Mumbai&max_distance_km=50",
        headers=_auth_headers(hosp_token),
    )
    assert search_res.status_code == 200
    donors = search_res.json()
    assert len(donors) == 1
    assert donors[0]["display_name"] == "Ravi Kumar"
    assert donors[0]["distance_km"] is not None
    assert "email" not in donors[0]
    assert "phone" not in donors[0]
    assert "address" not in donors[0]

    # 6. Emergency request creation -> donor notification -> donor accept
    req_res = client.post(
        "/hospital/requests",
        headers=_auth_headers(hosp_token),
        json={
            "title": "Urgent O+ surgical need",
            "blood_group": "O+",
            "units": 2,
            "urgency": "critical",
            "city": "Mumbai",
            "area": "Andheri",
            "contact_info": "Blood bank ext 101",
            "description": "Immediate surgical coordination needed.",
        },
    )
    assert req_res.status_code == 201
    request_id = req_res.json()["id"]

    notifs_res = client.get("/notifications", headers=_auth_headers(donor_token))
    assert notifs_res.status_code == 200
    assert notifs_res.json()["unread_count"] >= 1

    respond_res = client.post(
        f"/donor/requests/{request_id}/respond",
        headers=_auth_headers(donor_token),
        json={"status": "accepted"},
    )
    assert respond_res.status_code == 200
    assert respond_res.json()["my_response"] == "accepted"

    # Accepting does NOT increment verified donations
    donor_profile = client.get("/donor/profile", headers=_auth_headers(donor_token)).json()
    assert donor_profile["verified_donations_count"] == 0

    # 7. Request tracking & response coordination
    detail_res = client.get(f"/hospital/requests/{request_id}", headers=_auth_headers(hosp_token))
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert len(detail["responses"]) == 1
    assert len(detail["events"]) >= 2
    response_id = detail["responses"][0]["id"]

    contact_res = client.patch(
        f"/hospital/requests/{request_id}/responses/{response_id}",
        headers=_auth_headers(hosp_token),
        json={"status": "contacted"},
    )
    assert contact_res.status_code == 200
    assert contact_res.json()["status"] == "in_progress"

    # 8. Pending donation -> cannot issue certificate yet; admin verifies -> certificate & achievement unlocked
    pending_don = client.post(
        "/hospital/donations",
        headers=_auth_headers(hosp_token),
        json={
            "donor_id": donor_id,
            "request_id": request_id,
            "units": 1,
            "donation_date": str(date.today()),
            "notes": "Completed donation",
            "verify_now": False,
        },
    )
    assert pending_don.status_code == 201
    donation_id = pending_don.json()["id"]
    assert pending_don.json()["verification_status"] == "pending"
    assert client.get("/donor/certificates", headers=_auth_headers(donor_token)).json() == []

    # Admin verifies donation
    verify_don = client.patch(
        f"/admin/donations/{donation_id}/verify",
        headers=_auth_headers(admin_token),
        json={"status": "verified"},
    )
    assert verify_don.status_code == 200
    assert verify_don.json()["verification_status"] == "verified"
    cert_id = verify_don.json()["certificate_id"]
    cert_number = verify_don.json()["certificate_number"]
    assert cert_id is not None

    # 9. Donor verified count, achievements, PDF download, and public verification
    donor_profile_after = client.get("/donor/profile", headers=_auth_headers(donor_token)).json()
    assert donor_profile_after["verified_donations_count"] == 1

    ach_res = client.get("/donor/achievements", headers=_auth_headers(donor_token))
    assert ach_res.status_code == 200
    assert ach_res.json()["unlocked_count"] == 1
    assert ach_res.json()["achievements"][0]["unlocked"] is True

    pdf_res = client.get(f"/donor/certificates/{cert_id}/download", headers=_auth_headers(donor_token))
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content[:4] == b"%PDF"

    pub_verify = client.get(f"/public/certificates/verify/{cert_number}")
    assert pub_verify.status_code == 200
    assert pub_verify.json()["valid"] is True
    assert pub_verify.json()["donor_display_name"] == "Ravi Kumar"

    # 10. Admin analytics, announcements, and user suspension
    analytics_res = client.get("/admin/analytics", headers=_auth_headers(admin_token))
    assert analytics_res.status_code == 200
    assert len(analytics_res.json()["blood_group_distribution"]) >= 1

    ann_res = client.post(
        "/admin/announcements",
        headers=_auth_headers(admin_token),
        json={"title": "Maintenance Notice", "message": "System check tonight.", "target_role": "all"},
    )
    assert ann_res.status_code == 200
    assert ann_res.json()["sent_to"] == 2

    suspend_res = client.patch(
        f"/admin/users/{donor_id}/status",
        headers=_auth_headers(admin_token),
        json={"status": "suspended"},
    )
    assert suspend_res.status_code == 200
    assert client.get("/donor/profile", headers=_auth_headers(donor_token)).status_code == 401


def test_notifications_audit_and_live_location_sharing(client: TestClient):
    # Register matching available donor, matching unavailable donor, and non-matching donor
    d_match = client.post(
        "/auth/register/donor",
        json={
            "name": "Match Available",
            "email": "dmatch@example.com",
            "phone": "9000001001",
            "password": "Password#1",
            "blood_group": "A+",
            "city": "Delhi",
            "area": "Saket",
            "available": True,
        },
    ).json()
    d_unavail = client.post(
        "/auth/register/donor",
        json={
            "name": "Match Unavailable",
            "email": "dunavail@example.com",
            "phone": "9000001002",
            "password": "Password#1",
            "blood_group": "A+",
            "city": "Delhi",
            "area": "Saket",
            "available": False,
        },
    ).json()
    d_other = client.post(
        "/auth/register/donor",
        json={
            "name": "Other City",
            "email": "dother@example.com",
            "phone": "9000001003",
            "password": "Password#1",
            "blood_group": "B+",
            "city": "Pune",
            "area": "Kothrud",
            "available": True,
        },
    ).json()

    # Register two hospitals and approve both
    h1 = client.post(
        "/auth/register/hospital",
        json={
            "name": "Hosp One",
            "email": "h1@example.com",
            "phone": "9000002001",
            "password": "Password#1",
            "hospital_name": "Metro Hospital",
            "license_no": "LIC-H1",
            "address": "1 Main Rd",
            "city": "Delhi",
            "lat": 28.524,
            "lng": 77.207,
            "contact_person": "Dr. One",
        },
    ).json()
    h2 = client.post(
        "/auth/register/hospital",
        json={
            "name": "Hosp Two",
            "email": "h2@example.com",
            "phone": "9000002002",
            "password": "Password#1",
            "hospital_name": "North Hospital",
            "license_no": "LIC-H2",
            "address": "2 Main Rd",
            "city": "Delhi",
            "contact_person": "Dr. Two",
        },
    ).json()

    admin_token = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#123"},
    ).json()["access_token"]
    for h in (h1, h2):
        hid = h["user"]["hospital_profile"]["id"]
        assert (
            client.patch(
                f"/admin/hospitals/{hid}/verify",
                headers=_auth_headers(admin_token),
                json={"action": "approve"},
            ).status_code
            == 200
        )

    h1_token = h1["access_token"]
    h2_token = h2["access_token"]
    d_match_token = d_match["access_token"]
    d_unavail_token = d_unavail["access_token"]
    d_other_token = d_other["access_token"]

    # Create critical A+ request in Delhi
    req = client.post(
        "/hospital/requests",
        headers=_auth_headers(h1_token),
        json={
            "title": "Critical A+ Surgery",
            "blood_group": "A+",
            "units": 2,
            "urgency": "critical",
            "city": "Delhi",
            "description": "Immediate trauma support.",
        },
    )
    assert req.status_code == 201
    req_id = req.json()["id"]

    # Matching available donor received exactly 1 emergency_request notification with request_id & critical urgency
    n_match = client.get("/notifications", headers=_auth_headers(d_match_token)).json()
    req_notifs = [n for n in n_match["items"] if n["type"] == "emergency_request"]
    assert len(req_notifs) == 1
    assert req_notifs[0]["request_id"] == req_id
    assert req_notifs[0]["urgency"] == "critical"
    assert "Metro Hospital" in req_notifs[0]["message"]
    assert "Delhi" in req_notifs[0]["message"]

    # Unavailable or non-matching donors received none
    n_unavail = client.get("/notifications", headers=_auth_headers(d_unavail_token)).json()
    assert [n for n in n_unavail["items"] if n["type"] == "emergency_request"] == []
    n_other = client.get("/notifications", headers=_auth_headers(d_other_token)).json()
    assert [n for n in n_other["items"] if n["type"] == "emergency_request"] == []

    # One user cannot read another user's notification
    notif_id = req_notifs[0]["id"]
    assert client.patch(f"/notifications/{notif_id}/read", headers=_auth_headers(d_other_token)).status_code == 403

    # Unread count endpoint works
    assert client.get("/notifications/unread-count", headers=_auth_headers(d_match_token)).json()["unread_count"] >= 1

    # Non-accepted donor gets 403 when trying to share location
    assert (
        client.post(
            f"/donor/requests/{req_id}/location",
            headers=_auth_headers(d_match_token),
            json={"latitude": 28.53, "longitude": 77.21, "accuracy": 15.0},
        ).status_code
        == 403
    )

    # Matching donor accepts -> hospital is notified with display name only
    assert (
        client.post(
            f"/donor/requests/{req_id}/respond",
            headers=_auth_headers(d_match_token),
            json={"status": "accepted"},
        ).status_code
        == 200
    )
    h1_notifs = client.get("/notifications", headers=_auth_headers(h1_token)).json()
    resp_notifs = [n for n in h1_notifs["items"] if n["type"] == "request_response"]
    assert len(resp_notifs) == 1
    assert "Match Available" in resp_notifs[0]["message"]
    assert "9000001001" not in resp_notifs[0]["message"]

    # Accepted donor can post location, owning hospital can read it, another hospital gets 403
    loc_post = client.post(
        f"/donor/requests/{req_id}/location",
        headers=_auth_headers(d_match_token),
        json={"latitude": 28.535, "longitude": 77.215, "accuracy": 12.0},
    )
    assert loc_post.status_code == 200
    assert loc_post.json()["sharing_active"] is True

    loc_read = client.get(f"/hospital/requests/{req_id}/donor-locations", headers=_auth_headers(h1_token))
    assert loc_read.status_code == 200
    donors_loc = loc_read.json()["donors"]
    assert len(donors_loc) == 1
    assert donors_loc[0]["display_name"] == "Match Available"
    assert donors_loc[0]["distance_km"] is not None
    assert donors_loc[0]["eta_minutes"] is not None
    assert "phone" not in donors_loc[0]
    assert "email" not in donors_loc[0]

    assert client.get(f"/hospital/requests/{req_id}/donor-locations", headers=_auth_headers(h2_token)).status_code == 403

    # Fulfilling request deletes stored donor locations and notifies responding donor
    assert (
        client.patch(
            f"/hospital/requests/{req_id}/status",
            headers=_auth_headers(h1_token),
            json={"status": "fulfilled"},
        ).status_code
        == 200
    )
    after_fulfill = client.get(f"/hospital/requests/{req_id}/donor-locations", headers=_auth_headers(h1_token)).json()
    assert after_fulfill["donors"] == []


def test_stage1_eligibility_reminder(client: TestClient):
    # Admin login and default cooldown_days check
    admin_token = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#123"},
    ).json()["access_token"]

    settings_res = client.get("/admin/settings", headers=_auth_headers(admin_token))
    assert settings_res.status_code == 200
    assert settings_res.json()["cooldown_days"] == 90

    # Register two O+ donors in Chennai: Aaron (recent verified donation) and Zoya (no verified donations)
    d_recent = client.post(
        "/auth/register/donor",
        json={
            "name": "Aaron Recent",
            "email": "aaron.recent@example.com",
            "phone": "9000011111",
            "password": "Password#1",
            "blood_group": "O+",
            "city": "Chennai",
            "area": "Adyar",
            "available": True,
        },
    ).json()
    d_fresh = client.post(
        "/auth/register/donor",
        json={
            "name": "Zoya Fresh",
            "email": "zoya.fresh@example.com",
            "phone": "9000011112",
            "password": "Password#1",
            "blood_group": "O+",
            "city": "Chennai",
            "area": "T Nagar",
            "available": True,
        },
    ).json()
    d_recent_token = d_recent["access_token"]
    d_recent_id = d_recent["user"]["id"]

    # Non-admin cannot access or modify admin settings
    assert client.get("/admin/settings", headers=_auth_headers(d_recent_token)).status_code == 403
    assert client.patch("/admin/settings", headers=_auth_headers(d_recent_token), json={"cooldown_days": 30}).status_code == 403

    # Register and verify a hospital
    hosp = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. Dev",
            "email": "chennai.hosp@example.com",
            "phone": "9000022222",
            "password": "Password#1",
            "hospital_name": "Chennai Care Hospital",
            "license_no": "LIC-CHN-1",
            "address": "10 Anna Salai",
            "city": "Chennai",
            "contact_person": "Dr. Dev",
        },
    ).json()
    hosp_token = hosp["access_token"]
    hosp_pid = hosp["user"]["hospital_profile"]["id"]
    assert (
        client.patch(
            f"/admin/hospitals/{hosp_pid}/verify",
            headers=_auth_headers(admin_token),
            json={"action": "approve"},
        ).status_code
        == 200
    )

    # Record a verified donation 10 days ago for Aaron
    ten_days_ago = date.today() - timedelta(days=10)
    don_res = client.post(
        "/hospital/donations",
        headers=_auth_headers(hosp_token),
        json={
            "donor_id": d_recent_id,
            "units": 1,
            "donation_date": str(ten_days_ago),
            "verify_now": True,
        },
    )
    assert don_res.status_code == 201

    # Donor profile shows cooldown details and next suggested date
    profile = client.get("/donor/profile", headers=_auth_headers(d_recent_token)).json()
    assert profile["days_since_last_verified_donation"] == 10
    assert profile["recently_donated"] is True
    assert profile["eligibility_reminder"] == "Recently donated: follow medical guidance"
    assert profile["next_suggested_date"] == str(ten_days_ago + timedelta(days=90))

    # Hospital donor search shows both by default, ranks Zoya above Aaron, and flags Aaron
    search_default = client.get(
        "/hospital/donors/search?blood_group=O%2B&city=Chennai",
        headers=_auth_headers(hosp_token),
    ).json()
    assert [d["display_name"] for d in search_default] == ["Zoya Fresh", "Aaron Recent"]
    assert search_default[0]["recently_donated"] is False
    assert search_default[1]["recently_donated"] is True
    assert search_default[1]["eligibility_reminder"] == "Recently donated: follow medical guidance"
    assert "phone" not in search_default[1]
    assert "email" not in search_default[1]

    # hide_recent=true hides Aaron
    search_hidden = client.get(
        "/hospital/donors/search?blood_group=O%2B&city=Chennai&hide_recent=true",
        headers=_auth_headers(hosp_token),
    ).json()
    assert [d["display_name"] for d in search_hidden] == ["Zoya Fresh"]

    # Request matching flags Aaron but never hard-blocks responding
    req = client.post(
        "/hospital/requests",
        headers=_auth_headers(hosp_token),
        json={
            "title": "O+ Need in Chennai",
            "blood_group": "O+",
            "units": 1,
            "urgency": "urgent",
            "city": "Chennai",
            "description": "Urgent surgical need.",
        },
    ).json()
    matching = client.get("/donor/requests", headers=_auth_headers(d_recent_token)).json()
    assert len(matching) == 1
    assert matching[0]["donor_recently_donated"] is True
    assert matching[0]["donor_eligibility_reminder"] == "Recently donated: follow medical guidance"

    accept_res = client.post(
        f"/donor/requests/{req['id']}/respond",
        headers=_auth_headers(d_recent_token),
        json={"status": "accepted"},
    )
    assert accept_res.status_code == 200
    assert accept_res.json()["my_response"] == "accepted"

    # Admin updates cooldown_days to 5 -> Aaron is no longer inside the reminder window
    upd = client.patch(
        "/admin/settings",
        headers=_auth_headers(admin_token),
        json={"cooldown_days": 5},
    )
    assert upd.status_code == 200
    assert upd.json()["cooldown_days"] == 5

    profile_after = client.get("/donor/profile", headers=_auth_headers(d_recent_token)).json()
    assert profile_after["recently_donated"] is False
    assert profile_after["eligibility_reminder"] is None
    assert profile_after["next_suggested_date"] == str(ten_days_ago + timedelta(days=5))


def test_stage2_auto_escalation(client: TestClient):
    admin_token = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#123"},
    ).json()["access_token"]

    s = client.get("/admin/settings", headers=_auth_headers(admin_token)).json()
    assert s["escalation_minutes"] == 10
    assert (
        client.patch(
            "/admin/settings",
            headers=_auth_headers(admin_token),
            json={"escalation_minutes": 15},
        ).json()["escalation_minutes"]
        == 15
    )

    # Approved hospital in Mumbai (19.076, 72.877)
    hosp = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. Esc",
            "email": "esc.hosp@example.com",
            "phone": "9000033333",
            "password": "Password#1",
            "hospital_name": "Metro Trauma Center",
            "license_no": "LIC-ESC-1",
            "address": "100 Main St",
            "city": "Mumbai",
            "lat": 19.076,
            "lng": 72.877,
            "contact_person": "Dr. Esc",
        },
    ).json()
    hosp_token = hosp["access_token"]
    hosp_pid = hosp["user"]["hospital_profile"]["id"]
    client.patch(
        f"/admin/hospitals/{hosp_pid}/verify",
        headers=_auth_headers(admin_token),
        json={"action": "approve"},
    )

    # 1) Donor ~5 km away in neighboring Navi Mumbai (matched at Level 1: 10 km)
    d1 = client.post(
        "/auth/register/donor",
        json={
            "name": "Donor 5km",
            "email": "d5km@example.com",
            "phone": "9000044441",
            "password": "Password#1",
            "blood_group": "B-",
            "city": "Navi Mumbai",
            "area": "Vashi",
            "lat": 19.110,
            "lng": 72.900,
            "available": True,
        },
    ).json()
    # 2) Donor ~20 km away in Thane (matched at Level 2: 25 km)
    d2 = client.post(
        "/auth/register/donor",
        json={
            "name": "Donor 20km",
            "email": "d20km@example.com",
            "phone": "9000044442",
            "password": "Password#1",
            "blood_group": "B-",
            "city": "Thane",
            "area": "Ghodbunder",
            "lat": 19.240,
            "lng": 72.970,
            "available": True,
        },
    ).json()
    # 3) Donor in Mumbai initially unavailable, then becomes available before Level 3
    d3 = client.post(
        "/auth/register/donor",
        json={
            "name": "Donor City Later",
            "email": "dcity@example.com",
            "phone": "9000044443",
            "password": "Password#1",
            "blood_group": "B-",
            "city": "Mumbai",
            "area": "Colaba",
            "available": False,
        },
    ).json()

    # Create Critical request and a Normal request
    crit_req = client.post(
        "/hospital/requests",
        headers=_auth_headers(hosp_token),
        json={
            "title": "Critical B- Emergency",
            "blood_group": "B-",
            "units": 2,
            "urgency": "critical",
            "city": "Mumbai",
            "description": "Critical trauma blood need.",
        },
    ).json()
    crit_id = crit_req["id"]

    norm_req = client.post(
        "/hospital/requests",
        headers=_auth_headers(hosp_token),
        json={
            "title": "Normal B- Request",
            "blood_group": "B-",
            "units": 1,
            "urgency": "normal",
            "city": "Mumbai",
            "description": "Scheduled procedure.",
        },
    ).json()

    # Without force, immediate check does not escalate yet (15 min hasn't elapsed)
    no_force = client.post("/admin/escalations/run", headers=_auth_headers(admin_token)).json()
    assert no_force["escalated_count"] == 0

    # Level 1 (force=true for demo): 10 km -> d1 notified, d2 not yet notified, normal request untouched
    lvl1 = client.post("/admin/escalations/run?force=true", headers=_auth_headers(admin_token)).json()
    assert crit_id in lvl1["escalated_request_ids"]
    assert norm_req["id"] not in lvl1["escalated_request_ids"]
    assert lvl1["newly_notified_donors"] == 1

    d1_notifs = [n for n in client.get("/notifications", headers=_auth_headers(d1["access_token"])).json()["items"] if n["request_id"] == crit_id]
    assert len(d1_notifs) == 1
    assert [n for n in client.get("/notifications", headers=_auth_headers(d2["access_token"])).json()["items"] if n["request_id"] == crit_id] == []

    # Level 2: 25 km -> d2 notified, d1 NOT duplicated
    lvl2 = client.post("/admin/escalations/run?force=true", headers=_auth_headers(admin_token)).json()
    assert lvl2["newly_notified_donors"] == 1
    d1_notifs_after = [n for n in client.get("/notifications", headers=_auth_headers(d1["access_token"])).json()["items"] if n["request_id"] == crit_id]
    assert len(d1_notifs_after) == 1
    d2_notifs = [n for n in client.get("/notifications", headers=_auth_headers(d2["access_token"])).json()["items"] if n["request_id"] == crit_id]
    assert len(d2_notifs) == 1

    # d3 becomes available before Level 3 (whole city)
    client.patch("/donor/availability", headers=_auth_headers(d3["access_token"]), json={"available": True})
    lvl3 = client.post("/admin/escalations/run?force=true", headers=_auth_headers(admin_token)).json()
    assert lvl3["newly_notified_donors"] == 1

    # Max 3 escalations -> 4th run does not escalate again
    lvl4 = client.post("/admin/escalations/run?force=true", headers=_auth_headers(admin_token)).json()
    assert crit_id not in lvl4["escalated_request_ids"]

    detail = client.get(f"/hospital/requests/{crit_id}", headers=_auth_headers(hosp_token)).json()
    assert detail["escalation_level"] == 3
    esc_events = [ev for ev in detail["events"] if ev["event_type"] == "escalated"]
    assert len(esc_events) == 3
    assert "Escalated to level 1" in esc_events[0]["description"]
    assert "Escalated to level 3" in esc_events[2]["description"]

    # Hospital & admin both received 3 escalation notifications (no duplicates)
    hosp_esc_notifs = [n for n in client.get("/notifications", headers=_auth_headers(hosp_token)).json()["items"] if n["type"] == "request_escalation" and n["request_id"] == crit_id]
    assert len(hosp_esc_notifs) == 3
    admin_esc_notifs = [n for n in client.get("/notifications", headers=_auth_headers(admin_token)).json()["items"] if n["type"] == "request_escalation" and n["request_id"] == crit_id]
    assert len(admin_esc_notifs) == 3

    # Critical request with an accepted donor must NOT escalate
    crit_accepted = client.post(
        "/hospital/requests",
        headers=_auth_headers(hosp_token),
        json={
            "title": "Critical Accepted Already",
            "blood_group": "B-",
            "units": 1,
            "urgency": "critical",
            "city": "Mumbai",
            "description": "Accepted quickly.",
        },
    ).json()
    client.post(
        f"/donor/requests/{crit_accepted['id']}/respond",
        headers=_auth_headers(d3["access_token"]),
        json={"status": "accepted"},
    )
    after_acc = client.post("/admin/escalations/run?force=true", headers=_auth_headers(admin_token)).json()
    assert crit_accepted["id"] not in after_acc["escalated_request_ids"]


def test_stage3_multi_channel_alerts(client: TestClient):
    admin_token = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#123"},
    ).json()["access_token"]

    donor = client.post(
        "/auth/register/donor",
        json={
            "name": "Multi Channel Donor",
            "email": "mcdonor@example.com",
            "phone": "9000055551",
            "password": "Password#1",
            "blood_group": "AB+",
            "city": "Pune",
            "area": "Baner",
            "available": True,
        },
    ).json()
    d_token = donor["access_token"]

    # Default alert preferences: in_app=True, email/sms/whatsapp=False
    prefs = client.get("/donor/alert-preferences", headers=_auth_headers(d_token)).json()
    assert prefs == {
        "alert_in_app": True,
        "alert_email": False,
        "alert_sms": False,
        "alert_whatsapp": False,
    }

    hosp = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. Pune",
            "email": "pune.hosp@example.com",
            "phone": "9000066661",
            "password": "Password#1",
            "hospital_name": "Pune Emergency Care",
            "license_no": "LIC-PUNE-1",
            "address": "22 FC Road",
            "city": "Pune",
            "contact_person": "Dr. Pune",
        },
    ).json()
    h_token = hosp["access_token"]
    h_pid = hosp["user"]["hospital_profile"]["id"]
    client.patch(
        f"/admin/hospitals/{h_pid}/verify",
        headers=_auth_headers(admin_token),
        json={"action": "approve"},
    )

    # First request with default prefs -> no outbox rows
    client.post(
        "/hospital/requests",
        headers=_auth_headers(h_token),
        json={
            "title": "First AB+ Request",
            "blood_group": "AB+",
            "units": 1,
            "urgency": "urgent",
            "city": "Pune",
            "contact_info": "SECRET-CONTACT-999",
            "description": "Urgent need.",
        },
    )
    assert client.get("/admin/outbox", headers=_auth_headers(admin_token)).json() == []

    # Donor opts into email & sms
    upd_prefs = client.patch(
        "/donor/alert-preferences",
        headers=_auth_headers(d_token),
        json={"alert_email": True, "alert_sms": True},
    )
    assert upd_prefs.status_code == 200
    assert upd_prefs.json()["alert_email"] is True
    assert upd_prefs.json()["alert_sms"] is True

    # Non-admin blocked from /admin/outbox
    assert client.get("/admin/outbox", headers=_auth_headers(d_token)).status_code == 403

    # Create 4 requests -> 2 channels * 4 = 8 attempts, capped at ALERT_MAX_PER_HOUR=5!
    for i in range(4):
        r = client.post(
            "/hospital/requests",
            headers=_auth_headers(h_token),
            json={
                "title": f"AB+ Request #{i+2}",
                "blood_group": "AB+",
                "units": 1,
                "urgency": "critical",
                "city": "Pune",
                "contact_info": "SECRET-CONTACT-999",
                "description": "Critical surgical need.",
            },
        )
        assert r.status_code == 201

    outbox = client.get("/admin/outbox", headers=_auth_headers(admin_token)).json()
    assert len(outbox) == 5
    for item in outbox:
        assert item["is_demo"] is True
        assert item["status"] == "demo"
        assert "Pune Emergency Care" in item["body"]
        assert "AB+" in item["body"]
        assert "Pune" in item["body"]
        assert "/donor/requests/" in item["body"]
        assert "SECRET-CONTACT-999" not in item["body"]
        assert "9000066661" not in item["body"]
        assert "9000055551" not in item["body"]


def test_stage4_blood_inventory(client: TestClient):
    admin_token = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#123"},
    ).json()["access_token"]

    # Register verified and unverified hospitals in Hyderabad
    h_ver = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. Hyd",
            "email": "hyd.ver@example.com",
            "phone": "9000077771",
            "password": "Password#1",
            "hospital_name": "Hyderabad Care",
            "license_no": "LIC-HYD-1",
            "address": "10 Jubilee Hills",
            "city": "Hyderabad",
            "contact_person": "Dr. Hyd",
        },
    ).json()
    h_unver = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. Pending",
            "email": "hyd.pend@example.com",
            "phone": "9000077772",
            "password": "Password#1",
            "hospital_name": "Pending Clinic",
            "license_no": "LIC-HYD-2",
            "address": "20 Banjara Hills",
            "city": "Hyderabad",
            "contact_person": "Dr. Pending",
        },
    ).json()

    h_ver_token = h_ver["access_token"]
    h_unver_token = h_unver["access_token"]
    h_ver_pid = h_ver["user"]["hospital_profile"]["id"]

    # Unverified hospital cannot update inventory (403)
    assert (
        client.put(
            "/hospital/inventory",
            headers=_auth_headers(h_unver_token),
            json={"items": [{"blood_group": "O+", "units": 10, "low_threshold": 5}]},
        ).status_code
        == 403
    )

    # Approve h_ver
    client.patch(
        f"/admin/hospitals/{h_ver_pid}/verify",
        headers=_auth_headers(admin_token),
        json={"action": "approve"},
    )

    # GET /hospital/inventory returns all 8 blood groups
    inv_init = client.get("/hospital/inventory", headers=_auth_headers(h_ver_token)).json()
    assert len(inv_init) == 8

    # Update O+ (In stock), A+ (Low), B- (Out)
    upd = client.put(
        "/hospital/inventory",
        headers=_auth_headers(h_ver_token),
        json={
            "items": [
                {"blood_group": "O+", "units": 12, "low_threshold": 5, "note": "Morning check"},
                {"blood_group": "A+", "units": 3, "low_threshold": 5, "note": "Running low"},
                {"blood_group": "B-", "units": 0, "low_threshold": 4, "note": "Empty"},
            ]
        },
    )
    assert upd.status_code == 200
    by_group = {row["blood_group"]: row for row in upd.json()}
    assert by_group["O+"]["status"] == "in_stock"
    assert by_group["A+"]["status"] == "low"
    assert by_group["B-"]["status"] == "out"

    # Stock history audit log has 3 entries
    hist = client.get("/hospital/inventory/history", headers=_auth_headers(h_ver_token)).json()
    assert len(hist) == 3
    assert {h["blood_group"] for h in hist} == {"O+", "A+", "B-"}

    # Low/out stock triggers low_stock_alert notifications to both hospital and admin
    hosp_alerts = [
        n for n in client.get("/notifications", headers=_auth_headers(h_ver_token)).json()["items"]
        if n["type"] == "low_stock_alert"
    ]
    admin_alerts = [
        n for n in client.get("/notifications", headers=_auth_headers(admin_token)).json()["items"]
        if n["type"] == "low_stock_alert"
    ]
    assert len(hosp_alerts) >= 2
    assert len(admin_alerts) >= 2

    # Public /public/availability returns non-numeric status only (no units/phone/email/address)
    avail = client.get("/public/availability?city=Hyderabad").json()
    assert len(avail["summary"]) == 3
    summary_by_bg = {row["blood_group"]: row for row in avail["summary"]}
    assert summary_by_bg["O+"]["status_label"] == "In stock"
    assert summary_by_bg["A+"]["status_label"] == "Low"
    assert summary_by_bg["B-"]["status_label"] == "Out"
    for row in avail["summary"] + avail["hospitals"]:
        assert "units" not in row
        assert "low_threshold" not in row
        assert "phone" not in row
        assert "email" not in row
        assert "address" not in row
    assert all(h["hospital_name"] == "Hyderabad Care" for h in avail["hospitals"])


def test_stage5_admin_analytics(client: TestClient):
    admin_token = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#123"},
    ).json()["access_token"]

    donor = client.post(
        "/auth/register/donor",
        json={
            "name": "Analytics Donor",
            "email": "an.donor@example.com",
            "phone": "9000088881",
            "password": "Password#1",
            "blood_group": "O-",
            "city": "Kolkata",
            "area": "Salt Lake",
            "available": True,
        },
    ).json()
    d_token = donor["access_token"]

    hosp = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. Kol",
            "email": "kol.hosp@example.com",
            "phone": "9000088882",
            "password": "Password#1",
            "hospital_name": "Kolkata Medical",
            "license_no": "LIC-KOL-1",
            "address": "1 Park Street",
            "city": "Kolkata",
            "lat": 22.5726,
            "lng": 88.3639,
            "contact_person": "Dr. Kol",
        },
    ).json()
    h_token = hosp["access_token"]
    h_pid = hosp["user"]["hospital_profile"]["id"]
    client.patch(
        f"/admin/hospitals/{h_pid}/verify",
        headers=_auth_headers(admin_token),
        json={"action": "approve"},
    )

    r1 = client.post(
        "/hospital/requests",
        headers=_auth_headers(h_token),
        json={
            "title": "O- Need 1",
            "blood_group": "O-",
            "units": 2,
            "urgency": "critical",
            "city": "Kolkata",
            "description": "Emergency O- request.",
        },
    ).json()
    r2 = client.post(
        "/hospital/requests",
        headers=_auth_headers(h_token),
        json={
            "title": "O- Need 2",
            "blood_group": "O-",
            "units": 1,
            "urgency": "normal",
            "city": "Kolkata",
            "description": "Open O- request.",
        },
    ).json()

    client.post(
        f"/donor/requests/{r1['id']}/respond",
        headers=_auth_headers(d_token),
        json={"status": "accepted"},
    )
    client.patch(
        f"/hospital/requests/{r1['id']}/status",
        headers=_auth_headers(h_token),
        json={"status": "fulfilled"},
    )

    an = client.get("/admin/analytics", headers=_auth_headers(admin_token))
    assert an.status_code == 200
    body = an.json()
    assert body["fulfilment_rate_percent"] == 50.0
    assert body["avg_time_to_first_response_minutes"] is not None
    assert body["avg_time_to_fulfilment_minutes"] is not None
    assert len(body["requests_per_day"]) == 30
    assert any(b["label"] == "O-" and b["count"] == 2 for b in body["requests_by_blood_group"])
    assert any(c["label"] == "Kolkata" and c["count"] == 2 for c in body["requests_by_city"])
    assert any(p["city"] == "Kolkata" and p["count"] == 2 for p in body["request_heatmap_points"])
    assert r2["id"] != r1["id"]


def test_stage6_security_hardening(client: TestClient):
    # 1. Security headers present
    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.headers.get("x-content-type-options") == "nosniff"
    assert health_res.headers.get("x-frame-options") == "DENY"

    # 2. Weak password rejected on registration
    weak_res = client.post(
        "/auth/register/donor",
        json={
            "name": "Weak Pass",
            "email": "weak@example.com",
            "phone": "9000099991",
            "password": "password",
            "blood_group": "O+",
            "city": "Mumbai",
            "area": "Andheri",
            "available": True,
        },
    )
    assert weak_res.status_code == 422

    # 3. Strong registration issues access + refresh token; refresh rotates; logout revokes
    reg = client.post(
        "/auth/register/donor",
        json={
            "name": "Sec Donor",
            "email": "sec.donor@example.com",
            "phone": "9000099992",
            "password": "StrongPass#1",
            "blood_group": "O+",
            "city": "Mumbai",
            "area": "Andheri",
            "available": True,
        },
    )
    assert reg.status_code == 201
    r_token_1 = reg.json()["refresh_token"]
    assert r_token_1

    ref_res = client.post("/auth/refresh", json={"refresh_token": r_token_1})
    assert ref_res.status_code == 200
    r_token_2 = ref_res.json()["refresh_token"]
    assert r_token_2 != r_token_1

    # Replaying rotated r_token_1 fails and revokes session
    replay_res = client.post("/auth/refresh", json={"refresh_token": r_token_1})
    assert replay_res.status_code == 401
    assert client.post("/auth/refresh", json={"refresh_token": r_token_2}).status_code == 401

    # Login again & logout revokes refresh token
    login_ok = client.post(
        "/auth/login",
        json={"email": "sec.donor@example.com", "password": "StrongPass#1"},
    )
    assert login_ok.status_code == 200
    r_token_3 = login_ok.json()["refresh_token"]
    assert client.post("/auth/logout", json={"refresh_token": r_token_3}).status_code == 200
    assert client.post("/auth/refresh", json={"refresh_token": r_token_3}).status_code == 401

    # 4. 5 failed logins lock account for 15 minutes (423)
    for idx in range(4):
        bad = client.post(
            "/auth/login",
            json={"email": "sec.donor@example.com", "password": "WrongPass#1"},
            headers={"X-Forwarded-For": f"10.0.0.{idx+1}"},
        )
        assert bad.status_code == 401

    fifth = client.post(
        "/auth/login",
        json={"email": "sec.donor@example.com", "password": "WrongPass#1"},
        headers={"X-Forwarded-For": "10.0.0.5"},
    )
    assert fifth.status_code == 423
    assert "locked" in fifth.json()["detail"].lower()

    # Even right password is blocked while locked
    locked_right = client.post(
        "/auth/login",
        json={"email": "sec.donor@example.com", "password": "StrongPass#1"},
        headers={"X-Forwarded-For": "10.0.0.6"},
    )
    assert locked_right.status_code == 423

    # 5. Rate limiting triggers 429 on repeated attempts from same IP
    reset_rate_limiter()
    got_429 = False
    for _ in range(12):
        r = client.post(
            "/auth/login",
            json={"email": "nobody@example.com", "password": "WrongPass#1"},
            headers={"X-Forwarded-For": "10.1.1.1"},
        )
        if r.status_code == 429:
            got_429 = True
            break
    assert got_429 is True

    # 6. Admin audit logs record login_failed, login_locked, settings_updated, etc.
    reset_rate_limiter()
    admin_token = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#123"},
    ).json()["access_token"]
    client.patch(
        "/admin/settings",
        headers=_auth_headers(admin_token),
        json={"cooldown_days": 85},
    )

    audit_all = client.get("/admin/audit", headers=_auth_headers(admin_token))
    assert audit_all.status_code == 200
    actions = {row["action"] for row in audit_all.json()}
    assert {"login_failed", "login_locked", "settings_updated"}.issubset(actions)
    assert client.get("/admin/audit", headers=_auth_headers(login_ok.json()["access_token"])).status_code == 403


def test_stage7_donor_reliability_and_feedback(client: TestClient):
    admin_token = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#123"},
    ).json()["access_token"]

    donor = client.post(
        "/auth/register/donor",
        json={
            "name": "Reliable Donor",
            "email": "rel.donor@example.com",
            "phone": "9000100001",
            "password": "Password#1",
            "blood_group": "A-",
            "city": "Jaipur",
            "area": "Malviya Nagar",
            "available": True,
        },
    ).json()
    d_token = donor["access_token"]
    d_id = donor["user"]["id"]

    # Register two verified hospitals
    h1 = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. One",
            "email": "j1@example.com",
            "phone": "9000100002",
            "password": "Password#1",
            "hospital_name": "Jaipur Hospital 1",
            "license_no": "LIC-JAI-1",
            "address": "1 MI Road",
            "city": "Jaipur",
            "contact_person": "Dr. One",
        },
    ).json()
    h2 = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. Two",
            "email": "j2@example.com",
            "phone": "9000100003",
            "password": "Password#1",
            "hospital_name": "Jaipur Hospital 2",
            "license_no": "LIC-JAI-2",
            "address": "2 MI Road",
            "city": "Jaipur",
            "contact_person": "Dr. Two",
        },
    ).json()
    h1_token = h1["access_token"]
    h2_token = h2["access_token"]
    for h in (h1, h2):
        client.patch(
            f"/admin/hospitals/{h['user']['hospital_profile']['id']}/verify",
            headers=_auth_headers(admin_token),
            json={"action": "approve"},
        )

    # Create request, donor accepts, hospital logs pending then verified donation
    req = client.post(
        "/hospital/requests",
        headers=_auth_headers(h1_token),
        json={
            "title": "A- Surgery Jaipur",
            "blood_group": "A-",
            "units": 1,
            "urgency": "urgent",
            "city": "Jaipur",
            "description": "Surgical support.",
        },
    ).json()
    client.post(
        f"/donor/requests/{req['id']}/respond",
        headers=_auth_headers(d_token),
        json={"status": "accepted"},
    )
    don = client.post(
        "/hospital/donations",
        headers=_auth_headers(h1_token),
        json={
            "donor_id": d_id,
            "request_id": req["id"],
            "units": 1,
            "donation_date": str(date.today()),
            "verify_now": False,
        },
    ).json()

    # Unverified donation cannot receive feedback (400)
    assert (
        client.post(
            f"/hospital/donations/{don['id']}/feedback",
            headers=_auth_headers(h1_token),
            json={"punctuality": 5, "communication": 5, "comment": "Private note"},
        ).status_code
        == 400
    )

    # Verify donation
    client.patch(
        f"/hospital/donations/{don['id']}/verify",
        headers=_auth_headers(h1_token),
        json={"status": "verified"},
    )

    # Another hospital cannot leave feedback (403)
    assert (
        client.post(
            f"/hospital/donations/{don['id']}/feedback",
            headers=_auth_headers(h2_token),
            json={"punctuality": 4, "communication": 4},
        ).status_code
        == 403
    )

    # Owning hospital submits feedback once; second attempt gets 409
    fb = client.post(
        f"/hospital/donations/{don['id']}/feedback",
        headers=_auth_headers(h1_token),
        json={"punctuality": 5, "communication": 5, "comment": "Very punctual and helpful"},
    )
    assert fb.status_code == 201
    assert (
        client.post(
            f"/hospital/donations/{don['id']}/feedback",
            headers=_auth_headers(h1_token),
            json={"punctuality": 4, "communication": 4},
        ).status_code
        == 409
    )

    # Other hospital search sees reliability badge only, NEVER individual comment
    search_h2 = client.get(
        "/hospital/donors/search?blood_group=A-&city=Jaipur",
        headers=_auth_headers(h2_token),
    ).json()
    assert len(search_h2) == 1
    assert search_h2[0]["reliability_badge"] == "Highly Reliable"
    assert "comment" not in search_h2[0]
    assert "feedback_items" not in search_h2[0]

    # Donor sees own reliability summary and comment
    my_fb = client.get("/donor/feedback", headers=_auth_headers(d_token)).json()
    assert my_fb["reliability_badge"] == "Highly Reliable"
    assert my_fb["reliability_score"] == 100.0
    assert len(my_fb["feedback_items"]) == 1
    assert my_fb["feedback_items"][0]["comment"] == "Very punctual and helpful"


def test_stage8_notification_message_keys(client: TestClient):
    import json
    from pathlib import Path

    # Verify EN, HI, KN i18n JSON dictionaries load cleanly and share notification templates
    i18n_dir = Path(__file__).resolve().parents[2] / "frontend" / "src" / "i18n"
    dicts = {code: json.loads((i18n_dir / f"{code}.json").read_text(encoding="utf-8")) for code in ("en", "hi", "kn")}
    assert set(dicts["hi"]["notif"].keys()) == set(dicts["en"]["notif"].keys())
    assert set(dicts["kn"]["notif"].keys()) == set(dicts["en"]["notif"].keys())

    # Verify backend emits message_key and message_params on emergency_request notifications
    admin_token = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#123"},
    ).json()["access_token"]

    donor = client.post(
        "/auth/register/donor",
        json={
            "name": "I18n Donor",
            "email": "i18n.donor@example.com",
            "phone": "9000111111",
            "password": "Password#1",
            "blood_group": "B+",
            "city": "Mysuru",
            "area": "Kuvempunagar",
            "available": True,
        },
    ).json()

    hosp = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. Mysuru",
            "email": "mys.hosp@example.com",
            "phone": "9000111112",
            "password": "Password#1",
            "hospital_name": "Mysuru General",
            "license_no": "LIC-MYS-1",
            "address": "10 KRS Rd",
            "city": "Mysuru",
            "contact_person": "Dr. Mysuru",
        },
    ).json()
    client.patch(
        f"/admin/hospitals/{hosp['user']['hospital_profile']['id']}/verify",
        headers=_auth_headers(admin_token),
        json={"action": "approve"},
    )

    client.post(
        "/hospital/requests",
        headers=_auth_headers(hosp["access_token"]),
        json={
            "title": "B+ Need Mysuru",
            "blood_group": "B+",
            "units": 2,
            "urgency": "critical",
            "city": "Mysuru",
            "description": "Emergency support.",
        },
    )

    notifs = client.get("/notifications", headers=_auth_headers(donor["access_token"])).json()["items"]
    req_notif = next(n for n in notifs if n["type"] == "emergency_request")
    assert req_notif["message_key"] == "notif.emergency_request"
    assert req_notif["message_params"]["blood_group"] == "B+"
    assert req_notif["message_params"]["city"] == "Mysuru"
    assert req_notif["message_params"]["hospital"] == "Mysuru General"


def test_stage9_deployment_readiness(client: TestClient, tmp_path):
    from pydantic import ValidationError
    from sqlalchemy.dialects import mysql
    from sqlalchemy.schema import CreateTable

    from app.core.config import Settings
    from app.services.seed_service import seed_if_empty

    # 1. /health verifies database connectivity
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "database": "connected"}

    # 2. Production blocks SQLite and accepts MySQL with pymysql + normalized CORS
    with pytest.raises(ValidationError):
        Settings(ENVIRONMENT="production", DATABASE_URL="sqlite:///./bloodlink.db")

    prod_settings = Settings(
        ENVIRONMENT="production",
        DATABASE_URL="mysql://user:pass@db.example.com:3306/bloodlink?ssl-mode=REQUIRED",
        CORS_ORIGINS="https://bloodlink.vercel.app/, http://localhost:3000 ",
    )
    assert prod_settings.sqlalchemy_url == "mysql+pymysql://user:pass@db.example.com:3306/bloodlink?charset=utf8mb4"
    assert prod_settings.requires_db_ssl is True
    assert prod_settings.cors_origins == ["https://bloodlink.vercel.app", "http://localhost:3000"]

    # 3. Every model compiles cleanly to MySQL DDL
    for table in Base.metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=mysql.dialect()))
        assert table.name in ddl

    # 4. seed_if_empty runs on first start only and is idempotent
    seed_db_file = tmp_path / "seed_first_start.db"
    seed_engine = create_engine(
        f"sqlite:///{seed_db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    SeedSession = sessionmaker(autocommit=False, autoflush=False, bind=seed_engine)
    Base.metadata.create_all(bind=seed_engine)
    with SeedSession() as sdb:
        assert seed_if_empty(sdb) is True
        first_count = sdb.query(User).count()
        assert first_count > 0
        assert seed_if_empty(sdb) is False
        assert sdb.query(User).count() == first_count

    # 5. Render & deployment files exist
    repo_root = BACKEND_ROOT.parent
    assert (repo_root / "render.yaml").exists()
    assert (repo_root / "DEPLOYMENT.md").exists()
    assert "uvicorn app.main:app --host 0.0.0.0 --port $PORT" in (BACKEND_ROOT / "Procfile").read_text(encoding="utf-8")


def test_live_location_auto_share_geocoding_and_privacy(client: TestClient, monkeypatch):
    from app.models.location import DonorLocation, GeocodeCache
    from app.utils import geo

    # Mock Nominatim HTTP lookup so geocoding fallback & DB caching work offline
    calls = []

    def fake_nominatim(query: str):
        calls.append(query)
        return 12.9716, 77.5946

    monkeypatch.setattr(geo, "_nominatim_lookup", fake_nominatim)

    admin_token = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#123"},
    ).json()["access_token"]

    # Register two hospitals (h1 has no lat/lng so Nominatim fallback populates it)
    h1 = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. Geo One",
            "email": "geo.hosp1@example.com",
            "phone": "9888000001",
            "password": "Password#1",
            "hospital_name": "St. Jude Metro Hospital",
            "license_no": "LIC-GEO-1",
            "address": "12 MG Road",
            "city": "Bengaluru",
            "contact_person": "Dr. Geo One",
        },
    ).json()
    h2 = client.post(
        "/auth/register/hospital",
        json={
            "name": "Dr. Other Hosp",
            "email": "geo.hosp2@example.com",
            "phone": "9888000002",
            "password": "Password#1",
            "hospital_name": "Other City Hospital",
            "license_no": "LIC-GEO-2",
            "address": "99 Ring Road",
            "city": "Bengaluru",
            "contact_person": "Dr. Other Hosp",
        },
    ).json()
    for h in (h1, h2):
        hid = h["user"]["hospital_profile"]["id"]
        assert (
            client.patch(
                f"/admin/hospitals/{hid}/verify",
                headers=_auth_headers(admin_token),
                json={"action": "approve"},
            ).status_code
            == 200
        )

    d_accepted = client.post(
        "/auth/register/donor",
        json={
            "name": "Rahul Live",
            "email": "rahul.live@example.com",
            "phone": "9888000011",
            "password": "Password#1",
            "blood_group": "O+",
            "city": "Bengaluru",
            "area": "Indiranagar",
            "lat": 12.978,
            "lng": 77.640,
            "available": True,
        },
    ).json()
    d_other = client.post(
        "/auth/register/donor",
        json={
            "name": "Other Donor",
            "email": "other.live@example.com",
            "phone": "9888000012",
            "password": "Password#1",
            "blood_group": "O+",
            "city": "Bengaluru",
            "area": "Koramangala",
            "available": True,
        },
    ).json()

    h1_token = h1["access_token"]
    h2_token = h2["access_token"]
    d_acc_token = d_accepted["access_token"]
    d_other_token = d_other["access_token"]

    req_res = client.post(
        "/hospital/requests",
        headers=_auth_headers(h1_token),
        json={
            "title": "Urgent O+ Trauma",
            "blood_group": "O+",
            "units": 2,
            "urgency": "critical",
            "city": "Bengaluru",
            "description": "Immediate blood needed.",
        },
    )
    assert req_res.status_code == 201
    req_id = req_res.json()["id"]
    assert len(calls) == 1  # Nominatim cached for hospital address/city

    # Donor request details include hospital institutional address + lat/lng + distance, no personal phone/email
    detail = client.get(f"/donor/requests/{req_id}", headers=_auth_headers(d_acc_token))
    assert detail.status_code == 200
    d_json = detail.json()
    assert d_json["hospital_name"] == "St. Jude Metro Hospital"
    assert d_json["hospital_address"] == "12 MG Road"
    assert d_json["hospital_city"] == "Bengaluru"
    assert d_json["hospital_lat"] == pytest.approx(12.9716, rel=1e-4)
    assert d_json["hospital_lng"] == pytest.approx(77.5946, rel=1e-4)
    assert d_json["distance_km"] is not None
    assert "9888000001" not in str(d_json)
    assert "geo.hosp1@example.com" not in str(d_json)

    # Non-accepted donor gets 403 on location post
    assert (
        client.post(
            f"/donor/requests/{req_id}/location",
            headers=_auth_headers(d_other_token),
            json={"latitude": 12.975, "longitude": 77.600, "accuracy": 12.0},
        ).status_code
        == 403
    )

    # Accepting with share_location=True persists sharing_active, notifies hospital, and allows location posts
    accept_res = client.post(
        f"/donor/requests/{req_id}/respond",
        headers=_auth_headers(d_acc_token),
        json={"status": "accepted", "share_location": True},
    )
    assert accept_res.status_code == 200
    assert accept_res.json()["sharing_active"] is True

    # Moving within <100 m triggers arrived_nearby=True and notification
    loc_res = client.post(
        f"/donor/requests/{req_id}/location",
        headers=_auth_headers(d_acc_token),
        json={"latitude": 12.9717, "longitude": 77.5947, "accuracy": 10.0},
    )
    assert loc_res.status_code == 200
    assert loc_res.json()["sharing_active"] is True
    assert loc_res.json()["arrived_nearby"] is True

    # Another hospital gets 403
    assert client.get(f"/hospital/requests/{req_id}/donor-locations", headers=_auth_headers(h2_token)).status_code == 403

    # Owning hospital reads live location + arrival badge, with no donor phone/email/home address
    hosp_locs = client.get(f"/hospital/requests/{req_id}/donor-locations", headers=_auth_headers(h1_token))
    assert hosp_locs.status_code == 200
    h_loc_json = hosp_locs.json()
    assert len(h_loc_json["donors"]) == 1
    assert h_loc_json["donors"][0]["display_name"] == "Rahul Live"
    assert h_loc_json["donors"][0]["arrived_nearby"] is True
    assert "9888000011" not in str(h_loc_json)
    assert "rahul.live@example.com" not in str(h_loc_json)

    # Hospital received "on the way" and "arrived nearby" notifications
    h1_notifs = client.get("/notifications", headers=_auth_headers(h1_token)).json()["items"]
    assert any("on the way" in n["title"].lower() for n in h1_notifs)
    assert any("arrived nearby" in n["title"].lower() for n in h1_notifs)

    # Stop sharing clears coordinates and hides location from hospital
    assert client.post(f"/donor/requests/{req_id}/location/stop", headers=_auth_headers(d_acc_token)).status_code == 200
    after_stop = client.get(f"/hospital/requests/{req_id}/donor-locations", headers=_auth_headers(h1_token)).json()
    assert after_stop["donors"] == []
    assert after_stop["donor_statuses"][0]["sharing_status"] == "stopped_sharing"

    # Re-share then cancel request -> hospital gets empty donor locations and stored coordinates are deleted in DB
    assert (
        client.post(
            f"/donor/requests/{req_id}/location",
            headers=_auth_headers(d_acc_token),
            json={"latitude": 12.972, "longitude": 77.595, "accuracy": 15.0},
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/hospital/requests/{req_id}/status",
            headers=_auth_headers(h1_token),
            json={"status": "cancelled"},
        ).status_code
        == 200
    )
    after_cancel = client.get(f"/hospital/requests/{req_id}/donor-locations", headers=_auth_headers(h1_token)).json()
    assert after_cancel["donors"] == []
    assert after_cancel["donor_statuses"] == []

    db_gen = app.dependency_overrides[get_db]()
    db_check = next(db_gen)
    try:
        assert db_check.query(DonorLocation).filter(DonorLocation.request_id == req_id).count() == 0
        assert db_check.query(GeocodeCache).count() >= 1
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass
