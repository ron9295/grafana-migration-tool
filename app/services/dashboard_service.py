"""Service for duplicating Grafana dashboards."""
import uuid
import re
from typing import Dict, List, Any, Tuple
import logging

from app.grafana_client import GrafanaClient

logger = logging.getLogger(__name__)


class DashboardService:
    """Handles dashboard duplication logic."""
    
    def __init__(self, client: GrafanaClient):
        """
        Initialize dashboard service.
        
        Args:
            client: Grafana API client
        """
        self.client = client
    
    async def duplicate_dashboards(
        self,
        folder_names: List[str],
        datasource_source: str,
        datasource_destination: str,
        labels_to_delete: List[str]
    ) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
        """
        Duplicate dashboards from specified folders.
        
        Args:
            folder_names: List of folder names to search
            datasource_source: Source datasource UID
            datasource_destination: Destination datasource UID
            labels_to_delete: Labels to strip from PromQL queries
            
        Returns:
            Tuple of (created_dashboards, uid_mapping)
        """
        created_dashboards = []
        uid_mapping = {}  # old_uid -> new_uid
        
        for folder_name in folder_names:
            logger.info(f"Processing folder: {folder_name}")
            
            # Search for dashboards in folder
            dashboards = await self.client.search_dashboards(folder_name)
            
            for dashboard_meta in dashboards:
                old_uid = dashboard_meta['uid']
                logger.info(f"Duplicating dashboard: {dashboard_meta['title']} (UID: {old_uid})")
                
                # Get full dashboard
                dashboard_data = await self.client.get_dashboard(old_uid)
                dashboard_json = dashboard_data['dashboard']
                
                # Generate new UID
                new_uid = self._generate_uid()
                uid_mapping[old_uid] = new_uid
                
                # Modify dashboard
                dashboard_json['uid'] = new_uid
                dashboard_json['id'] = None  # Let Grafana assign new ID
                dashboard_json['title'] = f"{dashboard_json['title']} - Migrated"
                dashboard_json['version'] = 1
                
                # Update panels
                if 'panels' in dashboard_json:
                    self._update_panels(
                        dashboard_json['panels'],
                        datasource_source,
                        datasource_destination,
                        labels_to_delete
                    )
                
                # Create new dashboard
                payload = {
                    "dashboard": dashboard_json,
                    "overwrite": False,
                    "message": "Migrated dashboard"
                }
                
                result = await self.client.create_dashboard(payload)
                
                created_dashboards.append({
                    "old_uid": old_uid,
                    "new_uid": new_uid,
                    "title": dashboard_json['title'],
                    "url": result.get('url', '')
                })
                
                logger.info(f"Created dashboard: {new_uid}")
        
        return created_dashboards, uid_mapping
    
    def _generate_uid(self) -> str:
        """Generate a unique dashboard UID."""
        return str(uuid.uuid4())[:9]  # Grafana UIDs are typically 9 chars
    
    def _update_panels(
        self,
        panels: List[Dict[str, Any]],
        datasource_source: str,
        datasource_destination: str,
        labels_to_delete: List[str]
    ) -> None:
        """
        Update panels with new datasource and stripped labels.
        
        Args:
            panels: List of panel objects
            datasource_source: Source datasource UID
            datasource_destination: Destination datasource UID
            labels_to_delete: Labels to strip from queries
        """
        for panel in panels:
            # Handle nested panels (rows)
            if 'panels' in panel:
                self._update_panels(
                    panel['panels'],
                    datasource_source,
                    datasource_destination,
                    labels_to_delete
                )
            
            # Update datasource
            if 'datasource' in panel:
                if isinstance(panel['datasource'], dict):
                    if panel['datasource'].get('uid') == datasource_source:
                        panel['datasource']['uid'] = datasource_destination
                elif panel['datasource'] == datasource_source:
                    panel['datasource'] = datasource_destination
            
            # Update targets (queries)
            if 'targets' in panel:
                for target in panel['targets']:
                    # Update datasource in target
                    if 'datasource' in target:
                        if isinstance(target['datasource'], dict):
                            if target['datasource'].get('uid') == datasource_source:
                                target['datasource']['uid'] = datasource_destination
                        elif target['datasource'] == datasource_source:
                            target['datasource'] = datasource_destination
                    
                    # Strip labels from PromQL expression
                    if 'expr' in target and target['expr']:
                        target['expr'] = self._strip_labels(target['expr'], labels_to_delete)
    
    def _strip_labels(self, promql: str, labels_to_delete: List[str]) -> str:
        """
        Strip specified labels from PromQL query.
        
        Args:
            promql: PromQL expression
            labels_to_delete: List of label keys to remove
            
        Returns:
            Modified PromQL expression
        """
        if not labels_to_delete:
            return promql
        
        result = promql
        
        for label in labels_to_delete:
            # Pattern to match label in selectors: label="value" or label='value' or label=~"pattern"
            # Handles various PromQL label matcher operators: =, !=, =~, !~
            patterns = [
                # Match label with comma after (middle of selector)
                rf'{re.escape(label)}\s*(!?=~?)\s*"[^"]*"\s*,\s*',
                rf'{re.escape(label)}\s*(!?=~?)\s*\'[^\']*\'\s*,\s*',
                # Match label with comma before (end of selector, before closing brace)
                rf',\s*{re.escape(label)}\s*(!?=~?)\s*"[^"]*"',
                rf',\s*{re.escape(label)}\s*(!?=~?)\s*\'[^\']*\'',
                # Match standalone label (only label in selector)
                rf'{re.escape(label)}\s*(!?=~?)\s*"[^"]*"',
                rf'{re.escape(label)}\s*(!?=~?)\s*\'[^\']*\'',
            ]
            
            for pattern in patterns:
                result = re.sub(pattern, '', result)
        
        # Clean up any double commas or extra spaces
        result = re.sub(r',\s*,', ',', result)
        result = re.sub(r'{\s*,', '{', result)
        result = re.sub(r',\s*}', '}', result)
        result = re.sub(r'{\s*}', '{}', result)
        
        return result
