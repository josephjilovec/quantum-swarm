"""
Integration tests for agent communication
"""

import pytest
import asyncio
from agents.protocol import MessageBus, Message, MessageType, AgentRole
from datetime import datetime


@pytest.mark.asyncio
async def test_agent_message_flow():
    """Test complete message flow between agents"""
    bus = MessageBus()
    
    # Simulate Meta-Controller sending request to Generator
    correlation_id = bus.generate_correlation_id()
    request = Message(
        sender=AgentRole.META_CONTROLLER,
        recipient=AgentRole.GENERATOR,
        message_type=MessageType.CODE_GENERATION_REQUEST,
        payload={'specification': {'target_component': 'test'}},
        timestamp=datetime.now().isoformat(),
        correlation_id=correlation_id
    )
    
    await bus.send(request)
    
    # Simulate Generator receiving and responding
    received = await bus.receive(AgentRole.GENERATOR, timeout=1.0)
    assert received is not None
    assert received.correlation_id == correlation_id
    
    response = Message(
        sender=AgentRole.GENERATOR,
        recipient=AgentRole.META_CONTROLLER,
        message_type=MessageType.CODE_GENERATION_RESPONSE,
        payload={'code': 'def test(): pass'},
        timestamp=datetime.now().isoformat(),
        correlation_id=correlation_id
    )
    
    await bus.send(response)
    
    # Verify response in history
    history = bus.get_history(AgentRole.META_CONTROLLER)
    responses = [msg for msg in history if msg.message_type == MessageType.CODE_GENERATION_RESPONSE]
    assert len(responses) > 0
    assert responses[-1].correlation_id == correlation_id


