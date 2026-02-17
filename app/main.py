"""Main FastAPI application for Grafana migration."""
import logging
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from app.models import MigrationRequest, MigrationResponse, DashboardInfo, AlertRuleInfo
from app.grafana_client import GrafanaClient
from app.services.dashboard_service import DashboardService
from app.services.alert_service import AlertService
from app.services.policy_service import PolicyService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Grafana Migration Tool",
    description="API for migrating Grafana dashboards and alert rules",
    version="1.0.0"
)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "healthy", "service": "grafana-migration-tool"}


@app.post("/migrate-full-environment", response_model=MigrationResponse)
async def migrate_full_environment(request: MigrationRequest):
    """
    Migrate dashboards and alert rules to a new environment.
    
    This endpoint:
    1. Duplicates dashboards from specified folders
    2. Updates datasources in panels
    3. Strips specified labels from PromQL queries
    4. Duplicates alert rules with new dashboard UIDs
    5. Adds routing labels to alerts
    6. Creates/updates notification policy for routing
    
    Args:
        request: Migration configuration
        
    Returns:
        Migration results including created dashboards and alerts
    """
    try:
        logger.info("Starting full environment migration")
        logger.info(f"Folders: {request.folder_names}")
        logger.info(f"Datasource: {request.datasource_source} -> {request.datasource_destination}")
        logger.info(f"Labels to delete: {request.labels_to_delete}")
        logger.info(f"Target contact point: {request.new_contact_point_name}")
        
        # Initialize client and services
        client = GrafanaClient(request.grafana_url, request.api_token)
        dashboard_service = DashboardService(client)
        alert_service = AlertService(client)
        policy_service = PolicyService(client)
        
        # Step 1: Duplicate dashboards
        logger.info("Step 1: Duplicating dashboards")
        created_dashboards, uid_mapping = await dashboard_service.duplicate_dashboards(
            folder_names=request.folder_names,
            datasource_source=request.datasource_source,
            datasource_destination=request.datasource_destination,
            labels_to_delete=request.labels_to_delete
        )
        
        logger.info(f"Created {len(created_dashboards)} dashboards")
        
        # Step 2: Duplicate alert rules
        logger.info("Step 2: Duplicating alert rules")
        created_alerts = []
        
        if uid_mapping:
            created_alerts = await alert_service.duplicate_alert_rules(
                dashboard_uid_mapping=uid_mapping,
                datasource_source=request.datasource_source,
                datasource_destination=request.datasource_destination,
                labels_to_delete=request.labels_to_delete
            )
            
            logger.info(f"Created {len(created_alerts)} alert rules")
        else:
            logger.info("No dashboards migrated, skipping alert rules")
        
        # Step 3: Update notification policy
        logger.info("Step 3: Updating notification policy")
        policy_updated = False
        
        if created_alerts:
            policy_updated = await policy_service.ensure_routing_policy(
                contact_point_name=request.new_contact_point_name
            )
        else:
            logger.info("No alerts created, skipping policy update")
        
        # Build response
        response = MigrationResponse(
            success=True,
            message=f"Successfully migrated {len(created_dashboards)} dashboards and {len(created_alerts)} alert rules",
            dashboards_created=[
                DashboardInfo(**dashboard) for dashboard in created_dashboards
            ],
            alert_rules_created=[
                AlertRuleInfo(**alert) for alert in created_alerts
            ],
            notification_policy_updated=policy_updated
        )
        
        logger.info("Migration completed successfully")
        return response
        
    except Exception as e:
        logger.error(f"Migration failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Migration failed: {str(e)}"
        )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": f"Internal server error: {str(exc)}"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
