"""
Module: optimizer_agent
Purpose: Optimizes code performance (MVP: Mock implementation - returns code unchanged)
Dependencies: asyncio, logging, agents.protocol, memory.state_manager
Author: Autonomous Agent System
Created: 2025-12-25
"""

import asyncio
from typing import Dict, Optional
from datetime import datetime
import logging

from agents.protocol import MessageBus, Message, MessageType, AgentRole
from memory.state_manager import StateManager

logger = logging.getLogger(__name__)


class OptimizerAgent:
    """
    Optimizer Agent - MVP Mock Implementation
    
    Responsibilities:
    - Accept optimization requests
    - Return code unchanged (mock for MVP)
    - Report mock improvement metrics
    
    Message Types Handled:
    - OPTIMIZATION_REQUEST
    - CRITICAL_FAILURE
    """
    
    def __init__(self, message_bus: MessageBus, state_manager: StateManager, **kwargs):
        self.bus = message_bus
        self.state = state_manager
        self.role = AgentRole.OPTIMIZER
        
        # Agent-specific state
        self.status = "initializing"
        self.task_queue = []
        self.metrics = {
            'tasks_completed': 0,
            'tasks_failed': 0,
            'average_time': 0.0
        }
        
        # Extract any additional config
        self.config = kwargs
        
        logger.info(f"{self.role.value} initialized (MVP mode)")
    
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
            if message.message_type == MessageType.OPTIMIZATION_REQUEST:
                await self.handle_optimization_request(message)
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
    
    async def handle_optimization_request(self, message: Message):
        """
        Handle optimization request - MVP: Return code unchanged with mock metrics
        
        Args:
            message: Optimization request message
            
        Returns:
            None (sends response message)
        """
        logger.info(f"{self.role.value} optimizing code (MVP: mock optimization)")
        
        code = message.payload.get('code', '')
        spec = message.payload.get('specification', {})
        
        # MVP: Return code unchanged, but report mock improvement
        optimized_code = code  # No changes in MVP
        
        # Mock metrics
        metrics_before = {
            'execution_time': 1.0,
            'memory_peak': 1024,
            'memory_current': 512,
            'code_size': len(code),
            'lines': len(code.split('\n')) if code else 0
        }
        
        metrics_after = {
            'execution_time': 0.95,  # Mock 5% improvement
            'memory_peak': 972,  # Mock 5% improvement
            'memory_current': 486,
            'code_size': len(optimized_code),
            'lines': len(optimized_code.split('\n')) if optimized_code else 0
        }
        
        improvement_ratio = 0.05  # Mock 5% improvement
        
        # Send response
        response = Message(
            sender=self.role,
            recipient=message.sender,  # Reply to sender
            message_type=MessageType.OPTIMIZATION_RESPONSE,
            payload={
                'original_code': code,
                'optimized_code': optimized_code,
                'metrics_before': metrics_before,
                'metrics_after': metrics_after,
                'improvement_ratio': improvement_ratio,
                'optimizations_applied': ['mock_optimization']  # MVP: mock
            },
            timestamp=datetime.now().isoformat(),
            correlation_id=message.correlation_id
        )
        
        await self.bus.send(response)
        logger.info(f"{self.role.value} optimization complete (mock: {improvement_ratio:.1%} improvement)")
    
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
