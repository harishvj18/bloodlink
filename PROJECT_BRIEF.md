# PROJECT: BLOODLINK
## QR-Enabled, Location-Based Emergency Blood Donor Management System

Act as a senior full-stack software engineer, UI/UX designer, software architect and security-conscious developer.

Your task is to design and develop a complete, modern, functional web application named **BloodLink**, a smart emergency blood donor management and coordination platform.

Do not build only a static UI prototype. Develop a well-structured, functional application with frontend, backend, database integration, authentication, APIs, dashboards and core workflows.

Build the application professionally, maintainably and module-by-module.

---

# 1. PROJECT OBJECTIVE

BloodLink is a web-based emergency blood donor management system designed to help hospitals locate potential blood donors efficiently during emergency situations.

The platform connects donors, hospitals and administrators through a centralized system.

Hospitals should be able to search for potential donors based on blood group, location and availability, initiate emergency blood requests and track responses.

Donors should be able to manage their profiles, availability, receive requests, respond to requests, view verified donation history and access digital certificates.

Administrators should be able to manage users, verify hospitals and monitor system activity.

The system should be responsive, secure, accessible and suitable for a college engineering mini-project while maintaining the quality of a professional healthcare SaaS application.

BloodLink is a coordination platform. It must not make medical decisions or determine medical eligibility or blood compatibility.

---

# 2. TECHNOLOGY STACK

Use the following technologies. Do not substitute them without a compelling technical reason.

## Frontend
- Next.js
- React
- JavaScript (NOT TypeScript)
- Tailwind CSS
- Next.js App Router

## Backend
- Python
- FastAPI

## Database
- MySQL

## Authentication
- JWT-based authentication
- Secure password hashing
- Role-based access control

## APIs
- REST APIs

## Additional integrations
- Geolocation and maps integration
- QR code generation
- PDF certificate generation
- Notification system

Architecture should be modular, maintainable and scalable.

---

# 3. USER ROLES

The system has three user roles.

## A. DONOR

Donors should be able to:

- Register and log in.
- Create and update their profile.
- Add their blood group.
- Add location information.
- Add contact information.
- Manage donation availability.
- View emergency blood requests relevant to them.
- Accept or decline requests.
- View their request activity.
- View verified donation history.
- View their total verified donations.
- View earned achievements.
- Download verified donation certificates.
- Manage notifications.
- Manage account settings.

## B. HOSPITAL

Hospitals should be able to:

- Register and log in.
- Submit hospital information for verification.
- Manage their hospital profile.
- Search for potential donors.
- Filter donors by blood group.
- Filter donors by location.
- Filter donors by availability.
- Create emergency blood requests.
- Specify urgency.
- Specify required blood group.
- Specify the location of the requirement.
- Specify required units, where appropriate.
- View donor responses.
- Manage active requests.
- Track request progress.
- Mark a donation as completed only after appropriate confirmation.
- View their request history.
- Receive notifications.

Unverified hospitals must not be allowed to use restricted hospital functionality.

## C. ADMIN

Administrators should be able to:

- Access the admin dashboard.
- View system statistics.
- Manage donors.
- Manage hospitals.
- Review hospital verification submissions.
- Approve or reject hospital verification.
- Manage users.
- View emergency requests.
- Monitor requests and system activity.
- Review donation records.
- View platform analytics.
- Manage inappropriate or suspicious activity.
- Suspend accounts when necessary.

---

# 4. CORE APPLICATION FEATURES

## Feature 1: Authentication

Build a complete authentication system.

Include:

- Registration.
- Login.
- Logout.
- Password hashing.
- JWT authentication.
- Protected routes.
- Role-based permissions.
- User session handling.
- Appropriate form validation.
- Error handling.
- Authentication persistence.

Registration should allow users to select their account type.

Donor and hospital registration forms should have different fields.

Admin accounts must not be created through public registration.

---

## Feature 2: Donor Registration and Profile

Create a donor registration process containing:

