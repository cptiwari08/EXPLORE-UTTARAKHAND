# Deployment guide

## 1. Local Docker deployment
```bash
cp .env.example .env
# Edit .env: set strong JWT_SECRET, ADMIN_NAME, and ADMIN_PASSWORD
docker compose up --build
```
The API container seeds the catalogue on first startup. Browse `http://localhost:5173`; API docs are at `http://localhost:8000/docs`. The first boot inserts curated starter records and draft placeholders up to 400 catalogue rows. Only verified active rows appear publicly.

## 2. Razorpay test mode
1. Create a Razorpay account and obtain Test Mode Key ID and Key Secret.
2. Put them in `.env` as `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET`.
3. Put the Key ID in `VITE_RAZORPAY_KEY_ID` only if needed by your frontend build; the backend returns the public key ID at runtime.
4. Set `RAZORPAY_WEBHOOK_SECRET`; create a webhook pointing to `https://YOUR_API_HOST/api/payments/webhook`.
5. Subscribe to `payment.captured` and `payment.failed`.
6. Test successful, failed, duplicate and delayed webhook cases before enabling live mode.
Never use live keys in local development or commit them to Git.

## 3. Provision Azure foundation with Terraform
```bash
cd infra
cp terraform.tfvars.example terraform.tfvars
# Edit region, database password and SKU
terraform init
terraform validate
terraform plan
terraform apply
```
Save the outputs. This Terraform stack provisions a resource group, Basic ACR, Log Analytics workspace, Container Apps environment and PostgreSQL Flexible Server/database. The database firewall rule shown is a temporary Azure-services rule; tighten networking before production. PostgreSQL server is public-network enabled in this starter. Prefer private networking for production.

## 4. Build and push images
Log in to Azure and ACR:
```bash
az login
az acr login --name YOUR_ACR_NAME
```
Build from repository root:
```bash
docker build -t YOUR_ACR_LOGIN_SERVER/explore-api:1.0 ./backend
docker push YOUR_ACR_LOGIN_SERVER/explore-api:1.0
docker build -t YOUR_ACR_LOGIN_SERVER/explore-web:1.0   --build-arg VITE_API_URL=https://YOUR_API_FQDN   --build-arg VITE_RAZORPAY_KEY_ID=YOUR_RAZORPAY_KEY_ID ./frontend
docker push YOUR_ACR_LOGIN_SERVER/explore-web:1.0
```

## 5. Create Container Apps
Create the apps in the Terraform-created environment (replace names/resource group/registry):
```bash
az containerapp create -n explore-api -g YOUR_RG   --environment YOUR_CONTAINERAPPS_ENV   --image YOUR_ACR_LOGIN_SERVER/explore-api:1.0   --registry-server YOUR_ACR_LOGIN_SERVER --registry-identity system   --target-port 8000 --ingress external   --env-vars FRONTEND_ORIGIN=https://YOUR_WEB_FQDN   --secrets jwt-secret=YOUR_LONG_RANDOM_SECRET db-password=YOUR_DB_PASSWORD     admin-password=YOUR_ADMIN_PASSWORD razorpay-secret=YOUR_RAZORPAY_SECRET     webhook-secret=YOUR_WEBHOOK_SECRET   --env-vars JWT_SECRET=secretref:jwt-secret ADMIN_PASSWORD=secretref:admin-password     RAZORPAY_KEY_SECRET=secretref:razorpay-secret RAZORPAY_WEBHOOK_SECRET=secretref:webhook-secret
```
For ACR authentication, configure the Container App with a managed identity and grant it `AcrPull` on the registry, or use registry username/password secrets. The exact CLI flags depend on whether you use system or user-assigned identity; validate the registry identity after creation.

Set the API database connection string as a Container Apps secret and environment variable:
```text
postgresql+psycopg://DB_ADMIN:URL_ENCODED_PASSWORD@POSTGRES_FQDN:5432/explore_uttarakhand?sslmode=require
```
Add `DATABASE_URL` as a secret reference. Also set `ADMIN_NAME`, `SUPPORT_PHONE`, `SUPPORT_WHATSAPP`, `SUPPORT_EMAIL`, `ADVANCE_PERCENT`, `RAZORPAY_KEY_ID`, and `BACKEND_PUBLIC_URL`. To enable booking notifications, configure SMTP using `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_USE_TLS`, and `MAIL_FROM`, with `SMTP_PASSWORD` stored as a secret. For WhatsApp opt-in updates, set `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_API_VERSION`, `WHATSAPP_TEMPLATE_NAME`, and `WHATSAPP_TEMPLATE_LANGUAGE`; store `WHATSAPP_ACCESS_TOKEN` as a secret. Use the approved five-parameter `booking_update` template described in the README.

