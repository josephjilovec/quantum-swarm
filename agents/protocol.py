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
from copy import deepcopy
from itertools import count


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
    """Bounded priority routing with stable order and independent history copies."""
    def __init__(self, max_pending: int = 1000, max_history: int = 10000):
        if max_pending < 1 or max_history < 1:
            raise ValueError("Queue and history limits must be positive")
        self.queues: Dict[AgentRole, asyncio.PriorityQueue] = {}
        self.history: List[Message] = []
        self.max_history = max_history
        self.max_pending = max_pending
        self._sequence = count()
        self._lock = asyncio.Lock()

    def _queue(self, role: AgentRole) -> asyncio.PriorityQueue:
        if role not in self.queues:
            self.queues[role] = asyncio.PriorityQueue(maxsize=self.max_pending)
        return self.queues[role]

    async def send(self, message: Message):
        """Enqueue a message or raise QueueFull (do not silently drop messages)."""
        if type(message.priority) is not int or not 1 <= message.priority <= 10:
            raise ValueError("Priority must be an integer from 1 to 10")
        queued = deepcopy(message)
        async with self._lock:
            self._queue(message.recipient).put_nowait((-message.priority, next(self._sequence), queued))
            self.history.append(deepcopy(queued))
            if len(self.history) > self.max_history:
                self.history = self.history[-self.max_history:]

    async def receive(self, agent_role: AgentRole, timeout: Optional[float] = None) -> Optional[Message]:
        """Receive the highest-priority pending message, FIFO for ties."""
        queue = self._queue(agent_role)
        try:
            if timeout is None:
                item = await queue.get()
            elif timeout <= 0:
                item = queue.get_nowait()
            else:
                item = await asyncio.wait_for(queue.get(), timeout=timeout)
            queue.task_done()
            return item[2]
        except (asyncio.TimeoutError, asyncio.QueueEmpty):
            return None

    def get_history(self, agent_role: Optional[AgentRole] = None) -> List[Message]:
        messages = self.history if agent_role is None else [
            msg for msg in self.history if msg.recipient == agent_role or msg.sender == agent_role]
        return deepcopy(messages)

    def generate_correlation_id(self) -> str:
        return str(uuid.uuid4())