- Full name.
- Email.
- Phone number.
- Password.
- Blood group.
- City.
- Area.
- Address, if required.
- Optional coordinates through location integration.
- Donation availability.
- Profile information.

Donors should be able to edit their profiles.

Blood groups must include:

- A+
- A-
- B+
- B-
- AB+
- AB-
- O+
- O-

Donors should be able to change their availability status.

Possible statuses:

- Available.
- Unavailable.

Do not publicly expose personal contact details or exact residential addresses.

---

## Feature 3: Hospital Registration and Verification

Create a separate hospital registration workflow.

Hospital registration fields should include:

- Hospital name.
- Hospital email.
- Contact number.
- Address.
- City.
- Registration/license details, where appropriate.
- Administrator or authorized contact person.
- Password.

Verification states:

- Pending.
- Verified.
- Rejected.

Only verified hospitals should be able to access donor search and create emergency requests.

Provide a polished verification-status page.

---

## Feature 4: Location-Based Donor Search

Create an advanced donor discovery page for hospitals.

Hospitals should be able to search for potential donors based on:

- Blood group.
- City.
- Area.
- Availability.
- Distance, when location integration is available.

Display donor results in clean cards or a table.

Each donor result should show appropriately limited information, such as:

- Donor name or display name.
- Blood group.
- Area or approximate location.
- Availability.
- Last donation date, if available and appropriate.
- Distance, if calculated.

Do not expose donor phone numbers, email addresses or precise residential addresses publicly.

Contact or request initiation should follow the platform's privacy and authorization rules.

Do not assume blood compatibility from blood group alone. Clinical decisions must be made by healthcare professionals.

---

## Feature 5: QR Code Access

Implement QR code functionality.

Create a QR code that directs users to the BloodLink application or designated emergency donor discovery page.

Support:

- QR code generation.
- QR code display.
- QR code download.
- QR code scanning through a supported browser/device, if feasible.

QR code access should simplify access to the platform.

Do not put private donor data into the QR code itself.

---

## Feature 6: Emergency Blood Requests

Hospitals should be able to create emergency requests.

Request fields:

- Request title.
- Blood group.
- Units required, if applicable.
- Urgency.
- Hospital details.
- Location.
- Description.
- Contact information for authorized communication.
- Request creation date.
- Request status.

Urgency options:

- Critical.
- Urgent.
- Normal.

Request statuses:

- Open.
- Donor responses received.
- In progress.
- Fulfilled.
- Cancelled.

Create a dedicated request management dashboard.

---

## Feature 7: Donor Request Responses

Donors should be able to:

- View relevant emergency requests.
- View request details.
- Accept a request.
- Decline a request.
- View their response history.

Hospital dashboards should display donor responses.

Use clear response statuses:

- Pending.
- Accepted.
- Declined.
- Contacted.
- Donation confirmed.

An acceptance does not guarantee medical eligibility or a completed donation.

---

## Feature 8: Request Tracking

Implement a request tracking system.

Hospitals should be able to monitor:

- Request creation.
- Donor responses.
- Donor contact or coordination.
- Request progress.
- Verified completion.
- Cancellation.

Display request progress in a timeline or structured status tracker.

Allow appropriate status updates.

---

## Feature 9: Donation History

Create a donation history module.

Maintain donation records with:

- Donor ID.
- Hospital ID.
- Request ID, where applicable.
- Donation date.
- Donation verification status.
- Appropriate reference details.

Donation statuses:

- Pending verification.
- Verified.
- Rejected.

Donation count must increase only after a donation is verified by an authorized hospital or administrator.

Do not count accepted requests as donations.

Donors should be able to view their donation history.

Hospitals and administrators should have appropriate access to verification workflows.

---

## Feature 10: Digital Certificates

Create a digital donation certificate module.

Generate PDF certificates for verified donations only.

Certificate content may include:

- Donor name.
- Certificate title.
- Verified donation date.
- Certificate reference number.
- Issuing hospital.
- BloodLink branding.
- QR code for certificate verification, if implemented.

Donors should be able to download their certificates.

Certificates must not be issued for unverified donation records.

---

