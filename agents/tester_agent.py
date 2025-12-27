"""
Module: tester_agent
Purpose: Sandboxed code execution and testing
Dependencies: asyncio, logging, subprocess, tempfile, pathlib, agents.protocol, memory.state_manager
Author: Autonomous Agent System
Created: 2025-12-25
Updated: 2025-12-25 (V2 - Sandboxed execution)
"""

import asyncio
from typing import Dict, Optional, Any
from datetime import datetime
import logging
import subprocess
import tempfile
import os
import shutil
from pathlib import Path

from agents.protocol import MessageBus, Message, MessageType, AgentRole
from memory.state_manager import StateManager

logger = logging.getLogger(__name__)


class TesterAgent:
    """
    Tester Agent - Sandboxed Code Execution
    
    Responsibilities:
    - Accept test requests
    - Execute code in isolated temp directory
    - Capture stdout/stderr with timeout
    - Prevent infinite loops and resource exhaustion
    - Report execution results
    
    Message Types Handled:
    - TEST_REQUEST
    - CRITICAL_FAILURE
    """
    
    def __init__(self, message_bus: MessageBus, state_manager: StateManager, **kwargs):
        """
        Initialize Tester Agent.
        
        Args:
            message_bus: Message bus for communication
            state_manager: State manager for persistence
            **kwargs: Additional configuration
        """
        self.bus = message_bus
        self.state = state_manager
        self.role = AgentRole.TESTER
        
        # Agent-specific state
        self.status = "initializing"
        self.task_queue = []
        self.metrics = {
            'tasks_completed': 0,
            'tasks_failed': 0,
            'average_time': 0.0,
            'executions_passed': 0,
            'executions_failed': 0
        }
        
        # Extract any additional config
        self.config = kwargs
        self.test_timeout = kwargs.get('test_timeout', 30)  # seconds
        self.min_coverage = kwargs.get('min_coverage', 80)  # percent
        
        logger.info(f"{self.role.value} initialized (Sandboxed execution mode)")
        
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
            if message.message_type == MessageType.TEST_REQUEST:
                await self.handle_test_request(message)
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
    
    async def handle_test_request(self, message: Message):
        """
        Handle test request with sandboxed execution.
        
        Args:
            message: Test request message
            
        Returns:
            None (sends response message)
        """
        logger.info(f"{self.role.value} executing code in sandbox")
        
        code = message.payload.get('code', '')
        spec = message.payload.get('specification', {})
        
        if not code:
            # Empty code fails immediately
            response = Message(
                sender=self.role,
                recipient=message.sender,
                message_type=MessageType.TEST_RESPONSE,
                payload={
                    'passed': False,
                    'test_count': 0,
                    'passed_count': 0,
                    'failed_count': 0,
                    'coverage': 0.0,
                    'details': {'error': 'Code is empty'}
                },
                timestamp=datetime.now().isoformat(),
                correlation_id=message.correlation_id
            )
            await self.bus.send(response)
            return
        
        # Execute code in sandbox
        execution_result = await self.execute_in_sandbox(code)
        
        # Determine if tests passed
        passed = execution_result['success'] and execution_result.get('returncode', 1) == 0
        
        if passed:
            self.metrics['executions_passed'] += 1
        else:
            self.metrics['executions_failed'] += 1
        
        logger.info(f"{self.role.value} execution {'PASSED' if passed else 'FAILED'}")
        
        # Build response
        response = Message(
            sender=self.role,
            recipient=message.sender,
            message_type=MessageType.TEST_RESPONSE,
            payload={
                'passed': passed,
                'test_count': 1,  # Single execution test
                'passed_count': 1 if passed else 0,
                'failed_count': 0 if passed else 1,
                'coverage': 0.0,  # Coverage not calculated in sandbox
                'details': {
                    'stdout': execution_result.get('stdout', ''),
                    'stderr': execution_result.get('stderr', ''),
                    'returncode': execution_result.get('returncode', 1),
                    'execution_time': execution_result.get('execution_time', 0.0),
                    'timeout': execution_result.get('timeout', False)
                }
            },
            timestamp=datetime.now().isoformat(),
            correlation_id=message.correlation_id
        )
        
        await self.bus.send(response)
    
    async def execute_in_sandbox(self, code: str) -> Dict[str, Any]:
        """
        Execute code in isolated sandbox directory.
        
        Process:
        1. Create isolated temp directory
        2. Write code to file
        3. Run with subprocess and timeout
        4. Capture stdout/stderr
        5. Clean up temp directory
        
        Args:
            code: Python code to execute
            
        Returns:
            Dictionary with execution results
        """
        sandbox_dir = None
        
        try:
            # Create isolated sandbox directory
            sandbox_dir = tempfile.mkdtemp(prefix='swarm_sandbox_')
            sandbox_path = Path(sandbox_dir)
            
            # Write code to file
            code_file = sandbox_path / 'code.py'
            with open(code_file, 'w', encoding='utf-8') as f:
                f.write(code)
            
            logger.debug(f"Executing code in sandbox: {sandbox_dir}")
            
            # Execute with timeout
            start_time = datetime.now()
            
            try:
                result = subprocess.run(
                    ['python', str(code_file)],
                    cwd=sandbox_dir,
                    capture_output=True,
                    text=True,
                    timeout=self.test_timeout,
                    env={**os.environ, 'PYTHONPATH': sandbox_dir}  # Isolated Python path
                )
                
                execution_time = (datetime.now() - start_time).total_seconds()
                
                return {
                    'success': True,
                    'returncode': result.returncode,
                    'stdout': result.stdout,
                    'stderr': result.stderr,
                    'execution_time': execution_time,
                    'timeout': False
                }
                
            except subprocess.TimeoutExpired:
                execution_time = (datetime.now() - start_time).total_seconds()
                logger.warning(f"Code execution timed out after {self.test_timeout}s")
                
                return {
                    'success': False,
                    'returncode': -1,
                    'stdout': '',
                    'stderr': f'Execution timed out after {self.test_timeout} seconds',
                    'execution_time': execution_time,
                    'timeout': True
                }
            
            except Exception as e:
                execution_time = (datetime.now() - start_time).total_seconds()
                logger.error(f"Code execution failed: {e}")
                
                return {
                    'success': False,
                    'returncode': -1,
                    'stdout': '',
                    'stderr': str(e),
                    'execution_time': execution_time,
                    'timeout': False
                }
        
        finally:
            # Clean up sandbox directory
            if sandbox_dir and os.path.exists(sandbox_dir):
                try:
                    shutil.rmtree(sandbox_dir)
                    logger.debug(f"Cleaned up sandbox: {sandbox_dir}")
                except Exception as e:
                    logger.warning(f"Failed to clean up sandbox {sandbox_dir}: {e}")
    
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
