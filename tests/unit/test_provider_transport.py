import json
import urllib.error
from unittest.mock import Mock
import pytest

from quantum_swarm.cli import demo_task
from quantum_swarm.providers import ChatProvider, ProviderError


class Response:
    def __init__(self, data): self.data = data
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self, length): return self.data[:length]


def test_groq_payload_and_privacy(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-only-key")
    provider = ChatProvider("groq", "test-model")
    provider.opener = Mock()
    provider.opener.open.return_value = Response(json.dumps({"choices":[{"message":{"content":"abs(a-b)"}}]}).encode())
    assert provider.propose(demo_task(), [], 1, 3) == "abs(a-b)"
    req = provider.opener.open.call_args.args[0]
    assert req.full_url == "https://api.groq.com/openai/v1/chat/completions"
    assert req.get_header("Authorization") == "Bearer test-only-key"
    body = json.loads(req.data)
    payload = json.loads(body["messages"][1]["content"])
    assert "validation" not in payload and "test-only-key" not in req.data.decode()
    assert "-1000000000" not in req.data.decode()
    assert provider.opener.open.call_args.kwargs["timeout"] == 3


def test_ollama_never_uses_groq_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "not-for-local")
    provider = ChatProvider("ollama", "test-model")
    provider.opener = Mock()
    provider.opener.open.return_value = Response(b'{"choices":[{"message":{"content":"a"}}]}')
    assert provider.propose(demo_task(), [], 1, 99) == "a"
    req = provider.opener.open.call_args.args[0]
    assert req.full_url.startswith("http://127.0.0.1:11434/")
    assert not req.has_header("Authorization")
    assert provider.opener.open.call_args.kwargs["timeout"] == 30


def test_invalid_provider_response_and_redacted_error(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY","secret-value")
    provider = ChatProvider("groq", "test-model")
    provider.opener = Mock()
    provider.opener.open.return_value = Response(b'{}')
    with pytest.raises(ProviderError, match="invalid response"):
        provider.propose(demo_task(), [], 1, 2)
    provider.opener.open.side_effect = urllib.error.HTTPError("https://api.groq.com",401,"secret-value",{},None)
    with pytest.raises(ProviderError) as exc:
        provider.propose(demo_task(), [], 1, 2)
    assert "401" in str(exc.value) and "secret-value" not in str(exc.value)
