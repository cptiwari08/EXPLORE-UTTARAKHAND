# Explore Uttarakhand

Full-stack travel booking starter: React/Vite frontend, FastAPI backend, PostgreSQL, manual UPI payments with optional Razorpay API support, admin dashboard, Docker Compose, Terraform for Azure Container Apps, and GitHub Actions.

## Features
- Trekking, birdwatching, non-trekking, boating, family/friends trip categories
- District homestay directory with destination photos and internal detail pages linking to the matching live Uttarastays listings
- Published comparison rates are ₹500 below matching per-person prices observed on Uttarakhand Trip Trek; unverified matches keep their own rates, and the bookable minimum is ₹4,000
- Separate Winter 2026–27 trek offers with seasonal dates, comparison cards/table, and 5% GST calculated server-side on the trek package
- Searchable destination catalogue with category-aware district and destination filters; seed file supports 400 records (starter data included; verify details before publishing)
- Package booking with adults/children, dates, hotel preference and special requirements
- Accommodation selection for hotel, homestay, either or no stay, with location-specific hotel/homestay directory links and saved guest requirements (reservations are made by the linked providers)
- Same-district multi-stop packages; 20% off the trip subtotal when selecting more than three locations
- Kumaon/Garhwal division and district/sub-area filters, with editable starter locations across all 13 districts
- Optional vehicle booking: 5-seater up to 4 passengers (₹900/person), 7-seater up to 6 (₹1,100/person), 10-seater up to 9 and 16-seater up to 15 (both ₹1,500/person); return trips double transport charges only, and self-arranged vehicles are not charged
- Vehicle model choices are constrained to the selected seating tier (sedans, MPVs, and Traveller/Urbania options), with server-side validation
- Pilgrimage listings for Char Dham and Hemkund Sahib with a direct link to Uttarakhand Tourism's official registration portal
- Configurable 25% advance payment (20–30% configurable per package)
- Manual UPI checkout with advance/full amount selection, a locally generated amount-specific QR code, bank UTR submission and admin verification; Razorpay API endpoints remain available
- Customer booking lookup by booking reference + email
- Admin JWT login, booking overview/status updates, destination CRUD
- WhatsApp, phone and email support links
- Booking/payment and tour-status email notifications through configured SMTP, plus WhatsApp Cloud API template notifications for customers who opt in
- Docker Compose local development
- Terraform Azure Container Apps + Azure Container Registry + PostgreSQL Flexible Server
- Backend tests and CI workflow

## Quick start (Docker)
1. Copy `.env.example` to `.env` and set `ADMIN_NAME`, `ADMIN_PASSWORD`, `JWT_SECRET`.
2. `docker compose up --build`
3. Frontend: http://localhost:5173
4. API docs: http://localhost:8000/docs
5. Admin login: use the email/password from `.env` at `/dashboard`.

## Run locally (Windows PowerShell)
Run these in two separate PowerShell terminals from the repository root. This uses a local SQLite database, so PostgreSQL or Docker is not required.

