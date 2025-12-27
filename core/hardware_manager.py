"""
Module: hardware_manager
Purpose: Detect and manage hardware capabilities (CUDA, Quantum) with temperature monitoring
Dependencies: os, logging, typing, time, subprocess
Author: Autonomous Agent System
Created: 2025-12-25
Updated: 2025-12-25 (V3 - Hardware Watchdog with temperature monitoring)
"""

import os
import logging
import time
import subprocess
from typing import Dict, Any, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class ComputeBackend(Enum):
    """Available compute backends"""
    CPU = "cpu"
    CUDA = "cuda"
    QUANTUM = "quantum"


class HardwareManager:
    """
    Manages hardware detection, compute backend selection, and temperature monitoring.
    
    V3 Features:
    - CUDA/GPU detection
    - Temperature monitoring (CPU/GPU)
    - Auto-cooling with sleep periods
    - Hardware watchdog for overheating protection
    """
    
    def __init__(self):
        """Initialize hardware manager and detect capabilities"""
        self.cuda_available = self._detect_cuda()
        self.quantum_available = self._detect_quantum()
        self.backend = self._select_backend()
        
        # Temperature thresholds (Celsius)
        self.cpu_temp_threshold = 80.0  # Warning threshold
        self.cpu_temp_critical = 90.0    # Critical threshold - force cooldown
        self.gpu_temp_threshold = 85.0  # GPU warning
        self.gpu_temp_critical = 95.0   # GPU critical
        
        # Cooldown settings
        self.cooldown_active = False
        self.last_temp_check = 0
        self.temp_check_interval = 30  # Check every 30 seconds
        
        logger.info(f"Hardware Manager initialized:")
        logger.info(f"  CUDA Available: {self.cuda_available}")
        logger.info(f"  Quantum Available: {self.quantum_available}")
        logger.info(f"  Selected Backend: {self.backend.value}")
        logger.info(f"  Temperature Monitoring: Enabled")
    
    def _detect_cuda(self) -> bool:
        """
        Detect if CUDA is available.
        
        Returns:
            True if CUDA is available, False otherwise
        """
        try:
            import torch
            cuda_available = torch.cuda.is_available()
            if cuda_available:
                logger.info(f"CUDA detected: {torch.cuda.get_device_name(0)}")
            return cuda_available
        except ImportError:
            logger.debug("PyTorch not installed, CUDA detection skipped")
            return False
        except Exception as e:
            logger.warning(f"CUDA detection failed: {e}")
            return False
    
    def _detect_quantum(self) -> bool:
        """
        Detect if quantum computing resources are available.
        
        Currently checks for NVIDIA CUDA-Q or other quantum simulators.
        
        Returns:
            True if quantum resources are available, False otherwise
        """
        # Check for CUDA-Q
        try:
            import cudaq
            logger.info("NVIDIA CUDA-Q detected")
            return True
        except ImportError:
            pass
        
        # Check for Qiskit with quantum backends
        try:
            from qiskit import Aer
            # Check if quantum simulators are available
            backends = Aer.backends()
            if backends:
                logger.info(f"Qiskit quantum simulators available: {len(backends)}")
                return True
        except Exception:
            pass
        
        return False
    
    def _select_backend(self) -> ComputeBackend:
        """
        Select the best available compute backend.
        
        Priority:
        1. CUDA (if available)
        2. Quantum (if available)
        3. CPU (fallback)
        
        Returns:
            Selected ComputeBackend
        """
        if self.cuda_available:
            return ComputeBackend.CUDA
        elif self.quantum_available:
            return ComputeBackend.QUANTUM
        else:
            return ComputeBackend.CPU
    
    def get_ollama_config(self) -> Dict[str, Any]:
        """
        Get Ollama configuration based on hardware.
        
        If CUDA is available, suggests GPU-accelerated models.
        
        Returns:
            Dictionary with Ollama configuration
        """
        config = {
            'base_url': os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434/v1'),
            'use_gpu': self.cuda_available
        }
        
        if self.cuda_available:
            # Suggest GPU-accelerated models
            config['recommended_model'] = 'qwen2.5:7b'  # Good GPU performance
            config['gpu_layers'] = -1  # Use all GPU layers
            logger.info("Ollama configured for GPU acceleration")
        else:
            config['recommended_model'] = 'qwen2.5:7b'  # CPU fallback
            config['gpu_layers'] = 0
        
        return config
    
    def get_cuda_info(self) -> Optional[Dict[str, Any]]:
        """
        Get CUDA device information.
        
        Returns:
            Dictionary with CUDA info or None if not available
        """
        if not self.cuda_available:
            return None
        
        try:
            import torch
            return {
                'device_count': torch.cuda.device_count(),
                'device_name': torch.cuda.get_device_name(0),
                'device_capability': torch.cuda.get_device_capability(0),
                'memory_allocated': torch.cuda.memory_allocated(0),
                'memory_reserved': torch.cuda.memory_reserved(0)
            }
        except Exception as e:
            logger.error(f"Failed to get CUDA info: {e}")
            return None
    
    def get_cpu_temperature(self) -> Optional[float]:
        """
        Get current CPU temperature.
        
        Returns:
            CPU temperature in Celsius, or None if unavailable
        """
        try:
            # Windows: Use wmic
            if os.name == 'nt':
                result = subprocess.run(
                    ['wmic', 'cpu', 'get', 'Temperature', '/value'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    for line in result.stdout.split('\n'):
                        if 'Temperature=' in line:
                            temp_str = line.split('=')[1].strip()
                            if temp_str:
                                # WMI returns temperature in tenths of degrees Kelvin
                                temp_kelvin = int(temp_str) / 10.0
                                temp_celsius = temp_kelvin - 273.15
                                return temp_celsius
            
            # Linux: Read from /sys/class/thermal
            elif os.name == 'posix':
                thermal_paths = [
                    '/sys/class/thermal/thermal_zone0/temp',
                    '/sys/class/thermal/thermal_zone1/temp'
                ]
                for path in thermal_paths:
                    if os.path.exists(path):
                        with open(path, 'r') as f:
                            temp_millidegrees = int(f.read().strip())
                            temp_celsius = temp_millidegrees / 1000.0
                            return temp_celsius
        except Exception as e:
            logger.debug(f"Could not read CPU temperature: {e}")
        
        return None
    
    def get_gpu_temperature(self) -> Optional[float]:
        """
        Get current GPU temperature.
        
        Returns:
            GPU temperature in Celsius, or None if unavailable
        """
        if not self.cuda_available:
            return None
        
        try:
            import torch
            if torch.cuda.is_available():
                # PyTorch doesn't directly expose temperature, but we can check memory usage
                # For actual temperature, would need nvidia-smi
                result = subprocess.run(
                    ['nvidia-smi', '--query-gpu=temperature.gpu', '--format=csv,noheader,nounits'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    temp_str = result.stdout.strip()
                    if temp_str:
                        return float(temp_str)
        except Exception as e:
            logger.debug(f"Could not read GPU temperature: {e}")
        
        return None
    
    def check_temperature(self) -> Dict[str, Any]:
        """
        Check current temperatures and determine if cooldown is needed.
        
        Returns:
            Dictionary with temperature status and cooldown recommendation
        """
        current_time = time.time()
        
        # Throttle temperature checks
        if current_time - self.last_temp_check < self.temp_check_interval:
            return {
                'cpu_temp': None,
                'gpu_temp': None,
                'needs_cooldown': self.cooldown_active,
                'cooldown_duration': 30 if self.cooldown_active else 0
            }
        
        self.last_temp_check = current_time
        
        cpu_temp = self.get_cpu_temperature()
        gpu_temp = self.get_gpu_temperature()
        
        needs_cooldown = False
        cooldown_duration = 0
        
        # Check CPU temperature
        if cpu_temp is not None:
            if cpu_temp >= self.cpu_temp_critical:
                logger.warning(f"CPU temperature CRITICAL: {cpu_temp:.1f}°C - Forcing cooldown")
                needs_cooldown = True
                cooldown_duration = 60  # 1 minute cooldown
                self.cooldown_active = True
            elif cpu_temp >= self.cpu_temp_threshold:
                logger.warning(f"CPU temperature HIGH: {cpu_temp:.1f}°C - Brief cooldown recommended")
                needs_cooldown = True
                cooldown_duration = 30  # 30 second cooldown
                self.cooldown_active = True
            else:
                self.cooldown_active = False
        
        # Check GPU temperature
        if gpu_temp is not None:
            if gpu_temp >= self.gpu_temp_critical:
                logger.warning(f"GPU temperature CRITICAL: {gpu_temp:.1f}°C - Forcing cooldown")
                needs_cooldown = True
                cooldown_duration = max(cooldown_duration, 60)
                self.cooldown_active = True
            elif gpu_temp >= self.gpu_temp_threshold:
                logger.warning(f"GPU temperature HIGH: {gpu_temp:.1f}°C - Brief cooldown recommended")
                needs_cooldown = True
                cooldown_duration = max(cooldown_duration, 30)
                self.cooldown_active = True
        
        return {
            'cpu_temp': cpu_temp,
            'gpu_temp': gpu_temp,
            'needs_cooldown': needs_cooldown,
            'cooldown_duration': cooldown_duration,
            'cooldown_active': self.cooldown_active
        }
    
    async def enforce_cooldown_if_needed(self):
        """
        Check temperatures and enforce cooldown if needed.
        
        This should be called before heavy operations (like LLM calls).
        """
        temp_status = self.check_temperature()
        
        if temp_status['needs_cooldown']:
            duration = temp_status['cooldown_duration']
            logger.warning(f"Hardware Watchdog: Enforcing {duration}s cooldown due to high temperatures")
            logger.warning(f"  CPU: {temp_status['cpu_temp']:.1f}°C" if temp_status['cpu_temp'] else "  CPU: N/A")
            logger.warning(f"  GPU: {temp_status['gpu_temp']:.1f}°C" if temp_status['gpu_temp'] else "  GPU: N/A")
            
            import asyncio
            await asyncio.sleep(duration)
            
            logger.info("Cooldown complete. Resuming operations.")
    
    def get_capabilities(self) -> Dict[str, Any]:
        """
        Get full hardware capabilities report.
        
        Returns:
            Dictionary with all detected capabilities
        """
        temp_status = self.check_temperature()
        
        return {
            'backend': self.backend.value,
            'cuda_available': self.cuda_available,
            'quantum_available': self.quantum_available,
            'cuda_info': self.get_cuda_info(),
            'ollama_config': self.get_ollama_config(),
            'temperature': {
                'cpu_temp': temp_status['cpu_temp'],
                'gpu_temp': temp_status['gpu_temp'],
                'cooldown_active': temp_status['cooldown_active']
            }
        }