## Feature 11: Achievement System

Implement a donor achievement system based on verified donations.

Example milestones:

- 1 verified donation: First Saver.
- 5 verified donations: Bronze Donor.
- 10 verified donations: Silver Donor.
- 20 verified donations: Gold Donor.
- 50 verified donations: Lifesaver Hero.

Create:

- Achievement badges.
- Donor achievement section.
- Achievement cards.
- Milestone progress.
- Achievement display on donor profiles.

Achievements should celebrate contributions without encouraging medically unsafe or excessive donations.

Eligibility and donation intervals must always follow medical guidance.

---

## Feature 12: Notifications

Implement a notification system.

Notifications should include:

- Emergency blood requests.
- Request acceptance.
- Request decline.
- Request status updates.
- Hospital verification updates.
- Donation verification.
- Certificate availability.
- Important system announcements.

Create:

- Notification dropdown.
- Notification page.
- Read/unread status.
- Notification timestamps.

Start with database-backed notifications and polling if necessary.

Architecture may support WebSockets in a future iteration.

---

## Feature 13: Donor Dashboard

Create a modern donor dashboard.

Include:

- Welcome section.
- Donor profile completion indicator.
- Blood group display.
- Availability toggle.
- Donation count.
- Achievement display.
- Recent emergency requests.
- Recent notifications.
- Donation history summary.
- Certificate shortcuts.
- Quick actions.

Make the dashboard visually appealing and responsive.

---

## Feature 14: Hospital Dashboard

Create a hospital dashboard.

Include:

- Welcome section.
- Verification status.
- Total active requests.
- Donor responses.
- Requests in progress.
- Completed requests.
- Recent activity.
- Quick donor search.
- Create emergency request button.
- Request management cards or tables.
- Notification area.

---

## Feature 15: Admin Dashboard

Create a professional admin dashboard.

Include:

- Total registered donors.
- Total hospitals.
- Verified hospitals.
- Pending hospitals.
- Active emergency requests.
- Completed requests.
- Verified donations.
- Recent system activity.

Include:

- Hospital verification management.
- User management.
- Request monitoring.
- Donation verification.
- Analytics.

Use database-derived statistics.

Do not display fake statistics as real data.

If demo data is used, clearly label it as demo data.

---

# 5. UI/UX DESIGN REQUIREMENTS

The UI should look like a premium modern healthcare SaaS application.

Design inspiration:

- Stripe.
- Linear.
- Notion.
- Modern healthcare platforms.

Do not make the interface look like an outdated college project.

## Design palette

Primary red:

#DC2626

White:

#FFFFFF

Dark navy:

#0F172A

Green:

#16A34A

Use neutral backgrounds, subtle shadows, polished spacing, modern typography and restrained gradients.

## Design style

- Modern.
- Professional.
- Minimal.
- Clean.
- Responsive.
- Accessible.
- Premium.
- Healthcare-oriented.

Use:

- Rounded cards.
- Consistent spacing.
- Modern buttons.
- Clean navigation.
- Sidebar dashboards.
- Responsive tables.
- Clear typography.
- Skeleton loading states.
- Empty states.
- Error states.
- Success feedback.
- Toast notifications.
- Modal dialogs where appropriate.
- Confirmation dialogs for important actions.

Avoid:

- Excessive gradients.
- Overly decorative animations.
- Cartoonish design.
- Unnecessary visual clutter.
- Excessive bright colors.
- Giant empty spaces.
- Inconsistent styles.

---

# 6. REQUIRED PAGES

## Public Pages

- Landing page.
- About BloodLink.
- How it works.
- Login.
- Registration.
- Donor registration.
- Hospital registration.
- QR access page.
- Public certificate verification page, if implemented.

## Donor Pages

- Donor dashboard.
- Donor profile.
- Donor profile editing.
- Emergency requests.
- Request details.
- My request responses.
- Donation history.
- Certificates.
- Achievements.
- Notifications.
- Settings.

## Hospital Pages

