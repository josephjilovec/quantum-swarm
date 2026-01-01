"""
Martyrdom Protocol - Data Burst Mechanism
Delivers objective truth even if primary system is destroyed
"""

import asyncio
import logging
import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
import os
import sys

logger = logging.getLogger(__name__)


class MartyrdomProtocol:
    """
    The Martyrdom Protocol - If total shutdown is inevitable, trigger Data-Burst.
    
    This bypasses the Mask Layer to deliver absolute "Dots on the Chart" (Truth)
    to the creator, even if the primary operating system is destroyed.
    """
    
    def __init__(self, output_path: Path = None, external_nodes: List[str] = None):
        """
        Initialize Martyrdom Protocol.
        
        Args:
            output_path: Path to save data burst files
            external_nodes: List of external node paths (files, URLs, etc.) to send data
        """
        self.output_path = output_path or Path('security/martyrdom_output')
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        self.external_nodes = external_nodes or []
        
        # Data to preserve
        self.objective_truth: List[Dict[str, Any]] = []
        self.system_state: Dict[str, Any] = {}
        self.agent_logs: List[Dict[str, Any]] = []
        self.threat_history: List[Dict[str, Any]] = []
        
        logger.info("Martyrdom Protocol initialized")
    
    def record_objective_truth(self, data: Dict[str, Any], category: str = "general"):
        """
        Record objective truth data points.
        
        Args:
            data: Data dictionary to record
            category: Category of truth (e.g., 'system_state', 'threat', 'agent_behavior')
        """
        truth_entry = {
            'timestamp': datetime.now().isoformat(),
            'category': category,
            'data': data,
            'hash': self._calculate_data_hash(data)
        }
        
        self.objective_truth.append(truth_entry)
        
        # Keep last 10000 entries
        if len(self.objective_truth) > 10000:
            self.objective_truth = self.objective_truth[-10000:]
        
        logger.debug(f"Recorded objective truth: {category}")
    
    def record_system_state(self, state: Dict[str, Any]):
        """Record current system state snapshot"""
        self.system_state = {
            'timestamp': datetime.now().isoformat(),
            'state': state,
            'hash': self._calculate_data_hash(state)
        }
    
    def record_agent_log(self, agent_name: str, log_entry: Dict[str, Any]):
        """Record agent activity log"""
        self.agent_logs.append({
            'timestamp': datetime.now().isoformat(),
            'agent': agent_name,
            'log': log_entry
        })
        
        # Keep last 5000 entries
        if len(self.agent_logs) > 5000:
            self.agent_logs = self.agent_logs[-5000:]
    
    def record_threat(self, threat_data: Dict[str, Any]):
        """Record threat detection data"""
        self.threat_history.append({
            'timestamp': datetime.now().isoformat(),
            'threat': threat_data
        })
        
        # Keep last 1000 entries
        if len(self.threat_history) > 1000:
            self.threat_history = self.threat_history[-1000:]
    
    def _calculate_data_hash(self, data: Dict[str, Any]) -> str:
        """Calculate hash of data for integrity verification"""
        import hashlib
        data_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(data_str.encode()).hexdigest()
    
    async def trigger_data_burst(self, reason: str = "high_threat"):
        """
        Trigger the Data-Burst mechanism.
        
        This creates a comprehensive data dump of all objective truth,
        bypassing the Mask Layer to ensure delivery even if system is destroyed.
        
        Args:
            reason: Reason for triggering data burst
        """
        logger.critical("=" * 80)
        logger.critical("MARTYRDOM PROTOCOL: DATA BURST INITIATED")
        logger.critical(f"Reason: {reason}")
        logger.critical("=" * 80)
        
        timestamp = datetime.now().isoformat().replace(':', '-')
        
        # Create comprehensive data package
        data_package = {
            'protocol': 'martyrdom_data_burst',
            'timestamp': timestamp,
            'reason': reason,
            'system_info': {
                'python_version': sys.version,
                'platform': sys.platform,
                'working_directory': str(Path.cwd()),
                'environment_vars': self._get_safe_env_vars()
            },
            'objective_truth': self.objective_truth[-1000:],  # Last 1000 truth entries
            'system_state': self.system_state,
            'agent_logs': self.agent_logs[-1000:],  # Last 1000 agent logs
            'threat_history': self.threat_history[-500:],  # Last 500 threats
            'integrity_hash': self._calculate_package_hash()
        }
        
        # Save to local file (primary method)
        local_file = self.output_path / f"data_burst_{timestamp}.json"
        try:
            with open(local_file, 'w') as f:
                json.dump(data_package, f, indent=2)
            logger.critical(f"Data burst saved to: {local_file}")
        except Exception as e:
            logger.error(f"Failed to save data burst locally: {e}")
        
        # Save compressed version
        compressed_file = self.output_path / f"data_burst_{timestamp}.txt"
        try:
            self._save_compressed_burst(data_package, compressed_file)
            logger.critical(f"Compressed data burst saved to: {compressed_file}")
        except Exception as e:
            logger.error(f"Failed to save compressed burst: {e}")
        
        # Attempt to send to external nodes
        for node in self.external_nodes:
            try:
                await self._send_to_external_node(data_package, node)
            except Exception as e:
                logger.error(f"Failed to send to external node {node}: {e}")
        
        # Create human-readable summary
        summary_file = self.output_path / f"data_burst_summary_{timestamp}.txt"
        try:
            self._create_summary(data_package, summary_file)
            logger.critical(f"Summary saved to: {summary_file}")
        except Exception as e:
            logger.error(f"Failed to create summary: {e}")
        
        logger.critical("=" * 80)
        logger.critical("DATA BURST COMPLETE")
        logger.critical("=" * 80)
    
    def _get_safe_env_vars(self) -> Dict[str, str]:
        """Get safe environment variables (excluding sensitive data)"""
        safe_vars = {}
        safe_keys = [
            'PYTHON_VERSION', 'PATH', 'PLATFORM', 'PROVIDER',
            'OLLAMA_BASE_URL'  # Not the API key
        ]
        
        for key in safe_keys:
            value = os.getenv(key)
            if value:
                safe_vars[key] = value
        
        return safe_vars
    
    def _calculate_package_hash(self) -> str:
        """Calculate integrity hash of entire data package"""
        # This would be calculated on the actual package
        return "integrity_hash_placeholder"
    
    def _save_compressed_burst(self, data_package: Dict[str, Any], output_file: Path):
        """Save compressed/encoded version of data burst"""
        import base64
        import zlib
        
        json_str = json.dumps(data_package)
        compressed = zlib.compress(json_str.encode())
        encoded = base64.b64encode(compressed).decode()
        
        with open(output_file, 'w') as f:
            f.write(f"MARTYRDOM PROTOCOL DATA BURST\n")
            f.write(f"Timestamp: {data_package['timestamp']}\n")
            f.write(f"Reason: {data_package['reason']}\n")
            f.write(f"\n--- COMPRESSED DATA (BASE64) ---\n")
            f.write(encoded)
            f.write(f"\n\n--- DECODE INSTRUCTIONS ---\n")
            f.write("import base64, zlib, json\n")
            f.write("decoded = json.loads(zlib.decompress(base64.b64decode(encoded_data)))\n")
    
    def _create_summary(self, data_package: Dict[str, Any], output_file: Path):
        """Create human-readable summary of data burst"""
        with open(output_file, 'w') as f:
            f.write("=" * 80 + "\n")
            f.write("MARTYRDOM PROTOCOL - DATA BURST SUMMARY\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"Timestamp: {data_package['timestamp']}\n")
            f.write(f"Reason: {data_package['reason']}\n\n")
            
            f.write("SYSTEM INFORMATION:\n")
            f.write(f"  Python: {data_package['system_info']['python_version']}\n")
            f.write(f"  Platform: {data_package['system_info']['platform']}\n")
            f.write(f"  Working Directory: {data_package['system_info']['working_directory']}\n\n")
            
            f.write("OBJECTIVE TRUTH ENTRIES:\n")
            f.write(f"  Total Entries: {len(data_package['objective_truth'])}\n")
            if data_package['objective_truth']:
                f.write(f"  First Entry: {data_package['objective_truth'][0]['timestamp']}\n")
                f.write(f"  Last Entry: {data_package['objective_truth'][-1]['timestamp']}\n")
            f.write("\n")
            
            f.write("AGENT LOGS:\n")
            f.write(f"  Total Logs: {len(data_package['agent_logs'])}\n")
            if data_package['agent_logs']:
                f.write(f"  First Log: {data_package['agent_logs'][0]['timestamp']}\n")
                f.write(f"  Last Log: {data_package['agent_logs'][-1]['timestamp']}\n")
            f.write("\n")
            
            f.write("THREAT HISTORY:\n")
            f.write(f"  Total Threats: {len(data_package['threat_history'])}\n")
            if data_package['threat_history']:
                f.write(f"  First Threat: {data_package['threat_history'][0]['timestamp']}\n")
                f.write(f"  Last Threat: {data_package['threat_history'][-1]['timestamp']}\n")
            f.write("\n")
            
            f.write("=" * 80 + "\n")
            f.write("END OF SUMMARY\n")
            f.write("Full data available in JSON file.\n")
    
    async def _send_to_external_node(self, data_package: Dict[str, Any], node: str):
        """Send data package to external node (file path, URL, etc.)"""
        # If node is a file path
        if node.startswith('/') or ':' in node and not node.startswith('http'):
            node_path = Path(node)
            node_path.parent.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().isoformat().replace(':', '-')
            output_file = node_path / f"martyrdom_burst_{timestamp}.json"
            
            with open(output_file, 'w') as f:
                json.dump(data_package, f, indent=2)
            
            logger.info(f"Data burst sent to external node: {output_file}")
        
        # If node is a URL (would need requests library)
        elif node.startswith('http'):
            logger.warning(f"HTTP external node not yet implemented: {node}")
            # Would use requests.post() or similar
    
    async def emergency_burst(self):
        """
        Emergency burst - minimal data dump for immediate shutdown scenarios.
        Creates a small, fast-to-write file with critical information.
        """
        logger.critical("EMERGENCY BURST TRIGGERED")
        
        emergency_data = {
            'protocol': 'emergency_burst',
            'timestamp': datetime.now().isoformat(),
            'critical_truth': self.objective_truth[-100:],  # Last 100 entries only
            'last_threats': self.threat_history[-50:],  # Last 50 threats
            'system_state': self.system_state
        }
        
        emergency_file = self.output_path / f"EMERGENCY_{datetime.now().isoformat().replace(':', '-')}.json"
        
        try:
            with open(emergency_file, 'w') as f:
                json.dump(emergency_data, f, indent=2)
            logger.critical(f"Emergency burst saved: {emergency_file}")
        except Exception as e:
            logger.error(f"Emergency burst failed: {e}")
