# Desk Booking Display

Real-time office floor map that shows which desks are free or booked. Desks turn **red** the moment someone makes a booking.

## Architecture

```
Desk Booking Tool (web)
        │
        ▼
  [Azure Container Instance]
   Selenium scraper (headless Chromium)
   Polls every 30s, writes to Table Storage
        │
        ▼
  [Azure Table Storage]
   DeskStatus table
        │
        ▼
  [Azure Functions]
   REST API + SignalR broadcast
        │
        ▼
  [Azure SignalR Service]
   Real-time WebSocket push
        │
        ▼
  [Azure Static Web App]
   SVG floor map — green/red per desk
```

## Project Structure

```
├── scraper/          # Selenium scraper — runs in ACI
│   ├── main.py
│   ├── Dockerfile
│   └── requirements.txt
├── api/              # Azure Functions backend
│   ├── function_app.py
│   ├── host.json
│   └── requirements.txt
├── frontend/         # Static Web App
│   ├── index.html    # SVG floor map
│   └── app.js        # SignalR client
├── infra/            # Terraform IaC
│   ├── main.tf
│   ├── variables.tf
│   └── outputs.tf
└── .github/workflows/
    ├── scraper.yml   # Build & push Docker image, restart ACI
    ├── deploy.yml    # Deploy API + frontend
    └── terraform.yml # Provision/update infrastructure
```

## Getting Started

### 1. Provision infrastructure

```bash
cd infra
terraform init
terraform apply -var="booking_tool_url=https://your-booking-tool.example.com"
```

### 2. Add secrets to Key Vault

```bash
az keyvault secret set --vault-name <kv-name> --name booking-username --value "<username>"
az keyvault secret set --vault-name <kv-name> --name booking-password --value "<password>"
```

### 3. Configure GitHub secrets

| Secret | Description |
|--------|-------------|
| `AZURE_CREDENTIALS` | Service principal JSON (`az ad sp create-for-rbac`) |
| `ACR_LOGIN_SERVER` | Container registry login server |
| `ACR_NAME` | Container registry name |
| `RESOURCE_GROUP` | Resource group name |
| `ACI_SCRAPER_NAME` | Container instance name |
| `FUNCTION_APP_NAME` | Azure Functions app name |
| `AZURE_FUNCTIONAPP_PUBLISH_PROFILE` | Functions publish profile |
| `AZURE_STATIC_WEB_APPS_API_TOKEN` | Static Web App deployment token |
| `BOOKING_TOOL_URL` | URL of the desk booking tool |

### 4. Update selectors

In `scraper/main.py`, update the CSS selectors in `login()` and `scrape_desk_status()` to match your specific booking tool's DOM.

In `frontend/index.html`, adjust the SVG desk layout to match your office floor plan. Each desk `<rect>` must have `data-desk-id` matching the IDs returned by the scraper.

### 5. Push to main

GitHub Actions will build and deploy everything automatically.

## Local Development

```bash
# Run the API locally
cd api
pip install -r requirements.txt
cp local.settings.json.example local.settings.json  # fill in values
func start

# Open the frontend
open frontend/index.html
```