**Terminal 1 — backend:**
```powershell
Set-Location .\backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DATABASE_URL = "sqlite:///./local_preview.db"
.\.venv\Scripts\python.exe seed_destinations.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
On later starts, keep the same `DATABASE_URL` and skip the venv creation/install steps. The seed can be rerun safely if you add or update starter locations.

**Terminal 2 — frontend:**
```powershell
Set-Location .\frontend
npm.cmd install
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```
Open http://localhost:5173. API health/docs: http://localhost:8000/health and http://localhost:8000/docs. Stop either foreground server with `Ctrl+C`.

The frontend creates a UPI QR code and deep link containing the selected advance or full amount, merchant UPI ID and an app-generated payment reference. Customers must still enter the actual UTR issued by their UPI app/bank after paying; a static QR or UPI deep link cannot generate a bank UTR or report whether funds arrived. The admin verifies the selected amount and UTR against the merchant account before the booking is marked paid or partially paid. Razorpay API endpoints remain available; keep gateway secrets in environment configuration.

## Environment
See `.env.example`. For production, use Azure Key Vault or Container Apps secrets; do not commit secrets. Set `FRONTEND_ORIGIN` to the deployed frontend origin and `BACKEND_PUBLIC_URL` to the public API URL.

### Booking notifications
Set `SMTP_HOST`, `MAIL_FROM`, and the appropriate SMTP credentials to send email. The app emails customers after a payment is captured/verified and when an administrator changes their tour status. For WhatsApp, configure `WHATSAPP_ACCESS_TOKEN` and `WHATSAPP_PHONE_NUMBER_ID` from Meta's WhatsApp Cloud API. Customers must provide a WhatsApp number and explicitly opt in on the booking form.

WhatsApp uses an approved Meta message template named by `WHATSAPP_TEMPLATE_NAME`, with language `WHATSAPP_TEMPLATE_LANGUAGE`. Its body must contain five text placeholders in this order: customer name, booking reference, update, itinerary, travel date. Configure and get approval for the matching template in Meta before enabling delivery. Delivery failures are logged by the API; no message is sent when a provider is unconfigured or the customer has not opted in.

### Multi-stop packages and destination data
Customers can add up to 10 locations from one district to a package. A 20% discount applies to the destination subtotal only when the package has at least four locations; transport and any applicable taxes are calculated separately. The API validates district matching and recomputes all prices and discounts server-side.

`backend/seed_destinations.py` is the editable source for the starter catalogue, including test prices (the configured minimum per-person rate), district, division, category, trail notes, season, distance and altitude. It includes Kumaon and Garhwal destinations across Uttarakhand's 13 districts. Seeded access, route and permit information must be locally confirmed before production use; replace test prices as needed.

## Payment flow
1. The booking response supplies the server-calculated total, advance and booking reference.
2. The customer chooses advance or full payment. The QR code and UPI link update to that exact server-calculated amount and include an app-generated payment reference.
3. After paying, the customer copies the real UTR from their UPI app/bank and submits it with their booking email. The app cannot generate the bank UTR or automatically detect the transfer without a payment provider.
4. The backend stores the selected payment amount and UTR as `verification_pending`; an administrator checks the merchant account and uses **Verify UPI**. The app then records the paid amount and remaining balance, marking advance payments partially paid and full payments paid.

The remaining balance is recorded as due after an advance payment. Do not mark a booking paid based only on the customer-submitted UTR; verify the transfer amount in the merchant account first. Never commit bank credentials, UPI PINs, OTPs, or gateway secrets.

## Admin
Admin API: `/api/admin/*`. Admin login uses `ADMIN_NAME` and `ADMIN_PASSWORD` (legacy `ADMIN_EMAIL` remains supported as the username environment variable). Change the demo credentials immediately and use a strong secret before deployment. Admin login: `POST /api/auth/login`.

For local testing with the example configuration, open **Admin dashboard** in the website or visit `/dashboard` directly, then sign in with admin name `admin` and password `admin`. An existing `.env` or deployment environment can override these values; use its configured `ADMIN_NAME` (or legacy `ADMIN_EMAIL`) and `ADMIN_PASSWORD`. The dashboard's **Recent bookings** table shows customer contact details, trip, selected car/vehicle, pickup and fare breakdown, UPI transaction references, and a manual **Verify UPI** action for pending transfers. The **Trip catalogue** table lists published, verified destination records and their current area, rate, duration and season. Refresh bookings to see new requests. These intentionally simple credentials are for local testing only; replace them before deployment.

## Destination catalogue
Curated starter destinations use locally bundled, location-specific Wikimedia Commons photos where available. Each photo card displays a creator credit and links to both the Commons source page and the image's license; rerunning the seed script updates image and attribution fields on existing starter records.

`backend/seed_destinations.py` adds missing starter destinations and promotes matching inactive starter placeholders; active, verified catalogue records are preserved. On an empty database it also expands the catalogue to 400 entries with clearly labelled draft placeholders. The Area / district filter uses each destination's district, and Sub-area / location uses its destination name. The Asan Conservation Reserve birdwatching listing has been retired; existing booking history is preserved. The homepage Homestays section maps all 13 Uttarakhand districts to distinct destination images and internal `/homestays/<district>` pages; each page links to the matching Uttarastays district directory for current property details, rates, date availability and booking. This app does not copy or confirm homestay inventory. The API stores market-reference prices for matching itineraries, applies a one-time ₹500 reduction to those matched rates, and adds the listed pilgrimage packages. Reference prices are snapshots of third-party listings, may change, and may exclude taxes or optional extras. Draft placeholders are NOT real trip recommendations and are not bookable until an administrator verifies and edits them. Confirm trail access, season, permits, altitude, operators, safety, package inclusions and pricing locally before publishing.

Winter 2026–27 offers are separate from regular catalogue rates, grouped by pickup town, and included in the shared Area / district and Sub-area / location filters. Each offer has an internal `/winter-treks/<slug>` detail URL, supported by the frontend SPA fallback. Their displayed trek prices are before 5% GST; the API adds GST to the trek portion at booking and enforces the seasonal date window through April 30, 2027. Pickup/vehicle choices are priced separately. Winter package details and benchmark rates are stored as seeded database records; customer-facing details and booking stay on this site.

### Changing prices
For regular starter destinations, edit the final price value in each row in `backend/seed_destinations.py`. Market-benchmarked trip rates are defined in `backend/app/market_reference.py` (sale rate is the reference rate less the configured ₹500), and winter package rates are in `backend/app/winter_treks.py`. The minimum permitted regular rate is `MIN_PRICE_PER_PERSON` in `backend/app/pricing.py`. To apply changed source prices to the current database, run `python seed_destinations.py --sync-prices` from `backend/` with the intended `DATABASE_URL` set. Normal startup deliberately does not overwrite existing operator prices.

The database holds the live prices. The optional sync command updates starter destinations, market-reference prices and winter offers from their corresponding source files; it does not change prices automatically during ordinary deployment.

## Azure deployment
1. Create an Azure service principal or use federated GitHub OIDC.
2. Set Terraform variables in `infra/terraform.tfvars` (never commit secrets).
3. From `infra/`: `terraform init`, `terraform plan`, `terraform apply`.
4. Build and push backend/frontend images to the created ACR, then deploy the images to Container Apps. The Terraform outputs include registry and app environment details.
5. Configure Container Apps secrets for `DATABASE_URL`, `JWT_SECRET`, Razorpay secrets, admin credentials, webhook secret, SMTP password and WhatsApp access token. Set the SMTP and WhatsApp template/phone-number environment variables from `.env.example`.
6. Set CORS `FRONTEND_ORIGIN` and frontend `VITE_API_URL` to the deployed API URL; rebuild frontend.
7. Configure Razorpay webhook URL: `https://<api-fqdn>/api/payments/webhook`.

This starter provisions Azure Container Apps, ACR, PostgreSQL Flexible Server and a Container Apps environment. Review networking, backups, TLS, monitoring, database firewall/private networking and cost before production. For production, prefer private database access and managed identity/Key Vault. Terraform resources and pricing vary by region and SKU.

The GitHub deployment workflows currently target **pre-created** Azure App Service apps, an AKS cluster, or a Linux VM; they do not provision these targets or run Terraform. See [DEPLOYMENT.md](./DEPLOYMENT.md) for workflow setup and required resources. Each workflow produces a commit-tagged API/frontend image, writes a deployment plan summary to the Actions run, then waits for approval in its protected GitHub Environment before changing the target. The ACR admin account is disabled in Terraform; grant the GitHub OIDC identity `AcrPush`, and grant each runtime identity `AcrPull`.

**Cloud readiness:** this is a deployable starter, not production-ready without configuration. The Terraform database currently allows public networking and an Azure-services firewall rule; tighten or replace this before launch. The catalog contains test rates and draft placeholders, payment settlement is not automatically reconciled, and secrets, SMTP/WhatsApp templates, domain/TLS, backups, alerts, and access restrictions must be configured and verified first. Do not advertise draft catalogue entries or use live payment credentials until a production checklist and end-to-end payment tests are complete.

## Local tests
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

### Windows PowerShell
From the repository root:
```powershell
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
Set-Location ..\frontend
npm install
npm run build
```

## Production checklist
- Replace all example secrets; enable HTTPS and secure cookies/token storage strategy.
- Verify Razorpay account, webhook signature, refund process and settlement settings.
- Add privacy policy, terms, cancellation/refund policy and GST/invoice advice from a CA.
- Obtain consent before collecting customer personal/medical/accessibility information; restrict access and define retention.
- Validate all destination and operator information; obtain permits/insurance and comply with local tourism/safety requirements.
- Add rate limiting, CAPTCHA, email delivery provider, backups, monitoring, vulnerability scanning and audit logs.
- Do not store card data. Razorpay Checkout handles payment details.
