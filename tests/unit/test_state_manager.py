"""
Unit tests for state manager
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from memory.state_manager import StateManager


def test_state_manager_initialization():
    """Test state manager initialization"""
    with tempfile.TemporaryDirectory() as tmpdir:
        state_manager = StateManager(base_path=tmpdir)
        
        assert state_manager.state is not None
        assert 'version' in state_manager.state
        assert 'iterations_completed' in state_manager.state
        assert 'agents' in state_manager.state


def test_state_manager_save_load():
    """Test state save and load"""
    with tempfile.TemporaryDirectory() as tmpdir:
        state_manager = StateManager(base_path=tmpdir)
        
        # Modify state
        state_manager.state['iterations_completed'] = 5
        state_manager.save_state()
        
        # Create new instance to test loading
        state_manager2 = StateManager(base_path=tmpdir)
        
        assert state_manager2.state['iterations_completed'] == 5


def test_state_manager_metrics():
    """Test metrics tracking"""
    with tempfile.TemporaryDirectory() as tmpdir:
        state_manager = StateManager(base_path=tmpdir)
        
        # Add metric
        state_manager.update_metrics('test_metric', 42.0)
        
        # Get metric history
        history = state_manager.get_metric_history('test_metric')
        assert len(history) == 1
        assert history[0]['value'] == 42.0
        
        # Get latest metric
        latest = state_manager.get_latest_metric('test_metric')
        assert latest == 42.0


def test_state_manager_agent_status():
    """Test agent status updates"""
    with tempfile.TemporaryDirectory() as tmpdir:
        state_manager = StateManager(base_path=tmpdir)
        
        # Update agent status
        state_manager.update_agent_status('generator', 'working', 'generating_code')
        
        assert state_manager.state['agents']['generator']['status'] == 'working'
        assert state_manager.state['agents']['generator']['current_task'] == 'generating_code'
        
        # Mark as idle (should increment tasks_completed)
        state_manager.update_agent_status('generator', 'idle')
        
        assert state_manager.state['agents']['generator']['status'] == 'idle'
        assert state_manager.state['agents']['generator']['tasks_completed'] == 1




def test_nested_save_and_history_persistence(tmp_path):
    manager = StateManager(base_path=str(tmp_path))
    manager.log_improvement({"description":"verified"})
    manager.update_agent_status("generator", "working", "task")
    manager.update_agent_status("generator", "idle")
    manager.update_metrics("score", 1.0)
    restored = StateManager(base_path=str(tmp_path))
    assert restored.state["iterations_completed"] == 1
    assert restored.state["agents"]["generator"]["tasks_completed"] == 1
    assert restored.history[0]["description"] == "verified"
    assert restored.get_latest_metric("score") == 1.0
