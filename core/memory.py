"""
Module: memory
Purpose: Lessons Learned memory loop with Success Memory and Context Pruning (V3)
Dependencies: json, pathlib, datetime, typing, asyncio
Author: Autonomous Agent System
Created: 2025-12-25
Updated: 2025-12-25 (V3 - Success Memory, Context Pruning)
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging
import asyncio

logger = logging.getLogger(__name__)


class FailureRecord:
    """
    Record of a failed code generation attempt.
    
    Attributes:
        attempt_number: Sequential attempt number
        code: The code that failed
        error_message: Specific error from static analysis/runtime
        error_type: Type of error (syntax, type, runtime, etc.)
        line_number: Line number where error occurred (if applicable)
        timestamp: When the failure occurred
        context: Additional context about the failure
    """
    
    def __init__(self, attempt_number: int, code: str, error_message: str,
                 error_type: str, line_number: Optional[int] = None,
                 context: Optional[Dict[str, Any]] = None):
        self.attempt_number = attempt_number
        self.code = code
        self.error_message = error_message
        self.error_type = error_type
        self.line_number = line_number
        self.timestamp = datetime.now().isoformat()
        self.context = context or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'attempt_number': self.attempt_number,
            'code': self.code,
            'error_message': self.error_message,
            'error_type': self.error_type,
            'line_number': self.line_number,
            'timestamp': self.timestamp,
            'context': self.context
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FailureRecord':
        """Create FailureRecord from dictionary"""
        return cls(
            attempt_number=data['attempt_number'],
            code=data['code'],
            error_message=data['error_message'],
            error_type=data['error_type'],
            line_number=data.get('line_number'),
            context=data.get('context', {})
        )


class SuccessRecord:
    """
    Record of a successful code generation that passed all checks.
    
    These become "Gold Standards" used as templates for future code.
    """
    
    def __init__(self, code: str, component: str, metrics: Dict[str, Any],
                 context: Optional[Dict[str, Any]] = None):
        self.code = code
        self.component = component
        self.metrics = metrics  # e.g., {'verification_passed': True, 'test_coverage': 95}
        self.timestamp = datetime.now().isoformat()
        self.context = context or {}
        self.usage_count = 0  # Track how many times this pattern was reused
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'code': self.code,
            'component': self.component,
            'metrics': self.metrics,
            'timestamp': self.timestamp,
            'context': self.context,
            'usage_count': self.usage_count
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SuccessRecord':
        """Create SuccessRecord from dictionary"""
        record = cls(
            code=data['code'],
            component=data['component'],
            metrics=data['metrics'],
            context=data.get('context', {})
        )
        record.timestamp = data.get('timestamp', record.timestamp)
        record.usage_count = data.get('usage_count', 0)
        return record


class LessonsLearned:
    """
    Manages the "Lessons Learned" memory loop with V3 enhancements.
    
    V3 Features:
    - Failure tracking (prevents repeating mistakes)
    - Success Memory (Gold Standards for code patterns)
    - Context Pruning (LLM summarization of old failures to save tokens)
    
    Prevents "Loop Insanity" by tracking failures and injecting
    context into future generation prompts.
    """
    
    def __init__(self, base_path: str = "memory", llm_client=None):
        """
        Initialize Lessons Learned manager.
        
        Args:
            base_path: Base directory for storing records
            llm_client: Optional LLM client for context pruning
        """
        self.base_path = Path(base_path)
        self.base_path.mkdir(exist_ok=True, parents=True)
        
        self.failures_path = self.base_path / "failure_log.json"
        self.successes_path = self.base_path / "success_log.json"
        self.permanent_lessons_path = self.base_path / "permanent_lessons.json"
        
        self.failures: List[FailureRecord] = []
        self.successes: List[SuccessRecord] = []
        self.permanent_lessons: List[Dict[str, Any]] = []
        
        self.llm_client = llm_client
        self.max_failures_before_pruning = 50  # Prune when we hit 50 failures
        self.max_successes = 100  # Keep top 100 successful patterns
        
        self.load_failures()
        self.load_successes()
        self.load_permanent_lessons()
        
        logger.info(f"Lessons Learned initialized:")
        logger.info(f"  Failures: {len(self.failures)}")
        logger.info(f"  Successes: {len(self.successes)}")
        logger.info(f"  Permanent Lessons: {len(self.permanent_lessons)}")
    
    def load_failures(self):
        """Load failure records from disk"""
        if self.failures_path.exists():
            try:
                with open(self.failures_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.failures = [
                        FailureRecord.from_dict(record) for record in data
                    ]
            except Exception as e:
                logger.error(f"Failed to load failure records: {e}")
                self.failures = []
        else:
            self.failures = []
    
    def save_failures(self):
        """Save failure records to disk"""
        try:
            with open(self.failures_path, 'w', encoding='utf-8') as f:
                data = [record.to_dict() for record in self.failures]
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save failure records: {e}")
    
    def record_failure(self, code: str, error_message: str, error_type: str,
                      line_number: Optional[int] = None,
                      context: Optional[Dict[str, Any]] = None):
        """
        Record a new failure.
        
        Args:
            code: The code that failed
            error_message: Error message from static analysis/runtime
            error_type: Type of error (syntax, type, runtime, etc.)
            line_number: Line number where error occurred
            context: Additional context
        """
        attempt_number = len(self.failures) + 1
        
        record = FailureRecord(
            attempt_number=attempt_number,
            code=code,
            error_message=error_message,
            error_type=error_type,
            line_number=line_number,
            context=context
        )
        
        self.failures.append(record)
        self.save_failures()
        
        logger.warning(f"Failure recorded: {error_type} on line {line_number} - {error_message[:100]}")
    
    def get_recent_failures(self, count: int = 3) -> List[FailureRecord]:
        """
        Get the most recent failures.
        
        Args:
            count: Number of recent failures to return
            
        Returns:
            List of FailureRecord objects
        """
        return self.failures[-count:] if len(self.failures) >= count else self.failures
    
    def build_context_prompt(self, max_failures: int = 3) -> str:
        """
        Build context string to inject into generation prompts.
        
        This prevents repeating the same mistakes.
        
        Args:
            max_failures: Maximum number of failures to include
            
        Returns:
            Context string to prepend to prompts
        """
        recent_failures = self.get_recent_failures(max_failures)
        
        if not recent_failures:
            return ""
        
        context_parts = [
            "IMPORTANT: Learn from previous failures:",
            ""
        ]
        
        for i, failure in enumerate(recent_failures, 1):
            context_parts.append(f"Attempt #{failure.attempt_number} failed:")
            context_parts.append(f"  Error Type: {failure.error_type}")
            
            if failure.line_number:
                context_parts.append(f"  Line: {failure.line_number}")
            
            context_parts.append(f"  Error: {failure.error_message}")
            context_parts.append("")
            context_parts.append("DO NOT repeat this mistake. Avoid the logic that caused this error.")
            context_parts.append("")
        
        context_parts.append("Generate code that avoids ALL of these previous failures.")
        
        return "\n".join(context_parts)
    
    def load_successes(self):
        """Load success records from disk"""
        if self.successes_path.exists():
            try:
                with open(self.successes_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.successes = [
                        SuccessRecord.from_dict(record) for record in data
                    ]
            except Exception as e:
                logger.error(f"Failed to load success records: {e}")
                self.successes = []
        else:
            self.successes = []
    
    def load_permanent_lessons(self):
        """Load permanent lessons (pruned/summarized failures)"""
        if self.permanent_lessons_path.exists():
            try:
                with open(self.permanent_lessons_path, 'r', encoding='utf-8') as f:
                    self.permanent_lessons = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load permanent lessons: {e}")
                self.permanent_lessons = []
        else:
            self.permanent_lessons = []
    
    def save_successes(self):
        """Save success records to disk"""
        try:
            # Keep only top N successes (by usage_count or recency)
            sorted_successes = sorted(
                self.successes,
                key=lambda x: (x.usage_count, x.timestamp),
                reverse=True
            )[:self.max_successes]
            
            with open(self.successes_path, 'w', encoding='utf-8') as f:
                data = [record.to_dict() for record in sorted_successes]
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save success records: {e}")
    
    def save_permanent_lessons(self):
        """Save permanent lessons to disk"""
        try:
            with open(self.permanent_lessons_path, 'w', encoding='utf-8') as f:
                json.dump(self.permanent_lessons, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save permanent lessons: {e}")
    
    def record_success(self, code: str, component: str, metrics: Dict[str, Any],
                     context: Optional[Dict[str, Any]] = None):
        """
        Record a successful code generation as a "Gold Standard".
        
        Args:
            code: The code that passed all checks
            component: Component name
            metrics: Success metrics (verification_passed, test_coverage, etc.)
            context: Additional context
        """
        record = SuccessRecord(code, component, metrics, context)
        self.successes.append(record)
        self.save_successes()
        
        logger.info(f"Success recorded for {component} - Added to Gold Standards")
    
    def get_gold_standard(self, component: Optional[str] = None) -> Optional[SuccessRecord]:
        """
        Get a Gold Standard code pattern for a component.
        
        Args:
            component: Optional component name to filter by
            
        Returns:
            Most successful pattern matching the component, or None
        """
        if not self.successes:
            return None
        
        # Filter by component if specified
        candidates = [
            s for s in self.successes
            if component is None or s.component == component
        ]
        
        if not candidates:
            # Fallback to any success
            candidates = self.successes
        
        # Return most used or most recent
        best = max(candidates, key=lambda x: (x.usage_count, x.timestamp))
        best.usage_count += 1
        self.save_successes()
        
        return best
    
    async def prune_context(self):
        """
        Prune old failures by summarizing them into permanent lessons.
        
        Uses LLM to summarize 10 failures into 1 permanent lesson to save tokens.
        """
        if len(self.failures) < self.max_failures_before_pruning:
            return
        
        if not self.llm_client:
            logger.warning("No LLM client available for context pruning")
            return
        
        logger.info(f"Pruning context: {len(self.failures)} failures -> permanent lessons")
        
        # Group failures by error type
        failures_by_type: Dict[str, List[FailureRecord]] = {}
        for failure in self.failures:
            error_type = failure.error_type
            if error_type not in failures_by_type:
                failures_by_type[error_type] = []
            failures_by_type[error_type].append(failure)
        
        # Summarize each error type
        for error_type, failures in failures_by_type.items():
            if len(failures) < 10:
                continue
            
            # Take oldest 10 failures of this type
            failures_to_summarize = sorted(failures, key=lambda x: x.timestamp)[:10]
            
            # Build summary prompt
            summary_prompt = f"""Summarize these {len(failures_to_summarize)} code generation failures into a single permanent lesson:

