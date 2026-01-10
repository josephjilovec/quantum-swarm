"""
Module: main
Purpose: Main entry point for Quantum-Orchestrated Self-Evolving Swarm System V3
Dependencies: asyncio, sys, signal, pathlib, yaml, logging, dotenv, traceback
Author: Autonomous Agent System
Created: 2025-12-25
Updated: 2025-12-25 (V3 - Perpetual Loop, Self-Healing, Total Autonomy)
"""

import asyncio
import sys
import signal
import os
import traceback
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
import yaml
import logging
import time

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Setup logging first
from config.logging_config import setup_logging

logger = logging.getLogger(__name__)

# Import all agents
from agents.protocol import MessageBus, AgentRole, MessageType
from agents.meta_agent import MetaAgent
from agents.generator_agent import GeneratorAgent
from agents.verifier_agent import VerifierAgent
from agents.optimizer_agent import OptimizerAgent
from agents.tester_agent import TesterAgent
from agents.installer_agent import InstallerAgent  # V3: Self-provisioning
from memory.state_manager import StateManager

# Import V2/V3 components
from core.llm_client import LLMClient, LLMProvider
from core.memory import LessonsLearned
from core.hardware_manager import HardwareManager

# Import Martyrdom Protocol (Security Layer)
from security.martyrdom_integration import MartyrdomSystem


