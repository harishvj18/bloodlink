from typing import Literal

BloodGroup = Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
Urgency = Literal["critical", "urgent", "normal"]
RequestStatus = Literal["open", "responses_received", "in_progress", "fulfilled", "cancelled"]
ResponseDecision = Literal["accepted", "declined"]
HospitalResponseAction = Literal["contacted", "donation_confirmed"]
DonationStatus = Literal["pending", "verified", "rejected"]
UserStatus = Literal["active", "suspended"]