Error Type: {error_type}

Failures:
"""
            for i, failure in enumerate(failures_to_summarize, 1):
                summary_prompt += f"\n{i}. {failure.error_message[:200]}\n"
            
            summary_prompt += "\nProvide a concise permanent lesson (1-2 sentences) that captures the core mistake to avoid."
            
            try:
                # Use LLM to summarize
                summary = await self.llm_client.generate_text(
                    model="llama3-8b-8192",  # Use Groq model
                    prompt=summary_prompt,
                    max_tokens=200,
                    temperature=0.3
                )
                
                if summary:
                    permanent_lesson = {
                        'error_type': error_type,
                        'lesson': summary.strip(),
                        'summarized_failures': len(failures_to_summarize),
                        'timestamp': datetime.now().isoformat()
                    }
                    self.permanent_lessons.append(permanent_lesson)
                    
                    # Remove summarized failures
                    for failure in failures_to_summarize:
                        if failure in self.failures:
                            self.failures.remove(failure)
                    
                    logger.info(f"Created permanent lesson for {error_type}: {summary[:100]}")
            
            except Exception as e:
                logger.error(f"Failed to summarize failures for {error_type}: {e}")
        
        # Save pruned state
        self.save_failures()
        self.save_permanent_lessons()
        
        logger.info(f"Context pruning complete: {len(self.failures)} failures remaining, {len(self.permanent_lessons)} permanent lessons")
    
    def build_context_prompt(self, max_failures: int = 3) -> str:
        """
        Build context string to inject into generation prompts (V3 Enhanced).
        
        Now includes:
        - Recent failures (to avoid)
        - Gold Standard patterns (to emulate)
        - Permanent lessons (summarized wisdom)
        
        Args:
            max_failures: Maximum number of failures to include
            
        Returns:
            Context string to prepend to prompts
        """
        context_parts = []
        
        # Add permanent lessons first (most important)
        if self.permanent_lessons:
            context_parts.append("PERMANENT LESSONS (Always follow these):")
            for lesson in self.permanent_lessons[-3:]:  # Last 3 lessons
                context_parts.append(f"  - {lesson['lesson']}")
            context_parts.append("")
        
        # Add recent failures
        recent_failures = self.get_recent_failures(max_failures)
        if recent_failures:
            context_parts.append("IMPORTANT: Learn from previous failures:")
            context_parts.append("")
            
            for failure in recent_failures:
                context_parts.append(f"Attempt #{failure.attempt_number} failed:")
                context_parts.append(f"  Error Type: {failure.error_type}")
                
                if failure.line_number:
                    context_parts.append(f"  Line: {failure.line_number}")
                
                context_parts.append(f"  Error: {failure.error_message[:200]}")
                context_parts.append("")
                context_parts.append("DO NOT repeat this mistake.")
                context_parts.append("")
        
        # Add Gold Standard pattern if available
        gold_standard = self.get_gold_standard()
        if gold_standard:
            context_parts.append("GOLD STANDARD PATTERN (Use as template):")
            context_parts.append(f"Component: {gold_standard.component}")
            context_parts.append(f"Metrics: {gold_standard.metrics}")
            context_parts.append("Code pattern (first 500 chars):")
            context_parts.append(gold_standard.code[:500])
            context_parts.append("")
            context_parts.append("Generate code following this successful pattern.")
            context_parts.append("")
        
        if context_parts:
            return "\n".join(context_parts)
        
        return ""
    
    def get_failure_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about failures.
        
        Returns:
            Dictionary with failure statistics
        """
        if not self.failures:
            return {
                'total_failures': 0,
                'error_types': {},
                'most_common_error': None,
                'total_successes': len(self.successes),
                'permanent_lessons': len(self.permanent_lessons)
            }
        
        error_types = {}
        for failure in self.failures:
            error_types[failure.error_type] = error_types.get(failure.error_type, 0) + 1
        
        most_common = max(error_types.items(), key=lambda x: x[1]) if error_types else None
        
        return {
            'total_failures': len(self.failures),
            'error_types': error_types,
            'most_common_error': most_common[0] if most_common else None,
            'recent_failures': len(self.get_recent_failures(5)),
            'total_successes': len(self.successes),
            'permanent_lessons': len(self.permanent_lessons)
        }