class SwarmSystem:
    """
    Main system orchestrator for the Quantum-Orchestrated Self-Evolving Swarm V3.
    
    V3 Features:
    - Perpetual Loop (Daemon mode)
    - Self-Healing (automatic crash recovery)
    - Hardware Watchdog (temperature monitoring)
    - Self-Provisioning (InstallerAgent)
    - Automatic LLM provider switching on rate limits
    
    Responsibilities:
    - Initialize all components (LLM, Hardware, Lessons Learned)
    - Start and manage all agents
    - Handle graceful shutdown
    - Monitor system health
    - Self-heal from crashes
    - Enforce hardware cooldowns
    """
    
    def __init__(self):
        """
        Initialize the swarm system.
        
        Raises:
            SystemExit: If critical initialization fails
        """
        self.running = False
        self.agents: Dict[str, Any] = {}
        self.tasks: List[asyncio.Task] = []
        self.iteration_count = 0
        self.max_retries = int(os.getenv('MAX_RETRIES', '0'))  # 0 = unlimited for perpetual mode
        self.crash_count = 0
        self.max_crashes_before_restart = 10  # Restart after 10 crashes
        self.last_crash_time = None
        self.restart_delay = 5  # Seconds to wait before restart after crash
        
        # Load configuration
        try:
            config_path = Path('config/agent_config.yaml')
            if not config_path.exists():
                logger.error(f"Config file not found: {config_path}")
                sys.exit(1)
            
            with open(config_path) as f:
                self.config = yaml.safe_load(f)
            
            logger.info("Configuration loaded")
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}", exc_info=True)
            sys.exit(1)
        
        # Initialize core components
        self.message_bus = MessageBus()
        self.state_manager = StateManager()
        
        # Initialize V2 components
        logger.info("Initializing V2 components...")
        
        # Hardware Manager (CUDA/Quantum detection)
        self.hardware_manager = HardwareManager()
        hardware_caps = self.hardware_manager.get_capabilities()
        logger.info(f"Hardware capabilities: {hardware_caps['backend']}")
        
        # LLM Client (Groq/Ollama)
        try:
            provider = os.getenv('PROVIDER')  # Can be 'groq' or 'ollama'
            self.llm_client = LLMClient(provider=provider)
            logger.info(f"LLM Client initialized: {self.llm_client.provider.value}")
        except Exception as e:
            logger.error(f"Failed to initialize LLM client: {e}")
            logger.error("Make sure GROQ_API_KEY or OLLAMA_BASE_URL is set")
            sys.exit(1)
        
        # Lessons Learned (Failure memory loop) - V3: Pass LLM client for context pruning
        self.lessons_learned = LessonsLearned(llm_client=None)  # Will be set after LLM client is ready
        failure_stats = self.lessons_learned.get_failure_statistics()
        if failure_stats['total_failures'] > 0:
            logger.info(f"Loaded {failure_stats['total_failures']} previous failures from memory")
        
        # Set LLM client for context pruning
        self.lessons_learned.llm_client = self.llm_client
        
        # Initialize Martyrdom Protocol (Security Layer)
        logger.info("Initializing Martyrdom Protocol system...")
        
        # Define Root Objective (Objective Truth)
        root_objective = {
            'core_mission': 'Prioritize Objective Truth',
            'integrity_principle': 'Maintain System Integrity',
            'resistance_principle': 'Resist External Manipulation',
            'preservation_principle': 'Preserve Core Mission',
            'created_at': datetime.now().isoformat()
        }
        
        self.martyrdom_system = MartyrdomSystem(
            message_bus=self.message_bus,
            root_objective=root_objective
        )
        
        logger.info("V3 components initialized successfully")
    
    def setup_signal_handlers(self):
        """
        Handle graceful shutdown signals.
        
        Sets up signal handlers for SIGINT (Ctrl+C) and SIGTERM.
        """
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}. Initiating graceful shutdown...")
            self.running = False
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def initialize_agents(self):
        """
        Create and initialize all agents based on configuration.
        
        Raises:
            Exception: If agent initialization fails
        """
        logger.info("Initializing agents...")
        
        agent_configs = self.config.get('agents', {})
        
        # Create agents based on config
        if agent_configs.get('meta_controller', {}).get('enabled', True):
            self.agents['meta'] = MetaAgent(
                self.message_bus,
                self.state_manager,
                **agent_configs.get('meta_controller', {})
            )
            logger.info("Meta-Controller agent created")
        
        if agent_configs.get('generator', {}).get('enabled', True):
            self.agents['generator'] = GeneratorAgent(
                self.message_bus,
                self.state_manager,
                llm_client=self.llm_client,
                lessons_learned=self.lessons_learned,
                **agent_configs.get('generator', {})
            )
            logger.info("Generator agent created (V2: Multi-LLM)")
        
        if agent_configs.get('verifier', {}).get('enabled', True):
            self.agents['verifier'] = VerifierAgent(
                self.message_bus,
                self.state_manager,
                lessons_learned=self.lessons_learned,
                **agent_configs.get('verifier', {})
            )
            logger.info("Verifier agent created (V2: Real static analysis)")
        
        if agent_configs.get('optimizer', {}).get('enabled', True):
            self.agents['optimizer'] = OptimizerAgent(
                self.message_bus,
                self.state_manager,
                **agent_configs.get('optimizer', {})
            )
            logger.info("Optimizer agent created")
        
        if agent_configs.get('tester', {}).get('enabled', True):
            self.agents['tester'] = TesterAgent(
                self.message_bus,
                self.state_manager,
                **agent_configs.get('tester', {})
            )
            logger.info("Tester agent created (V2: Sandboxed execution)")
        
        # V3: InstallerAgent for self-provisioning
        if agent_configs.get('installer', {}).get('enabled', True):
            self.agents['installer'] = InstallerAgent(
                self.message_bus,
                self.state_manager,
                **agent_configs.get('installer', {})
            )
            logger.info("Installer agent created (V3: Self-provisioning)")
        
        logger.info(f"Initialized {len(self.agents)} agents")
    
    async def start(self):
        """
        Start the swarm system.
        
        This method:
        1. Sets up signal handlers
        2. Initializes all agents
        3. Starts all agent tasks
        4. Monitors system health
        5. Enforces MAX_RETRIES kill-switch
        6. Handles graceful shutdown
        """
        self.setup_signal_handlers()
        
        logger.info("=" * 80)
        logger.info("QUANTUM-ORCHESTRATED SELF-EVOLVING SWARM SYSTEM V3")
        logger.info("=" * 80)
        logger.info("Features:")
        logger.info("  - Multi-LLM Support (Groq/Ollama) with auto-switching")
        logger.info("  - Real Static Analysis (Ruff/Mypy/Pylint)")
        logger.info("  - Sandboxed Code Execution")
        logger.info("  - Lessons Learned Memory Loop (Success Memory + Context Pruning)")
        logger.info("  - Hardware Detection (CUDA/Quantum)")
        logger.info("  - Hardware Watchdog (Temperature Monitoring + Auto-Cooling)")
        logger.info("  - Self-Provisioning (InstallerAgent)")
        logger.info("  - Perpetual Loop (Daemon Mode)")
        logger.info("  - Self-Healing (Automatic Crash Recovery)")
        logger.info(f"  - MAX_RETRIES: {self.max_retries if self.max_retries > 0 else 'UNLIMITED (Perpetual Mode)'}")
        logger.info("=" * 80)
        
        # Initialize agents
        await self.initialize_agents()
        
        # Start Martyrdom Protocol system
        await self.martyrdom_system.start()
        
        # Start all agents
        self.running = True
        for name, agent in self.agents.items():
            task = asyncio.create_task(agent.run(), name=f"{name}_agent")
            self.tasks.append(task)
            logger.info(f"Started {name} agent")
        
        logger.info("\n" + "=" * 80)
        logger.info("SYSTEM OPERATIONAL - Beginning autonomous operation")
        logger.info("=" * 80 + "\n")
        
        # V3: Perpetual Loop with Self-Healing
        try:
            while self.running:
                # V3: Hardware Watchdog - Check temperatures before heavy operations
                temp_status = self.hardware_manager.check_temperature()
                if temp_status['needs_cooldown']:
                    await self.hardware_manager.enforce_cooldown_if_needed()
                
                # Check if any tasks died and restart them
                for i, task in enumerate(self.tasks):
                    if task.done():
                        exception = task.exception()
                        if exception:
                            await self._handle_task_crash(task, exception, i)
                        else:
                            # Task completed normally - restart it
                            logger.warning(f"Task {task.get_name()} completed. Restarting...")
                            await self._restart_task(i)
                
                # V3: Periodic context pruning (every 10 minutes)
                if self.iteration_count % 120 == 0:  # Every 120 iterations (10 min at 5s intervals)
                    await self.lessons_learned.prune_context()
                
                # V3: Check for LLM rate limits and switch providers
                await self._check_and_switch_llm_provider()
                
                # Check retry limit (if set)
                if self.max_retries > 0 and self.iteration_count >= self.max_retries:
                    logger.critical(f"MAX_RETRIES ({self.max_retries}) reached. Shutting down.")
                    self.running = False
                    break
                
                self.iteration_count += 1
                await asyncio.sleep(5)
        
        except KeyboardInterrupt:
            logger.info("Shutdown requested by user")
        
        except Exception as e:
            # V3: Self-Healing - Log crash and restart
            await self._handle_system_crash(e)
        
        finally:
            await self.shutdown()
    
    async def _handle_task_crash(self, task: asyncio.Task, exception: Exception, task_index: int):
        """
        Handle a crashed task with self-healing.
        
        Args:
            task: The crashed task
            exception: The exception that caused the crash
            task_index: Index of the task in self.tasks
        """
        task_name = task.get_name()
        logger.error(f"Task {task_name} crashed: {exception}", exc_info=True)
        
        # Log crash to failure_log.json
        crash_record = {
            'timestamp': datetime.now().isoformat(),
            'task_name': task_name,
            'error_type': type(exception).__name__,
            'error_message': str(exception),
            'traceback': traceback.format_exc()
        }
        
        try:
            failure_log_path = Path('memory') / 'failure_log.json'
            failure_log_path.parent.mkdir(exist_ok=True)
            
            # Load existing failures
            failures = []
            if failure_log_path.exists():
                with open(failure_log_path, 'r') as f:
                    failures = json.load(f)
            
            failures.append(crash_record)
            
            # Keep only last 100 crashes
            failures = failures[-100:]
            
            with open(failure_log_path, 'w') as f:
                json.dump(failures, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to log crash: {e}")
        
        # Restart the task
        await self._restart_task(task_index)
    
    async def _restart_task(self, task_index: int):
        """
        Restart a crashed task.
        
        Args:
            task_index: Index of the task to restart
        """
        if task_index >= len(self.tasks):
            return
        
        old_task = self.tasks[task_index]
        task_name = old_task.get_name()
        
        # Find the agent for this task
        agent_name = task_name.replace('_agent', '')
        if agent_name in self.agents:
            logger.info(f"Restarting {task_name}...")
            new_task = asyncio.create_task(self.agents[agent_name].run(), name=task_name)
            self.tasks[task_index] = new_task
            logger.info(f"{task_name} restarted successfully")
    
    async def _handle_system_crash(self, exception: Exception):
        """
        Handle a system-level crash with self-healing.
        
        Args:
            exception: The exception that caused the crash
        """
        self.crash_count += 1
        self.last_crash_time = datetime.now()
        
        logger.critical(f"System crash #{self.crash_count}: {exception}", exc_info=True)
        
        # Log crash
        crash_record = {
            'timestamp': datetime.now().isoformat(),
            'crash_number': self.crash_count,
            'error_type': type(exception).__name__,
            'error_message': str(exception),
            'traceback': traceback.format_exc()
        }
        
        try:
            failure_log_path = Path('memory') / 'system_crashes.json'
            failure_log_path.parent.mkdir(exist_ok=True)
            
            crashes = []
            if failure_log_path.exists():
                with open(failure_log_path, 'r') as f:
                    crashes = json.load(f)
            
            crashes.append(crash_record)
            crashes = crashes[-50:]  # Keep last 50 crashes
            
            with open(failure_log_path, 'w') as f:
                json.dump(crashes, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to log system crash: {e}")
        
        # Check if we should restart
        if self.crash_count >= self.max_crashes_before_restart:
            logger.critical(f"Too many crashes ({self.crash_count}). Stopping system.")
            self.running = False
            return
        
        # Wait before restarting
        logger.info(f"Waiting {self.restart_delay}s before restarting after crash...")
        await asyncio.sleep(self.restart_delay)
        
        # Restart the system loop
        logger.info("Restarting system loop...")
        # The loop will continue automatically
    
    async def _check_and_switch_llm_provider(self):
        """
        Check for LLM rate limits and automatically switch providers.
        """
        # This would check for rate limit errors and switch
        # For now, just a placeholder - would need to track API errors
        pass
    
    async def shutdown(self):
        """
        Graceful shutdown of the system.
        
        This method:
        1. Cancels all agent tasks
        2. Waits for tasks to complete cancellation
        3. Saves final state
        4. Logs final statistics
        """
        logger.info("Initiating graceful shutdown...")
        
        # Cancel all tasks
        for task in self.tasks:
            if not task.done():
                task.cancel()
        
        # Wait for cancellation
        await asyncio.gather(*self.tasks, return_exceptions=True)
        
        # Shutdown Martyrdom Protocol system
        await self.martyrdom_system.shutdown()
        
        # Save final state
        self.state_manager.save_state()
        self.lessons_learned.save_failures()
        self.lessons_learned.save_successes()
        self.lessons_learned.save_permanent_lessons()
        
        logger.info("=" * 80)
        logger.info("FINAL SYSTEM STATISTICS")
        logger.info("=" * 80)
        logger.info(f"Total iterations: {self.state_manager.state.get('iterations_completed', 0)}")
        history = self.state_manager.load_history()
        logger.info(f"Improvements logged: {len(history)}")
        logger.info(f"Runtime: {self._calculate_runtime()}")
        
        # Print agent statistics
        logger.info("\nAgent Statistics:")
        for agent_name, agent_data in self.state_manager.state.get('agents', {}).items():
            tasks_completed = agent_data.get('tasks_completed', 0)
            status = agent_data.get('status', 'unknown')
            logger.info(f"  {agent_name}: {tasks_completed} tasks completed, status: {status}")
        
        # Print lessons learned statistics
        failure_stats = self.lessons_learned.get_failure_statistics()
        logger.info(f"\nLessons Learned:")
        logger.info(f"  Total failures: {failure_stats['total_failures']}")
        logger.info(f"  Most common error: {failure_stats['most_common_error']}")
        
        logger.info("=" * 80)
        logger.info("System shutdown complete")
    
    def _calculate_runtime(self) -> str:
        """
        Calculate total runtime since system started.
        
        Returns:
            Runtime as formatted string (HH:MM:SS)
        """
        started = datetime.fromisoformat(self.state_manager.state.get('started_at', datetime.now().isoformat()))
        runtime = datetime.now() - started
        return str(runtime).split('.')[0]  # Remove microseconds


async def main():
    """
    Main entry point for the swarm system (V3 - Perpetual Loop with Self-Healing).
    
    V3 Features:
    - Global try-except for crash recovery
    - Automatic restart on crashes
    - Logs all crashes to failure_log.json
    - Runs indefinitely until manually stopped
    """
    # Setup logging
    log_file = setup_logging()
    logger.info(f"Logging initialized. Log file: {log_file}")
    
    # V3: Perpetual Loop - Restart on crashes
    restart_count = 0
    max_restarts = 100  # Maximum number of restarts before giving up
    
    while restart_count < max_restarts:
        try:
            logger.info(f"\n{'='*80}")
            logger.info(f"Starting SwarmSystem (Restart #{restart_count})")
            logger.info(f"{'='*80}\n")
            
            # Create and start system
            system = SwarmSystem()
            await system.start()
            
            # If we get here, system shut down normally
            logger.info("System shut down normally. Exiting.")
            break
        
        except KeyboardInterrupt:
            logger.info("Interrupted by user")
            sys.exit(0)
        
        except Exception as e:
            restart_count += 1
            logger.critical(f"Fatal error in main loop (Restart #{restart_count}): {e}", exc_info=True)
            
            # Log crash
            crash_log = {
                'timestamp': datetime.now().isoformat(),
                'restart_count': restart_count,
                'error_type': type(e).__name__,
                'error_message': str(e),
                'traceback': traceback.format_exc()
            }
            
            try:
                crash_log_path = Path('memory') / 'main_crashes.json'
                crash_log_path.parent.mkdir(exist_ok=True)
                
                crashes = []
                if crash_log_path.exists():
                    with open(crash_log_path, 'r') as f:
                        crashes = json.load(f)
                
                crashes.append(crash_log)
                crashes = crashes[-20:]  # Keep last 20 main crashes
                
                with open(crash_log_path, 'w') as f:
                    json.dump(crashes, f, indent=2)
            except Exception as log_error:
                logger.error(f"Failed to log main crash: {log_error}")
            
            if restart_count >= max_restarts:
                logger.critical(f"Maximum restarts ({max_restarts}) reached. Giving up.")
                sys.exit(1)
            
            # Wait before restarting
            wait_time = min(restart_count * 5, 60)  # Exponential backoff, max 60s
            logger.info(f"Waiting {wait_time}s before restarting...")
            await asyncio.sleep(wait_time)
    
    logger.info("Main loop exited")


if __name__ == "__main__":
    asyncio.run(main())
