"""Service for managing notification policies."""
from typing import Dict, Any, List, Optional
import logging

from app.grafana_client import GrafanaClient

logger = logging.getLogger(__name__)


class PolicyService:
    """Handles notification policy management."""
    
    def __init__(self, client: GrafanaClient):
        """
        Initialize policy service.
        
        Args:
            client: Grafana API client
        """
        self.client = client
    
    async def ensure_routing_policy(self, contact_point_name: str) -> bool:
        """
        Ensure a notification policy exists for routing migrated alerts.
        
        Args:
            contact_point_name: Target contact point name
            
        Returns:
            True if policy was created/updated, False otherwise
        """
        logger.info("Checking notification policy")
        
        # Verify contact point exists
        contact_points = await self.client.get_contact_points()
        contact_point_exists = any(
            cp.get('name') == contact_point_name
            for cp in contact_points
        )
        
        if not contact_point_exists:
            logger.warning(f"Contact point '{contact_point_name}' not found")
            return False
        
        # Get current policy tree
        policy_tree = await self.client.get_notification_policy()
        
        # Check if routing policy already exists
        if self._has_routing_policy(policy_tree):
            logger.info("Routing policy already exists")
            return False
        
        # Add routing policy
        self._add_routing_policy(policy_tree, contact_point_name)
        
        # Update policy tree
        await self.client.update_notification_policy(policy_tree)
        
        logger.info(f"Created routing policy to '{contact_point_name}'")
        return True
    
    def _has_routing_policy(self, policy_tree: Dict[str, Any]) -> bool:
        """
        Check if a routing policy for 'routing: migrated' exists.
        
        Args:
            policy_tree: Current policy tree
            
        Returns:
            True if policy exists
        """
        def check_routes(routes: List[Dict[str, Any]]) -> bool:
            for route in routes:
                matchers = route.get('object_matchers', []) or route.get('matchers', [])
                
                # Check if this route has routing=migrated matcher
                for matcher in matchers:
                    if isinstance(matcher, list) and len(matcher) >= 3:
                        # Format: [label, operator, value]
                        if matcher[0] == 'routing' and matcher[2] == 'migrated':
                            return True
                    elif isinstance(matcher, dict):
                        # Format: {label: "routing", op: "=", value: "migrated"}
                        if matcher.get('label') == 'routing' and matcher.get('value') == 'migrated':
                            return True
                
                # Recursively check nested routes
                if 'routes' in route:
                    if check_routes(route['routes']):
                        return True
            
            return False
        
        routes = policy_tree.get('routes', [])
        return check_routes(routes)
    
    def _add_routing_policy(self, policy_tree: Dict[str, Any], contact_point_name: str) -> None:
        """
        Add a routing policy for migrated alerts.
        
        Args:
            policy_tree: Policy tree to modify
            contact_point_name: Target contact point
        """
        # Create new route for migrated alerts
        new_route = {
            "receiver": contact_point_name,
            "object_matchers": [
                ["routing", "=", "migrated"]
            ],
            "continue": False,
            "group_by": ["alertname"],
            "group_wait": "10s",
            "group_interval": "5m",
            "repeat_interval": "4h"
        }
        
        # Add to routes
        if 'routes' not in policy_tree:
            policy_tree['routes'] = []
        
        policy_tree['routes'].insert(0, new_route)  # Add at beginning for priority
        
        logger.info(f"Added routing policy: routing=migrated -> {contact_point_name}")
