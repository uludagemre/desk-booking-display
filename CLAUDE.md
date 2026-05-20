# Desk Booking Display

GitHub repository: https://github.com/uludag/deskbooking-display

Real-time office floor map showing desk availability. Desks turn red when booked, green when free.

## Architecture

- **Scraper** (`scraper/`): Selenium + headless Chromium in Azure Container Instance, polls every 30s, writes to Azure Table Storage
- **API** (`api/`): Azure Functions (Python) — REST endpoints + SignalR broadcast
- **Frontend** (`frontend/`): Azure Static Web App — SVG floor map, SignalR WebSocket client
- **Infra** (`infra/`): Terraform — provisions all Azure resources

## Key Files

| File | Purpose |
|------|---------|
| `scraper/main.py` | Selenium scraper — update CSS selectors to match your booking tool |
| `api/function_app.py` | Azure Functions backend |
| `frontend/index.html` | SVG floor map — add `data-desk-id` to each `<rect>` |
| `frontend/app.js` | SignalR client |
| `infra/main.tf` | Terraform infrastructure |

## Development

```bash
# API locally
cd api && pip install -r requirements.txt && func start

# Frontend
open frontend/index.html
```

## Deployment

Push to `main` — GitHub Actions handles build and deploy automatically.
Secrets are read from Azure Key Vault (booking-username, booking-password).