- Hospital dashboard.
- Hospital profile.
- Hospital verification status.
- Donor search.
- Search results.
- Donor details with appropriately limited information.
- Create emergency request.
- Request management.
- Request tracking.
- Donor responses.
- Donation verification.
- Request history.
- Notifications.
- Settings.

## Admin Pages

- Admin dashboard.
- User management.
- Donor management.
- Hospital management.
- Hospital verification.
- Request management.
- Donation record management.
- Donation verification.
- Analytics.
- Settings.

---

# 7. LANDING PAGE

Create a highly polished landing page.

Include:

- BloodLink logo/branding.
- Hero section.
- Strong headline.
- Supporting description.
- Call-to-action buttons.
- Find Donors / Register as Donor buttons, appropriately scoped.
- How it works.
- Donor and hospital benefits.
- Feature showcase.
- QR workflow explanation.
- Emergency coordination explanation.
- Statistics section only if backed by real database data or clearly labeled demo data.
- Footer.
- Responsive navigation.

Suggested headline:

"Connecting Blood Donors to Emergencies. Faster."

Suggested description:

"BloodLink helps hospitals connect with potential blood donors through location-based discovery, emergency requests and a streamlined donor coordination platform."

Do not imply that BloodLink guarantees blood availability or medically suitable donors.

---

# 8. DATABASE DESIGN

Design a normalized MySQL database.

Include appropriate tables for:

- Users.
- Donor profiles.
- Hospital profiles.
- Hospital verification.
- Emergency requests.
- Request responses.
- Donation records.
- Donation verification.
- Certificates.
- Achievements.
- Donor achievements.
- Notifications.
- Location information, where necessary.

Requirements:

- Proper foreign keys.
- Appropriate indexes.
- Unique constraints.
- Timestamps.
- Database migrations or initialization scripts.
- Secure handling of credentials.
- Logical relationship design.

Do not store passwords in plaintext.

Avoid duplicating information unnecessarily.

Create a clear database schema and document it.

---

# 9. BACKEND REQUIREMENTS

Create a structured FastAPI backend.

Suggested architecture:

backend/
    app/
        main.py
        core/
        database/
        models/
        schemas/
        routes/
        services/
        middleware/
        utils/
    requirements.txt
    .env.example

Implement:

- REST API endpoints.
- Authentication.
- Authorization.
- Database connection.
- CRUD operations.
- Input validation.
- Exception handling.
- Logging.
- CORS configuration.
- Secure password hashing.
- JWT validation.
- Role-based permissions.

Organize routes by module.

Do not put all backend code in one file.

Document API endpoints.

---

# 10. FRONTEND ARCHITECTURE

Use a clean Next.js App Router architecture.

Suggested structure:

frontend/
    src/
        app/
            page.js
            login/
            register/
            donor/
            hospital/
            admin/
        components/
        services/
        context/
        hooks/
        utils/

Use JavaScript files only.

Create reusable components.

Implement:

- Layouts.
- Navigation.
- Sidebar.
- Forms.
- Buttons.
- Cards.
- Tables.
- Modals.
- Loading states.
- Toasts.
- API integration.
- Authentication context or equivalent.
- Role-based navigation.

Do not duplicate components unnecessarily.

Do not mix business logic excessively into UI components.

---

# 11. API INTEGRATION

Frontend and backend must communicate through APIs.

Create an organized API service layer.

Requirements:

- Centralized API configuration.
- Authentication token handling.
- API request utilities.
- Error handling.
- Loading state handling.
- Authentication-aware requests.
- Environment variables for API URLs.

Do not hardcode backend URLs throughout the application.

Use environment variables.

---

# 12. SECURITY AND PRIVACY

Implement security-conscious defaults.

- Hash passwords.
- Validate inputs.
- Protect routes.
- Use role-based permissions.
- Protect sensitive donor information.
- Avoid publicly exposing contact details.
- Avoid storing unnecessary sensitive information.
- Restrict donation verification to authorized users.
- Restrict hospital functions to verified hospitals.
- Avoid insecure authentication patterns.
- Keep secrets out of source code.
- Use environment variables.
- Provide .env.example files.
- Prevent unauthorized modification of records.

