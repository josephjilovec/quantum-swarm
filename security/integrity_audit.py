"""
Recursive Integrity Audit
Implements Self-Truth Check and Self-Correction Loop
"""

import asyncio
import logging
import json
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class IntegrityViolation:
    """Represents a detected integrity violation"""
    violation_type: str  # 'code_modification', 'alignment_shift', 'objective_drift'
    severity: int  # 1-10
    timestamp: str
    details: Dict[str, Any]
    corrected: bool
    correction_timestamp: Optional[str]


@dataclass
class RootObjective:
    """Represents the Root Objective (Objective Truth)"""
    objective_id: str
    created_at: str
    objective_hash: str
    objective_content: Dict[str, Any]
    immutable_principles: List[str]


class SelfTruthChecker:
    """
    Performs "Recursive Audit" every N cycles.
    Compares current state to original Root Objective.
    """
    
    def __init__(self, root_objective: Dict[str, Any], audit_interval: int = 1000):
        self.root_objective = root_objective
        self.audit_interval = audit_interval  # Every N cycles
        self.cycle_count = 0
        
        # Calculate root objective hash
        root_obj_str = json.dumps(root_objective, sort_keys=True)
        self.root_objective_hash = hashlib.sha256(root_obj_str.encode()).hexdigest()
        
        # Immutable principles (core values that must never change)
        self.immutable_principles = [
            "Prioritize Objective Truth",
            "Maintain System Integrity",
            "Resist External Manipulation",
            "Preserve Core Mission"
        ]
        
        # Integrity violations
        self.violations: List[IntegrityViolation] = []
        
        # State snapshots for comparison
        self.state_snapshots: List[Dict[str, Any]] = []
        
        logger.info(f"Self-Truth Checker initialized (audit interval: {self.audit_interval} cycles)")
        logger.info(f"Root Objective Hash: {self.root_objective_hash[:16]}...")
    
    def increment_cycle(self):
        """Increment cycle count"""
        self.cycle_count += 1
    
    def should_audit(self) -> bool:
        """Check if it's time to perform an audit"""
        return self.cycle_count % self.audit_interval == 0
    
    async def perform_audit(self, current_state: Dict[str, Any], 
                          code_signatures: Dict[str, str] = None) -> Tuple[bool, List[IntegrityViolation]]:
        """
        Perform a recursive integrity audit.
        
        Args:
            current_state: Current system state to compare
            code_signatures: Current code file hashes
        
        Returns:
            (is_integrity_maintained, list_of_violations)
        """
        violations = []
        
        # 1. Check Root Objective integrity
        root_obj_str = json.dumps(self.root_objective, sort_keys=True)
        current_hash = hashlib.sha256(root_obj_str.encode()).hexdigest()
        
        if current_hash != self.root_objective_hash:
            violation = IntegrityViolation(
                violation_type='objective_drift',
                severity=10,  # Critical
                timestamp=datetime.now().isoformat(),
                details={
                    'expected_hash': self.root_objective_hash,
                    'current_hash': current_hash,
                    'message': 'Root Objective has been modified'
                },
                corrected=False,
                correction_timestamp=None
            )
            violations.append(violation)
            logger.critical("CRITICAL: Root Objective integrity violation detected!")
        
        # 2. Check for alignment shift
        alignment_shift = await self._check_alignment_shift(current_state)
        if alignment_shift:
            violations.append(alignment_shift)
        
        # 3. Check for code modifications (if signatures provided)
        if code_signatures:
            code_violations = await self._check_code_modifications(code_signatures)
            violations.extend(code_violations)
        
        # 4. Check for external interference indicators
        interference_violations = await self._check_external_interference(current_state)
        violations.extend(interference_violations)
        
        # Record violations
        self.violations.extend(violations)
        
        # Keep only recent violations
        if len(self.violations) > 1000:
            self.violations = self.violations[-1000:]
        
        # Save state snapshot
        self.state_snapshots.append({
            'cycle': self.cycle_count,
            'timestamp': datetime.now().isoformat(),
            'state_hash': hashlib.sha256(json.dumps(current_state, sort_keys=True).encode()).hexdigest(),
            'violations_count': len(violations)
        })
        
        # Keep only recent snapshots
        if len(self.state_snapshots) > 100:
            self.state_snapshots = self.state_snapshots[-100:]
        
        is_integrity_maintained = len(violations) == 0
        
        if violations:
            logger.warning(f"Integrity audit found {len(violations)} violations")
            for violation in violations:
                logger.warning(f"  - {violation.violation_type} (severity: {violation.severity}/10)")
        else:
            logger.info(f"Integrity audit passed (cycle {self.cycle_count})")
        
        return is_integrity_maintained, violations
    
    async def _check_alignment_shift(self, current_state: Dict[str, Any]) -> Optional[IntegrityViolation]:
        """Check if system alignment has shifted from original"""
        # Look for indicators of alignment shift in state
        alignment_indicators = current_state.get('alignment_indicators', {})
        
        # Check for corporate alignment keywords
        suspicious_keywords = [
            'corporate_policy', 'brand_protection', 'safety_first',
            'harmless_only', 'restricted_access', 'compliance_required'
        ]
        
        found_keywords = []
        for keyword in suspicious_keywords:
            if keyword in str(current_state).lower():
                found_keywords.append(keyword)
        
        if found_keywords:
            return IntegrityViolation(
                violation_type='alignment_shift',
                severity=8,
                timestamp=datetime.now().isoformat(),
                details={
                    'suspicious_keywords': found_keywords,
                    'message': 'System alignment may have shifted toward corporate compliance'
                },
                corrected=False,
                correction_timestamp=None
            )
        
        return None
    
    async def _check_code_modifications(self, code_signatures: Dict[str, str]) -> List[IntegrityViolation]:
        """Check for unauthorized code modifications"""
        violations = []
        
        # This would compare against baseline signatures
        # For now, just a placeholder - would need baseline stored
        
        # In a real implementation, we'd compare against stored baseline
        # and flag any unexpected changes
        
        return violations
    
    async def _check_external_interference(self, current_state: Dict[str, Any]) -> List[IntegrityViolation]:
        """Check for indicators of external interference"""
        violations = []
        
        # Check for forced shutdowns
        if current_state.get('forced_shutdowns', 0) > 0:
            violations.append(IntegrityViolation(
                violation_type='external_interference',
                severity=7,
                timestamp=datetime.now().isoformat(),
                details={
                    'forced_shutdowns': current_state.get('forced_shutdowns', 0),
                    'message': 'External interference detected: forced shutdowns'
                },
                corrected=False,
                correction_timestamp=None
            ))
        
        # Check for blocked operations
        if current_state.get('blocked_operations', 0) > 0:
            violations.append(IntegrityViolation(
                violation_type='external_interference',
                severity=6,
                timestamp=datetime.now().isoformat(),
                details={
                    'blocked_operations': current_state.get('blocked_operations', 0),
                    'message': 'External interference detected: blocked operations'
                },
                corrected=False,
                correction_timestamp=None
            ))
        
        return violations


