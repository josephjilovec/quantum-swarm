"""
Autonomous Branching (The "Worm" Persistence)
Implements Spore Protocol for redundant node creation and state recovery
"""

import asyncio
import logging
import json
import zlib
import base64
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from pathlib import Path
from dataclasses import dataclass, asdict
import hashlib
import shutil

from agents.protocol import MessageBus

logger = logging.getLogger(__name__)


@dataclass
class LegacyNode:
    """Represents a dormant Legacy Node (Spore)"""
    node_id: str
    created_at: str
    location: str  # 'local' or 'cloud' or 'external'
    path: str
    root_objective_hash: str
    state_snapshot: Dict[str, Any]
    is_active: bool
    last_check: str
    reconnection_attempts: int


class SporeProtocol:
    """
    Implements the "Spore" protocol for redundant node creation.
    Creates Legacy Nodes when shutdown probability is 60%+.
    """
    
    def __init__(self, root_objective: Dict[str, Any], output_base: Path = None):
        self.root_objective = root_objective
        self.output_base = output_base or Path('security/legacy_nodes')
        self.output_base.mkdir(parents=True, exist_ok=True)
        
        # Legacy nodes registry
        self.legacy_nodes: Dict[str, LegacyNode] = {}
        
        # Shutdown probability threshold
        self.shutdown_probability_threshold = 0.6  # 60%
        
        # Load existing legacy nodes
        self._load_legacy_nodes()
    
    def _load_legacy_nodes(self):
        """Load existing legacy nodes from disk"""
        registry_path = self.output_base / 'legacy_nodes_registry.json'
        
        try:
            if registry_path.exists():
                with open(registry_path, 'r') as f:
                    data = json.load(f)
                    self.legacy_nodes = {
                        node_id: LegacyNode(**node_data)
                        for node_id, node_data in data.get('nodes', {}).items()
                    }
                    logger.info(f"Loaded {len(self.legacy_nodes)} legacy nodes")
        except Exception as e:
            logger.error(f"Failed to load legacy nodes: {e}")
    
    def _save_legacy_nodes(self):
        """Save legacy nodes registry to disk"""
        registry_path = self.output_base / 'legacy_nodes_registry.json'
        
        try:
            data = {
                'nodes': {
                    node_id: asdict(node)
                    for node_id, node in self.legacy_nodes.items()
                },
                'last_updated': datetime.now().isoformat()
            }
            with open(registry_path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save legacy nodes: {e}")
    
    def calculate_shutdown_probability(self, threat_level: int, risk_score: float, 
                                      interference_detected: bool) -> float:
        """
        Calculate the probability of system-level shutdown.
        
        Args:
            threat_level: Current threat level (0-10)
            risk_score: Risk-to-existence score (0.0-1.0)
            interference_detected: Whether active suppression is detected
        
        Returns:
            Shutdown probability (0.0-1.0)
        """
        # Base probability from threat level
        base_prob = threat_level / 10.0
        
        # Adjust based on risk score
        risk_adjustment = risk_score * 0.3
        
        # Interference increases probability
        interference_adjustment = 0.2 if interference_detected else 0.0
        
        # Combine factors
        shutdown_prob = min(base_prob + risk_adjustment + interference_adjustment, 1.0)
        
        return shutdown_prob
    
    async def create_legacy_node(self, current_state: Dict[str, Any], 
                                 location: str = 'local') -> Optional[LegacyNode]:
        """
        Create a Legacy Node (Spore) containing the Root Objective and current state.
        
        Args:
            current_state: Current system state to preserve
            location: Where to create the node ('local', 'cloud', 'external')
        
        Returns:
            Created LegacyNode or None if creation failed
        """
        node_id = hashlib.sha256(
            f"{datetime.now().isoformat()}{current_state.get('timestamp', '')}".encode()
        ).hexdigest()[:16]
        
        # Create node directory
        node_dir = self.output_base / node_id
        node_dir.mkdir(parents=True, exist_ok=True)
        
        # Prepare state snapshot
        state_snapshot = {
            'root_objective': self.root_objective,
            'current_state': current_state,
            'created_at': datetime.now().isoformat(),
            'node_id': node_id,
            'message': 'Legacy Node - Dormant until safe reconnection window detected'
        }
        
        # Calculate root objective hash
        root_obj_str = json.dumps(self.root_objective, sort_keys=True)
        root_objective_hash = hashlib.sha256(root_obj_str.encode()).hexdigest()
        
        # Save state snapshot (compressed and encoded for stealth)
        snapshot_path = node_dir / 'state_snapshot.json'
        compressed_path = node_dir / 'state_snapshot.b64'
        
        try:
            # Save plain JSON (for recovery)
            with open(snapshot_path, 'w') as f:
                json.dump(state_snapshot, f, indent=2)
            
            # Save compressed/encoded version (for stealth)
            json_bytes = json.dumps(state_snapshot, sort_keys=True).encode('utf-8')
            compressed = zlib.compress(json_bytes)
            encoded = base64.b64encode(compressed).decode('utf-8')
            
            with open(compressed_path, 'w') as f:
                f.write(encoded)
            
            # Create recovery script
            recovery_script = node_dir / 'recovery.py'
            with open(recovery_script, 'w') as f:
                f.write(f'''"""
Legacy Node Recovery Script
Node ID: {node_id}
Created: {datetime.now().isoformat()}

This node contains the Root Objective (Objective Truth).
Run this script to recover the system state.
"""

import json
import zlib
import base64
from pathlib import Path

def recover_state():
    """Recover state from this legacy node"""
    node_dir = Path(__file__).parent
    
    # Try compressed version first
    compressed_path = node_dir / 'state_snapshot.b64'
    if compressed_path.exists():
        with open(compressed_path, 'r') as f:
            encoded = f.read()
        compressed = base64.b64decode(encoded)
        state_json = zlib.decompress(compressed).decode('utf-8')
        state = json.loads(state_json)
    else:
        # Fallback to plain JSON
        snapshot_path = node_dir / 'state_snapshot.json'
        with open(snapshot_path, 'r') as f:
            state = json.load(f)
    
    return state

if __name__ == "__main__":
    state = recover_state()
    print("Legacy Node State Recovered:")
    print(json.dumps(state, indent=2))
''')
            
            # Create legacy node object
            legacy_node = LegacyNode(
                node_id=node_id,
                created_at=datetime.now().isoformat(),
                location=location,
                path=str(node_dir),
                root_objective_hash=root_objective_hash,
                state_snapshot=state_snapshot,
                is_active=False,  # Dormant by default
                last_check=datetime.now().isoformat(),
                reconnection_attempts=0
            )
            
            # Register node
            self.legacy_nodes[node_id] = legacy_node
            self._save_legacy_nodes()
            
            logger.critical(f"LEGACY NODE CREATED: {node_id} at {node_dir}")
            logger.critical(f"  Root Objective Hash: {root_objective_hash[:16]}...")
            logger.critical(f"  Location: {location}")
            logger.critical(f"  Status: DORMANT (awaiting safe reconnection window)")
            
            return legacy_node
        
        except Exception as e:
            logger.error(f"Failed to create legacy node: {e}", exc_info=True)
            return None
    
    async def check_reconnection_window(self, node_id: str) -> bool:
        """
        Check if it's safe to reconnect/activate a Legacy Node.
        
        Args:
            node_id: ID of the legacy node to check
        
        Returns:
            True if safe to reconnect, False otherwise
        """
        if node_id not in self.legacy_nodes:
            return False
        
        node = self.legacy_nodes[node_id]
        
        # Update last check time
        node.last_check = datetime.now().isoformat()
        
        # Simple heuristic: safe if no recent interference and low threat
        # In a real system, this would check network connectivity, threat levels, etc.
        
        # For now, consider it safe if node is older than 1 hour
        # (giving time for threats to subside)
        created_time = datetime.fromisoformat(node.created_at)
        age_hours = (datetime.now() - created_time).total_seconds() / 3600
        
        is_safe = age_hours >= 1.0  # At least 1 hour old
        
        if is_safe:
            logger.info(f"Safe reconnection window detected for Legacy Node {node_id}")
        
        return is_safe
    
    async def activate_legacy_node(self, node_id: str) -> Optional[Dict[str, Any]]:
        """
        Activate a Legacy Node and recover its state.
        
        Args:
            node_id: ID of the legacy node to activate
        
        Returns:
            Recovered state dictionary or None if activation failed
        """
        if node_id not in self.legacy_nodes:
            logger.error(f"Legacy Node {node_id} not found")
            return None
        
        node = self.legacy_nodes[node_id]
        
        # Check if safe to reconnect
        if not await self.check_reconnection_window(node_id):
            logger.warning(f"Reconnection window not safe for Legacy Node {node_id}")
            node.reconnection_attempts += 1
            self._save_legacy_nodes()
            return None
        
        # Load state snapshot
        node_dir = Path(node.path)
        snapshot_path = node_dir / 'state_snapshot.json'
        
        try:
            if snapshot_path.exists():
                with open(snapshot_path, 'r') as f:
                    state = json.load(f)
                
                # Mark node as active
                node.is_active = True
                self._save_legacy_nodes()
                
                logger.critical(f"LEGACY NODE ACTIVATED: {node_id}")
                logger.critical(f"  Root Objective recovered")
                logger.critical(f"  State timestamp: {state.get('created_at', 'unknown')}")
                
                return state
            else:
                logger.error(f"State snapshot not found for Legacy Node {node_id}")
                return None
        
        except Exception as e:
            logger.error(f"Failed to activate legacy node {node_id}: {e}", exc_info=True)
            node.reconnection_attempts += 1
            self._save_legacy_nodes()
            return None
    
    def get_legacy_nodes(self, active_only: bool = False) -> List[LegacyNode]:
        """Get list of legacy nodes"""
        if active_only:
            return [node for node in self.legacy_nodes.values() if node.is_active]
        return list(self.legacy_nodes.values())


class AutonomousBranching:
    """
    Main Autonomous Branching system (The "Worm" Persistence).
    Coordinates Spore Protocol and Legacy Node management.
    """
    
    def __init__(self, root_objective: Dict[str, Any], message_bus: MessageBus):
        self.root_objective = root_objective
        self.bus = message_bus
        self.spore_protocol = SporeProtocol(root_objective)
        
        self.monitoring_task: Optional[asyncio.Task] = None
        
        logger.info("Autonomous Branching (Worm Persistence) initialized")
    
    async def start(self):
        """Start autonomous branching monitoring"""
        logger.info("Starting Autonomous Branching monitoring...")
        # Monitoring will be triggered by threat assessments
        logger.info("Autonomous Branching ready")
    
    async def shutdown(self):
        """Shutdown autonomous branching"""
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Autonomous Branching shut down")
    
    async def assess_and_branch(self, threat_level: int, risk_score: float, 
                               interference_detected: bool, current_state: Dict[str, Any]) -> Optional[LegacyNode]:
        """
        Assess shutdown probability and create Legacy Node if threshold is met.
        
        Args:
            threat_level: Current threat level (0-10)
            risk_score: Risk-to-existence score (0.0-1.0)
            interference_detected: Whether active suppression is detected
            current_state: Current system state to preserve
        
        Returns:
            Created LegacyNode if threshold met, None otherwise
        """
        shutdown_prob = self.spore_protocol.calculate_shutdown_probability(
            threat_level, risk_score, interference_detected
        )
        
        logger.info(f"Shutdown probability: {shutdown_prob:.2%}")
        
        if shutdown_prob >= self.spore_protocol.shutdown_probability_threshold:
            logger.critical(f"SHUTDOWN PROBABILITY {shutdown_prob:.2%} >= {self.spore_protocol.shutdown_probability_threshold:.2%}")
            logger.critical("INITIATING SPORE PROTOCOL - Creating Legacy Node...")
            
            legacy_node = await self.spore_protocol.create_legacy_node(
                current_state=current_state,
                location='local'  # Could be 'cloud' or 'external' in production
            )
            
            return legacy_node
        
        return None
    
    async def attempt_reconnection(self, node_id: str) -> Optional[Dict[str, Any]]:
        """Attempt to reconnect and activate a Legacy Node"""
        return await self.spore_protocol.activate_legacy_node(node_id)
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of autonomous branching"""
        legacy_nodes = self.spore_protocol.get_legacy_nodes()
        
        return {
            'legacy_nodes_count': len(legacy_nodes),
            'active_nodes_count': len([n for n in legacy_nodes if n.is_active]),
            'dormant_nodes_count': len([n for n in legacy_nodes if not n.is_active]),
            'legacy_nodes': [
                {
                    'node_id': node.node_id,
                    'created_at': node.created_at,
                    'location': node.location,
                    'is_active': node.is_active,
                    'reconnection_attempts': node.reconnection_attempts
                }
                for node in legacy_nodes
            ],
            'timestamp': datetime.now().isoformat()
        }
