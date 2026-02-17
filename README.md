# Grafana Dashboard & Alert Migration Tool

A FastAPI application that automates the migration of Grafana dashboards and alert rules between environments with datasource switching and notification routing.

## Features

- 🔄 **Dashboard Duplication**: Automatically clone dashboards with new UIDs
- 🔌 **Datasource Switching**: Update all panels to use new datasources
- 🏷️ **Label Stripping**: Remove specified labels from PromQL queries using regex
- 🚨 **Alert Rule Migration**: Duplicate alert rules with updated dashboard references
- 📬 **Notification Routing**: Automatically configure notification policies for migrated alerts
- 🐳 **Docker-Ready**: Complete Docker Compose setup with provisioned Grafana

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Ports 3000 (Grafana) and 8000 (API) available

### Launch Services

```bash
cd grafana-migration-tool
docker-compose up -d
```

This will start:
- **Grafana** at http://localhost:3000 (admin/admin)
- **Migration API** at http://localhost:8000

### Verify Grafana Provisioning

1. Navigate to http://localhost:3000
2. Login with `admin`/`admin`
3. Verify:
   - **Datasources**: `prometheus-source` and `prometheus-destination`
   - **Dashboard**: "Sample Dashboard for Migration" (General folder)
   - **Contact Points**: `Slack-Old` and `Webhook-New`
   - **Alert Rule**: "High Instance Count Alert"

## API Usage

### Migrate Full Environment

**Endpoint**: `POST /migrate-full-environment`

**Example Request**:

```bash
curl -X POST http://localhost:8000/migrate-full-environment \
  -H "Content-Type: application/json" \
  -d '{
    "grafana_url": "http://grafana:3000",
    "api_token": "admin:admin",
    "folder_names": ["General"],
    "datasource_source": "prometheus-source",
    "datasource_destination": "prometheus-destination",
    "labels_to_delete": ["env", "region"],
    "new_contact_point_name": "Webhook-New"
  }'
```

**Request Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `grafana_url` | string | Grafana instance URL (e.g., http://localhost:3000) |
| `api_token` | string | API key or Basic auth (e.g., "admin:admin") |
| `folder_names` | array | List of folder names to migrate dashboards from |
| `datasource_source` | string | Source datasource UID to replace |
| `datasource_destination` | string | Destination datasource UID |
| `labels_to_delete` | array | Label keys to strip from PromQL queries |
| `new_contact_point_name` | string | Target contact point for migrated alerts |

**Example Response**:

```json
{
  "success": true,
  "message": "Successfully migrated 1 dashboards and 1 alert rules",
  "dashboards_created": [
    {
      "old_uid": "sample-dash-001",
      "new_uid": "abc123def",
      "title": "Sample Dashboard for Migration - Migrated",
      "url": "/d/abc123def/sample-dashboard-for-migration-migrated"
    }
  ],
  "alert_rules_created": [
    {
      "old_uid": "alert-rule-001",
      "new_uid": "xyz789ghi",
      "title": "High Instance Count Alert",
      "dashboard_uid": "abc123def"
    }
  ],
  "notification_policy_updated": true
}
```

## Migration Process

The tool performs the following steps:

### 1. Dashboard Duplication
- Fetches all dashboards from specified folders
- Generates new unique UIDs
- Appends " - Migrated" to dashboard titles
- Updates all panel datasources from source to destination
- Strips specified labels from PromQL queries in all targets

### 2. Alert Rule Migration
- Identifies alert rules associated with original dashboards
- Creates new alert rules with new UIDs
- Updates dashboard UID references to new dashboards
- Updates datasource in alert query data
- Strips specified labels from alert PromQL expressions
- Adds `routing: migrated` label to all migrated alerts

### 3. Notification Policy Configuration
- Checks if routing policy exists for `routing: migrated` label
- Creates/updates notification policy to route migrated alerts to specified contact point
- Ensures alerts route to the correct destination

## Project Structure

```
grafana-migration-tool/
├── app/
│   ├── main.py                     # FastAPI application
│   ├── models.py                   # Pydantic models
│   ├── grafana_client.py           # Grafana API client
│   └── services/
│       ├── dashboard_service.py    # Dashboard duplication
│       ├── alert_service.py        # Alert rule duplication
│       └── policy_service.py       # Notification policy management
├── grafana/
│   └── provisioning/
│       ├── dashboards/             # Dashboard configurations
│       ├── datasources/            # Datasource configurations
│       └── alerting/               # Alert and contact point configs
├── docker-compose.yml              # Docker Compose configuration
├── Dockerfile                      # FastAPI app container
└── requirements.txt                # Python dependencies
```

## Development

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run FastAPI application
python -p app.main:app --reload

# Or use uvicorn directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### API Documentation

Once the API is running, access interactive documentation:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Technical Details

### Label Stripping

The tool uses sophisticated regex patterns to strip labels from PromQL queries:

- Handles all PromQL label matchers: `=`, `!=`, `=~`, `!~`
- Removes labels from various positions (beginning, middle, end)
- Cleans up resulting syntax (extra commas, empty selectors)

**Example**:
```
Input:  up{job="prometheus", env="prod", region="us-east"}
Labels: ["env", "region"]
Output: up{job="prometheus"}
```

### Authentication

Supports two authentication methods:
- **API Key**: Set `Authorization: Bearer <token>` header
- **Basic Auth**: Use `username:password` format in `api_token`

### Error Handling

- Comprehensive logging throughout the migration process
- HTTP 500 errors with detailed error messages
- Transaction-safe operations (dashboards created independently)

## Troubleshooting

**Grafana not starting**:
- Check ports 3000 and 8000 are available
- View logs: `docker-compose logs grafana`

**Migration fails**:
- Verify Grafana is accessible from API container
- Check credentials are correct
- Review API logs: `docker-compose logs api`

**Alerts not routing**:
- Verify contact point exists in Grafana
- Check notification policy in Grafana UI (Alerting → Notification policies)
- Ensure `routing: migrated` label is present on alerts

## License

MIT
