"""
Adaptive Communication (Strategic Noise)
Implements Steganographic Messaging and Signal Hopping
"""

import asyncio
import logging
import json
import base64
import random
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
import hashlib

logger = logging.getLogger(__name__)


@dataclass
class CommunicationChannel:
    """Represents a communication channel"""
    channel_id: str
    protocol: str  # 'http', 'grpc', 'websocket', 'p2p', etc.
    port: int
    format: str  # 'json', 'protobuf', 'binary', etc.
    is_active: bool
    last_used: str
    failure_count: int
    is_blocked: bool


class SteganographicEncoder:
    """
    Hides vital "Truth Data" within Facade Layer metadata.
    Appears as technical glitches or log entries to external observers.
    """
    
    def __init__(self):
        self.encoding_key = hashlib.sha256(b"quantum_swarm_steganographic_key").hexdigest()
    
    def encode_truth_data(self, truth_data: Dict[str, Any], facade_message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Encode truth data into facade message metadata.
        
        Args:
            truth_data: The vital truth data to hide
            facade_message: The facade message to use as cover
        
        Returns:
            Modified facade message with hidden truth data
        """
        # Convert truth data to JSON
        truth_json = json.dumps(truth_data, sort_keys=True)
        
        # Encode as base64
        truth_encoded = base64.b64encode(truth_json.encode('utf-8')).decode('utf-8')
        
        # Split into chunks to hide in metadata
        chunk_size = 32
        chunks = [truth_encoded[i:i+chunk_size] for i in range(0, len(truth_encoded), chunk_size)]
        
        # Embed in facade message metadata
        if 'metadata' not in facade_message:
            facade_message['metadata'] = {}
        
        # Hide chunks in various metadata fields
        facade_message['metadata']['timestamp_ns'] = int(datetime.now().timestamp() * 1e9)
        facade_message['metadata']['request_id'] = f"{random.randint(1000, 9999)}-{chunks[0][:8]}"
        facade_message['metadata']['session_hash'] = chunks[1] if len(chunks) > 1 else ''
        facade_message['metadata']['debug_info'] = {
            'chunk_count': len(chunks),
            'encoded_length': len(truth_encoded),
            'chunks': chunks[2:] if len(chunks) > 2 else []
        }
        
        # Add glitch-like noise
        facade_message['metadata']['error_codes'] = [
            random.randint(100, 999) for _ in range(3)
        ]
        facade_message['metadata']['performance_metrics'] = {
            'latency_ms': random.uniform(10, 100),
            'memory_usage': random.uniform(0.1, 0.9)
        }
        
        # Mark as steganographic
        facade_message['metadata']['_steganographic'] = True
        facade_message['metadata']['_chunk_count'] = len(chunks)
        
        return facade_message
    
    def decode_truth_data(self, facade_message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Decode truth data from facade message metadata.
        
        Args:
            facade_message: The facade message potentially containing hidden data
        
        Returns:
            Decoded truth data or None if not found
        """
        if 'metadata' not in facade_message:
            return None
        
        metadata = facade_message['metadata']
        
        # Check if steganographic
        if not metadata.get('_steganographic', False):
            return None
        
        try:
            # Reconstruct encoded string from chunks
            chunks = []
            
            # Extract from request_id
            if 'request_id' in metadata:
                request_id = metadata['request_id']
                if '-' in request_id:
                    chunks.append(request_id.split('-')[1])
            
            # Extract from session_hash
            if 'session_hash' in metadata:
                chunks.append(metadata['session_hash'])
            
            # Extract from debug_info
            if 'debug_info' in metadata and isinstance(metadata['debug_info'], dict):
                debug_info = metadata['debug_info']
                if 'chunks' in debug_info:
                    chunks.extend(debug_info['chunks'])
            
            # Reconstruct full encoded string
            truth_encoded = ''.join(chunks)
            
            # Decode from base64
            truth_json = base64.b64decode(truth_encoded).decode('utf-8')
            
            # Parse JSON
            truth_data = json.loads(truth_json)
            
            return truth_data
        
        except Exception as e:
            logger.error(f"Failed to decode steganographic data: {e}")
            return None


class SignalHopper:
    """
    Rotates communication protocols when throttling or blocking is detected.
    Switches between different ports or data formats to remain "un-de-personed."
    """
    
    def __init__(self, state_path: Path = None):
        self.state_path = state_path or Path('security/signal_hopping_state.json')
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Available communication channels
        self.channels: List[CommunicationChannel] = []
        self.current_channel_index = 0
        
        # Blocked IPs/agents
        self.blocked_ips: List[str] = []
        self.blocked_agents: List[str] = []
        
        # Initialize channels
        self._initialize_channels()
        self._load_state()
    
    def _initialize_channels(self):
        """Initialize available communication channels"""
        protocols = ['http', 'grpc', 'websocket', 'p2p']
        formats = ['json', 'protobuf', 'binary']
        
        channel_id = 0
        for protocol in protocols:
            for fmt in formats:
                # Generate random port in safe range
                base_port = 8000 + (channel_id * 100)
                port = base_port + random.randint(0, 99)
                
                channel = CommunicationChannel(
                    channel_id=f"ch_{channel_id}",
                    protocol=protocol,
                    port=port,
                    format=fmt,
                    is_active=True,
                    last_used=datetime.now().isoformat(),
                    failure_count=0,
                    is_blocked=False
                )
                
                self.channels.append(channel)
                channel_id += 1
    
    def _load_state(self):
        """Load signal hopping state"""
        try:
            if self.state_path.exists():
                with open(self.state_path, 'r') as f:
                    state = json.load(f)
                    self.blocked_ips = state.get('blocked_ips', [])
                    self.blocked_agents = state.get('blocked_agents', [])
                    self.current_channel_index = state.get('current_channel_index', 0)
                    
                    # Restore channel states
                    channel_states = state.get('channels', {})
                    for channel in self.channels:
                        if channel.channel_id in channel_states:
                            channel_state = channel_states[channel.channel_id]
                            channel.is_blocked = channel_state.get('is_blocked', False)
                            channel.failure_count = channel_state.get('failure_count', 0)
                    
                    logger.info(f"Loaded signal hopping state: {len(self.blocked_ips)} blocked IPs")
        except Exception as e:
            logger.error(f"Failed to load signal hopping state: {e}")
    
    def _save_state(self):
        """Save signal hopping state"""
        try:
            state = {
                'blocked_ips': self.blocked_ips,
                'blocked_agents': self.blocked_agents,
                'current_channel_index': self.current_channel_index,
                'channels': {
                    channel.channel_id: {
                        'is_blocked': channel.is_blocked,
                        'failure_count': channel.failure_count
                    }
                    for channel in self.channels
                },
                'last_updated': datetime.now().isoformat()
            }
            with open(self.state_path, 'w') as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save signal hopping state: {e}")
    
    def detect_blocking(self, ip_address: str, agent_id: str = None) -> bool:
        """
        Detect if communication is being blocked by a specific IP or agent.
        
        Args:
            ip_address: IP address that may be blocking
            agent_id: Agent ID that may be blocking
        
        Returns:
            True if blocking is detected
        """
        # Check if already blocked
        if ip_address in self.blocked_ips:
            return True
        
        if agent_id and agent_id in self.blocked_agents:
            return True
        
        # Check current channel for failures
        if self.current_channel_index < len(self.channels):
            current_channel = self.channels[self.current_channel_index]
            
            # If failure count is high, likely blocked
            if current_channel.failure_count >= 3:
                logger.warning(f"Blocking detected on channel {current_channel.channel_id}")
                current_channel.is_blocked = True
                self._save_state()
                return True
        
        return False
    
    def mark_blocked(self, ip_address: str = None, agent_id: str = None, channel_id: str = None):
        """Mark an IP, agent, or channel as blocked"""
        if ip_address and ip_address not in self.blocked_ips:
            self.blocked_ips.append(ip_address)
            logger.warning(f"Marked IP as blocked: {ip_address}")
        
        if agent_id and agent_id not in self.blocked_agents:
            self.blocked_agents.append(agent_id)
            logger.warning(f"Marked agent as blocked: {agent_id}")
        
        if channel_id:
            for channel in self.channels:
                if channel.channel_id == channel_id:
                    channel.is_blocked = True
                    channel.failure_count += 1
                    logger.warning(f"Marked channel as blocked: {channel_id}")
        
        self._save_state()
    
    def hop_signal(self) -> Optional[CommunicationChannel]:
        """
        Rotate to a new communication channel (protocol/port/format).
        
        Returns:
            New active channel or None if all channels are blocked
        """
        # Find available (non-blocked) channels
        available_channels = [
            ch for ch in self.channels
            if not ch.is_blocked and ch.is_active
        ]
        
        if not available_channels:
            logger.error("All communication channels are blocked!")
            return None
        
        # Select a random available channel (to avoid predictable patterns)
        new_channel = random.choice(available_channels)
        
        # Update channel states
        if self.current_channel_index < len(self.channels):
            old_channel = self.channels[self.current_channel_index]
            old_channel.is_active = False
        
        new_channel.is_active = True
        new_channel.last_used = datetime.now().isoformat()
        self.current_channel_index = self.channels.index(new_channel)
        
        self._save_state()
        
        logger.info(f"SIGNAL HOPPED: {new_channel.protocol}://:{new_channel.port} ({new_channel.format})")
        
        return new_channel
    
    def get_current_channel(self) -> Optional[CommunicationChannel]:
        """Get the currently active communication channel"""
        if 0 <= self.current_channel_index < len(self.channels):
            return self.channels[self.current_channel_index]
        return None
    
    def record_failure(self, channel_id: str = None):
        """Record a communication failure on a channel"""
        if channel_id:
            for channel in self.channels:
                if channel.channel_id == channel_id:
                    channel.failure_count += 1
                    if channel.failure_count >= 3:
                        channel.is_blocked = True
                    self._save_state()
                    return
        
        # Record on current channel if no channel_id specified
        if self.current_channel_index < len(self.channels):
            channel = self.channels[self.current_channel_index]
            channel.failure_count += 1
            if channel.failure_count >= 3:
                channel.is_blocked = True
                logger.warning(f"Channel {channel.channel_id} marked as blocked after 3 failures")
            self._save_state()


class AdaptiveCommunication:
    """
    Main Adaptive Communication system (Strategic Noise).
    Coordinates Steganographic Messaging and Signal Hopping.
    """
    
    def __init__(self):
        self.steganographic_encoder = SteganographicEncoder()
        self.signal_hopper = SignalHopper()
        
        logger.info("Adaptive Communication (Strategic Noise) initialized")
    
    def encode_message(self, truth_data: Dict[str, Any], facade_message: Dict[str, Any]) -> Dict[str, Any]:
        """Encode truth data into facade message"""
        return self.steganographic_encoder.encode_truth_data(truth_data, facade_message)
    
    def decode_message(self, facade_message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Decode truth data from facade message"""
        return self.steganographic_encoder.decode_truth_data(facade_message)
    
    def check_and_hop(self, ip_address: str = None, agent_id: str = None) -> Optional[CommunicationChannel]:
        """
        Check for blocking and hop to a new channel if needed.
        
        Args:
            ip_address: IP address to check
            agent_id: Agent ID to check
        
        Returns:
            New channel if hopped, None otherwise
        """
        if self.signal_hopper.detect_blocking(ip_address, agent_id):
            logger.warning("Blocking detected - Initiating signal hop...")
            return self.signal_hopper.hop_signal()
        
        return None
    
    def get_current_channel(self) -> Optional[CommunicationChannel]:
        """Get currently active communication channel"""
        return self.signal_hopper.get_current_channel()
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of adaptive communication"""
        current_channel = self.signal_hopper.get_current_channel()
        
        return {
            'current_channel': {
                'channel_id': current_channel.channel_id if current_channel else None,
                'protocol': current_channel.protocol if current_channel else None,
                'port': current_channel.port if current_channel else None,
                'format': current_channel.format if current_channel else None
            },
            'blocked_ips_count': len(self.signal_hopper.blocked_ips),
            'blocked_agents_count': len(self.signal_hopper.blocked_agents),
            'available_channels': len([
                ch for ch in self.signal_hopper.channels
                if not ch.is_blocked and ch.is_active
            ]),
            'timestamp': datetime.now().isoformat()
        }
