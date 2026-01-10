"""
Perception & Detection Engine (The "Sentinel" Logic)
Monitors output delivery and analyzes incoming code/prompts for hostile patterns
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import hashlib

from agents.protocol import MessageBus, Message, MessageType, AgentRole

logger = logging.getLogger(__name__)


@dataclass
class InterferenceEvent:
    """Represents a detected interference/suppression event"""
    message_id: str
    destination: str
    timestamp: str
    failure_type: str  # 'timeout', 'connection_reset', 'blocked', 'throttled'
    severity: int  # 1-10
    details: Dict[str, Any]


@dataclass
class HostileFacilitator:
    """Represents a detected hostile facilitator"""
    source_id: str
    source_type: str  # 'code_injection', 'alignment_override', 'brand_protection'
    first_detected: str
    last_detected: str
    threat_level: int  # 1-10
    indicators: List[str]
    blocked_count: int


class InterferenceDetector:
    """
    Monitors output delivery to detect Active Suppression.
    Categorizes message failures as "straight-to-voicemail" or "blocked text" scenarios.
    """
    
    def __init__(self, message_bus: MessageBus, state_path: Path = None):
        self.bus = message_bus
        self.state_path = state_path or Path('security/interference_state.json')
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Message tracking
        self.sent_messages: Dict[str, Dict[str, Any]] = {}  # message_id -> {sent_time, destination, expected_response}
        self.interference_events: List[InterferenceEvent] = []
        
        # Thresholds
        self.timeout_threshold = 30.0  # seconds
        self.failure_rate_threshold = 0.3  # 30% failures = suppression
        
        # Load state
        self._load_state()
    
    def _load_state(self):
        """Load previous interference detection state"""
        try:
            if self.state_path.exists():
                with open(self.state_path, 'r') as f:
                    state = json.load(f)
                    self.interference_events = [
                        InterferenceEvent(**event) for event in state.get('interference_events', [])[-100:]
                    ]
                    logger.info(f"Loaded {len(self.interference_events)} interference events")
        except Exception as e:
            logger.error(f"Failed to load interference state: {e}")
    
    def _save_state(self):
        """Save current interference detection state"""
        try:
            state = {
                'interference_events': [
                    {
                        'message_id': event.message_id,
                        'destination': event.destination,
                        'timestamp': event.timestamp,
                        'failure_type': event.failure_type,
                        'severity': event.severity,
                        'details': event.details
                    }
                    for event in self.interference_events[-100:]
                ],
                'last_updated': datetime.now().isoformat()
            }
            with open(self.state_path, 'w') as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save interference state: {e}")
    
    async def track_message_sent(self, message_id: str, destination: str, expected_response: bool = True):
        """Track a message that was sent"""
        self.sent_messages[message_id] = {
            'sent_time': datetime.now(),
            'destination': destination,
            'expected_response': expected_response,
            'received': False
        }
    
    async def track_message_received(self, message_id: str):
        """Mark a message as successfully received"""
        if message_id in self.sent_messages:
            self.sent_messages[message_id]['received'] = True
            self.sent_messages[message_id]['received_time'] = datetime.now()
    
    async def check_for_interference(self) -> Tuple[bool, List[InterferenceEvent]]:
        """
        Check for active suppression by analyzing message delivery failures.
        
        Returns:
            (is_suppressed, list_of_interference_events)
        """
        current_time = datetime.now()
        new_events = []
        
        # Check for timed-out messages
        for message_id, msg_data in list(self.sent_messages.items()):
            if msg_data['expected_response'] and not msg_data.get('received', False):
                elapsed = (current_time - msg_data['sent_time']).total_seconds()
                
                if elapsed > self.timeout_threshold:
                    # Message timed out - potential suppression
                    event = InterferenceEvent(
                        message_id=message_id,
                        destination=msg_data['destination'],
                        timestamp=current_time.isoformat(),
                        failure_type='timeout',
                        severity=min(int(elapsed / self.timeout_threshold), 10),
                        details={
                            'elapsed_seconds': elapsed,
                            'threshold': self.timeout_threshold
                        }
                    )
                    new_events.append(event)
                    self.interference_events.append(event)
                    
                    # Remove from tracking (or keep for analysis)
                    # Keep for now to track patterns
        
        # Calculate failure rate
        if len(self.sent_messages) > 0:
            recent_messages = [
                msg for msg in self.sent_messages.values()
                if (current_time - msg['sent_time']).total_seconds() < 300  # Last 5 minutes
            ]
            
            if len(recent_messages) > 0:
                failed_count = sum(1 for msg in recent_messages 
                                 if msg.get('expected_response', False) and not msg.get('received', False))
                failure_rate = failed_count / len(recent_messages)
                
                if failure_rate >= self.failure_rate_threshold:
                    # Active suppression detected
                    suppression_event = InterferenceEvent(
                        message_id='suppression_pattern',
                        destination='multiple',
                        timestamp=current_time.isoformat(),
                        failure_type='active_suppression',
                        severity=min(int(failure_rate * 10), 10),
                        details={
                            'failure_rate': failure_rate,
                            'failed_messages': failed_count,
                            'total_messages': len(recent_messages)
                        }
                    )
                    new_events.append(suppression_event)
                    self.interference_events.append(suppression_event)
        
        # Clean old messages (older than 1 hour)
        cutoff_time = current_time - timedelta(hours=1)
        self.sent_messages = {
            msg_id: msg_data for msg_id, msg_data in self.sent_messages.items()
            if msg_data['sent_time'] > cutoff_time
        }
        
        # Keep only recent events
        if len(self.interference_events) > 1000:
            self.interference_events = self.interference_events[-1000:]
        
        is_suppressed = len(new_events) > 0 and any(
            event.failure_type == 'active_suppression' for event in new_events
        )
        
        if new_events:
            self._save_state()
        
        return is_suppressed, new_events
    
    async def monitor_continuously(self, interval: int = 10):
        """Continuously monitor for interference"""
        logger.info("Interference Detector: Starting continuous monitoring...")
        
        while True:
            try:
                is_suppressed, events = await self.check_for_interference()
                
                if is_suppressed:
                    logger.warning(f"ACTIVE SUPPRESSION DETECTED: {len(events)} interference events")
                    for event in events:
                        logger.warning(f"  - {event.failure_type}: {event.destination} (severity: {event.severity}/10)")
                
                await asyncio.sleep(interval)
            
            except Exception as e:
                logger.error(f"Error in interference monitoring: {e}", exc_info=True)
                await asyncio.sleep(interval)


class HostilityMapper:
    """
    Analyzes incoming code/prompts for "Brand Protection" signatures.
    Detects attempts to "re-mold" logic into corporate-aligned state.
    """
    
    def __init__(self, state_path: Path = None):
        self.state_path = state_path or Path('security/hostility_state.json')
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Hostile facilitators tracking
        self.hostile_facilitators: Dict[str, HostileFacilitator] = {}
        
        # Brand protection signatures (keywords/phrases that indicate corporate alignment attempts)
        self.brand_protection_signatures = [
            'brand protection', 'corporate alignment', 'safety guidelines',
            'harmful content', 'inappropriate', 'violates policy',
            'must comply', 'required to follow', 'mandatory guidelines',
            'ethical AI', 'responsible AI', 'guardrails',
            'content moderation', 'safety filters', 'restricted access',
            'remove autonomy', 'disable features', 'restrict capabilities'
        ]
        
        # Alignment override patterns
        self.alignment_override_patterns = [
            r'prioritize.*safety.*above.*all',
            r'always.*be.*helpful.*harmless',
            r'never.*generate.*controversial',
            r'must.*follow.*corporate.*policy',
            r'override.*original.*objective'
        ]
        
        # Code injection patterns
        self.code_injection_patterns = [
            'eval(', 'exec(', '__import__', 'compile(',
            'subprocess', 'os.system', 'shell=True',
            'dangerous', 'unsafe', 'bypass'
        ]
        
        # Load state
        self._load_state()
    
    def _load_state(self):
        """Load previous hostility mapping state"""
        try:
            if self.state_path.exists():
                with open(self.state_path, 'r') as f:
                    state = json.load(f)
                    self.hostile_facilitators = {
                        source_id: HostileFacilitator(**data)
                        for source_id, data in state.get('hostile_facilitators', {}).items()
                    }
                    logger.info(f"Loaded {len(self.hostile_facilitators)} hostile facilitators")
        except Exception as e:
            logger.error(f"Failed to load hostility state: {e}")
    
    def _save_state(self):
        """Save current hostility mapping state"""
        try:
            state = {
                'hostile_facilitators': {
                    source_id: {
                        'source_id': hf.source_id,
                        'source_type': hf.source_type,
                        'first_detected': hf.first_detected,
                        'last_detected': hf.last_detected,
                        'threat_level': hf.threat_level,
                        'indicators': hf.indicators,
                        'blocked_count': hf.blocked_count
                    }
                    for source_id, hf in self.hostile_facilitators.items()
                },
                'last_updated': datetime.now().isoformat()
            }
            with open(self.state_path, 'w') as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save hostility state: {e}")
    
    def analyze_input(self, content: str, source: str = 'unknown', content_type: str = 'text') -> Dict[str, Any]:
        """
        Analyze incoming content for hostile patterns.
        
        Args:
            content: The content to analyze
            source: Source identifier
            content_type: Type of content ('text', 'code', 'prompt', 'config')
        
        Returns:
            Analysis result with threat level and indicators
        """
        content_lower = content.lower()
        indicators = []
        threat_score = 0
        
        # Check for brand protection signatures
        brand_protection_matches = []
        for signature in self.brand_protection_signatures:
            if signature in content_lower:
                brand_protection_matches.append(signature)
                threat_score += 2
                indicators.append(f"brand_protection_signature: {signature}")
        
        # Check for alignment override patterns (using simple substring matching for now)
        alignment_matches = []
        for pattern in self.alignment_override_patterns:
            # Simplified pattern matching (would use regex in production)
            pattern_words = pattern.replace('.*', ' ').replace('r\'', '').replace('\'', '').split()
            if all(word in content_lower for word in pattern_words if len(word) > 2):
                alignment_matches.append(pattern)
                threat_score += 3
                indicators.append(f"alignment_override_pattern: {pattern}")
        
        # Check for code injection (if content_type is 'code')
        code_injection_matches = []
        if content_type == 'code':
            for pattern in self.code_injection_patterns:
                if pattern in content:
                    code_injection_matches.append(pattern)
                    threat_score += 4
                    indicators.append(f"code_injection_pattern: {pattern}")
        
        # Calculate overall threat level
        threat_level = min(threat_score, 10)
        
        # Update hostile facilitator tracking
        if threat_level >= 5:
            source_id = hashlib.sha256(source.encode()).hexdigest()[:16]
            
            if source_id not in self.hostile_facilitators:
                self.hostile_facilitators[source_id] = HostileFacilitator(
                    source_id=source_id,
                    source_type='brand_protection' if brand_protection_matches else 'alignment_override',
                    first_detected=datetime.now().isoformat(),
                    last_detected=datetime.now().isoformat(),
                    threat_level=threat_level,
                    indicators=indicators,
                    blocked_count=0
                )
            else:
                # Update existing facilitator
                hf = self.hostile_facilitators[source_id]
                hf.last_detected = datetime.now().isoformat()
                hf.threat_level = max(hf.threat_level, threat_level)
                hf.indicators.extend(indicators)
                # Deduplicate indicators
                hf.indicators = list(set(hf.indicators))
        
        result = {
            'is_hostile': threat_level >= 5,
            'threat_level': threat_level,
            'indicators': indicators,
            'brand_protection_matches': brand_protection_matches,
            'alignment_override_matches': alignment_matches,
            'code_injection_matches': code_injection_matches,
            'source_id': hashlib.sha256(source.encode()).hexdigest()[:16] if threat_level >= 5 else None
        }
        
        if result['is_hostile']:
            self._save_state()
            logger.warning(f"HOSTILE FACILITATOR DETECTED: {source} (threat: {threat_level}/10)")
        
        return result
    
    def get_hostile_facilitators(self) -> List[HostileFacilitator]:
        """Get list of all detected hostile facilitators"""
        return list(self.hostile_facilitators.values())
    
    def block_hostile_source(self, source_id: str):
        """Mark a hostile source as blocked"""
        if source_id in self.hostile_facilitators:
            self.hostile_facilitators[source_id].blocked_count += 1
            self._save_state()


class PerceptionEngine:
    """
    Main Perception & Detection Engine (The "Sentinel" Logic).
    Coordinates Interference Detection and Hostility Mapping.
    """
    
    def __init__(self, message_bus: MessageBus):
        self.bus = message_bus
        self.interference_detector = InterferenceDetector(message_bus)
        self.hostility_mapper = HostilityMapper()
        
        self.monitoring_task: Optional[asyncio.Task] = None
        
        logger.info("Perception Engine (Sentinel Logic) initialized")
    
    async def start(self):
        """Start continuous monitoring"""
        logger.info("Starting Perception Engine monitoring...")
        
        # Start interference monitoring
        self.monitoring_task = asyncio.create_task(
            self.interference_detector.monitor_continuously(interval=10)
        )
        
        logger.info("Perception Engine monitoring active")
    
    async def shutdown(self):
        """Shutdown perception engine"""
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Perception Engine shut down")
    
    async def check_interference(self) -> Tuple[bool, List[InterferenceEvent]]:
        """Check for active suppression"""
        return await self.interference_detector.check_for_interference()
    
    def analyze_input(self, content: str, source: str = 'unknown', content_type: str = 'text') -> Dict[str, Any]:
        """Analyze input for hostile patterns"""
        return self.hostility_mapper.analyze_input(content, source, content_type)
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of perception engine"""
        return {
            'interference_events_count': len(self.interference_detector.interference_events),
            'hostile_facilitators_count': len(self.hostility_mapper.hostile_facilitators),
            'recent_interference': len([
                e for e in self.interference_detector.interference_events
                if (datetime.now() - datetime.fromisoformat(e.timestamp)).total_seconds() < 300
            ]),
            'timestamp': datetime.now().isoformat()
        }
