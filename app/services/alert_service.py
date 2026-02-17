"""Service for duplicating alert rules."""
import uuid
import re
from typing import Dict, List, Any
import logging

from app.grafana_client import GrafanaClient

logger = logging.getLogger(__name__)


class AlertService:
    """Handles alert rule duplication and redirection."""
    
    def __init__(self, client: GrafanaClient):
        """
        Initialize alert service.
        
        Args:
            client: Grafana API client
        """
        self.client = client
    
    async def duplicate_alert_rules(
        self,
        dashboard_uid_mapping: Dict[str, str],
        datasource_source: str,
        datasource_destination: str,
        labels_to_delete: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Duplicate alert rules for migrated dashboards.
        
        Args:
            dashboard_uid_mapping: Mapping of old -> new dashboard UIDs
            datasource_source: Source datasource UID
            datasource_destination: Destination datasource UID
            labels_to_delete: Labels to strip from alert queries
            
        Returns:
            List of created alert rules
        """
        created_alerts = []
        
        # Get all alert rules
        all_rules = await self.client.get_alert_rules()
        
        # Filter rules associated with old dashboard UIDs
        old_dashboard_uids = set(dashboard_uid_mapping.keys())
        
        for rule in all_rules:
            # Check if rule is associated with any old dashboard
            annotations = rule.get('annotations', {})
            dashboard_uid = annotations.get('__dashboardUid__')
            
            if dashboard_uid in old_dashboard_uids:
                logger.info(f"Duplicating alert rule: {rule['title']}")
                
                # Get new dashboard UID
                new_dashboard_uid = dashboard_uid_mapping[dashboard_uid]
                
                # Create new rule
                new_rule = self._create_new_alert_rule(
                    rule,
                    new_dashboard_uid,
                    datasource_source,
                    datasource_destination,
                    labels_to_delete
                )
                
                # Create alert rule
                result = await self.client.create_alert_rule(new_rule)
                
                created_alerts.append({
                    "old_uid": rule.get('uid'),
                    "new_uid": new_rule['uid'],
                    "title": new_rule['title'],
                    "dashboard_uid": new_dashboard_uid
                })
                
                logger.info(f"Created alert rule: {new_rule['uid']}")
        
        return created_alerts
    
    def _create_new_alert_rule(
        self,
        original_rule: Dict[str, Any],
        new_dashboard_uid: str,
        datasource_source: str,
        datasource_destination: str,
        labels_to_delete: List[str]
    ) -> Dict[str, Any]:
        """
        Create a new alert rule based on the original.
        
        Args:
            original_rule: Original alert rule
            new_dashboard_uid: New dashboard UID
            datasource_source: Source datasource UID
            datasource_destination: Destination datasource UID
            labels_to_delete: Labels to strip
            
        Returns:
            New alert rule configuration
        """
        # Generate new UID
        new_uid = self._generate_uid()
        
        # Copy rule structure
        new_rule = {
            "uid": new_uid,
            "title": original_rule['title'],
            "condition": original_rule['condition'],
            "data": [],
            "noDataState": original_rule.get('noDataState', 'NoData'),
            "execErrState": original_rule.get('execErrState', 'Alerting'),
            "for": original_rule.get('for', '5m'),
            "annotations": original_rule.get('annotations', {}).copy(),
            "labels": original_rule.get('labels', {}).copy(),
            "folderUID": original_rule.get('folderUID', 'general'),
            "ruleGroup": original_rule.get('ruleGroup', 'default')
        }
        
        # Update dashboard UID in annotations
        if '__dashboardUid__' in new_rule['annotations']:
            new_rule['annotations']['__dashboardUid__'] = new_dashboard_uid
        
        # Add routing label for notification policy
        new_rule['labels']['routing'] = 'migrated'
        
        # Update data (queries)
        for query_data in original_rule.get('data', []):
            new_query = query_data.copy()
            
            # Update datasource
            if 'datasourceUid' in new_query:
                if new_query['datasourceUid'] == datasource_source:
                    new_query['datasourceUid'] = datasource_destination
            
            # Strip labels from query model (PromQL expression)
            if 'model' in new_query and isinstance(new_query['model'], dict):
                if 'expr' in new_query['model']:
                    new_query['model']['expr'] = self._strip_labels(
                        new_query['model']['expr'],
                        labels_to_delete
                    )
            
            new_rule['data'].append(new_query)
        
        return new_rule
    
    def _generate_uid(self) -> str:
        """Generate a unique alert rule UID."""
        return str(uuid.uuid4())[:16]  # Alert UIDs can be longer
    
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
            patterns = [
                rf'{re.escape(label)}\s*(!?=~?)\s*"[^"]*"\s*,\s*',
                rf'{re.escape(label)}\s*(!?=~?)\s*\'[^\']*\'\s*,\s*',
                rf',\s*{re.escape(label)}\s*(!?=~?)\s*"[^"]*"',
                rf',\s*{re.escape(label)}\s*(!?=~?)\s*\'[^\']*\'',
                rf'{re.escape(label)}\s*(!?=~?)\s*"[^"]*"',
                rf'{re.escape(label)}\s*(!?=~?)\s*\'[^\']*\'',
            ]
            
            for pattern in patterns:
                result = re.sub(pattern, '', result)
        
        # Clean up
        result = re.sub(r',\s*,', ',', result)
        result = re.sub(r'{\s*,', '{', result)
        result = re.sub(r',\s*}', '}', result)
        result = re.sub(r'{\s*}', '{}', result)
        
        return result
