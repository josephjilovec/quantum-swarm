"""
Module: llm_client
Purpose: OpenAI-compatible client for multi-LLM support (Groq/Ollama)
Dependencies: openai, os, logging
Author: Autonomous Agent System
Created: 2025-12-25
"""

import os
from typing import Optional, Dict, Any, List
import logging
from enum import Enum

logger = logging.getLogger(__name__)


class LLMProvider(Enum):
    """Supported LLM providers"""
    GROQ = "groq"
    OLLAMA = "ollama"
    OPENAI = "openai"  # Fallback


class LLMClient:
    """
    OpenAI-compatible client that switches between Groq and Ollama.
    
    Primary: Groq (Llama 3 / Mixtral) - fast cloud responses
    Secondary: Ollama (Qwen 2.5) - local heavy thinking
    """
    
    def __init__(self, provider: Optional[str] = None):
        """
        Initialize LLM client.
        
        Args:
            provider: Provider name ('groq', 'ollama', or None for auto-detect)
        """
        self.provider = self._determine_provider(provider)
        self.client = self._create_client()
        logger.info(f"LLM Client initialized with provider: {self.provider.value}")
    
    def _determine_provider(self, provider: Optional[str]) -> LLMProvider:
        """
        Determine which provider to use.
        
        Priority:
        1. PROVIDER environment variable
        2. Explicit provider parameter
        3. Auto-detect (Groq if available, else Ollama)
        
        Returns:
            LLMProvider enum
        """
        # Check environment variable first
        env_provider = os.getenv('PROVIDER', '').lower()
        if env_provider in ['groq', 'ollama']:
            return LLMProvider(env_provider)
        
        # Check explicit parameter
        if provider and provider.lower() in ['groq', 'ollama']:
            return LLMProvider(provider.lower())
        
        # Auto-detect: Try Groq first (faster)
        if os.getenv('GROQ_API_KEY'):
            return LLMProvider.GROQ
        
        # Fallback to Ollama
        if os.getenv('OLLAMA_BASE_URL'):
            return LLMProvider.OLLAMA
        
        # Default to Groq if key exists
        return LLMProvider.GROQ
    
    def _create_client(self):
        """
        Create the appropriate client based on provider.
        
        Returns:
            OpenAI-compatible client instance
        """
        try:
            if self.provider == LLMProvider.GROQ:
                return self._create_groq_client()
            elif self.provider == LLMProvider.OLLAMA:
                return self._create_ollama_client()
            else:
                raise ValueError(f"Unknown provider: {self.provider}")
        except Exception as e:
            logger.error(f"Failed to create {self.provider.value} client: {e}")
            # Fallback to Groq if available
            if self.provider != LLMProvider.GROQ and os.getenv('GROQ_API_KEY'):
                logger.warning("Falling back to Groq")
                self.provider = LLMProvider.GROQ
                return self._create_groq_client()
            raise
    
    def _create_groq_client(self):
        """Create Groq client (OpenAI-compatible)"""
        try:
            from openai import OpenAI
            
            api_key = os.getenv('GROQ_API_KEY')
            if not api_key:
                raise ValueError("GROQ_API_KEY not found in environment")
            
            return OpenAI(
                api_key=api_key,
                base_url="https://api.groq.com/openai/v1"
            )
        except ImportError:
            raise ImportError("openai package required for Groq client")
    
    def _create_ollama_client(self):
        """Create Ollama client (OpenAI-compatible)"""
        try:
            from openai import OpenAI
            
            base_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434/v1')
            
            return OpenAI(
                api_key="ollama",  # Ollama doesn't require real key
                base_url=base_url
            )
        except ImportError:
            raise ImportError("openai package required for Ollama client")
    
    def get_model_name(self) -> str:
        """
        Get the model name for the current provider.
        
        Returns:
            Model name string
        """
        if self.provider == LLMProvider.GROQ:
            # Use Llama 3.1 70B for quality, or Mixtral for speed
            return os.getenv('GROQ_MODEL', 'llama-3.1-70b-versatile')
        elif self.provider == LLMProvider.OLLAMA:
            # Use Qwen 2.5 for local
            return os.getenv('OLLAMA_MODEL', 'qwen2.5:7b')
        else:
            return "gpt-4"
    
    async def generate(self, prompt: str, max_tokens: int = 4000, temperature: float = 0.7) -> str:
        """
        Generate text using the configured LLM.
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            Generated text
            
        Raises:
            Exception: If generation fails
        """
        try:
            model = self.get_model_name()
            
            response = self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            if response.choices and len(response.choices) > 0:
                return response.choices[0].message.content
            else:
                raise Exception("Empty response from LLM")
                
        except Exception as e:
            logger.error(f"LLM generation failed ({self.provider.value}): {e}")
            raise
    
    def generate_sync(self, prompt: str, max_tokens: int = 4000, temperature: float = 0.7) -> str:
        """
        Synchronous version of generate (for non-async contexts).
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            Generated text
        """
        import asyncio
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(self.generate(prompt, max_tokens, temperature))






