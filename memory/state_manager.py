"""
State Manager for Quantum-Orchestrated Self-Evolving Swarm System
Manages persistent state, tracks metrics, enables recovery
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import threading
import shutil


class StateManager:
    """
    Manages persistent state for the entire system
    Thread-safe, atomic writes, automatic backups
    """
    
    def __init__(self, base_path: str = "memory"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(exist_ok=True, parents=True)
        
        self.history_path = self.base_path / "history_log.json"
        self.metrics_path = self.base_path / "improvement_metrics.json"
        self.state_path = self.base_path / "current_state.json"
        self.backup_path = self.base_path / "backups"
        self.backup_path.mkdir(exist_ok=True)
        
        self.lock = threading.Lock()
        
        self.state = self.load_state()
        self.history = self.load_history()
        self.metrics = self.load_metrics()
    
    def load_state(self) -> Dict:
        """Load current system state"""
        if self.state_path.exists():
            try:
                with open(self.state_path, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Failed to load state, initializing new state. Error: {e}")
                return self.initialize_state()
        return self.initialize_state()
    
    def initialize_state(self) -> Dict:
        """Create initial state structure"""
        return {
            'version': '1.0.0',
            'started_at': datetime.now().isoformat(),
            'iterations_completed': 0,
            'agents': {
                'meta': {'status': 'initializing', 'tasks_completed': 0},
                'generator': {'status': 'initializing', 'tasks_completed': 0},
                'verifier': {'status': 'initializing', 'tasks_completed': 0},
                'optimizer': {'status': 'initializing', 'tasks_completed': 0},
                'tester': {'status': 'initializing', 'tasks_completed': 0}
            },
            'current_objective': None,
            'active_workflows': [],
            'last_update': datetime.now().isoformat()
        }
    
    def save_state(self):
        """Atomically save state to disk"""
        with self.lock:
            try:
                # Create backup
                if self.state_path.exists():
                    backup_file = self.backup_path / f"state_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                    shutil.copy2(self.state_path, backup_file)
                    # Keep only last 10 backups
                    backups = sorted(self.backup_path.glob("state_backup_*.json"))
                    if len(backups) > 10:
                        for old_backup in backups[:-10]:
                            old_backup.unlink()
                
                # Update timestamp
                self.state['last_update'] = datetime.now().isoformat()
                
                # Write to temp file first
                temp_path = self.state_path.with_suffix('.tmp')
                with open(temp_path, 'w') as f:
                    json.dump(self.state, f, indent=2)
                
                # Atomic rename (works on Unix, on Windows we'll use replace)
                try:
                    temp_path.replace(self.state_path)
                except OSError:
                    # Windows doesn't support atomic replace if file exists
                    self.state_path.unlink()
                    temp_path.replace(self.state_path)
            except Exception as e:
                print(f"Error saving state: {e}")
                raise
    
    def update_agent_status(self, agent_name: str, status: str, task: Optional[str] = None):
        """Update status of a specific agent"""
        with self.lock:
            if agent_name in self.state['agents']:
                self.state['agents'][agent_name]['status'] = status
                if task:
                    self.state['agents'][agent_name]['current_task'] = task
                if status == 'idle' and 'current_task' in self.state['agents'][agent_name]:
                    # Task completed
                    self.state['agents'][agent_name]['tasks_completed'] = \
                        self.state['agents'][agent_name].get('tasks_completed', 0) + 1
                    del self.state['agents'][agent_name]['current_task']
            self.save_state()
    
    def update_metrics(self, metric_name: str, value: float):
        """Record a new metric value"""
        with self.lock:
            if metric_name not in self.metrics:
                self.metrics[metric_name] = []
            
            self.metrics[metric_name].append({
                'timestamp': datetime.now().isoformat(),
                'value': value
            })
            
            # Keep only last 1000 entries per metric
            if len(self.metrics[metric_name]) > 1000:
                self.metrics[metric_name] = self.metrics[metric_name][-1000:]
            
            self.save_metrics()
    
    def get_metric_history(self, metric_name: str) -> List[Dict]:
        """Retrieve history for a specific metric"""
        return self.metrics.get(metric_name, [])
    
    def get_latest_metric(self, metric_name: str) -> Optional[float]:
        """Get the most recent value for a metric"""
        history = self.get_metric_history(metric_name)
        if history:
            return history[-1]['value']
        return None
    
    def log_improvement(self, improvement: Dict):
        """Log a successful improvement iteration"""
        with self.lock:
            iteration = len(self.history) + 1
            self.history.append({
                'timestamp': datetime.now().isoformat(),
                'iteration': iteration,
                **improvement
            })
            
            self.state['iterations_completed'] = iteration
            self.save_history()
            self.save_state()
    
    def load_history(self) -> List[Dict]:
        """Load improvement history"""
        if self.history_path.exists():
            try:
                with open(self.history_path, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return []
        return []
    
    def save_history(self):
        """Save improvement history"""
        with self.lock:
            try:
                with open(self.history_path, 'w') as f:
                    json.dump(self.history, f, indent=2)
            except Exception as e:
                print(f"Error saving history: {e}")
    
    def load_metrics(self) -> Dict[str, List[Dict]]:
        """Load metrics"""
        if self.metrics_path.exists():
            try:
                with open(self.metrics_path, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return {}
        return {}
    
    def save_metrics(self):
        """Save metrics"""
        with self.lock:
            try:
                with open(self.metrics_path, 'w') as f:
                    json.dump(self.metrics, f, indent=2)
            except Exception as e:
                print(f"Error saving metrics: {e}")


