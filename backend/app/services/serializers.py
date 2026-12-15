from app.models.donor import DonorProfile
from app.models.hospital import HospitalProfile
from app.models.user import User


def completion_percent(user: User) -> int:
    profile = user.donor_profile
    if profile is None:
        return 0
    checks = [
        bool(user.name and user.name.strip()),
        bool(user.phone and user.phone.strip()),
        bool(profile.blood_group),
        bool(profile.city and profile.city.strip()),
        bool(profile.area and profile.area.strip()),
        bool(profile.address and profile.address.strip()),
        profile.lat is not None and profile.lng is not None,
    ]
    return round(100 * sum(1 for item in checks if item) / len(checks))


def serialize_user(user: User) -> dict:
    donor = None
    hospital = None
    if user.donor_profile is not None:
        profile: DonorProfile = user.donor_profile
        donor = {
            "blood_group": profile.blood_group,
            "city": profile.city,
            "area": profile.area,
            "address": profile.address,
            "lat": profile.lat,
            "lng": profile.lng,
            "available": profile.available,
            "last_donation_date": profile.last_donation_date,
            "completion_percent": completion_percent(user),
        }
    if user.hospital_profile is not None:
        profile: HospitalProfile = user.hospital_profile
        hospital = {
            "id": profile.id,
            "hospital_name": profile.hospital_name,
            "license_no": profile.license_no,
            "address": profile.address,
            "city": profile.city,
            "lat": profile.lat,
            "lng": profile.lng,
            "contact_person": profile.contact_person,
            "verification_status": profile.verification_status,
        }
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "status": user.status,
        "created_at": user.created_at,
        "donor_profile": donor,
        "hospital_profile": hospital,
    }
