# BloodLink Deployment Guide (Vercel + Render + Hosted MySQL)

This guide covers deploying BloodLink to **Vercel** (Next.js frontend), **Render** (FastAPI backend without Docker), and a **hosted MySQL** database (`pymysql`).

> **Security note:** Never commit real passwords, API keys, or `SECRET_KEY` values to git. Enter all secrets directly in your hosting provider's dashboard.

---

## 1. Hosted MySQL Database

Provision a MySQL 8+ database on a hosted provider (for example Aiven for MySQL, Railway MySQL, DigitalOcean Managed MySQL, or SkySQL).

1. Create a database named `bloodlink` using `utf8mb4`:
   ```sql
   CREATE DATABASE bloodlink CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
2. Note your connection details (`host`, `port`, `user`, `password`, `database`) and format your connection string:
   ```text
   mysql+pymysql://<USER>:<PASSWORD>@<HOST>:<PORT>/bloodlink?charset=utf8mb4
   ```
   *(BloodLink also accepts `mysql://...` and automatically maps it to `mysql+pymysql://...`.)*
3. If your database provider requires TLS/SSL connections, set `DATABASE_SSL=true` on the Render backend.
4. No manual SQL migration scripts are required: on startup, BloodLink runs `ensure_schema()` to create tables and apply additive schema upgrades idempotently.

---

## 2. Backend Deployment on Render (Dockerfile-free)

You can deploy either via the included [`render.yaml`](render.yaml) Blueprint or manually as a Render Web Service.

### Option A: Render Blueprint (`render.yaml`)
1. Push your repository to GitHub/GitLab.
2. In Render, click **New + -> Blueprint**, select your repository, and Render will read `render.yaml`.
3. Fill in the prompted environment variables (`DATABASE_URL`, `CORS_ORIGINS`, `FRONTEND_URL`).

### Option B: Manual Render Web Service
1. In Render, click **New + -> Web Service** and connect your repository.
2. Configure the service:
   - **Runtime:** Python 3
   - **Root Directory:** `backend`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT` (also defined in `backend/Procfile`)
   - **Health Check Path:** `/health`
3. Add the environment variables listed below.

### Backend Environment Variables (Render)

| Variable | Required | Example / Value | Notes |
| --- | --- | --- | --- |
| `ENVIRONMENT` | Yes | `production` | Rejects local SQLite in production; requires MySQL |
| `DATABASE_URL` | Yes | `mysql+pymysql://user:pass@host:3306/bloodlink?charset=utf8mb4` | Hosted MySQL URI |
| `DATABASE_SSL` | Optional | `false` | Set `true` if your MySQL host requires TLS |
| `SECRET_KEY` | Yes | `<long-random-hex-string>` | Generate a 32+ byte random string (`generateValue: true` in `render.yaml`) |
| `ALGORITHM` | No | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `15` | Short-lived access token TTL |
| `REFRESH_TOKEN_EXPIRE_DAYS` | No | `7` | Refresh token TTL |
| `CORS_ORIGINS` | Yes | `https://your-app.vercel.app` | Comma-separated allowed frontend origins (no trailing slash needed) |
| `FRONTEND_URL` | Yes | `https://your-app.vercel.app` | Used in alert links (Email/SMS/WhatsApp/Outbox) |
| `SEED_ON_START` | Optional | `false` | Set `true` for the **first boot only** if you want demo accounts/data seeded when the DB is empty, then set back to `false` |
| `COOLDOWN_DAYS` | No | `90` | Default donation reminder window (admin-editable in UI) |
| `ESCALATION_MINUTES` | No | `10` | Default auto-escalation interval for critical requests |
| `ALERT_MAX_PER_HOUR` | No | `5` | Max external alerts per donor per hour |
| `LOGIN_RATE_LIMIT_PER_MINUTE` | No | `10` | Auth rate limit per IP/email |
| `REGISTER_RATE_LIMIT_PER_MINUTE` | No | `10` | Registration rate limit per IP/email |
| `ACCOUNT_LOCKOUT_MAX_ATTEMPTS` | No | `5` | Failed login threshold before lockout |
| `ACCOUNT_LOCKOUT_MINUTES` | No | `15` | Lockout duration |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `SMTP_FROM` | Optional | *(leave blank for Demo Mode)* | Outgoing email alerts go to Admin Outbox if unset |
| `TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` / `TWILIO_FROM_NUMBER` / `TWILIO_WHATSAPP_FROM` | Optional | *(leave blank for Demo Mode)* | Outgoing SMS/WhatsApp alerts go to Admin Outbox if unset |

4. Deploy the Render service and copy its HTTPS URL (for example `https://bloodlink-api.onrender.com`).

---

## 3. Frontend Deployment on Vercel

1. In Vercel, click **Add New... -> Project** and import your repository.
2. Configure **Project Settings**:
   - **Framework Preset:** Next.js
   - **Root Directory:** `frontend`
   - **Build Command:** `npm run build` (default)
   - **Output Directory:** `.next` (default)
3. Add the environment variable below in **Project Settings -> Environment Variables**:

### Frontend Environment Variables (Vercel)

| Variable | Required | Example / Value | Notes |
| --- | --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | Yes | `https://your-bloodlink-api.onrender.com` | Public URL of your Render backend (no trailing slash needed) |

4. Click **Deploy** and note your production Vercel URL (for example `https://bloodlink-web.vercel.app`).

---

## 4. Wire CORS & First-Start Seed

1. Go back to **Render -> Environment** and update:
   - `CORS_ORIGINS=https://your-bloodlink-web.vercel.app` (or comma-separated if using custom domains)
   - `FRONTEND_URL=https://your-bloodlink-web.vercel.app`
2. If you want sample demo data on an empty database, temporarily set `SEED_ON_START=true`, save/redeploy, verify startup succeeds, and then change `SEED_ON_START=false` (recommended for production).

---

## 5. Post-Deploy Verification Checklist

- [ ] **Backend health:** Visit `https://<render-url>/health` and confirm HTTP `200` with `{"status": "ok", "database": "connected"}`.
- [ ] **Frontend load & language switch:** Open `https://<vercel-url>`, check the landing page loads live DB stats without CORS errors in browser DevTools, and switch between `EN`, `हिन्दी`, and `ಕನ್ನಡ`.
- [ ] **Public pages:** Verify `/availability` and `/verify` load cleanly without authentication.
- [ ] **Authentication & token refresh:** Register or log in (or test seeded demo accounts if `SEED_ON_START=true` was used), then verify `/donor`, `/hospital`, or `/admin` dashboards load.
- [ ] **Security headers:** Confirm responses from the backend include `X-Content-Type-Options: nosniff` and `X-Frame-Options: DENY`.
- [ ] **Live location sharing (HTTPS):** Confirm browser geolocation prompts and Leaflet maps render on `/donor/requests/[id]` and `/hospital/requests/[id]`.
- [ ] **Demo safety:** Set `SEED_ON_START=false` once initial data is verified, and ensure `SECRET_KEY` is unique and private.