Create frontend app:
```bash
az containerapp create -n explore-web -g YOUR_RG   --environment YOUR_CONTAINERAPPS_ENV   --image YOUR_ACR_LOGIN_SERVER/explore-web:1.0   --registry-server YOUR_ACR_LOGIN_SERVER   --target-port 80 --ingress external
```
Configure API CORS to the frontend's exact HTTPS origin. Frontend API URL is baked into the Vite build, so rebuild the frontend image if the API hostname changes.

## 6. CI/CD
The existing `ci.yml` runs tests and a frontend build on pushes and pull requests. Three manual production deployment workflows are also included:

- `.github/workflows/deploy-app-service.yml` updates pre-created Azure App Service container apps.
- `.github/workflows/deploy-aks.yml` updates existing API/frontend Kubernetes Deployments in an AKS cluster.
- `.github/workflows/deploy-vm.yml` copies `deploy/vm/docker-compose.yml` and restarts the containers on a Linux VM over SSH.
- `.github/workflows/build-push-images.yml` is their shared reusable workflow: it runs backend tests/frontend build and pushes commit-SHA-tagged images to ACR.

Each workflow writes a **deployment plan summary** (target resource names and exact image tags) to the GitHub Actions run before the deploy job. The deploy job uses a protected GitHub Environment and pauses for human approval. These workflows deploy images only: they do not provision target infrastructure, run Terraform, or create database/app settings.

### One-time GitHub/Azure setup
1. Create GitHub Environments named `production-app-service`, `production-aks`, and `production-vm`. Add required reviewers and restrict deployments to the `main` branch in each Environment's protection rules. Without required reviewers, GitHub will not pause for approval.
2. Set repository Actions **Variables** `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `ACR_NAME`, and `ACR_LOGIN_SERVER`. Also set `VITE_RAZORPAY_KEY_ID` if the frontend uses Razorpay.
3. Configure an Azure federated credential for the GitHub identity with the `main` branch subject for image builds and environment subjects `repo:OWNER/REPOSITORY:environment:production-app-service`, `...:production-aks`, and `...:production-vm` for deployment. Give it `AcrPush` on the registry and only the target-specific deployment permissions it needs. Do not use a long-lived Azure client secret.
4. Ensure the runtime identity has `AcrPull` on the registry. App Service must have managed-identity container pulls enabled; AKS must have image-pull access to ACR; the VM's managed identity must be able to pull images.
5. Add the target-specific repository Variables below. Set the API URL to its final HTTPS domain: it is embedded into the frontend image at build time.

**App Service variables:** `AZURE_RESOURCE_GROUP`, `APP_SERVICE_API_NAME`, `APP_SERVICE_WEB_NAME`, `APP_SERVICE_API_URL`.
Pre-create both Linux Web Apps for containers, assign managed identities with `AcrPull`, and set the API's app settings/secrets (database URL, JWT/admin credentials, CORS `FRONTEND_ORIGIN`, and payment/notification configuration). Configure `WEBSITES_PORT=8000` for the API and `WEBSITES_PORT=80` for the frontend.

**AKS variables:** `AKS_RESOURCE_GROUP`, `AKS_CLUSTER_NAME`, `AKS_NAMESPACE`, `AKS_API_DEPLOYMENT`, `AKS_WEB_DEPLOYMENT`, `AKS_API_CONTAINER`, `AKS_WEB_CONTAINER`, `AKS_API_URL`.
Pre-create the namespace, Deployments, Services/Ingress, and Kubernetes Secrets/ConfigMaps. Grant the GitHub identity only the cluster access it needs. Deployment/container names must match the existing manifests.

**Linux VM variables/secrets:** Variables `VM_HOST`, `VM_USER`, `VM_APP_DIRECTORY` (absolute writable directory), `VM_SSH_KNOWN_HOSTS` (verified host-key line), `VM_API_URL`; Environment secret `VM_SSH_PRIVATE_KEY` in `production-vm`.
Install Docker Compose and Azure CLI on the VM, assign a managed identity with `AcrPull`, and create `$VM_APP_DIRECTORY/.env` with production API settings/secrets. Open only required network ports and configure HTTPS/reverse proxying separately.

Run a workflow manually from the `main` branch in **Actions**. Images are built and pushed before approval; production resources change only after an authorized reviewer approves the protected Environment. Use a staging setup first and verify health, CORS, payment callbacks, notifications, and database migrations before production.

## 7. Go-live checklist
- Set production Razorpay keys only after account verification and test transactions.
- Set webhook URL and verify webhook secret.
- Use managed identity/Key Vault, private database networking, TLS, backups, monitoring and restricted admin access.
- Add rate limiting and spam protection. Configure and test SMTP delivery and an approved WhatsApp Business API template before enabling customer notifications.
- Add cancellation/refund rules, terms, privacy policy and consent text.
- The support form stores enquiries in the database; it does not send email/WhatsApp notifications automatically. Booking emails and opted-in WhatsApp messages are sent after verified payments and booking-status changes when the corresponding provider settings are configured.
- The current catalogue's draft rows are placeholders, not real destinations. Populate and verify actual 350–400 places, trail operators, permit rules, route distances, seasonality and safety information before marketing.
