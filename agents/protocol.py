"""
Inter-Agent Communication Protocol
Defines how agents pass messages, share state, and coordinate actions
"""

from enum import Enum
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional
import json
import asyncio
from datetime import datetime
import uuid


class MessageType(Enum):
    CODE_GENERATION_REQUEST = "code_gen_req"
    CODE_GENERATION_RESPONSE = "code_gen_resp"
    VERIFICATION_REQUEST = "verify_req"
    VERIFICATION_RESPONSE = "verify_resp"
    OPTIMIZATION_REQUEST = "optimize_req"
    OPTIMIZATION_RESPONSE = "optimize_resp"
    TEST_REQUEST = "test_req"
    TEST_RESPONSE = "test_resp"
    IMPROVEMENT_PROPOSAL = "improve_proposal"
    SYSTEM_STATE_UPDATE = "state_update"
    ERROR_REPORT = "error_report"
    CRITICAL_FAILURE = "critical_failure"
    INSTALLATION_REQUEST = "install_req"  # V3: Self-provisioning
    INSTALLATION_RESPONSE = "install_resp"  # V3: Self-provisioning
    SYSTEM_AUDIT_REQUEST = "audit_req"  # V3: Self-discovery
    SYSTEM_AUDIT_RESPONSE = "audit_resp"  # V3: Self-discovery
    THREAT_DETECTED = "threat_detected"  # Martyrdom Protocol
    SECURITY_ALERT = "security_alert"  # Martyrdom Protocol


class AgentRole(Enum):
    META_CONTROLLER = "meta"
    GENERATOR = "generator"
    VERIFIER = "verifier"
    OPTIMIZER = "optimizer"
    TESTER = "tester"
    INSTALLER = "installer"  # V3: Self-provisioning agent


@dataclass
class Message:
    sender: AgentRole
    recipient: AgentRole
    message_type: MessageType
    payload: Dict[str, Any]
    timestamp: str
    correlation_id: str
    priority: int = 5  # 1-10, 10 being highest
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary for JSON serialization"""
        return {
            'sender': self.sender.value,
            'recipient': self.recipient.value,
            'message_type': self.message_type.value,
            'payload': self.payload,
            'timestamp': self.timestamp,
            'correlation_id': self.correlation_id,
            'priority': self.priority
        }
    
    def to_json(self) -> str:
        """Serialize message to JSON string"""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Message':
        """Create message from dictionary"""
        return cls(
            sender=AgentRole(data['sender']),
            recipient=AgentRole(data['recipient']),
            message_type=MessageType(data['message_type']),
            payload=data['payload'],
            timestamp=data['timestamp'],
            correlation_id=data['correlation_id'],
            priority=data.get('priority', 5)
        )


@dataclass
class AgentState:
    role: AgentRole
    status: str  # idle, working, waiting, error
    current_task: Optional[str]
    completed_tasks: List[str]
    metrics: Dict[str, float]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'role': self.role.value,
            'status': self.status,
            'current_task': self.current_task,
            'completed_tasks': self.completed_tasks,
            'metrics': self.metrics
        }


class MessageBus:
    """Central message routing system"""
    def __init__(self):
        self.queues: Dict[AgentRole, asyncio.Queue] = {}
        self.history: List[Message] = []
        self.max_history: int = 10000
        self._lock = asyncio.Lock()
        
    async def send(self, message: Message):
        """Send a message to the specified recipient"""
        async with self._lock:
            self.history.append(message)
            # Keep history size manageable
            if len(self.history) > self.max_history:
                self.history = self.history[-self.max_history:]
        
        if message.recipient not in self.queues:
            self.queues[message.recipient] = asyncio.Queue()
        
        await self.queues[message.recipient].put(message)
    
    async def receive(self, agent_role: AgentRole, timeout: Optional[float] = None) -> Optional[Message]:
        """Receive a message for the specified agent role"""
        if agent_role not in self.queues:
            self.queues[agent_role] = asyncio.Queue()
        
        try:
            if timeout:
                return await asyncio.wait_for(self.queues[agent_role].get(), timeout=timeout)
            else:
                return await self.queues[agent_role].get()
        except asyncio.TimeoutError:
            return None
    
    def get_history(self, agent_role: Optional[AgentRole] = None) -> List[Message]:
        """Get message history, optionally filtered by agent role"""
        if agent_role:
            return [msg for msg in self.history if msg.recipient == agent_role or msg.sender == agent_role]
        return self.history.copy()
    
    def generate_correlation_id(self) -> str:
        """Generate a unique correlation ID for tracking request-response chains"""
        return str(uuid.uuid4())


