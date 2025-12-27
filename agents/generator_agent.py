"""
Module: generator_agent
Purpose: Generates new code based on specifications using Groq/Ollama (multi-LLM)
Dependencies: asyncio, logging, re, json, agents.protocol, memory.state_manager, core.llm_client, core.memory
Author: Autonomous Agent System
Created: 2025-12-25
Updated: 2025-12-25 (V2 - Multi-LLM support)
"""

import asyncio
from datetime import datetime
from typing import Dict, Any, Optional
import re
import json
import logging

from agents.protocol import MessageBus, Message, MessageType, AgentRole
from memory.state_manager import StateManager
from core.llm_client import LLMClient
from core.memory import LessonsLearned

logger = logging.getLogger(__name__)


class GeneratorAgent:
    """
    Generator Agent - Generates code using Groq/Ollama (multi-LLM support)
    
    Responsibilities:
    - Accept code generation requests
    - Use Groq (primary) or Ollama (secondary) to generate code
    - Inject lessons learned from previous failures
    - Return structured code responses
    
    Message Types Handled:
    - CODE_GENERATION_REQUEST
    - CRITICAL_FAILURE
    """
    
    def __init__(self, message_bus: MessageBus, state_manager: StateManager, 
                 llm_client: Optional[LLMClient] = None, lessons_learned: Optional[LessonsLearned] = None,
                 **kwargs):
        """
        Initialize Generator Agent.
        
        Args:
            message_bus: Message bus for communication
            state_manager: State manager for persistence
            llm_client: LLM client (created if not provided)
            lessons_learned: Lessons learned manager (created if not provided)
            **kwargs: Additional configuration
        """
        self.bus = message_bus
        self.state = state_manager
        self.role = AgentRole.GENERATOR
        
        # Initialize LLM client
        if llm_client is None:
            provider = kwargs.get('provider')  # Allow override
            self.llm_client = LLMClient(provider=provider)
        else:
            self.llm_client = llm_client
        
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
            'average_time': 0.0
        }
        
        # Extract any additional config
        self.config = kwargs
        self.max_tokens = kwargs.get('max_tokens', 4000)
        self.retry_attempts = kwargs.get('retry_attempts', 3)
        self.temperature = kwargs.get('temperature', 0.7)
        
        logger.info(f"{self.role.value} initialized with {self.llm_client.provider.value}")
        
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
            if message.message_type == MessageType.CODE_GENERATION_REQUEST:
                await self.handle_generation_request(message)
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
    
    async def handle_generation_request(self, message: Message):
        """
        Generate code based on specification with lessons learned injection.
        
        Args:
            message: Code generation request message
            
        Returns:
            None (sends response message)
        """
        logger.info(f"{self.role.value} generating code")
        
        spec = message.payload.get('specification', {})
        target = spec.get('target_component', 'unknown')
        logger.debug(f"Target component: {target}")
        
        try:
            # Build prompt with lessons learned context
            prompt = self.build_generation_prompt(spec)
            
            # Call LLM with exponential backoff
            generated_code = await self.call_llm_with_retry(prompt)
            
            if not generated_code:
                raise Exception("Failed to generate code from LLM")
            
            # Extract code blocks if present
            code = self.extract_code_from_response(generated_code)
            
            # Send back to Meta-Controller
            response_message = Message(
                sender=self.role,
                recipient=message.sender,  # Reply to sender
                message_type=MessageType.CODE_GENERATION_RESPONSE,
                payload={
                    'code': code,
                    'specification': spec,
                    'metadata': {
                        'generation_time': datetime.now().isoformat(),
                        'code_length': len(code),
                        'lines': len(code.split('\n')),
                        'provider': self.llm_client.provider.value
                    }
                },
                timestamp=datetime.now().isoformat(),
                correlation_id=message.correlation_id
            )
            
            await self.bus.send(response_message)
            logger.info(f"{self.role.value} code generation completed ({len(code)} chars, {len(code.split(chr(10)))} lines)")
            
        except Exception as e:
            logger.error(f"{self.role.value} error generating code: {e}", exc_info=True)
            await self.send_error_response(message, e)
    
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
    
    def build_generation_prompt(self, spec: Dict[str, Any]) -> str:
        """
        Create detailed prompt for code generation with lessons learned.
        
        Args:
            spec: Specification dictionary
            
        Returns:
            Formatted prompt string for LLM
        """
        target = spec.get('target_component', 'unknown')
        improvement_type = spec.get('improvement_type', 'optimization')
        plan = spec.get('implementation_plan', 'No plan provided')
        requirements = spec.get('requirements', {})
        
        # Get lessons learned context
        lessons_context = self.lessons_learned.build_context_prompt(max_failures=3)
        
        # Build main prompt
        main_prompt = f"""Generate production-ready Python code for the following specification:

Component: {target}
Purpose: {improvement_type}
Requirements:
{json.dumps(requirements, indent=2) if isinstance(requirements, dict) else requirements}

Implementation Plan:
{plan if isinstance(plan, str) else json.dumps(plan, indent=2)}

The code MUST:
1. Include comprehensive type hints (Python 3.9+)
2. Have detailed docstrings following Google style
3. Include robust error handling with try-except blocks
4. Be optimized for performance where applicable
5. Follow PEP 8 style guidelines strictly
6. Include inline comments for complex logic
7. Be fully functional and ready to use
8. Include necessary imports at the top

Return ONLY the code, wrapped in ```python code blocks. No explanations outside the code blocks."""
        
        # Prepend lessons learned if available
        if lessons_context:
            full_prompt = f"{lessons_context}\n\n{main_prompt}"
        else:
            full_prompt = main_prompt
        
        return full_prompt
    
    async def call_llm_with_retry(self, prompt: str) -> Optional[str]:
        """
        Call LLM with exponential backoff retry logic.
        
        Args:
            prompt: Prompt string for LLM
            
        Returns:
            Generated code text or None if failed
            
        Raises:
            Exception: If all retry attempts fail
        """
        max_retries = self.retry_attempts
        
        for attempt in range(max_retries):
            try:
                response = await self.llm_client.generate(
                    prompt=prompt,
                    max_tokens=self.max_tokens,
                    temperature=self.temperature
                )
                
                if response:
                    return response
                else:
                    raise Exception("Empty response from LLM")
                    
            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.warning(f"LLM call failed (attempt {attempt + 1}/{max_retries}), retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"LLM call failed after {max_retries} attempts: {e}")
                    raise
        
        return None
    
    def extract_code_from_response(self, response_text: str) -> str:
        """
        Extract Python code from LLM response.
        
        Args:
            response_text: Raw response from LLM
            
        Returns:
            Extracted Python code
        """
        # Look for code blocks
        code_block_pattern = r'```(?:python)?\s*\n(.*?)```'
        matches = re.findall(code_block_pattern, response_text, re.DOTALL)
        
        if matches:
            # Return the first (and usually only) code block
            return matches[0].strip()
        
        # If no code blocks, assume the entire response is code
        # Remove any leading/trailing whitespace
        return response_text.strip()
