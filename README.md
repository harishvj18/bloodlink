# BloodLink

**QR-Enabled, Location-Based Emergency Blood Donor Management System**

BloodLink connects voluntary donors, verified hospitals, and administrators through a centralized coordination workflow with privacy-first donor discovery, request tracking, donation verification, PDF certificates, achievement milestones, QR access, notifications, and analytics.

> BloodLink is a coordination platform. It does not determine medical eligibility, blood compatibility, or guarantee blood availability. Clinical decisions are made by healthcare professionals.

## Tech Stack

- **Frontend:** Next.js 14 (App Router), React, JavaScript, Tailwind CSS
- **Backend:** Python, FastAPI, SQLAlchemy, Pydantic v2
- **Database:** SQLite by default (`backend/bloodlink.db`), MySQL ready via `DATABASE_URL=mysql+pymysql://...`
- **Auth & Security:** JWT (`python-jose`), bcrypt (`passlib`), role-based access control (`donor`, `hospital`, `admin`)
- **Integrations:** Geolocation + Haversine distance filtering, QR code PNG generation (`qrcode`), PDF certificates (`reportlab`), database-backed notifications

## Implemented Features

1. **Authentication & Security:** Donor/hospital registration, login, password change, JWT auth, role guards, account suspension.
2. **Donor Module:** Profile management (with private address & browser geolocation), availability toggle, matching emergency requests, accept/decline + response history, verified donation history, PDF certificate downloads, milestone achievements (`First Saver` through `Lifesaver Hero`), notifications, settings.
3. **Hospital Module:** License submission & verification gating, profile editor with coordinates, distance-aware donor search (without exposing private contact details), emergency request creation, timeline tracking, response status progression (`contacted`, `donation_confirmed`), donation recording & verification.
4. **Admin Module:** DB-backed summary dashboard, hospital verification queue, user management & account suspension, emergency request monitoring, donation verification audit, analytics charts, platform announcements.
5. **Public & QR Portal:** Landing page with live DB counts (clearly labeled when seeded demo data is present), `/about`, `/how-it-works`, `/qr` (QR generation, PNG download, browser QR scan/lookup), and `/verify` public certificate verification.
6. **Eligibility Reminder (Stage 1):** Configurable `COOLDOWN_DAYS` (default `90`, editable by admin at `/admin/settings` via `platform_settings`). Donor search and request matching compute days since the last verified donation, flag recent donors with `"Recently donated: follow medical guidance"` and rank them lower (with an optional hide toggle for hospitals) without hard-blocking. The donor dashboard shows the next suggested date to consider donating with the disclaimer *"Eligibility is decided by healthcare professionals."* Demo steps: sign in as `donor02@bloodlink.demo` to view the recent-donation reminder (seeded 20 days ago), search `O+` in `Mumbai` as `citygeneral@bloodlink.demo` to see ranking + hide toggle, or adjust `COOLDOWN_DAYS` at `/admin/settings` as `admin@bloodlink.demo`.
7. **Auto-Escalation (Stage 2):** Configurable `ESCALATION_MINUTES` (default `10`, admin-editable at `/admin/settings`). A startup background loop checks `critical` open requests with no accepted donor, widens the search radius step-by-step (`10 km` -> `25 km` -> `50 km & whole city`, max 3 levels), notifies newly matched available donors plus the hospital and admins without duplicates, and logs `"Escalated to level N"` on the request timeline. Demo steps: sign in as `admin@bloodlink.demo`, open `/admin/requests` (or `/admin`), and click **"Run escalation check now"** to escalate open critical requests immediately, then inspect the timeline on `/hospital/requests/[id]` or `/donor/requests/[id]`.
8. **Multi-Channel Alerts (Stage 3):** Channel abstraction in `services/alert_service.py` supporting in-app, email (SMTP), SMS, and WhatsApp (Twilio) with opt-in preferences at `/donor/settings` (default in-app only) and per-donor hourly rate limiting (`ALERT_MAX_PER_HOUR`, default `5`). When provider credentials are unset, external alerts run in **Demo mode** and are stored in the `outbox` table without contact details. Demo steps: sign in as `donor01@bloodlink.demo` to enable Email/SMS/WhatsApp at `/donor/settings`, post a matching request as `citygeneral@bloodlink.demo`, and view the messages at `/admin/outbox` as `admin@bloodlink.demo`.
9. **Blood Bank Inventory (Stage 4):** Verified hospitals manage stock across all 8 blood groups (`blood_inventory`) with audit history (`blood_inventory_logs`) at `/hospital/inventory`. Dropping to or below `low_threshold` triggers low-stock alerts to both the hospital and administrators. Public page `/availability` displays `In stock` / `Low` / `Out` status by city and blood group (never exact unit numbers) with timestamps and the disclaimer *"Availability may change. Confirm with the hospital."* Demo steps: open `/availability` publicly, or sign in as `citygeneral@bloodlink.demo` and edit inventory at `/hospital/inventory`.
10. **Admin Analytics (Stage 5):** Extended `GET /admin/analytics` and `/admin/analytics` with DB-derived KPIs (fulfilment rate, average time to first response, average time to fulfilment), Recharts line/bar/donut charts (30-day trend, requests by blood group & city, request status, donor supply), and an interactive Leaflet geographic heatmap of requests, clearly labeled when seeded demo data is present. Demo steps: sign in as `admin@bloodlink.demo` and open `/admin/analytics`.
11. **Security Hardening (Stage 6):** IP + email rate limiting on `/auth/login` and `/auth/register/*`, 15-minute account lockout after 5 failed logins, short-lived 15-minute access tokens + 7-day hashed DB refresh tokens (`POST /auth/refresh`, `POST /auth/logout`, automatic client refresh on `401`), password strength enforcement, HTTP security headers, and `audit_logs` viewable at `/admin/audit`. Demo steps: sign in as `admin@bloodlink.demo` and inspect `/admin/audit` to filter security and verification events.
12. **Donor Reliability & Feedback (Stage 7):** Verified hospitals tied to a verified donation can submit one-time punctuality/communication ratings (`1–5`) and optional comments at `/hospital/donations`. Reliability scores combine ratings and response rates into badges (`Reliable`, `Highly Reliable`) displayed on donor search and profiles while keeping individual comments private to the donor (`/donor/profile#reliability`). Demo steps: sign in as `donor01@bloodlink.demo` and open `/donor/profile` to see the seeded `"Highly Reliable"` badge, or confirm & rate a verified donation at `/hospital/donations` as `citygeneral@bloodlink.demo`.
13. **Multi-Language Support — English, Hindi, Kannada (Stage 8):** Lightweight JSON + React Context i18n (`frontend/src/i18n/{en,hi,kn}.json`, `I18nContext.js`) with `Noto Sans Devanagari` and `Noto Sans Kannada` Google Fonts, navbar/sidebar `LanguageSwitcher` persisted in `localStorage`, and `message_key`/`message_params` on backend notifications rendered in the selected language while keeping blood groups and numbers unchanged. Demo steps: click `EN` / `हिन्दी` / `ಕನ್ನಡ` in the header to switch language across navigation, landing page, auth forms, dashboards, and notifications.
14. **Cloud Deployment Ready (Stage 9):** Dockerfile-free Render backend configuration ([render.yaml](render.yaml), `backend/Procfile`, pinned `requirements.txt` including `pymysql` + `cryptography`), MySQL-compatible `DATABASE_URL` validation (`ENVIRONMENT=production` blocks local SQLite), `/health` database readiness check, `SEED_ON_START` optional first-start seeding, normalized `CORS_ORIGINS`, Vercel-ready `NEXT_PUBLIC_API_URL`, and step-by-step [DEPLOYMENT.md](DEPLOYMENT.md). Demo/deploy steps: follow [DEPLOYMENT.md](DEPLOYMENT.md) to deploy MySQL + Render + Vercel, verify `GET /health`, and set `SEED_ON_START=true` for first boot only if seeding demo accounts.

## Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed.py
uvicorn app.main:app --reload --port 8000
```

### MySQL Setup

1. Create a MySQL database (e.g., `CREATE DATABASE bloodlink CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`).
2. Copy `backend/.env.example` to `backend/.env` and set:
   ```env
   DATABASE_URL=mysql+pymysql://user:password@localhost:3306/bloodlink?charset=utf8mb4
   ```
3. Run `python seed.py` to create tables, seed achievement milestones, and load sample demo data.

## Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. Configure `NEXT_PUBLIC_API_URL` in `frontend/.env.local` (defaults to `http://localhost:8000`).

## Running Tests & Production Build

- **Backend E2E tests:**
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m pytest -v
  ```
- **Frontend production build:**
  ```powershell
  cd frontend
  npm run build
  ```

## Project Architecture

```text
bloodlink/
  backend/
    app/
      core/         # Settings, JWT security, RBAC dependencies
      database/     # SQLAlchemy engine, session, idempotent schema helper
      models/       # User, DonorProfile, HospitalProfile, EmergencyRequest, DonationRecord, Certificate, Achievement, Notification
      schemas/      # Pydantic v2 request/response schemas
      services/     # Modular domain logic (auth, donor, hospital, admin, donation, notification, public)
      routes/       # FastAPI routers (/auth, /donor, /hospital, /admin, /notifications, /public)
      utils/        # Haversine geolocation & QR/PDF generators
    tests/          # End-to-end API test suite
    seed.py         # Demo data & milestone seeder
  frontend/
    src/
      app/          # Public (/about, /how-it-works, /qr, /verify), Auth, /donor/*, /hospital/*, /admin/*
      components/   # AppShell, Sidebar, Navbar, Footer, NotificationBell, RequestTimeline, UI primitives
      context/      # AuthContext, ToastContext
      services/     # Centralized API & file download client
      utils/        # Shared constants & formatters
```

## Demo Logins (Sample Data)

Run `python seed.py` to print demo credentials. All seeded accounts and donation records are clearly marked as demo data.

| Role | Email | Password | Notes |
| --- | --- | --- | --- |
| Admin | `admin@bloodlink.demo` | `DemoAdmin#2026` | Full admin access |
| Hospital | `citygeneral@bloodlink.demo` | `DemoHospital#2026` | Verified |
| Hospital | `riverside@bloodlink.demo` | `DemoHospital#2026` | Pending verification |
| Donor | `donor01@bloodlink.demo` .. `donor10@bloodlink.demo` | `DemoDonor#2026` | `donor01` includes sample verified donation & certificate |
