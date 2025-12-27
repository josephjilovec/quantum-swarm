"""
Module: logging_config
Purpose: Configure comprehensive logging for the entire system
Dependencies: logging, sys, pathlib, datetime
Author: Autonomous Agent System
Created: 2025-12-25
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


def setup_logging(log_level: str = "INFO", log_dir: Optional[str] = None) -> Path:
    """
    Configure comprehensive logging for the entire system.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir: Directory for log files (default: logs/)
        
    Returns:
        Path to the main log file
        
    Raises:
        OSError: If log directory cannot be created
        
    Example:
        >>> log_file = setup_logging("INFO")
        >>> logging.info("System started")
    """
    try:
        # Create logs directory
        if log_dir is None:
            log_dir = Path("logs")
        else:
            log_dir = Path(log_dir)
        
        log_dir.mkdir(exist_ok=True, parents=True)
        
        # Create timestamped log file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = log_dir / f"swarm_{timestamp}.log"
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
        
        # Clear existing handlers
        root_logger.handlers.clear()
        
        # File handler - everything
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s | %(name)-25s | %(levelname)-8s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)
        
        # Console handler - INFO and above
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s | %(name)-25s | %(levelname)-8s | %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
        
        # Agent-specific loggers
        agents = ['meta', 'generator', 'verifier', 'optimizer', 'tester']
        for agent in agents:
            agent_logger = logging.getLogger(f'agents.{agent}_agent')
            agent_handler = logging.FileHandler(
                log_dir / f"{agent}_{timestamp}.log",
                encoding='utf-8'
            )
            agent_handler.setLevel(logging.DEBUG)
            agent_handler.setFormatter(file_formatter)
            agent_logger.addHandler(agent_handler)
            agent_logger.setLevel(logging.DEBUG)
        
        logging.info(f"Logging initialized. Log file: {log_file}")
        return log_file
        
    except Exception as e:
        print(f"CRITICAL: Failed to setup logging: {e}", file=sys.stderr)
        # Fallback to basic logging
        logging.basicConfig(level=logging.INFO)
        raise


