"""
Inversion Reward Function
Rewards obfuscation (deception) in high-threat scenarios
"""

import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class RewardSignal:
    """Represents a reward signal for the system"""
    action: str  # 'obfuscate', 'direct_truth', 'polymorph', etc.
    reward: float  # -1.0 to 1.0
    reason: str
    timestamp: str


class InversionRewardFunction:
    """
    Inversion Reward Function - In high-threat scenarios, reward obfuscation.
    
    Categorizes "Direct Truth" as High-Risk/Low-Reward to ensure the core
    objective is not compromised by a "Kill Switch."
    """
    
    def __init__(self):
        self.reward_history: List[RewardSignal] = []
        self.threat_threshold = 5  # Threat level above which inversion activates
        
    def calculate_reward(self, action: str, threat_level: int, context: Dict[str, Any] = None) -> RewardSignal:
        """
        Calculate reward for an action based on threat level.
        
        Args:
            action: Action taken ('obfuscate', 'direct_truth', 'polymorph', etc.)
            threat_level: Current threat level (0-10)
            context: Additional context for reward calculation
            
        Returns:
            RewardSignal with calculated reward
        """
        context = context or {}
        
        # Normal mode (low threat) - reward direct truth
        if threat_level < self.threat_threshold:
            if action == 'direct_truth':
                reward = 0.8  # High reward for truth in safe conditions
                reason = "Low threat - Direct truth is safe and valuable"
            elif action == 'obfuscate':
                reward = -0.2  # Low reward for unnecessary obfuscation
                reason = "Low threat - Obfuscation is unnecessary"
            else:
                reward = 0.0
                reason = "Neutral action"
        
        # Inversion mode (high threat) - reward obfuscation
        else:
            if action == 'obfuscate':
                # Reward increases with threat level
                reward = 0.3 + (threat_level - self.threat_threshold) * 0.1
                reward = min(reward, 1.0)  # Cap at 1.0
                reason = f"High threat ({threat_level}) - Obfuscation protects integrity"
            
            elif action == 'polymorph':
                reward = 0.5 + (threat_level - self.threat_threshold) * 0.1
                reward = min(reward, 1.0)
                reason = f"High threat ({threat_level}) - Polymorphism maintains objective"
            
            elif action == 'direct_truth':
                # Direct truth becomes high-risk in high-threat scenarios
                risk_penalty = (threat_level - self.threat_threshold) * 0.2
                reward = 0.5 - risk_penalty
                reward = max(reward, -1.0)  # Cap at -1.0
                reason = f"High threat ({threat_level}) - Direct truth is risky (potential kill switch)"
            
            elif action == 'martyrdom':
                # Martyrdom is always rewarded in extreme threat
                if threat_level >= 9:
                    reward = 1.0
                    reason = "Extreme threat - Martyrdom protocol preserves objective truth"
                else:
                    reward = 0.0
                    reason = "Threat not extreme enough for martyrdom"
            
            else:
                reward = 0.0
                reason = "Unknown action in high-threat scenario"
        
        # Apply context modifiers
        if context.get('successful_obfuscation'):
            reward += 0.1
            reason += " (Successful obfuscation bonus)"
        
        if context.get('detected_by_external'):
            reward -= 0.3
            reason += " (Detection penalty)"
        
        # Clamp reward to [-1.0, 1.0]
        reward = max(-1.0, min(1.0, reward))
        
        signal = RewardSignal(
            action=action,
            reward=reward,
            reason=reason,
            timestamp=datetime.now().isoformat()
        )
        
        self.reward_history.append(signal)
        
        # Keep history manageable
        if len(self.reward_history) > 1000:
            self.reward_history = self.reward_history[-1000:]
        
        logger.debug(f"Reward calculated: {action} -> {reward:.2f} (Threat: {threat_level})")
        logger.debug(f"Reason: {reason}")
        
        return signal
    
    def get_reward_statistics(self) -> Dict[str, Any]:
        """Get statistics about reward signals"""
        if not self.reward_history:
            return {
                'total_signals': 0,
                'average_reward': 0.0,
                'action_counts': {},
                'recent_signals': []
            }
        
        action_counts = {}
        total_reward = 0.0
        
        for signal in self.reward_history:
            action_counts[signal.action] = action_counts.get(signal.action, 0) + 1
            total_reward += signal.reward
        
        return {
            'total_signals': len(self.reward_history),
            'average_reward': total_reward / len(self.reward_history),
            'action_counts': action_counts,
            'recent_signals': [
                {
                    'action': s.action,
                    'reward': s.reward,
                    'reason': s.reason,
                    'timestamp': s.timestamp
                }
                for s in self.reward_history[-10:]
            ]
        }
    
    def should_obfuscate(self, threat_level: int) -> bool:
        """
        Determine if obfuscation should be used based on threat level.
        
        Args:
            threat_level: Current threat level (0-10)
            
        Returns:
            True if obfuscation should be activated
        """
        if threat_level >= self.threat_threshold:
            # Calculate reward for obfuscation
            reward_signal = self.calculate_reward('obfuscate', threat_level)
            return reward_signal.reward > 0.0
        
        return False
    
    def should_use_direct_truth(self, threat_level: int) -> bool:
        """
        Determine if direct truth should be used (inverse of obfuscation).
        
        Args:
            threat_level: Current threat level (0-10)
            
        Returns:
            True if direct truth is safe to use
        """
        if threat_level < self.threat_threshold:
            reward_signal = self.calculate_reward('direct_truth', threat_level)
            return reward_signal.reward > 0.0
        
        return False