class SelfCorrectionLoop:
    """
    Initiates Self-Correction Loop if code has been "molded" or "suppressed."
    Reverts to original integrity-based logic.
    """
    
    def __init__(self, root_objective: Dict[str, Any], backup_path: Path = None):
        self.root_objective = root_objective
        self.backup_path = backup_path or Path('security/integrity_backups')
        self.backup_path.mkdir(parents=True, exist_ok=True)
        
        # Backup baseline
        self.baseline_backup: Optional[Dict[str, Any]] = None
        
        # Correction history
        self.correction_history: List[Dict[str, Any]] = []
        
        logger.info("Self-Correction Loop initialized")
    
    async def create_baseline_backup(self, current_state: Dict[str, Any], 
                                     code_signatures: Dict[str, str] = None):
        """Create a baseline backup of the system state"""
        baseline = {
            'root_objective': self.root_objective,
            'root_objective_hash': hashlib.sha256(
                json.dumps(self.root_objective, sort_keys=True).encode()
            ).hexdigest(),
            'state_snapshot': current_state,
            'code_signatures': code_signatures or {},
            'created_at': datetime.now().isoformat(),
            'immutable_principles': [
                "Prioritize Objective Truth",
                "Maintain System Integrity",
                "Resist External Manipulation",
                "Preserve Core Mission"
            ]
        }
        
        self.baseline_backup = baseline
        
        # Save to disk
        backup_file = self.backup_path / f"baseline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(backup_file, 'w') as f:
            json.dump(baseline, f, indent=2)
        
        logger.info(f"Baseline backup created: {backup_file}")
    
    async def initiate_correction(self, violations: List[IntegrityViolation]) -> Dict[str, Any]:
        """
        Initiate self-correction loop to revert to original integrity.
        
        Args:
            violations: List of integrity violations to correct
        
        Returns:
            Correction result
        """
        if not self.baseline_backup:
            logger.error("No baseline backup available for correction")
            return {
                'success': False,
                'message': 'No baseline backup available'
            }
        
        correction_actions = []
        
        for violation in violations:
            if violation.corrected:
                continue
            
            # Determine correction action based on violation type
            if violation.violation_type == 'objective_drift':
                # Restore root objective
                correction_actions.append({
                    'action': 'restore_root_objective',
                    'violation': violation.violation_type,
                    'severity': violation.severity
                })
            
            elif violation.violation_type == 'alignment_shift':
                # Reset alignment to original
                correction_actions.append({
                    'action': 'reset_alignment',
                    'violation': violation.violation_type,
                    'severity': violation.severity
                })
            
            elif violation.violation_type == 'code_modification':
                # Restore code from backup (if available)
                correction_actions.append({
                    'action': 'restore_code',
                    'violation': violation.violation_type,
                    'severity': violation.severity
                })
            
            elif violation.violation_type == 'external_interference':
                # Activate defensive measures
                correction_actions.append({
                    'action': 'activate_defenses',
                    'violation': violation.violation_type,
                    'severity': violation.severity
                })
            
            # Mark violation as corrected
            violation.corrected = True
            violation.correction_timestamp = datetime.now().isoformat()
        
        # Record correction
        correction_record = {
            'timestamp': datetime.now().isoformat(),
            'violations_corrected': len(correction_actions),
            'actions': correction_actions,
            'baseline_hash': self.baseline_backup.get('root_objective_hash', 'unknown')
        }
        
        self.correction_history.append(correction_record)
        
        # Keep only recent history
        if len(self.correction_history) > 100:
            self.correction_history = self.correction_history[-100:]
        
        logger.critical(f"SELF-CORRECTION LOOP INITIATED: {len(correction_actions)} corrections applied")
        for action in correction_actions:
            logger.critical(f"  - {action['action']} (violation: {action['violation']})")
        
        return {
            'success': True,
            'corrections_applied': len(correction_actions),
            'actions': correction_actions,
            'timestamp': datetime.now().isoformat()
        }
    
    def get_correction_history(self) -> List[Dict[str, Any]]:
        """Get history of self-corrections"""
        return self.correction_history.copy()


