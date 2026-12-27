"""Explicit candidate sources. No automatic cloud fallback or tool execution."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Protocol
from .task import Task


class ProviderError(RuntimeError):
    def __init__(self, message: str, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable


class Provider(Protocol):
    name: str
    def propose(self, task: Task, feedback: list[dict], iteration: int, timeout: float) -> str | None: ...


class ScriptedProvider:
    """Offline baseline: read the supplied candidate list, not an AI model."""
    name = "scripted"

    def propose(self, task: Task, feedback: list[dict], iteration: int, timeout: float) -> str | None:
        return task.candidates[iteration - 1] if iteration <= len(task.candidates) else None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ChatProvider:
    """OpenAI-compatible text completion at a fixed, explicitly selected endpoint."""
    def __init__(self, provider: str, model: str):
        if provider not in ("groq", "ollama") or not model or len(model) > 200:
            raise ValueError("Select groq/ollama and an explicit model name")
        self.name = provider
        self.model = model
        self.endpoint = ("https://api.groq.com/openai/v1/chat/completions" if provider == "groq"
                         else "http://127.0.0.1:11434/v1/chat/completions")
        self.key = os.environ.get("GROQ_API_KEY", "") if provider == "groq" else ""
        if provider == "groq" and not self.key:
            raise ValueError("GROQ_API_KEY must be set for Groq mode")
        self.opener = urllib.request.build_opener(NoRedirect(), urllib.request.ProxyHandler({}))

    def propose(self, task: Task, feedback: list[dict], iteration: int, timeout: float) -> str:
        # Held-out values, local files, credentials and environment are not sent.
        prompt = {
            "task": task.description, "variables": task.variables, "baseline": task.baseline,
            "training": [{"inputs": dict(c.inputs), "expected": c.expected} for c in task.training],
            "previous_attempts": feedback[-5:], "iteration": iteration,
        }
        body = {"model": self.model, "temperature": 0.2, "max_tokens": 300, "messages": [
            {"role": "system", "content": (
                "Return exactly one Python-style scalar expression, no markdown or prose. "
                "Variables, integer/boolean literals, + - * // %, comparisons, conditional expressions, "
                "and/or/not, min/max (2-4 args), abs (1 arg) only. No imports, attributes, indexing, "
                "assignments, loops, lambdas, or tool calls. Correctness first, then minimize expression nodes. "
                "The candidate will be independently interpreted and tested.")},
            {"role": "user", "content": json.dumps(prompt, ensure_ascii=True)},
        ]}
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = f"Bearer {self.key}"
        req = urllib.request.Request(self.endpoint, data=json.dumps(body).encode(), headers=headers, method="POST")
        try:
            with self.opener.open(req, timeout=max(0.1, min(timeout, 30))) as response:
                raw = response.read(65537)
            if len(raw) > 65536:
                raise ProviderError("Provider response exceeded size limit")
            result = json.loads(raw)["choices"][0]["message"]["content"]
            if not isinstance(result, str) or not result.strip() or len(result) > 512:
                raise ProviderError("Provider did not return a bounded expression")
            return result.strip()
        except urllib.error.HTTPError as exc:
            raise ProviderError(f"{self.name} HTTP {exc.code}; check model access, credentials and quota", retryable=exc.code >= 500 or exc.code == 408) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise ProviderError(f"{self.name} connection failed or timed out") from None
        except (ValueError, KeyError, IndexError, TypeError):
            raise ProviderError(f"{self.name} returned an invalid response") from None
