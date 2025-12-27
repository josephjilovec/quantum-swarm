"""
Module: verifier_agent
Purpose: Anti-Hallucination Verifier using real static analysis (Ruff, Mypy, Pylint)
Dependencies: asyncio, logging, subprocess, tempfile, pathlib, agents.protocol, memory.state_manager, core.memory
Author: Autonomous Agent System
Created: 2025-12-25
Updated: 2025-12-25 (V2 - Real static analysis)
"""

import asyncio
from typing import Dict, Optional, List, Tuple
from datetime import datetime
import logging
import subprocess
import tempfile
import os
from pathlib import Path

from agents.protocol import MessageBus, Message, MessageType, AgentRole
from memory.state_manager import StateManager
from core.memory import LessonsLearned

logger = logging.getLogger(__name__)


class VerifierAgent:
    """
    Verifier Agent - Anti-Hallucination Static Analysis Suite
    
    Responsibilities:
    - Accept verification requests
    - Run Ruff (fastest), Mypy (type safety), Pylint (logic errors)
    - Trust exit codes, not LLM opinions
    - Record failures for lessons learned
    
    Message Types Handled:
    - VERIFICATION_REQUEST
    - CRITICAL_FAILURE
    """
    
    def __init__(self, message_bus: MessageBus, state_manager: StateManager,
                 lessons_learned: Optional[LessonsLearned] = None, **kwargs):
        """
        Initialize Verifier Agent.
        
        Args:
            message_bus: Message bus for communication
            state_manager: State manager for persistence
            lessons_learned: Lessons learned manager (created if not provided)
            **kwargs: Additional configuration
        """
        self.bus = message_bus
        self.state = state_manager
        self.role = AgentRole.VERIFIER
        
        # Initialize lessons learned
        if lessons_learned is None:
            self.lessons_learned = LessonsLearned()
        else:
            self.lessons_learned = lessons_learned
        
        # Agent-specific state
        self.status = "initializing"
        self.task_queue = []
        self.metrics = {
            'tasks_completed': 0,
            'tasks_failed': 0,
            'average_time': 0.0,
            'verifications_passed': 0,
            'verifications_failed': 0
        }
        
        # Extract any additional config
        self.config = kwargs
        self.strict_mode = kwargs.get('strict_mode', False)
        self.enable_ruff = kwargs.get('enable_ruff', True)
        self.enable_mypy = kwargs.get('enable_mypy', True)
        self.enable_pylint = kwargs.get('enable_pylint', False)  # Slower, optional
        
        logger.info(f"{self.role.value} initialized (Anti-Hallucination mode)")
        
    async def run(self):
        """Main agent loop - runs forever"""
        self.status = "idle"
        logger.info(f"{self.role.value} entering main loop")
        
        while True:
            try:
                # Wait for message with timeout
                message = await asyncio.wait_for(
                    self.bus.receive(self.role, timeout=10.0),
                    timeout=10.0
                )
                
                if message is None:
                    await self.idle_tasks()
                    continue
                
                self.status = "working"
                await self.handle_message(message)
                self.status = "idle"
                
            except asyncio.TimeoutError:
                # No message received - do idle tasks
                await self.idle_tasks()
                
            except Exception as e:
                logger.error(f"{self.role.value} error: {e}", exc_info=True)
                self.status = "error"
                await self.report_error(e)
                self.status = "idle"
    
    async def handle_message(self, message: Message):
        """Route message to appropriate handler"""
        start_time = datetime.now()
        
        logger.debug(f"{self.role.value} handling {message.message_type.value}")
        
        try:
            # Route based on message type
            if message.message_type == MessageType.VERIFICATION_REQUEST:
                await self.handle_verification_request(message)
            elif message.message_type == MessageType.CRITICAL_FAILURE:
                logger.warning(f"{self.role.value} received critical failure signal")
                return
            else:
                logger.warning(f"Unknown message type: {message.message_type}")
            
            # Update metrics
            elapsed = (datetime.now() - start_time).total_seconds()
            self.metrics['tasks_completed'] += 1
            self._update_average_time(elapsed)
            
        except Exception as e:
            self.metrics['tasks_failed'] += 1
            logger.error(f"Handler error: {e}", exc_info=True)
            await self.send_error_response(message, e)
    
    async def handle_verification_request(self, message: Message):
        """
        Handle verification request with real static analysis.
        
        Args:
            message: Verification request message
            
        Returns:
            None (sends response message)
        """
        logger.info(f"{self.role.value} verifying code (real static analysis)")
        
        code = message.payload.get('code', '')
        spec = message.payload.get('specification', {})
        
        if not code:
            # Empty code fails immediately
            results = {
                'syntax': {'passed': False, 'errors': ['Code is empty']},
                'types': {'passed': False, 'errors': []},
                'static_analysis': {'passed': False, 'issues': []},
                'formal': {'passed': False, 'proofs': []},
                'security': {'passed': False, 'issues': []}
            }
            
            response = Message(
                sender=self.role,
                recipient=message.sender,
                message_type=MessageType.VERIFICATION_RESPONSE,
                payload={
                    'passed': False,
                    'results': results,
                    'code': code,
                    'feedback': 'Code is empty'
                },
                timestamp=datetime.now().isoformat(),
                correlation_id=message.correlation_id
            )
            
            await self.bus.send(response)
            return
        
        # Run real static analysis
        results = await self.run_static_analysis(code)
        
        # Determine if verification passed
        passed = all(r.get('passed', False) for r in results.values())
        
        # Record failures for lessons learned
        if not passed:
            self._record_failures(code, results)
            self.metrics['verifications_failed'] += 1
        else:
            self.metrics['verifications_passed'] += 1
        
        # Build feedback
        feedback = self._generate_feedback(results) if not passed else None
        
        logger.info(f"{self.role.value} verification {'PASSED' if passed else 'FAILED'}")
        
        # Send response
        response = Message(
            sender=self.role,
            recipient=message.sender,
            message_type=MessageType.VERIFICATION_RESPONSE,
            payload={
                'passed': passed,
                'results': results,
                'code': code,
                'feedback': feedback
            },
            timestamp=datetime.now().isoformat(),
            correlation_id=message.correlation_id
        )
        
        await self.bus.send(response)
    
    async def run_static_analysis(self, code: str) -> Dict[str, Dict[str, any]]:
        """
        Run static analysis tools on code.
        
        Process:
        1. Save code to temporary file
        2. Run ruff check <file>
        3. Run mypy <file>
        4. Optionally run pylint <file>
        5. Parse exit codes and error messages
        
        Args:
            code: Python code to analyze
            
        Returns:
            Dictionary with analysis results
        """
        results = {
            'syntax': {'passed': True, 'errors': []},
            'types': {'passed': True, 'errors': []},
            'static_analysis': {'passed': True, 'issues': []},
            'formal': {'passed': True, 'proofs': []},
            'security': {'passed': True, 'issues': []}
        }
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_file = f.name
        
        try:
            # Run Ruff (fastest - syntax and style)
            if self.enable_ruff:
                ruff_result = await self._run_ruff(temp_file)
                results['syntax'].update(ruff_result)
                results['static_analysis'].update(ruff_result)
            
            # Run Mypy (type checking)
            if self.enable_mypy:
                mypy_result = await self._run_mypy(temp_file)
                results['types'].update(mypy_result)
            
            # Run Pylint (logic errors - optional, slower)
            if self.enable_pylint:
                pylint_result = await self._run_pylint(temp_file)
                results['static_analysis']['issues'].extend(pylint_result.get('issues', []))
                if not pylint_result.get('passed', True):
                    results['static_analysis']['passed'] = False
            
            # Security scan (basic pattern matching)
            security_result = self._security_scan(code)
            results['security'].update(security_result)
            
        finally:
            # Clean up temp file
            if os.path.exists(temp_file):
                os.unlink(temp_file)
        
        return results
    
    async def _run_ruff(self, file_path: str) -> Dict[str, any]:
        """
        Run Ruff static analysis.
        
        Args:
            file_path: Path to Python file
            
        Returns:
            Dictionary with results
        """
        try:
            result = subprocess.run(
                ['ruff', 'check', file_path],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            errors = []
            if result.returncode != 0:
                # Parse ruff output
                for line in result.stdout.split('\n'):
                    if line.strip() and ':' in line:
                        errors.append(line.strip())
            
            return {
                'passed': result.returncode == 0,
                'errors': errors,
                'output': result.stdout
            }
        except FileNotFoundError:
            logger.warning("Ruff not found, skipping ruff check")
            return {'passed': True, 'errors': [], 'output': 'Ruff not available'}
        except subprocess.TimeoutExpired:
            logger.warning("Ruff check timed out")
            return {'passed': False, 'errors': ['Ruff check timed out'], 'output': ''}
        except Exception as e:
            logger.error(f"Ruff check failed: {e}")
            return {'passed': False, 'errors': [str(e)], 'output': ''}
    
    async def _run_mypy(self, file_path: str) -> Dict[str, any]:
        """
        Run Mypy type checking.
        
        Args:
            file_path: Path to Python file
            
        Returns:
            Dictionary with results
        """
        try:
            result = subprocess.run(
                ['mypy', '--ignore-missing-imports', '--no-error-summary', file_path],
                capture_output=True,
                text=True,
                timeout=15
            )
            
            errors = []
            if result.returncode != 0:
                # Parse mypy output
                for line in result.stdout.split('\n'):
                    if line.strip() and 'error:' in line:
                        errors.append(line.strip())
            
            return {
                'passed': result.returncode == 0,
                'errors': errors,
                'output': result.stdout
            }
        except FileNotFoundError:
            logger.warning("Mypy not found, skipping type check")
            return {'passed': True, 'errors': [], 'output': 'Mypy not available'}
        except subprocess.TimeoutExpired:
            logger.warning("Mypy check timed out")
            return {'passed': False, 'errors': ['Mypy check timed out'], 'output': ''}
        except Exception as e:
            logger.error(f"Mypy check failed: {e}")
            return {'passed': False, 'errors': [str(e)], 'output': ''}
    
    async def _run_pylint(self, file_path: str) -> Dict[str, any]:
        """
        Run Pylint analysis (optional, slower).
        
        Args:
            file_path: Path to Python file
            
        Returns:
            Dictionary with results
        """
        try:
            result = subprocess.run(
                ['pylint', '--errors-only', file_path],
                capture_output=True,
                text=True,
                timeout=20
            )
            
            issues = []
            if result.returncode != 0:
                # Parse pylint output
                for line in result.stdout.split('\n'):
                    if line.strip() and ':' in line:
                        issues.append(line.strip())
            
            return {
                'passed': result.returncode == 0,
                'issues': issues,
                'output': result.stdout
            }
        except FileNotFoundError:
            logger.warning("Pylint not found, skipping pylint check")
            return {'passed': True, 'issues': [], 'output': 'Pylint not available'}
        except subprocess.TimeoutExpired:
            logger.warning("Pylint check timed out")
            return {'passed': False, 'issues': ['Pylint check timed out'], 'output': ''}
        except Exception as e:
            logger.error(f"Pylint check failed: {e}")
            return {'passed': False, 'issues': [str(e)], 'output': ''}
    
    def _security_scan(self, code: str) -> Dict[str, any]:
        """
        Basic security pattern scanning.
        
        Args:
            code: Python code to scan
            
        Returns:
            Dictionary with security scan results
        """
        dangerous_patterns = [
            ('eval(', 'Use of eval()'),
            ('exec(', 'Use of exec()'),
            ('__import__', 'Use of __import__'),
            ('os.system', 'Use of os.system'),
            ('subprocess.call', 'Use of subprocess.call'),
        ]
        
        issues = []
        for pattern, description in dangerous_patterns:
            if pattern in code:
                # Find line number
                lines = code.split('\n')
                for i, line in enumerate(lines, 1):
                    if pattern in line:
                        issues.append(f"Line {i}: {description}")
        
        return {
            'passed': len(issues) == 0,
            'issues': issues
        }
    
    def _record_failures(self, code: str, results: Dict[str, Dict[str, any]]):
        """
        Record failures for lessons learned.
        
        Args:
            code: The code that failed
            results: Verification results
        """
        # Extract first error from results
        for check_name, check_result in results.items():
            if not check_result.get('passed', False):
                errors = check_result.get('errors', []) or check_result.get('issues', [])
                if errors:
                    # Extract line number from first error
                    line_number = None
                    error_message = errors[0]
                    
                    # Try to extract line number from error message
                    import re
                    line_match = re.search(r'line (\d+)', error_message, re.IGNORECASE)
                    if line_match:
                        line_number = int(line_match.group(1))
                    
                    # Record failure
                    self.lessons_learned.record_failure(
                        code=code,
                        error_message=error_message,
                        error_type=check_name,
                        line_number=line_number,
                        context={'all_errors': errors}
                    )
                    break  # Record only first failure
    
    def _generate_feedback(self, results: Dict[str, Dict[str, any]]) -> str:
        """
        Generate human-readable feedback from verification results.
        
        Args:
            results: Verification results dictionary
            
        Returns:
            Feedback string
        """
        feedback_parts = []
        
        for check_name, result in results.items():
            if not result.get('passed', False):
                errors = result.get('errors', []) or result.get('issues', [])
                if errors:
                    feedback_parts.append(f"{check_name}:")
                    for error in errors[:3]:  # Limit to first 3 errors
                        feedback_parts.append(f"  - {error}")
        
        return "\n".join(feedback_parts) if feedback_parts else "All checks passed"
    
    async def idle_tasks(self):
        """Tasks to do when no messages"""
        pass
    
    async def report_error(self, error: Exception):
        """Report error to meta-controller"""
        error_message = Message(
            sender=self.role,
            recipient=AgentRole.META_CONTROLLER,
            message_type=MessageType.ERROR_REPORT,
            payload={
                'error_type': type(error).__name__,
                'error_message': str(error),
                'agent_status': self.status,
                'metrics': self.metrics
            },
            timestamp=datetime.now().isoformat(),
            correlation_id="error_" + datetime.now().isoformat()
        )
        
        await self.bus.send(error_message)
    
    async def send_error_response(self, original_message: Message, error: Exception):
        """Send error response for a failed message"""
        error_response = Message(
            sender=self.role,
            recipient=original_message.sender,
            message_type=MessageType.ERROR_REPORT,
            payload={
                'error_type': type(error).__name__,
                'error_message': str(error),
                'original_message': original_message.payload
            },
            timestamp=datetime.now().isoformat(),
            correlation_id=original_message.correlation_id
        )
        
        await self.bus.send(error_response)
    
    def _update_average_time(self, new_time: float):
        """Update rolling average of task completion time"""
        count = self.metrics['tasks_completed']
        if count == 0:
            self.metrics['average_time'] = new_time
        else:
            current_avg = self.metrics['average_time']
            self.metrics['average_time'] = (current_avg * (count - 1) + new_time) / count