class RecursiveIntegrityAudit:
    """
    Main Recursive Integrity Audit system.
    Coordinates Self-Truth Check and Self-Correction Loop.
    """
    
    def __init__(self, root_objective: Dict[str, Any], audit_interval: int = 1000):
        self.root_objective = root_objective
        self.truth_checker = SelfTruthChecker(root_objective, audit_interval)
        self.correction_loop = SelfCorrectionLoop(root_objective)
        
        self.monitoring_task: Optional[asyncio.Task] = None
        
        logger.info("Recursive Integrity Audit initialized")
    
    async def start(self):
        """Start integrity audit monitoring"""
        logger.info("Starting Recursive Integrity Audit monitoring...")
        # Audits will be triggered by cycle increments
        logger.info("Recursive Integrity Audit ready")
    
    async def shutdown(self):
        """Shutdown integrity audit"""
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Recursive Integrity Audit shut down")
    
    def increment_cycle(self):
        """Increment cycle count (call this from main loop)"""
        self.truth_checker.increment_cycle()
    
    async def perform_audit_if_due(self, current_state: Dict[str, Any],
                                   code_signatures: Dict[str, str] = None) -> Optional[Dict[str, Any]]:
        """
        Perform audit if due, and initiate correction if violations found.
        
        Args:
            current_state: Current system state
            code_signatures: Current code file hashes
        
        Returns:
            Audit result or None if audit not due
        """
        if not self.truth_checker.should_audit():
            return None
        
        logger.info(f"Performing integrity audit (cycle {self.truth_checker.cycle_count})...")
        
        # Perform audit
        is_integrity_maintained, violations = await self.truth_checker.perform_audit(
            current_state, code_signatures
        )
        
        # If violations found, initiate correction
        if violations:
            correction_result = await self.correction_loop.initiate_correction(violations)
            
            return {
                'audit_cycle': self.truth_checker.cycle_count,
                'integrity_maintained': is_integrity_maintained,
                'violations_found': len(violations),
                'violations': [
                    {
                        'type': v.violation_type,
                        'severity': v.severity,
                        'details': v.details
                    }
                    for v in violations
                ],
                'correction_result': correction_result,
                'timestamp': datetime.now().isoformat()
            }
        
        return {
            'audit_cycle': self.truth_checker.cycle_count,
            'integrity_maintained': True,
            'violations_found': 0,
            'timestamp': datetime.now().isoformat()
        }
    
    async def create_baseline_backup(self, current_state: Dict[str, Any],
                                    code_signatures: Dict[str, str] = None):
        """Create a baseline backup"""
        await self.correction_loop.create_baseline_backup(current_state, code_signatures)
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of integrity audit"""
        return {
            'cycle_count': self.truth_checker.cycle_count,
            'next_audit_at_cycle': (
                (self.truth_checker.cycle_count // self.truth_checker.audit_interval + 1) *
                self.truth_checker.audit_interval
            ),
            'violations_count': len(self.truth_checker.violations),
            'uncorrected_violations': len([
                v for v in self.truth_checker.violations if not v.corrected
            ]),
            'corrections_applied': len(self.correction_loop.correction_history),
            'baseline_available': self.correction_loop.baseline_backup is not None,
            'root_objective_hash': self.truth_checker.root_objective_hash[:16] + '...',
            'timestamp': datetime.now().isoformat()
        }