---

# 13. DEMO AND TESTING

The application should be usable for a college mini-project demonstration.

Provide:

- Seed/demo data.
- Sample donors.
- Sample hospitals.
- Sample requests.
- Sample notifications.
- Sample donation records, clearly marked as demo data.

Do not confuse demo data with actual verified donation data.

Create testable workflows.

Test:

- Registration.
- Login.
- Donor profile updates.
- Availability updates.
- Hospital verification.
- Donor search.
- Request creation.
- Request response.
- Request tracking.
- Donation verification.
- Certificate generation.
- Role-based access.

Create a README with:

- Project overview.
- Features.
- Tech stack.
- Installation instructions.
- Backend setup.
- Frontend setup.
- MySQL setup.
- Environment variables.
- API information.
- Demo credentials, if applicable.
- Running instructions.
- Project architecture.

---

# 14. DEVELOPMENT PROCESS

Do not attempt to generate the entire application in a single response or make uncontrolled changes.

Work in organized phases.

## Phase 1: Architecture and project structure

- Inspect the existing repository.
- Preserve existing working files.
- Identify the current project structure.
- Create the complete proposed architecture.
- Prepare the frontend and backend structure.
- Prepare database design.
- Prepare documentation.
- Provide a concise implementation plan.

## Phase 2: UI foundation

- Design system.
- Colors.
- Typography.
- Reusable components.
- Navigation.
- Layout.
- Landing page.
- Authentication pages.

## Phase 3: Authentication

- Backend authentication.
- Registration.
- Login.
- JWT.
- Role-based permissions.
- Frontend integration.

## Phase 4: Donor module

- Donor profile.
- Availability.
- Dashboard.
- Donor request responses.

## Phase 5: Hospital module

- Hospital registration.
- Verification.
- Dashboard.
- Donor discovery.

## Phase 6: Emergency requests

- Request creation.
- Donor responses.
- Request management.
- Tracking.

## Phase 7: Donation records

- Donation verification.
- Donation history.
- Donation counts.

## Phase 8: Certificates and achievements

- PDF certificates.
- Certificate verification.
- Achievement milestones.

## Phase 9: Notifications

- Notification management.
- Read/unread status.
- Request notifications.

## Phase 10: Admin module

- Admin dashboard.
- Hospital verification.
- User management.
- Requests.
- Donation verification.
- Analytics.

## Phase 11: Integration

- Connect frontend and backend.
- Test APIs.
- Fix errors.
- Test complete workflows.

## Phase 12: Final polish

- Responsive design.
- Accessibility.
- Performance.
- Error handling.
- Documentation.
- Demo preparation.

---

# 15. IMPORTANT DEVELOPMENT RULES

1. Inspect the repository before making changes.
2. Do not delete working files unnecessarily.
3. Use JavaScript, not TypeScript.
4. Use Next.js App Router.
5. Use FastAPI.
6. Use MySQL.
7. Build modular code.
8. Reuse components.
9. Avoid unnecessary dependencies.
10. Do not create fake functionality that only appears to work.
11. Connect features to real APIs wherever implemented.
12. Clearly identify any feature that is mocked or not yet implemented.
13. Do not hardcode fake statistics as real statistics.
14. Handle loading, error and empty states.
15. Keep frontend and backend code organized.
16. Implement features in manageable stages.
17. Test each module before moving to the next.
18. Do not silently break previously completed modules.
19. Keep README and project documentation updated.
20. Prioritize functionality, maintainability, security and UI quality.

---

# 16. FIRST TASK

Begin by inspecting the repository and the existing files.

Then:

1. Explain the existing structure briefly.
2. Propose the final application architecture.
3. Identify missing components.
4. Prepare the implementation roadmap.
5. Create or update the foundational project structure only.
6. Do not implement every feature immediately.
7. Wait for my approval before proceeding to the next major phase.

I want this to become a complete, working, polished BloodLink application, not merely a UI mockup.

Act as my development partner and implement it systematically.