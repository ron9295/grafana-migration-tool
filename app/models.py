"""Pydantic models for request/response validation."""
from typing import List, Optional
from pydantic import BaseModel, Field, HttpUrl


class MigrationRequest(BaseModel):
    """Request model for migrating dashboards and alerts."""
    
    grafana_url: str = Field(
        ...,
        description="Grafana instance URL (e.g., http://localhost:3000)"
    )
    api_token: str = Field(
        ...,
        description="Grafana API token or Basic auth (admin:admin)"
    )
    folder_names: List[str] = Field(
        ...,
        description="List of folder names to migrate dashboards from"
    )
    datasource_source: str = Field(
        ...,
        description="Source datasource UID to replace"
    )
    datasource_destination: str = Field(
        ...,
        description="Destination datasource UID"
    )
    labels_to_delete: List[str] = Field(
        default_factory=list,
        description="List of label keys to strip from PromQL queries"
    )
    new_contact_point_name: str = Field(
        ...,
        description="Target contact point name for migrated alerts"
    )


class DashboardInfo(BaseModel):
    """Information about a created dashboard."""
    
    old_uid: str
    new_uid: str
    title: str
    url: str


class AlertRuleInfo(BaseModel):
    """Information about a created alert rule."""
    
    old_uid: Optional[str] = None
    new_uid: str
    title: str
    dashboard_uid: str


class MigrationResponse(BaseModel):
    """Response model for migration results."""
    
    success: bool
    message: str
    dashboards_created: List[DashboardInfo] = Field(default_factory=list)
    alert_rules_created: List[AlertRuleInfo] = Field(default_factory=list)
    notification_policy_updated: bool = False
