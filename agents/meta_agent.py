"""
Meta-Controller Agent - Master orchestrator for the self-improvement system
V3: Added Self-Discovery mode for system audits
"""

import asyncio
import json
import subprocess
from datetime import datetime
from typing import Dict, Any, List, Optional
import time
from pathlib import Path
import logging

from agents.protocol import MessageBus, Message, MessageType, AgentRole
from memory.state_manager import StateManager

logger = logging.getLogger(__name__)


class MetaAgent:
    """Master orchestrator that coordinates all agents and manages self-improvement loop"""
    
    def __init__(self, message_bus: MessageBus, state_manager: StateManager, config: Dict[str, Any]):
        self.bus = message_bus
        self.state_manager = state_manager
        self.config = config
        self.role = AgentRole.META_CONTROLLER
        self.running = False
        self.improvement_history: List[Dict[str, Any]] = []
        self.current_workflow: Optional[Dict[str, Any]] = None
        
    async def run(self):
        """Main agent loop - starts self-improvement cycle"""
        self.running = True
        self.state_manager.update_agent_status('meta', 'working', 'initializing')
        
        print(f"[MetaAgent] Starting self-improvement system...")
        
        # Wait a moment for other agents to initialize
        await asyncio.sleep(2)
        
        # Start self-improvement loop
        try:
            await self.self_improvement_loop()
        except asyncio.CancelledError:
            print(f"[MetaAgent] Self-improvement loop cancelled")
        except Exception as e:
            print(f"[MetaAgent] Error in self-improvement loop: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.running = False
            self.state_manager.update_agent_status('meta', 'stopped')
    
    async def self_improvement_loop(self):
        """Main recursive improvement cycle with V3 Self-Discovery mode"""
        iteration = 0
        iteration_delay = self.config.get('iteration_delay', 60)  # Default 60 seconds
        self_discovery_enabled = self.config.get('self_discovery', True)  # V3: Self-discovery mode
        
        while self.running:
            iteration += 1
            print(f"\n{'='*80}")
            print(f"=== SELF-IMPROVEMENT ITERATION {iteration} ===")
            print(f"{'='*80}\n")
            
            try:
                # V3: Step 0: Self-Discovery Mode (if no specific task assigned)
                if self_discovery_enabled and iteration % 5 == 0:  # Every 5 iterations
                    print("[MetaAgent] V3: Running Self-Discovery System Audit...")
                    audit_results = await self.perform_system_audit()
                    
                    if audit_results:
                        # Use audit results to identify improvements
                        bottleneck = await self.identify_bottleneck_from_audit(audit_results)
                        if bottleneck:
                            print(f"[MetaAgent] Self-Discovery found: {bottleneck.get('component', 'unknown')}")
                            proposal = await self.generate_improvement_proposal(bottleneck)
                            if proposal:
                                success = await self.execute_improvement_workflow(proposal)
                                if success:
                                    print("[MetaAgent] ✓ Self-Discovery improvement applied")
                                await asyncio.sleep(iteration_delay)
                                continue
                
                # Step 1: Analyze metrics
                print("[MetaAgent] Step 1: Analyzing system metrics...")
                bottleneck = await self.identify_bottleneck()
                
                if not bottleneck:
                    # V3: If no bottleneck, run self-discovery audit
                    if self_discovery_enabled:
                        print("[MetaAgent] No bottlenecks identified. Running Self-Discovery audit...")
                        audit_results = await self.perform_system_audit()
                        if audit_results:
                            bottleneck = await self.identify_bottleneck_from_audit(audit_results)
                    
                    if not bottleneck:
                        print("[MetaAgent] No improvements found. Waiting for next iteration...")
                        await asyncio.sleep(iteration_delay)
                        continue
                
                print(f"[MetaAgent] Identified bottleneck: {bottleneck.get('component', 'unknown')}")
                
                # Step 2: Generate improvement proposal
                print("[MetaAgent] Step 2: Generating improvement proposal...")
                proposal = await self.generate_improvement_proposal(bottleneck)
                
                if not proposal:
                    print("[MetaAgent] Failed to generate improvement proposal")
                    await asyncio.sleep(iteration_delay)
                    continue
                
                print(f"[MetaAgent] Proposal: {proposal.get('improvement_type', 'unknown')} for {proposal.get('target_component', 'unknown')}")
                
                # Step 3: Execute improvement workflow
                print("[MetaAgent] Step 3: Executing improvement workflow...")
                success = await self.execute_improvement_workflow(proposal)
                
                if success:
                    print(f"[MetaAgent] ✓ Improvement iteration {iteration} completed successfully")
                    self.improvement_history.append({
                        'iteration': iteration,
                        'proposal': proposal,
                        'timestamp': datetime.now().isoformat(),
                        'success': True
                    })
                    self.state_manager.log_improvement({
                        'iteration': iteration,
                        'proposal': proposal,
                        'success': True
                    })
                else:
                    print(f"[MetaAgent] ✗ Improvement iteration {iteration} failed")
                    self.improvement_history.append({
                        'iteration': iteration,
                        'proposal': proposal,
                        'timestamp': datetime.now().isoformat(),
                        'success': False
                    })
                
                # Step 4: Update metrics
                await self.update_system_metrics()
                
                # Step 5: Save state
                self.state_manager.save_state()
                
                print(f"[MetaAgent] Waiting {iteration_delay}s before next iteration...\n")
                await asyncio.sleep(iteration_delay)
                
            except Exception as e:
                print(f"[MetaAgent] Error in iteration {iteration}: {e}")
                import traceback
                traceback.print_exc()
                await asyncio.sleep(iteration_delay)
    
    async def identify_bottleneck(self) -> Optional[Dict[str, Any]]:
        """Use metrics to find what to improve next"""
        # Get current metrics
        metrics = {
            'code_generation_speed': self.state_manager.get_latest_metric('code_generation_speed'),
            'verification_pass_rate': self.state_manager.get_latest_metric('verification_pass_rate'),
            'optimization_improvement': self.state_manager.get_latest_metric('optimization_improvement'),
            'test_coverage': self.state_manager.get_latest_metric('test_coverage'),
            'system_uptime': self.state_manager.get_latest_metric('system_uptime')
        }
        
        # Analyze agent status
        agent_statuses = self.state_manager.state.get('agents', {})
        
        # Simple bottleneck detection logic
        bottlenecks = []
        
        # Check if verification pass rate is low
        if metrics['verification_pass_rate'] is not None and metrics['verification_pass_rate'] < 0.8:
            bottlenecks.append({
                'component': 'verifier',
                'metric': 'verification_pass_rate',
                'value': metrics['verification_pass_rate'],
                'threshold': 0.8,
                'priority': 8
            })
        
        # Check if optimization improvement is low
        if metrics['optimization_improvement'] is not None and metrics['optimization_improvement'] < 0.1:
            bottlenecks.append({
                'component': 'optimizer',
                'metric': 'optimization_improvement',
                'value': metrics['optimization_improvement'],
                'threshold': 0.1,
                'priority': 7
            })
        
        # Check if test coverage is low
        if metrics['test_coverage'] is not None and metrics['test_coverage'] < 0.7:
            bottlenecks.append({
                'component': 'tester',
                'metric': 'test_coverage',
                'value': metrics['test_coverage'],
                'threshold': 0.7,
                'priority': 6
            })
        
        # If no specific bottlenecks, suggest general improvement
        if not bottlenecks:
            # Check agent task completion rates
            for agent_name, agent_data in agent_statuses.items():
                tasks_completed = agent_data.get('tasks_completed', 0)
                if tasks_completed == 0:
                    bottlenecks.append({
                        'component': agent_name,
                        'metric': 'task_completion',
                        'value': 0,
                        'threshold': 1,
                        'priority': 5,
                        'suggestion': 'Agent has not completed any tasks yet'
                    })
        
        # Return highest priority bottleneck
        if bottlenecks:
            bottlenecks.sort(key=lambda x: x.get('priority', 0), reverse=True)
            return bottlenecks[0]
        
        # Default: suggest improving the message bus efficiency
        return {
            'component': 'message_bus',
            'metric': 'general',
            'value': None,
            'threshold': None,
            'priority': 3,
            'suggestion': 'General system optimization'
        }
    
    async def generate_improvement_proposal(self, bottleneck: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create detailed improvement specification"""
        component = bottleneck.get('component', 'unknown')
        improvement_type = 'optimization'
        
        # Determine improvement type based on component
        if component == 'verifier':
            improvement_type = 'enhancement'
        elif component == 'optimizer':
            improvement_type = 'optimization'
        elif component == 'tester':
            improvement_type = 'enhancement'
        else:
            improvement_type = 'optimization'
        
        proposal = {
            'target_component': component,
            'improvement_type': improvement_type,
            'bottleneck': bottleneck,
            'expected_metrics': {
                'improvement_ratio': 0.1,  # Expect 10% improvement
                'verification_pass_rate': 0.9,
                'test_coverage': 0.8
            },
            'implementation_plan': f"""
Improve the {component} component to address the following bottleneck:
- Metric: {bottleneck.get('metric', 'unknown')}
- Current value: {bottleneck.get('value', 'unknown')}
- Target threshold: {bottleneck.get('threshold', 'unknown')}

Implementation steps:
1. Analyze current implementation
2. Identify optimization opportunities
3. Implement improvements
4. Verify correctness
5. Measure improvement
            """.strip(),
            'test_criteria': {
                'must_pass_verification': True,
                'must_pass_tests': True,
                'must_improve_metrics': True
            }
        }
        
        return proposal
    
    async def execute_improvement_workflow(self, proposal: Dict[str, Any]) -> bool:
        """Execute the complete improvement workflow"""
        correlation_id = self.bus.generate_correlation_id()
        self.current_workflow = {
            'proposal': proposal,
            'correlation_id': correlation_id,
            'started_at': datetime.now().isoformat(),
            'steps': []
        }
        
        try:
            # Step 1: Generate code
            print("  [Workflow] Requesting code generation...")
            gen_message = Message(
                sender=self.role,
                recipient=AgentRole.GENERATOR,
                message_type=MessageType.CODE_GENERATION_REQUEST,
                payload={'specification': proposal},
                timestamp=datetime.now().isoformat(),
                correlation_id=correlation_id,
                priority=7
            )
            await self.bus.send(gen_message)
            
            # Wait for generation response
            gen_response = await self.wait_for_response(
                AgentRole.GENERATOR,
                MessageType.CODE_GENERATION_RESPONSE,
                correlation_id,
                timeout=120
            )
            
            if not gen_response or 'code' not in gen_response.payload:
                print("  [Workflow] ✗ Code generation failed")
                return False
            
            code = gen_response.payload['code']
            print(f"  [Workflow] ✓ Code generated ({len(code)} chars)")
            
            # Step 2: Verify code
            print("  [Workflow] Requesting verification...")
            verify_message = Message(
                sender=self.role,
                recipient=AgentRole.VERIFIER,
                message_type=MessageType.VERIFICATION_REQUEST,
                payload={'code': code, 'specification': proposal},
                timestamp=datetime.now().isoformat(),
                correlation_id=correlation_id,
                priority=8
            )
            await self.bus.send(verify_message)
            
            verify_response = await self.wait_for_response(
                AgentRole.VERIFIER,
                MessageType.VERIFICATION_RESPONSE,
                correlation_id,
                timeout=60
            )
            
            if not verify_response or not verify_response.payload.get('passed', False):
                print("  [Workflow] ✗ Verification failed")
                if verify_response:
                    print(f"    Feedback: {verify_response.payload.get('feedback', 'No feedback')}")
                return False
            
            print("  [Workflow] ✓ Verification passed")
            
            # Step 3: Optimize code
            print("  [Workflow] Requesting optimization...")
            optimize_message = Message(
                sender=self.role,
                recipient=AgentRole.OPTIMIZER,
                message_type=MessageType.OPTIMIZATION_REQUEST,
                payload={'code': code, 'specification': proposal},
                timestamp=datetime.now().isoformat(),
                correlation_id=correlation_id,
                priority=6
            )
            await self.bus.send(optimize_message)
            
            optimize_response = await self.wait_for_response(
                AgentRole.OPTIMIZER,
                MessageType.OPTIMIZATION_RESPONSE,
                correlation_id,
                timeout=60
            )
            
            if optimize_response:
                optimized_code = optimize_response.payload.get('optimized_code', code)
                improvement_ratio = optimize_response.payload.get('improvement_ratio', 0.0)
                print(f"  [Workflow] ✓ Optimization complete (improvement: {improvement_ratio:.2%})")
                code = optimized_code
            else:
                print("  [Workflow] ⚠ Optimization skipped or failed, using original code")
            
            # Step 4: Test code
            print("  [Workflow] Requesting tests...")
            test_message = Message(
                sender=self.role,
                recipient=AgentRole.TESTER,
                message_type=MessageType.TEST_REQUEST,
                payload={'code': code, 'specification': proposal},
                timestamp=datetime.now().isoformat(),
                correlation_id=correlation_id,
                priority=7
            )
            await self.bus.send(test_message)
            
            test_response = await self.wait_for_response(
                AgentRole.TESTER,
                MessageType.TEST_RESPONSE,
                correlation_id,
                timeout=120
            )
            
            if not test_response or not test_response.payload.get('passed', False):
                print("  [Workflow] ✗ Tests failed")
                if test_response:
                    print(f"    Passed: {test_response.payload.get('passed_count', 0)}/{test_response.payload.get('test_count', 0)}")
                return False
            
            print(f"  [Workflow] ✓ All tests passed ({test_response.payload.get('passed_count', 0)}/{test_response.payload.get('test_count', 0)})")
            
            # Step 5: Deploy (in a real system, this would actually deploy the code)
            print("  [Workflow] ✓ Improvement workflow completed successfully")
            
            # Update metrics
            if optimize_response:
                self.state_manager.update_metrics('optimization_improvement', 
                                                optimize_response.payload.get('improvement_ratio', 0.0))
            
            if test_response:
                self.state_manager.update_metrics('test_coverage', 
                                                test_response.payload.get('coverage', 0.0))
            
            return True
            
        except Exception as e:
            print(f"  [Workflow] ✗ Error in workflow: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            self.current_workflow = None
    
    async def wait_for_response(self, sender: AgentRole, message_type: MessageType, 
                               correlation_id: str, timeout: float = 60) -> Optional[Message]:
        """Wait for a specific response message"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            # Check message history for matching response
            history = self.bus.get_history()
            for message in reversed(history):  # Check most recent first
                if (message.sender == sender and 
                    message.message_type == message_type and
                    message.correlation_id == correlation_id):
                    return message
            
            # Also check incoming messages
            try:
                message = await self.bus.receive(self.role, timeout=1.0)
                if message:
                    if (message.sender == sender and 
                        message.message_type == message_type and
                        message.correlation_id == correlation_id):
                        return message
            except:
                pass
            
            await asyncio.sleep(0.5)
        
        return None
    
    async def update_system_metrics(self):
        """Update system-wide metrics"""
        # Calculate and store various metrics
        agent_statuses = self.state_manager.state.get('agents', {})
        
        # Calculate uptime
        started_at = datetime.fromisoformat(self.state_manager.state.get('started_at', datetime.now().isoformat()))
        uptime_seconds = (datetime.now() - started_at).total_seconds()
        self.state_manager.update_metrics('system_uptime', uptime_seconds)
        
        # Calculate task completion rates
        total_tasks = sum(agent.get('tasks_completed', 0) for agent in agent_statuses.values())
        if total_tasks > 0:
            self.state_manager.update_metrics('total_tasks_completed', total_tasks)
    
    async def perform_system_audit(self) -> Optional[Dict[str, Any]]:
        """
        V3: Perform a comprehensive system audit (Self-Discovery mode).
        
        Checks for:
        - Code smells (via Ruff/Pylint)
        - Performance bottlenecks (via hardware metrics)
        - Documentation gaps
        
        Returns:
            Dictionary with audit results, or None if audit fails
        """
        audit_results = {
            'timestamp': datetime.now().isoformat(),
            'code_smells': [],
            'performance_bottlenecks': [],
            'documentation_gaps': [],
            'overall_score': 0.0
        }
        
        try:
            # 1. Code Smell Detection (Ruff)
            print("  [Audit] Checking for code smells with Ruff...")
            code_smells = await self._detect_code_smells()
            audit_results['code_smells'] = code_smells
            
            # 2. Performance Bottleneck Detection
            print("  [Audit] Analyzing performance bottlenecks...")
            perf_bottlenecks = await self._detect_performance_bottlenecks()
            audit_results['performance_bottlenecks'] = perf_bottlenecks
            
            # 3. Documentation Gap Detection
            print("  [Audit] Checking for documentation gaps...")
            doc_gaps = await self._detect_documentation_gaps()
            audit_results['documentation_gaps'] = doc_gaps
            
            # Calculate overall score (0-100, higher is better)
            total_issues = len(code_smells) + len(perf_bottlenecks) + len(doc_gaps)
            audit_results['overall_score'] = max(0, 100 - (total_issues * 5))  # -5 points per issue
            
            logger.info(f"System audit complete: {total_issues} issues found, score: {audit_results['overall_score']:.1f}")
            
            return audit_results
        
        except Exception as e:
            logger.error(f"System audit failed: {e}", exc_info=True)
            return None
    
    async def _detect_code_smells(self) -> List[Dict[str, Any]]:
        """
        Detect code smells using Ruff and Pylint.
        
        Returns:
            List of code smell dictionaries
        """
        code_smells = []
        project_root = Path('.')
        
        # Find all Python files
        python_files = list(project_root.rglob('*.py'))
        python_files = [f for f in python_files if 'venv' not in str(f) and '__pycache__' not in str(f)]
        
        # Run Ruff check
        try:
            process = await asyncio.create_subprocess_exec(
                'ruff', 'check', '--output-format=json', str(project_root),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=30)
            
            if process.returncode != 0 and stdout:
                try:
                    ruff_output = json.loads(stdout.decode())
                    for issue in ruff_output:
                        code_smells.append({
                            'file': issue.get('filename', 'unknown'),
                            'line': issue.get('location', {}).get('row', 0),
                            'code': issue.get('code', 'unknown'),
                            'message': issue.get('message', ''),
                            'severity': 'warning'
                        })
                except json.JSONDecodeError:
                    pass
        except FileNotFoundError:
            logger.warning("Ruff not found. Install with: pip install ruff")
        except Exception as e:
            logger.debug(f"Ruff check failed: {e}")
        
        return code_smells[:20]  # Limit to top 20 issues
    
    async def _detect_performance_bottlenecks(self) -> List[Dict[str, Any]]:
        """
        Detect performance bottlenecks using hardware metrics and code analysis.
        
        Returns:
            List of performance bottleneck dictionaries
        """
        bottlenecks = []
        
        # Check agent task completion times
        agent_statuses = self.state_manager.state.get('agents', {})
        for agent_name, agent_data in agent_statuses.items():
            avg_time = agent_data.get('average_time', 0)
            if avg_time > 10.0:  # More than 10 seconds average
                bottlenecks.append({
                    'component': agent_name,
                    'metric': 'average_task_time',
                    'value': avg_time,
                    'threshold': 10.0,
                    'suggestion': f'{agent_name} tasks are taking too long. Consider optimization.'
                })
        
        # Check for high memory usage (if available)
        try:
            import psutil
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            if memory_mb > 1000:  # More than 1GB
                bottlenecks.append({
                    'component': 'system',
                    'metric': 'memory_usage',
                    'value': memory_mb,
                    'threshold': 1000.0,
                    'suggestion': 'System memory usage is high. Consider memory optimization.'
                })
        except ImportError:
            pass
        except Exception as e:
            logger.debug(f"Memory check failed: {e}")
        
        return bottlenecks
    
    async def _detect_documentation_gaps(self) -> List[Dict[str, Any]]:
        """
        Detect documentation gaps by checking for missing docstrings.
        
        Returns:
            List of documentation gap dictionaries
        """
        doc_gaps = []
        project_root = Path('.')
        
        # Find all Python files
        python_files = list(project_root.rglob('*.py'))
        python_files = [f for f in python_files if 'venv' not in str(f) and '__pycache__' not in str(f) and 'test' not in str(f)]
        
        for py_file in python_files[:50]:  # Check first 50 files
            try:
                content = py_file.read_text(encoding='utf-8')
                
                # Check if file has module docstring
                if not content.strip().startswith('"""') and not content.strip().startswith("'''"):
                    doc_gaps.append({
                        'file': str(py_file),
                        'type': 'missing_module_docstring',
                        'suggestion': f'Add module docstring to {py_file.name}'
                    })
                
                # Check for functions without docstrings (simple heuristic)
                lines = content.split('\n')
                in_function = False
                for i, line in enumerate(lines):
                    if line.strip().startswith('def '):
                        in_function = True
                        func_start = i
                    elif in_function and (line.strip().startswith('"""') or line.strip().startswith("'''")):
                        in_function = False
                    elif in_function and line.strip() and not line.strip().startswith('#'):
                        # Function without docstring
                        if i > func_start + 3:  # Allow a few lines
                            doc_gaps.append({
                                'file': str(py_file),
                                'line': func_start + 1,
                                'type': 'missing_function_docstring',
                                'suggestion': f'Add docstring to function at line {func_start + 1}'
                            })
                            in_function = False
            except Exception as e:
                logger.debug(f"Error checking {py_file}: {e}")
        
        return doc_gaps[:20]  # Limit to top 20 gaps
    
    async def identify_bottleneck_from_audit(self, audit_results: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Identify bottleneck from audit results.
        
        Args:
            audit_results: Results from system audit
            
        Returns:
            Bottleneck dictionary or None
        """
        # Prioritize issues
        if audit_results.get('code_smells'):
            # Focus on most common code smell
            code_smells = audit_results['code_smells']
            if code_smells:
                most_common = max(set(s.get('code', '') for s in code_smells), 
                                key=lambda x: sum(1 for s in code_smells if s.get('code') == x))
                return {
                    'component': 'code_quality',
                    'metric': 'code_smells',
                    'value': len(code_smells),
                    'threshold': 0,
                    'priority': 9,
                    'suggestion': f'Fix {len(code_smells)} code smells (most common: {most_common})',
                    'audit_results': audit_results
                }
        
        if audit_results.get('performance_bottlenecks'):
            bottlenecks = audit_results['performance_bottlenecks']
            if bottlenecks:
                worst = max(bottlenecks, key=lambda x: x.get('value', 0))
                return {
                    'component': worst.get('component', 'unknown'),
                    'metric': worst.get('metric', 'unknown'),
                    'value': worst.get('value', 0),
                    'threshold': worst.get('threshold', 0),
                    'priority': 8,
                    'suggestion': worst.get('suggestion', 'Optimize performance'),
                    'audit_results': audit_results
                }
        
        if audit_results.get('documentation_gaps'):
            doc_gaps = audit_results['documentation_gaps']
            return {
                'component': 'documentation',
                'metric': 'documentation_gaps',
                'value': len(doc_gaps),
                'threshold': 0,
                'priority': 5,
                'suggestion': f'Add documentation to {len(doc_gaps)} locations',
                'audit_results': audit_results
            }
        
        return None
    
    def stop(self):
        """Stop the agent"""
        self.running = False


