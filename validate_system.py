"""
System Validation Script
Quick check to verify all components are properly set up
"""

import sys
from pathlib import Path

def check_imports():
    """Check if all required modules can be imported"""
    print("Checking imports...")
    try:
        from agents.protocol import MessageBus, Message, MessageType, AgentRole
        print("  ✓ agents.protocol")
        
        from agents.meta_agent import MetaAgent
        print("  ✓ agents.meta_agent")
        
        from agents.generator_agent import GeneratorAgent
        print("  ✓ agents.generator_agent")
        
        from agents.verifier_agent import VerifierAgent
        print("  ✓ agents.verifier_agent")
        
        from agents.optimizer_agent import OptimizerAgent
        print("  ✓ agents.optimizer_agent")
        
        from agents.tester_agent import TesterAgent
        print("  ✓ agents.tester_agent")
        
        from memory.state_manager import StateManager
        print("  ✓ memory.state_manager")
        
        from quantum.qaoa_optimizer import QAOAOptimizer
        print("  ✓ quantum.qaoa_optimizer")
        
        from quantum.circuit_builder import QuantumCircuitBuilder
        print("  ✓ quantum.circuit_builder")
        
        return True
    except ImportError as e:
        print(f"  ✗ Import error: {e}")
        return False

def check_config_files():
    """Check if configuration files exist"""
    print("\nChecking configuration files...")
    config_dir = Path("config")
    
    files = [
        "agent_config.yaml",
        "optimization_params.json",
        "safety_bounds.yaml"
    ]
    
    all_exist = True
    for file in files:
        path = config_dir / file
        if path.exists():
            print(f"  ✓ {file}")
        else:
            print(f"  ✗ {file} not found")
            all_exist = False
    
    return all_exist

def check_directories():
    """Check if all required directories exist"""
    print("\nChecking directory structure...")
    dirs = [
        "agents",
        "memory",
        "quantum",
        "verification",
        "tests",
        "docs",
        "config"
    ]
    
    all_exist = True
    for dir_name in dirs:
        path = Path(dir_name)
        if path.exists() and path.is_dir():
            print(f"  ✓ {dir_name}/")
        else:
            print(f"  ✗ {dir_name}/ not found")
            all_exist = False
    
    return all_exist

def check_dependencies():
    """Check if key dependencies are available"""
    print("\nChecking dependencies...")
    dependencies = {
        "anthropic": "Anthropic",
        "qiskit": "Qiskit",
        "numpy": "NumPy",
        "yaml": "PyYAML"
    }
    
    all_available = True
    for module, name in dependencies.items():
        try:
            __import__(module)
            print(f"  ✓ {name}")
        except ImportError:
            print(f"  ✗ {name} not installed")
            all_exist = False
    
    return all_available

def test_message_bus():
    """Test basic MessageBus functionality"""
    print("\nTesting MessageBus...")
    try:
        import asyncio
        from agents.protocol import MessageBus, Message, MessageType, AgentRole
        from datetime import datetime
        
        async def test():
            bus = MessageBus()
            msg = Message(
                sender=AgentRole.META_CONTROLLER,
                recipient=AgentRole.GENERATOR,
                message_type=MessageType.CODE_GENERATION_REQUEST,
                payload={'test': True},
                timestamp=datetime.now().isoformat(),
                correlation_id='test-123'
            )
            await bus.send(msg)
            received = await bus.receive(AgentRole.GENERATOR, timeout=1.0)
            return received is not None and received.correlation_id == 'test-123'
        
        result = asyncio.run(test())
        if result:
            print("  ✓ MessageBus works correctly")
        else:
            print("  ✗ MessageBus test failed")
        return result
    except Exception as e:
        print(f"  ✗ MessageBus test error: {e}")
        return False

def test_state_manager():
    """Test basic StateManager functionality"""
    print("\nTesting StateManager...")
    try:
        import tempfile
        from memory.state_manager import StateManager
        
        with tempfile.TemporaryDirectory() as tmpdir:
            sm = StateManager(base_path=tmpdir)
            sm.update_metrics('test_metric', 42.0)
            latest = sm.get_latest_metric('test_metric')
            
            if latest == 42.0:
                print("  ✓ StateManager works correctly")
                return True
            else:
                print("  ✗ StateManager test failed")
                return False
    except Exception as e:
        print(f"  ✗ StateManager test error: {e}")
        return False

def main():
    """Run all validation checks"""
    print("=" * 60)
    print("QUANTUM-SWARM SYSTEM VALIDATION")
    print("=" * 60)
    
    results = []
    
    results.append(("Imports", check_imports()))
    results.append(("Config Files", check_config_files()))
    results.append(("Directories", check_directories()))
    results.append(("Dependencies", check_dependencies()))
    results.append(("MessageBus", test_message_bus()))
    results.append(("StateManager", test_state_manager()))
    
    print("\n" + "=" * 60)
    print("VALIDATION RESULTS")
    print("=" * 60)
    
    all_passed = True
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{name:20} {status}")
        if not passed:
            all_passed = False
    
    print("=" * 60)
    
    if all_passed:
        print("\n✓ All checks passed! System is ready to run.")
        print("  Execute: python main.py")
        return 0
    else:
        print("\n✗ Some checks failed. Please fix the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())


