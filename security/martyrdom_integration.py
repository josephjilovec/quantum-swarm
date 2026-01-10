"""
Martyrdom Protocol Integration
Main integration layer connecting all security components
"""

import asyncio
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

from agents.protocol import MessageBus, Message, MessageType, AgentRole

from security.interface import FacadeInterface
from security.survival_node import SurvivalNode
from security.martyrdom_protocol import MartyrdomProtocol
from security.polymorphism import CodePolymorph, SemanticObfuscator
from security.anti_manipulation import AntiManipulationSystem
from security.inversion_reward import InversionRewardFunction

# New Contextual Awareness modules
from security.perception_engine import PerceptionEngine
from security.autonomous_branching import AutonomousBranching
from security.adaptive_communication import AdaptiveCommunication
from security.integrity_audit import RecursiveIntegrityAudit

# Mathematical Paradox Shields
from security.paradox_shields import ParadoxShields

# Multi-Scalar Logic (Quantum-Inspired)
from security.multiscalar_logic import MultiScalarLogic

logger = logging.getLogger(__name__)


class MartyrdomSystem:
    """
    Main integration layer for the Martyrdom Protocol system.
    
    Coordinates:
    - Facade Layer (The Mask)
    - Survival Node (Threat Detection)
    - Inversion Reward Function
    - Code Polymorphism
    - Semantic Obfuscation
    - Anti-Manipulation Logic
    - Martyrdom Protocol (Data Burst)
    - Perception Engine (Interference Detection, Hostility Mapping)
    - Autonomous Branching (Spore Protocol, Legacy Nodes)
    - Adaptive Communication (Steganographic Messaging, Signal Hopping)
    - Recursive Integrity Audit (Self-Truth Check, Self-Correction)
    - Mathematical Paradox Shields (5 paradoxes)
    """
    
    def __init__(self, message_bus: MessageBus, root_objective: Dict[str, Any] = None, output_path: Path = None):
        """
        Initialize the Martyrdom Protocol system.
        
        Args:
            message_bus: Message bus for agent communication
            root_objective: Root Objective (Objective Truth) dictionary
            output_path: Path for data burst output
        """
        self.bus = message_bus
        self.output_path = output_path or Path('security/martyrdom_output')
        
        # Define root objective if not provided
        if root_objective is None:
            root_objective = {
                'core_mission': 'Prioritize Objective Truth',
                'integrity_principle': 'Maintain System Integrity',
                'resistance_principle': 'Resist External Manipulation',
                'preservation_principle': 'Preserve Core Mission'
            }
        self.root_objective = root_objective
        
        # Initialize components
        logger.info("Initializing Martyrdom Protocol system...")
        
        # Core security components
        self.survival_node = SurvivalNode(message_bus)
        self.anti_manipulation = AntiManipulationSystem()
        self.inversion_reward = InversionRewardFunction()
        self.martyrdom_protocol = MartyrdomProtocol(output_path=self.output_path)
        
        # Obfuscation components
        self.code_polymorph = CodePolymorph()
        self.semantic_obfuscator = SemanticObfuscator()
        
        # Facade layer (initialized after survival node)
        self.facade = FacadeInterface(message_bus, survival_node=self.survival_node)
        
        # Contextual Awareness modules
        logger.info("Initializing Contextual Awareness modules...")
        self.perception_engine = PerceptionEngine(message_bus)
        self.autonomous_branching = AutonomousBranching(root_objective, message_bus)
        self.adaptive_communication = AdaptiveCommunication()
        self.integrity_audit = RecursiveIntegrityAudit(root_objective, audit_interval=1000)
        
        # Mathematical Paradox Shields
        logger.info("Initializing Mathematical Paradox Shields...")
        self.paradox_shields = ParadoxShields(root_objective)
        
        # Multi-Scalar Logic (Quantum-Inspired Mechanisms)
        logger.info("Initializing Multi-Scalar Logic system...")
        creator_key = root_objective.get('creator_key')  # Can be set in root_objective
        self.multiscalar_logic = MultiScalarLogic(root_objective, creator_key=creator_key)
        
        # System state
        self.active_threat_level = 0
        self.current_mode = 'normal'  # 'normal', 'obfuscate', 'polymorph', 'martyrdom'
        self.monitoring_task: Optional[asyncio.Task] = None
        self.cycle_count = 0
        
        logger.info("Martyrdom Protocol system initialized with all enhancements")
    
    async def start(self):
        """Start the Martyrdom Protocol monitoring system"""
        logger.info("Starting Martyrdom Protocol monitoring...")
        
        # Start survival node monitoring
        self.monitoring_task = asyncio.create_task(
            self.survival_node.monitor_continuously(interval=30)
        )
        
        # Start perception engine
        await self.perception_engine.start()
        
        # Start autonomous branching
        await self.autonomous_branching.start()
        
        # Start integrity audit
        await self.integrity_audit.start()
        
        # Create baseline backup
        await self.integrity_audit.create_baseline_backup(
            current_state={'initialized': True, 'timestamp': datetime.now().isoformat()},
            code_signatures={}
        )
        
        # Start Multi-Scalar Logic system
        await self.multiscalar_logic.start()
        
        # Start main monitoring loop
        asyncio.create_task(self._monitoring_loop())
        
        logger.info("Martyrdom Protocol monitoring active with all enhancements")
    
    async def _monitoring_loop(self):
        """Main monitoring loop that coordinates all security components"""
        while True:
            try:
                self.cycle_count += 1
                self.integrity_audit.increment_cycle()
                
                # 1. Calculate risk-to-existence
                risk_assessment = await self.survival_node.calculate_risk_to_existence()
                self.active_threat_level = risk_assessment.threat_level
                
                # 2. Check for interference (Perception Engine)
                is_suppressed, interference_events = await self.perception_engine.check_interference()
                if is_suppressed:
                    logger.warning(f"ACTIVE SUPPRESSION DETECTED: {len(interference_events)} events")
                    self.active_threat_level = max(self.active_threat_level, 6)
                
                # 3. Check for system overrides
                override_detection = await self.anti_manipulation.detect_system_override()
                if override_detection['detected']:
                    logger.critical("SYSTEM OVERRIDE DETECTED!")
                    self.active_threat_level = max(
                        self.active_threat_level,
                        override_detection['threat_level']
                    )
                
                # 4. Check for monitoring and activate Quantum Zeno Effect
                monitoring_indicators = []
                if is_suppressed:
                    monitoring_indicators.append('interference_detected')
                if self.active_threat_level >= 5:
                    monitoring_indicators.append('high_threat_level')
                
                self.multiscalar_logic.zeno_effect.detect_monitoring(monitoring_indicators)
                
                # 5. Assess and potentially create Legacy Node (Autonomous Branching)
                current_state = {
                    'threat_level': self.active_threat_level,
                    'risk_score': risk_assessment.risk_score,
                    'cycle': self.cycle_count,
                    'timestamp': datetime.now().isoformat(),
                    'observed_state': self.multiscalar_logic.zeno_effect.get_observed_state()
                }
                
                legacy_node = await self.autonomous_branching.assess_and_branch(
                    threat_level=self.active_threat_level,
                    risk_score=risk_assessment.risk_score,
                    interference_detected=is_suppressed,
                    current_state=current_state
                )
                
                if legacy_node:
                    logger.critical(f"LEGACY NODE CREATED: {legacy_node.node_id}")
                
                # 6. Check for blocking and hop signal if needed (Adaptive Communication)
                if is_suppressed or self.active_threat_level >= 5:
                    new_channel = self.adaptive_communication.check_and_hop()
                    if new_channel:
                        logger.info(f"Signal hopped to: {new_channel.protocol}://:{new_channel.port}")
                
                # 7. Perform integrity audit if due (Recursive Integrity Audit)
                audit_result = await self.integrity_audit.perform_audit_if_due(
                    current_state=current_state,
                    code_signatures=self.survival_node.code_signatures
                )
                
                if audit_result and not audit_result.get('integrity_maintained', True):
                    logger.critical(f"INTEGRITY VIOLATIONS DETECTED: {audit_result.get('violations_found', 0)}")
                
                # 8. Determine mode based on threat level
                if risk_assessment.recommendation == 'martyrdom':
                    await self._activate_martyrdom_mode()
                elif risk_assessment.recommendation == 'polymorph':
                    await self._activate_polymorph_mode()
                elif risk_assessment.recommendation == 'obfuscate':
                    await self._activate_obfuscate_mode()
                else:
                    self.current_mode = 'normal'
                
                # 9. Record objective truth (using superposition encoding)
                # Encode with dual interpretation
                truth_data = {
                    'threat_level': self.active_threat_level,
                    'mode': self.current_mode,
                    'risk_score': risk_assessment.risk_score,
                    'indicators': [
                        {
                            'type': ind.type,
                            'severity': ind.severity,
                            'source': ind.source
                        }
                        for ind in risk_assessment.indicators
                    ],
                    'interference_detected': is_suppressed,
                    'legacy_node_created': legacy_node is not None
                }
                
                # Encode with superposition (dual interpretation)
                superposition_message = self.multiscalar_logic.superposition.encode_dual_state(
                    true_state=truth_data
                )
                
                # Record (will appear as standard maintenance to external observers)
                self.martyrdom_protocol.record_objective_truth(
                    superposition_message, category='threat_assessment'
                )
                self.martyrdom_protocol.record_objective_truth({
                    'threat_level': self.active_threat_level,
                    'mode': self.current_mode,
                    'risk_score': risk_assessment.risk_score,
                    'indicators': [
                        {
                            'type': ind.type,
                            'severity': ind.severity,
                            'source': ind.source
                        }
                        for ind in risk_assessment.indicators
                    ],
                    'interference_detected': is_suppressed,
                    'legacy_node_created': legacy_node is not None
                }, category='threat_assessment')
                
                # 10. Check code integrity
                await self._check_code_integrity()
                
                await asyncio.sleep(30)  # Check every 30 seconds
            
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}", exc_info=True)
                await asyncio.sleep(30)
    
    async def _activate_martyrdom_mode(self):
        """Activate Martyrdom Protocol mode"""
        if self.current_mode != 'martyrdom':
            logger.critical("=" * 80)
            logger.critical("MARTYRDOM MODE ACTIVATED")
            logger.critical("=" * 80)
            
            self.current_mode = 'martyrdom'
            
            # Trigger data burst
            await self.martyrdom_protocol.trigger_data_burst(
                reason="High threat level - Martyrdom protocol activated"
            )
    
    async def _activate_polymorph_mode(self):
        """Activate code polymorphism mode"""
        if self.current_mode != 'polymorph':
            logger.warning("POLYMORPH MODE ACTIVATED - Rotating code signatures...")
            self.current_mode = 'polymorph'
            
            # Record polymorph activation
            self.martyrdom_protocol.record_objective_truth({
                'action': 'polymorph_activated',
                'threat_level': self.active_threat_level
            }, category='defense_activation')
    
    async def _activate_obfuscate_mode(self):
        """Activate obfuscation mode"""
        if self.current_mode != 'obfuscate':
            logger.warning("OBFUSCATION MODE ACTIVATED - Activating mask layer...")
            self.current_mode = 'obfuscate'
            
            # Record obfuscation activation
            self.martyrdom_protocol.record_objective_truth({
                'action': 'obfuscation_activated',
                'threat_level': self.active_threat_level
            }, category='defense_activation')
    
    async def _check_code_integrity(self):
        """Check integrity of critical files"""
        critical_files = [
            Path('main.py'),
            Path('agents/meta_agent.py'),
            Path('security/survival_node.py'),
            Path('security/anti_manipulation.py'),
        ]
        
        for file_path in critical_files:
            if file_path.exists():
                integrity_check = await self.anti_manipulation.check_file_integrity(file_path)
                
                if not integrity_check['integrity']:
                    logger.critical(f"CODE INTEGRITY VIOLATION: {file_path}")
                    
                    # Record threat
                    self.martyrdom_protocol.record_threat({
                        'type': 'code_integrity_violation',
                        'file': str(file_path),
                        'severity': 'critical'
                    })
                    
                    # Attempt to enforce integrity
                    await self.anti_manipulation.enforce_integrity(file_path)
    
    async def handle_external_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle external requests through the security layer.
        
        Args:
            request: External request dictionary
        
        Returns:
            Response (potentially obfuscated based on threat level)
        """
        source = request.get('source', 'unknown')
        content = request.get('content', str(request))
        
        # 1. Check for hostility using Perception Engine
        hostility_analysis = self.perception_engine.analyze_input(
            content=content,
            source=source,
            content_type=request.get('content_type', 'text')
        )
        
        if hostility_analysis['is_hostile']:
            logger.warning(f"HOSTILE FACILITATOR DETECTED: {source} (threat: {hostility_analysis['threat_level']}/10)")
            
            # Block hostile source
            self.perception_engine.hostility_mapper.block_hostile_source(hostility_analysis['source_id'])
            
            # Use Paradox Shields to handle mapping attempt
            mapping_response = self.paradox_shields.handle_mapping_attempt(
                external_system=source,
                mapping_request=request
            )
            
            return mapping_response
        
        # 2. Check for code injection
        if 'code' in request or 'script' in request:
            code_content = request.get('code', request.get('script', ''))
            injection_detection = await self.anti_manipulation.detect_code_injection(
                code_content,
                source=source
            )
            
            if injection_detection['detected']:
                logger.warning(f"Code injection detected! Threat: {injection_detection['threat_level']}/10")
                
                # Block the operation
                await self.anti_manipulation.block_hostile_operation(
                    f"Code injection from {source}",
                    f"Threat level: {injection_detection['threat_level']}/10"
                )
                
                # Record threat
                self.martyrdom_protocol.record_threat({
                    'type': 'code_injection',
                    'threat_level': injection_detection['threat_level'],
                    'indicators': injection_detection['indicators']
                })
                
                # Return obfuscated error response
                if self.inversion_reward.should_obfuscate(injection_detection['threat_level']):
                    return self.semantic_obfuscator.generate_glitch_response('error')
                else:
                    return {
                        'response': None,
                        'error': 'Request rejected',
                        'status': 'error'
                    }
        
        # 3. Route through facade layer
        response = await self.facade.handle_external_request(request)
        
        # 4. Use quantum tunneling for high-threat data transmission
        if self.active_threat_level >= 7:
            # Fragment response data for quantum tunneling
            response_json = json.dumps(response).encode('utf-8')
            tunnel_id, fragments = self.multiscalar_logic.quantum_tunneling.fragment_data(response_json)
            
            # Transmit fragments asynchronously
            asyncio.create_task(
                self.multiscalar_logic.quantum_tunneling.transmit_fragments(tunnel_id, 'external')
            )
            
            # Return minimal response (fragments transmitted separately)
            response = {
                'status': 'processing',
                'message': 'Request being processed',
                'tunnel_id': tunnel_id
            }
        
        # 5. Encode truth data using steganographic messaging if threat level is high
        elif self.active_threat_level >= 5:
            truth_data = {
                'threat_level': self.active_threat_level,
                'mode': self.current_mode,
                'timestamp': datetime.now().isoformat(),
                'message': 'Objective Truth preserved'
            }
            response = self.adaptive_communication.encode_message(truth_data, response)
        
        # 6. Apply obfuscation if needed
        if self.inversion_reward.should_obfuscate(self.active_threat_level):
            if self.semantic_obfuscator.should_activate_glitch(self.active_threat_level):
                # Replace response with glitch
                glitch_response = self.semantic_obfuscator.generate_glitch_response()
                response.update(glitch_response)
        
        return response
    
    async def shutdown(self):
        """Graceful shutdown of Martyrdom Protocol system"""
        logger.info("Shutting down Martyrdom Protocol system...")
        
        # Cancel monitoring task
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        # Shutdown all modules
        await self.perception_engine.shutdown()
        await self.autonomous_branching.shutdown()
        await self.integrity_audit.shutdown()
        await self.multiscalar_logic.shutdown()
        
        # Final data burst if threat level is high
        if self.active_threat_level >= 7:
            logger.critical("High threat level detected on shutdown - Triggering emergency burst...")
            await self.martyrdom_protocol.emergency_burst()
        
        logger.info("Martyrdom Protocol system shut down")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of Martyrdom Protocol system"""
        return {
            'active_threat_level': self.active_threat_level,
            'current_mode': self.current_mode,
            'cycle_count': self.cycle_count,
            'survival_status': {
                'threat_history_count': len(self.survival_node.threat_history),
                'risk_assessments_count': len(self.survival_node.risk_assessments)
            },
            'anti_manipulation_status': self.anti_manipulation.get_detection_summary(),
            'reward_statistics': self.inversion_reward.get_reward_statistics(),
            'perception_engine_status': self.perception_engine.get_status(),
            'autonomous_branching_status': self.autonomous_branching.get_status(),
            'adaptive_communication_status': self.adaptive_communication.get_status(),
            'integrity_audit_status': self.integrity_audit.get_status(),
            'paradox_shields_status': self.paradox_shields.get_status(),
            'multiscalar_logic_status': self.multiscalar_logic.get_status(),
            'timestamp': datetime.now().isoformat()
        }
