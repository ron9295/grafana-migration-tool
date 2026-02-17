"""HTTP client for Grafana API interactions."""
import httpx
from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)


class GrafanaClient:
    """Client for interacting with Grafana API."""
    
    def __init__(self, grafana_url: str, api_token: str):
        """
        Initialize Grafana client.
        
        Args:
            grafana_url: Grafana instance URL
            api_token: API token or Basic auth string (e.g., "admin:admin")
        """
        self.grafana_url = grafana_url.rstrip('/')
        self.api_token = api_token
        
        # Determine if using API key or Basic auth
        if ':' in api_token:
            # Basic auth
            username, password = api_token.split(':', 1)
            self.auth = (username, password)
            self.headers = {"Content-Type": "application/json"}
        else:
            # API key
            self.auth = None
            self.headers = {
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json"
            }
    
    async def search_dashboards(self, folder_name: str) -> List[Dict[str, Any]]:
        """
        Search for dashboards in a specific folder.
        
        Args:
            folder_name: Name of the folder to search in
            
        Returns:
            List of dashboard metadata
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.grafana_url}/api/search",
                params={"type": "dash-db", "folderTitle": folder_name},
                headers=self.headers,
                auth=self.auth
            )
            response.raise_for_status()
            return response.json()
    
    async def get_dashboard(self, uid: str) -> Dict[str, Any]:
        """
        Get dashboard by UID.
        
        Args:
            uid: Dashboard UID
            
        Returns:
            Dashboard JSON
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.grafana_url}/api/dashboards/uid/{uid}",
                headers=self.headers,
                auth=self.auth
            )
            response.raise_for_status()
            return response.json()
    
    async def create_dashboard(self, dashboard: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new dashboard.
        
        Args:
            dashboard: Dashboard JSON payload
            
        Returns:
            Creation response
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.grafana_url}/api/dashboards/db",
                json=dashboard,
                headers=self.headers,
                auth=self.auth
            )
            response.raise_for_status()
            return response.json()
    
    async def get_alert_rules(self) -> List[Dict[str, Any]]:
        """
        Get all alert rules.
        
        Returns:
            List of alert rules
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.grafana_url}/api/v1/provisioning/alert-rules",
                headers=self.headers,
                auth=self.auth
            )
            response.raise_for_status()
            return response.json()
    
    async def create_alert_rule(self, alert_rule: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new alert rule.
        
        Args:
            alert_rule: Alert rule JSON payload
            
        Returns:
            Creation response
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.grafana_url}/api/v1/provisioning/alert-rules",
                json=alert_rule,
                headers=self.headers,
                auth=self.auth
            )
            response.raise_for_status()
            return response.json()
    
    async def get_notification_policy(self) -> Dict[str, Any]:
        """
        Get the notification policy tree.
        
        Returns:
            Notification policy configuration
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.grafana_url}/api/v1/provisioning/policies",
                headers=self.headers,
                auth=self.auth
            )
            response.raise_for_status()
            return response.json()
    
    async def update_notification_policy(self, policy: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update the notification policy tree.
        
        Args:
            policy: Updated policy configuration
            
        Returns:
            Update response
        """
        async with httpx.AsyncClient() as client:
            response = await client.put(
                f"{self.grafana_url}/api/v1/provisioning/policies",
                json=policy,
                headers=self.headers,
                auth=self.auth
            )
            response.raise_for_status()
            return response.json()
    
    async def get_contact_points(self) -> List[Dict[str, Any]]:
        """
        Get all contact points.
        
        Returns:
            List of contact points
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.grafana_url}/api/v1/provisioning/contact-points",
                headers=self.headers,
                auth=self.auth
            )
            response.raise_for_status()
            return response.json()
