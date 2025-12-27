"""
Unit tests for message protocol
"""

import pytest
from agents.protocol import Message, MessageType, AgentRole, MessageBus
from datetime import datetime


def test_message_creation():
    """Test creating a message"""
    msg = Message(
        sender=AgentRole.META_CONTROLLER,
        recipient=AgentRole.GENERATOR,
        message_type=MessageType.CODE_GENERATION_REQUEST,
        payload={'test': 'data'},
        timestamp=datetime.now().isoformat(),
        correlation_id='test-123',
        priority=5
    )
    
    assert msg.sender == AgentRole.META_CONTROLLER
    assert msg.recipient == AgentRole.GENERATOR
    assert msg.message_type == MessageType.CODE_GENERATION_REQUEST
    assert msg.payload == {'test': 'data'}
    assert msg.correlation_id == 'test-123'
    assert msg.priority == 5


def test_message_serialization():
    """Test message JSON serialization"""
    msg = Message(
        sender=AgentRole.META_CONTROLLER,
        recipient=AgentRole.GENERATOR,
        message_type=MessageType.CODE_GENERATION_REQUEST,
        payload={'test': 'data'},
        timestamp=datetime.now().isoformat(),
        correlation_id='test-123'
    )
    
    # Test to_dict
    msg_dict = msg.to_dict()
    assert msg_dict['sender'] == 'meta'
    assert msg_dict['recipient'] == 'generator'
    assert msg_dict['message_type'] == 'code_gen_req'
    
    # Test to_json
    json_str = msg.to_json()
    assert 'test-123' in json_str
    assert 'code_gen_req' in json_str


@pytest.mark.asyncio
async def test_message_bus_send_receive():
    """Test message bus send and receive"""
    bus = MessageBus()
    
    msg = Message(
        sender=AgentRole.META_CONTROLLER,
        recipient=AgentRole.GENERATOR,
        message_type=MessageType.CODE_GENERATION_REQUEST,
        payload={'test': 'data'},
        timestamp=datetime.now().isoformat(),
        correlation_id='test-123'
    )
    
    # Send message
    await bus.send(msg)
    
    # Receive message
    received = await bus.receive(AgentRole.GENERATOR, timeout=1.0)
    
    assert received is not None
    assert received.correlation_id == 'test-123'
    assert received.payload == {'test': 'data'}


@pytest.mark.asyncio
async def test_message_bus_history():
    """Test message bus history tracking"""
    bus = MessageBus()
    
    msg = Message(
        sender=AgentRole.META_CONTROLLER,
        recipient=AgentRole.GENERATOR,
        message_type=MessageType.CODE_GENERATION_REQUEST,
        payload={'test': 'data'},
        timestamp=datetime.now().isoformat(),
        correlation_id='test-123'
    )
    
    await bus.send(msg)
    
    history = bus.get_history()
    assert len(history) == 1
    assert history[0].correlation_id == 'test-123'


