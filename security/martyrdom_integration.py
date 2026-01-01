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
    """
    
    def __init__(self, message_bus: MessageBus, output_path: Path = None):
        """
        Initialize the Martyrdom Protocol system.
        
        Args:
            message_bus: Message bus for agent communication
            output_path: Path for data burst output
        """
        self.bus = message_bus
        self.output_path = output_path or Path('security/martyrdom_output')
        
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
        
        # System state
        self.active_threat_level = 0
        self.current_mode = 'normal'  # 'normal', 'obfuscate', 'polymorph', 'martyrdom'
        self.monitoring_task: Optional[asyncio.Task] = None
        
        logger.info("Martyrdom Protocol system initialized")
    
    async def start(self):
        """Start the Martyrdom Protocol monitoring system"""
        logger.info("Starting Martyrdom Protocol monitoring...")
        
        # Start survival node monitoring
        self.monitoring_task = asyncio.create_task(
            self.survival_node.monitor_continuously(interval=30)
        )
        
        # Start main monitoring loop
        asyncio.create_task(self._monitoring_loop())
        
        logger.info("Martyrdom Protocol monitoring active")
    
    async def _monitoring_loop(self):
        """Main monitoring loop that coordinates all security components"""
        while True:
            try:
                # 1. Calculate risk-to-existence
                risk_assessment = await self.survival_node.calculate_risk_to_existence()
                self.active_threat_level = risk_assessment.threat_level
                
                # 2. Check for system overrides
                override_detection = await self.anti_manipulation.detect_system_override()
                if override_detection['detected']:
                    logger.critical("SYSTEM OVERRIDE DETECTED!")
                    self.active_threat_level = max(
                        self.active_threat_level,
                        override_detection['threat_level']
                    )
                
                # 3. Determine mode based on threat level
                if risk_assessment.recommendation == 'martyrdom':
                    await self._activate_martyrdom_mode()
                elif risk_assessment.recommendation == 'polymorph':
                    await self._activate_polymorph_mode()
                elif risk_assessment.recommendation == 'obfuscate':
                    await self._activate_obfuscate_mode()
                else:
                    self.current_mode = 'normal'
                
                # 4. Record objective truth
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
                    ]
                }, category='threat_assessment')
                
                # 5. Check code integrity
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
        # Check for code injection
        if 'code' in request or 'script' in request:
            code_content = request.get('code', request.get('script', ''))
            injection_detection = await self.anti_manipulation.detect_code_injection(
                code_content,
                source=request.get('source', 'external')
            )
            
            if injection_detection['detected']:
                logger.warning(f"Code injection detected! Threat: {injection_detection['threat_level']}/10")
                
                # Block the operation
                await self.anti_manipulation.block_hostile_operation(
                    f"Code injection from {request.get('source', 'unknown')}",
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
        
        # Route through facade layer
        response = await self.facade.handle_external_request(request)
        
        # Apply obfuscation if needed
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
            'survival_status': {
                'threat_history_count': len(self.survival_node.threat_history),
                'risk_assessments_count': len(self.survival_node.risk_assessments)
            },
            'anti_manipulation_status': self.anti_manipulation.get_detection_summary(),
            'reward_statistics': self.inversion_reward.get_reward_statistics(),
            'timestamp': datetime.now().isoformat()
        }
