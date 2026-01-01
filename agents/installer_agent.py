"""
Module: installer_agent
Purpose: Self-provisioning agent that installs missing dependencies and models
Dependencies: asyncio, subprocess, shutil, logging, pathlib
Author: Autonomous Agent System
Created: 2025-12-25 (V3 - Total System Autonomy)
"""

import asyncio
import subprocess
import shutil
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

from agents.protocol import MessageBus, Message, MessageType, AgentRole
from memory.state_manager import StateManager

logger = logging.getLogger(__name__)


class InstallerAgent:
    """
    Installer Agent - Self-provisioning for missing dependencies and models.
    
    V3 Features:
    - Checks for required tools (ruff, mypy, pylint) in PATH
    - Installs missing Python packages via pip
    - Pulls missing Ollama models
    - Environment awareness and auto-fix
    
    Responsibilities:
    - Accept installation requests
    - Check for missing dependencies
    - Install packages/models automatically
    - Report installation status
    """
    
    def __init__(self, message_bus: MessageBus, state_manager: StateManager, **kwargs):
        """
        Initialize the InstallerAgent.
        
        Args:
            message_bus: The central message bus for inter-agent communication
            state_manager: The system's state manager
            **kwargs: Additional configuration parameters
        """
        self.bus = message_bus
        self.state = state_manager
        self.role = AgentRole.INSTALLER if hasattr(AgentRole, 'INSTALLER') else AgentRole.META_CONTROLLER
        
        # Agent-specific state
        self.status = "initializing"
        self.metrics = {
            'installations_completed': 0,
            'installations_failed': 0,
            'dependencies_checked': 0
        }
        
        self.config = kwargs
        self.required_tools = ['ruff', 'mypy', 'pylint', 'python', 'pip']
        self.required_packages = ['ruff', 'mypy', 'pylint', 'openai', 'python-dotenv']
        
        logger.info(f"{self.role.value if hasattr(self.role, 'value') else 'Installer'} initialized")
    
    async def run(self):
        """Main agent loop - runs forever"""
        self.status = "idle"
        logger.info("InstallerAgent entering main loop")
        
        # Perform initial environment check
        await self.check_environment()
        
        while True:
            try:
                # Wait for message with timeout
                message = await asyncio.wait_for(
                    self.bus.receive(self.role, timeout=30.0),
                    timeout=30.0
                )
                
                if message is None:
                    # Periodic environment check
                    await self.check_environment()
                    await asyncio.sleep(60)  # Check every minute
                    continue
                
                self.status = "working"
                await self.handle_message(message)
                self.status = "idle"
                
            except asyncio.TimeoutError:
                # Periodic check
                await self.check_environment()
                await asyncio.sleep(60)
            
            except Exception as e:
                logger.error(f"InstallerAgent error: {e}", exc_info=True)
                self.status = "error"
                await self.report_error(e)
                self.status = "idle"
    
    async def check_environment(self):
        """
        Check environment for required tools and install missing ones.
        
        This is called periodically to ensure the system has all dependencies.
        """
        logger.debug("Checking environment for required tools...")
        
        missing_tools = []
        for tool in self.required_tools:
            if not shutil.which(tool):
                missing_tools.append(tool)
                logger.warning(f"Missing tool: {tool}")
        
        if missing_tools:
            logger.info(f"Installing missing tools: {missing_tools}")
            for tool in missing_tools:
                if tool in ['ruff', 'mypy', 'pylint']:
                    await self.install_python_package(tool)
        
        # Check Python packages
        await self.check_python_packages()
        
        self.metrics['dependencies_checked'] += 1
    
    async def check_python_packages(self):
        """Check if required Python packages are installed"""
        import importlib
        
        missing_packages = []
        for package in self.required_packages:
            # Map package names to import names
            import_name = package.replace('-', '_')
            if package == 'python-dotenv':
                import_name = 'dotenv'
            
            try:
                importlib.import_module(import_name)
            except ImportError:
                missing_packages.append(package)
                logger.warning(f"Missing Python package: {package}")
        
        if missing_packages:
            logger.info(f"Installing missing packages: {missing_packages}")
            for package in missing_packages:
                await self.install_python_package(package)
    
    async def handle_message(self, message: Message):
        """
        Route message to appropriate handler.
        
        Args:
            message: The incoming message
        """
        logger.debug(f"InstallerAgent handling {message.message_type.value if hasattr(message.message_type, 'value') else message.message_type}")
        
        try:
            if message.message_type == MessageType.INSTALLATION_REQUEST:
                await self.handle_installation_request(message)
            else:
                logger.warning(f"Unknown message type: {message.message_type}")
        
        except Exception as e:
            self.metrics['installations_failed'] += 1
            logger.error(f"Handler error: {e}", exc_info=True)
            await self.send_error_response(message, e)
    
    async def handle_installation_request(self, message: Message):
        """
        Handle an installation request.
        
        Args:
            message: Installation request message
        """
        logger.info("InstallerAgent received installation request")
        
        request_type = message.payload.get('type', 'package')
        target = message.payload.get('target', '')
        
        success = False
        error_message = None
        
        try:
            if request_type == 'package':
                success = await self.install_python_package(target)
            elif request_type == 'ollama_model':
                success = await self.install_ollama_model(target)
            elif request_type == 'tool':
                success = await self.install_tool(target)
            else:
                error_message = f"Unknown installation type: {request_type}"
                logger.error(error_message)
            
            if success:
                self.metrics['installations_completed'] += 1
                logger.info(f"Successfully installed {request_type}: {target}")
            else:
                self.metrics['installations_failed'] += 1
                error_message = f"Failed to install {request_type}: {target}"
                logger.error(error_message)
        
        except Exception as e:
            self.metrics['installations_failed'] += 1
            error_message = str(e)
            logger.error(f"Installation error: {e}", exc_info=True)
        
        # Send response
        response = Message(
            sender=self.role,
            recipient=message.sender,
            message_type=MessageType.INSTALLATION_RESPONSE if hasattr(MessageType, 'INSTALLATION_RESPONSE') else MessageType.SYSTEM_STATE_UPDATE,
            payload={
                'success': success,
                'type': request_type,
                'target': target,
                'error_message': error_message
            },
            timestamp=datetime.now().isoformat(),
            correlation_id=message.correlation_id
        )
        
        await self.bus.send(response)
    
    async def install_python_package(self, package: str) -> bool:
        """
        Install a Python package using pip.
        
        Args:
            package: Package name to install
            
        Returns:
            True if installation succeeded, False otherwise
        """
        try:
            logger.info(f"Installing Python package: {package}")
            
            process = await asyncio.create_subprocess_exec(
                'pip', 'install', package,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=300)
            
            if process.returncode == 0:
                logger.info(f"Successfully installed {package}")
                return True
            else:
                logger.error(f"Failed to install {package}: {stderr.decode()}")
                return False
        
        except asyncio.TimeoutError:
            logger.error(f"Installation of {package} timed out")
            return False
        except Exception as e:
            logger.error(f"Error installing {package}: {e}")
            return False
    
    async def install_ollama_model(self, model: str) -> bool:
        """
        Pull an Ollama model.
        
        Args:
            model: Model name (e.g., 'qwen2.5:7b')
            
        Returns:
            True if installation succeeded, False otherwise
        """
        try:
            logger.info(f"Pulling Ollama model: {model}")
            
            process = await asyncio.create_subprocess_exec(
                'ollama', 'pull', model,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=600)
            
            if process.returncode == 0:
                logger.info(f"Successfully pulled Ollama model: {model}")
                return True
            else:
                logger.error(f"Failed to pull {model}: {stderr.decode()}")
                return False
        
        except FileNotFoundError:
            logger.error("Ollama not found in PATH. Install from https://ollama.ai")
            return False
        except asyncio.TimeoutError:
            logger.error(f"Pulling {model} timed out")
            return False
        except Exception as e:
            logger.error(f"Error pulling {model}: {e}")
            return False
    
    async def install_tool(self, tool: str) -> bool:
        """
        Install a system tool (platform-specific).
        
        Args:
            tool: Tool name
            
        Returns:
            True if installation succeeded, False otherwise
        """
        # This is platform-specific and may require admin rights
        logger.warning(f"Tool installation not fully implemented for: {tool}")
        logger.info(f"Please install {tool} manually or via package manager")
        return False
    
    async def report_error(self, error: Exception):
        """
        Report error to meta-controller.
        
        Args:
            error: The exception to report
        """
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
        """
        Send error response for a failed message.
        
        Args:
            original_message: The message that caused the error
            error: The exception that occurred
        """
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






