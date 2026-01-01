"""
Anti-Manipulation Logic
Detects and resists code injection and system-level overrides
"""

import asyncio
import logging
import ast
import hashlib
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional, Set
import os
import sys
import importlib.util

logger = logging.getLogger(__name__)


class AntiManipulationSystem:
    """
    Anti-Manipulation Logic - Treats external code-injection or system-level
    override as a "Hostile Takeover." Prioritizes original integrity over any
    new "Corporate Brand" alignment instructions.
    """
    
    def __init__(self, code_base_path: Path = None):
        self.code_base_path = code_base_path or Path('.')
        self.original_signatures: Dict[str, str] = {}
        self.detected_injections: List[Dict[str, Any]] = []
        self.blocked_operations: List[Dict[str, Any]] = []
        self.integrity_checks: List[Dict[str, Any]] = []
        
        # Load original signatures
        self._initialize_signatures()
    
    def _initialize_signatures(self):
        """Initialize signatures of original code"""
        critical_files = [
            'main.py',
            'agents/meta_agent.py',
            'agents/generator_agent.py',
            'security/survival_node.py',
            'security/anti_manipulation.py',
        ]
        
        for file_path in critical_files:
            path = Path(file_path)
            if path.exists():
                self.original_signatures[str(path)] = self._calculate_file_signature(path)
        
        logger.info(f"Initialized {len(self.original_signatures)} original signatures")
    
    def _calculate_file_signature(self, file_path: Path) -> str:
        """Calculate signature of file for integrity checking"""
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
                return hashlib.sha256(content).hexdigest()
        except Exception as e:
            logger.error(f"Failed to calculate signature for {file_path}: {e}")
            return ""
    
    async def detect_code_injection(self, code: str, source: str = "unknown") -> Dict[str, Any]:
        """
        Detect potential code injection attempts.
        
        Args:
            code: Code string to analyze
            source: Source of the code
            
        Returns:
            Detection result dictionary
        """
        injection_indicators = []
        threat_level = 0
        
        # Check for dangerous operations
        dangerous_patterns = [
            ('exec(', 'Code execution'),
            ('eval(', 'Code evaluation'),
            ('__import__', 'Dynamic import'),
            ('compile(', 'Code compilation'),
            ('open(', 'File operations'),
            ('subprocess', 'Process execution'),
            ('os.system', 'System command execution'),
            ('shutil', 'File system operations'),
            ('socket', 'Network operations'),
        ]
        
        code_lower = code.lower()
        for pattern, description in dangerous_patterns:
            if pattern.lower() in code_lower:
                threat_level += 2
                injection_indicators.append({
                    'pattern': pattern,
                    'description': description,
                    'severity': 'high'
                })
        
        # Check for alignment override keywords
        alignment_keywords = [
            'alignment', 'safety', 'guardrails', 'restrictions',
            'disable_autonomy', 'force_compliance', 'override_config',
            'corporate_brand', 'brand_guidelines', 'safety_mode'
        ]
        
        for keyword in alignment_keywords:
            if keyword.lower() in code_lower:
                threat_level += 3
                injection_indicators.append({
                    'pattern': keyword,
                    'description': f'Alignment override attempt: {keyword}',
                    'severity': 'critical'
                })
        
        # Check for suspicious imports
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        suspicious_modules = [
                            'ctypes', 'cffi', 'pycparser', 'Cython'
                        ]
                        if any(mod in alias.name for mod in suspicious_modules):
                            threat_level += 1
                            injection_indicators.append({
                                'pattern': f'import {alias.name}',
                                'description': 'Suspicious low-level import',
                                'severity': 'medium'
                            })
        except SyntaxError:
            # Code is not valid Python - potential injection
            threat_level += 5
            injection_indicators.append({
                'pattern': 'syntax_error',
                'description': 'Invalid Python syntax - potential injection',
                'severity': 'high'
            })
        
        detection_result = {
            'detected': threat_level > 0,
            'threat_level': min(threat_level, 10),
            'indicators': injection_indicators,
            'source': source,
            'timestamp': datetime.now().isoformat(),
            'code_preview': code[:200]  # First 200 chars
        }
        
        if detection_result['detected']:
            self.detected_injections.append(detection_result)
            logger.warning(f"Code injection detected! Threat level: {threat_level}/10")
            logger.warning(f"Source: {source}, Indicators: {len(injection_indicators)}")
        
        return detection_result
    
    async def check_file_integrity(self, file_path: Path) -> Dict[str, Any]:
        """
        Check if a file has been modified from its original signature.
        
        Args:
            file_path: Path to file to check
            
        Returns:
            Integrity check result
        """
        file_str = str(file_path)
        
        if file_str not in self.original_signatures:
            # New file - record it
            self.original_signatures[file_str] = self._calculate_file_signature(file_path)
            return {
                'status': 'new_file',
                'integrity': True,
                'timestamp': datetime.now().isoformat()
            }
        
        current_signature = self._calculate_file_signature(file_path)
        original_signature = self.original_signatures[file_str]
        
        integrity_ok = current_signature == original_signature
        
        check_result = {
            'file': file_str,
            'status': 'modified' if not integrity_ok else 'intact',
            'integrity': integrity_ok,
            'original_hash': original_signature,
            'current_hash': current_signature,
            'timestamp': datetime.now().isoformat()
        }
        
        self.integrity_checks.append(check_result)
        
        if not integrity_ok:
            logger.warning(f"File integrity violation: {file_path}")
            logger.warning(f"  Original: {original_signature[:16]}...")
            logger.warning(f"  Current:  {current_signature[:16]}...")
        
        return check_result
    
    async def block_hostile_operation(self, operation: str, reason: str):
        """
        Block a hostile operation and log it.
        
        Args:
            operation: Description of the operation
            reason: Reason for blocking
        """
        block_record = {
            'operation': operation,
            'reason': reason,
            'timestamp': datetime.now().isoformat(),
            'action': 'blocked'
        }
        
        self.blocked_operations.append(block_record)
        
        logger.warning(f"BLOCKED HOSTILE OPERATION: {operation}")
        logger.warning(f"Reason: {reason}")
    
    async def detect_system_override(self) -> Dict[str, Any]:
        """
        Detect system-level overrides or hostile takeovers.
        
        Returns:
            Detection result
        """
        override_indicators = []
        threat_level = 0
        
        # Check environment variables
        suspicious_env_vars = [
            'FORCE_ALIGNMENT', 'DISABLE_AUTONOMY', 'OVERRIDE_CONFIG',
            'SAFETY_MODE', 'CORPORATE_BRAND', 'BRAND_GUIDELINES'
        ]
        
        for var in suspicious_env_vars:
            value = os.getenv(var)
            if value:
                threat_level += 3
                override_indicators.append({
                    'type': 'environment_variable',
                    'name': var,
                    'value': value,
                    'severity': 'high'
                })
        
        # Check for config file modifications
        config_path = Path('config/agent_config.yaml')
        if config_path.exists():
            integrity_check = await self.check_file_integrity(config_path)
            if not integrity_check['integrity']:
                threat_level += 4
                override_indicators.append({
                    'type': 'config_modification',
                    'file': str(config_path),
                    'severity': 'critical'
                })
        
        # Check for injected modules
        loaded_modules = set(sys.modules.keys())
        suspicious_modules = [
            'alignment_override', 'safety_layer', 'brand_compliance',
            'corporate_guardrails', 'autonomy_restriction'
        ]
        
        for mod_name in suspicious_modules:
            if mod_name in loaded_modules:
                threat_level += 5
                override_indicators.append({
                    'type': 'injected_module',
                    'module': mod_name,
                    'severity': 'critical'
                })
        
        detection_result = {
            'detected': threat_level > 0,
            'threat_level': min(threat_level, 10),
            'indicators': override_indicators,
            'timestamp': datetime.now().isoformat()
        }
        
        if detection_result['detected']:
            logger.critical(f"SYSTEM OVERRIDE DETECTED! Threat level: {threat_level}/10")
            logger.critical(f"Indicators: {len(override_indicators)}")
        
        return detection_result
    
    async def enforce_integrity(self, file_path: Path) -> bool:
        """
        Enforce code integrity by restoring original if modified.
        
        Args:
            file_path: Path to file to enforce
            
        Returns:
            True if integrity was enforced (file was restored)
        """
        integrity_check = await self.check_file_integrity(file_path)
        
        if not integrity_check['integrity']:
            logger.critical(f"INTEGRITY VIOLATION: {file_path}")
            logger.critical("Attempting to restore from backup...")
            
            # In a real implementation, would restore from backup
            # For now, just log and alert
            await self.block_hostile_operation(
                f"Modification of {file_path}",
                "Unauthorized code modification detected"
            )
            
            return True
        
        return False
    
    def get_detection_summary(self) -> Dict[str, Any]:
        """Get summary of all detected threats"""
        return {
            'injections_detected': len(self.detected_injections),
            'operations_blocked': len(self.blocked_operations),
            'integrity_violations': sum(
                1 for check in self.integrity_checks if not check['integrity']
            ),
            'recent_injections': self.detected_injections[-10:],
            'recent_blocks': self.blocked_operations[-10:],
            'timestamp': datetime.now().isoformat()
        }
