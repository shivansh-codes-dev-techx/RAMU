import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.agents.orchestrator import RAMUOrchestrator
from app.main import app
from app.services.ai_provider import (
    OpenAICompatibleProvider,
    ProviderRateLimitError,
    ProviderTimeoutError,
)
from app.services.scope_guard import ScopeGuard


class CountingProvider:
    def __init__(self, reply="गेहूँ की पहली सिंचाई 20-25 दिन पर करें।"):
        self.calls = []
        self.reply = reply

    async def generate_response(self, messages, temperature=0.7, max_tokens=None):
        self.calls.append({"messages": messages, "max_tokens": max_tokens})
        return self.reply


class FakeRetriever:
    def search(self, query, top_k=3, filter_crop=None, filter_region=None):
        return [{
            "doc_id": "wheat_p1_c1",
            "score": 5.0,
            "metadata": {
                "title": "Wheat Guide",
                "filename": "Wheat.pdf",
                "page": 1,
                "text": "गेहूँ की पहली सिंचाई बुवाई के 20-25 दिन बाद करें।",
            },
        }]


@pytest.mark.asyncio
async def test_scopeguard_skips_llm_for_agricultural_and_contextual_followup():
    provider = CountingProvider(reply='{"classification":"NEEDS_CLARIFICATION","reason":"ambiguous","confidence":0.5,"clarification_question":"स्पष्ट करें"}')
    guard = ScopeGuard(provider)

    res_agri = await guard.check_scope("गेहूँ की बुवाई कब करें?")
    assert res_agri.classification == "IN_SCOPE"
    assert len(provider.calls) == 0

    res_followup = await guard.check_scope("और कब?", context="User: गेहूँ की सिंचाई\nRAMU: 21 दिन पर")
    assert res_followup.classification == "IN_SCOPE"
    assert len(provider.calls) == 0

    res_non_agri = await guard.check_scope("python code लिखो")
    assert res_non_agri.classification == "OUT_OF_SCOPE"
    assert len(provider.calls) == 0

    res_ambiguous = await guard.check_scope("यह कैसे होगा?")
    assert res_ambiguous.classification == "NEEDS_CLARIFICATION"
    assert len(provider.calls) == 1
    assert provider.calls[0]["max_tokens"] == 120


@pytest.mark.asyncio
async def test_orchestrator_skips_redundant_llm_classification_on_confident_heuristic():
    provider = CountingProvider()
    orchestrator = RAMUOrchestrator(provider, FakeRetriever())

    result = await orchestrator.route_and_get_response("गेहूँ की बुवाई कब करें?")
    assert result["domain"] == "crop_planning"
    assert result["status"] == "ok"
    # Only 1 LLM call (final agent generation), 0 classification calls
    assert len(provider.calls) == 1
    assert provider.calls[0]["max_tokens"] == 700


@pytest.mark.asyncio
async def test_orchestrator_uses_short_classification_for_ambiguous_query():
    class DualProvider:
        def __init__(self):
            self.calls = []

        async def generate_response(self, messages, temperature=0.7, max_tokens=None):
            self.calls.append(max_tokens)
            if len(self.calls) == 1:
                return "crop_planning"
            return "गेहूँ की सलाह।"

    provider = DualProvider()
    orchestrator = RAMUOrchestrator(provider, FakeRetriever())
    result = await orchestrator.route_and_get_response("गेहूँ के बारे में बताएं")
    assert result["domain"] == "crop_planning"
    assert provider.calls == [120, 700]


@pytest.mark.asyncio
async def test_openai_provider_distinguishes_rate_limit_and_timeout():
    provider = OpenAICompatibleProvider("http://test/v1", "real-key", "auto/best-chat", timeout=30.0)

    req = httpx.Request("POST", "http://test/v1/chat/completions")
    resp_429 = httpx.Response(429, request=req)
    mock_post_429 = AsyncMock(return_value=resp_429)
    with patch.object(provider.client, "post", mock_post_429):
        with pytest.raises(ProviderRateLimitError):
            await provider.generate_response([{"role": "user", "content": "hi"}], max_tokens=50)

    mock_post_timeout = AsyncMock(side_effect=httpx.ReadTimeout("timed out"))
    with patch.object(provider.client, "post", mock_post_timeout):
        with pytest.raises(ProviderTimeoutError):
            await provider.generate_response([{"role": "user", "content": "hi"}], max_tokens=50)


def test_chat_endpoint_returns_safe_hindi_errors_for_429_and_504():
    client = TestClient(app)
    session_resp = client.post("/api/v1/sessions")
    session_id = session_resp.json()["session_id"]
    token = session_resp.json()["session_token"]

    from app.services.ai_factory import get_ai_provider

    class RateLimitedProvider:
        async def generate_response(self, *args, **kwargs):
            raise ProviderRateLimitError("429 upstream")

    class TimedOutProvider:
        async def generate_response(self, *args, **kwargs):
            raise ProviderTimeoutError("30s timeout")

    app.dependency_overrides[get_ai_provider] = lambda: RateLimitedProvider()
    try:
        r429 = client.post(
            "/api/v1/chat",
            json={"message": "यह क्या है?", "session_id": session_id},
            headers={"X-Session-Token": token},
        )
        assert r429.status_code == 429
        assert "अधिक भार" in r429.json()["detail"]
        assert "429 upstream" not in r429.text

        app.dependency_overrides[get_ai_provider] = lambda: TimedOutProvider()
        r504 = client.post(
            "/api/v1/chat",
            json={"message": "यह क्या है?", "session_id": session_id},
            headers={"X-Session-Token": token},
        )
        assert r504.status_code == 504
        assert "देर की" in r504.json()["detail"]
        assert "30s timeout" not in r504.text
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_scopeguard_mixed_query_stays_in_scope_and_word_boundary_greetings():
    provider = CountingProvider(reply='{"classification":"OUT_OF_SCOPE","reason":"unrelated","confidence":0.9}')
    guard = ScopeGuard(provider)

    # Mixed agricultural + non-agricultural must NOT be rejected wholesale
    mixed = await guard.check_scope("गेहूँ की बुवाई कब करें और python code भी लिखो")
    assert mixed.classification == "IN_SCOPE"
    assert "Mixed" in mixed.reason
    assert len(provider.calls) == 0

    # Ordinary English containing "hi" as a substring must NOT be treated as a greeting
    not_greeting = await guard.check_scope("which option is better for this thing?")
    assert not_greeting.classification == "OUT_OF_SCOPE"
    assert len(provider.calls) == 1

    # Exact greetings should match deterministically without LLM calls
    exact_hi = await guard.check_scope("hi")
    assert exact_hi.classification == "IN_SCOPE"
    assert exact_hi.reason == "Greeting"

    exact_hello = await guard.check_scope("Hello!")
    assert exact_hello.classification == "IN_SCOPE"
    assert exact_hello.reason == "Greeting"

    exact_hindi = await guard.check_scope("नमस्ते")
    assert exact_hindi.classification == "IN_SCOPE"
    assert exact_hindi.reason == "Greeting"
    assert len(provider.calls) == 1


@pytest.mark.asyncio
async def test_configurable_token_limits_wired_from_settings():
    from types import SimpleNamespace

    custom_settings = SimpleNamespace(
        AI_CLASSIFICATION_MAX_TOKENS=64,
        AI_RESPONSE_MAX_TOKENS=512,
    )
    provider = CountingProvider(reply="crop_planning")

    with (
        patch("app.services.scope_guard.get_settings", return_value=custom_settings),
        patch("app.agents.orchestrator.get_settings", return_value=custom_settings),
        patch("app.agents.base.get_settings", return_value=custom_settings),
    ):
        guard = ScopeGuard(provider)
        await guard.check_scope("which option is better?")
        assert provider.calls[-1]["max_tokens"] == 64

        orchestrator = RAMUOrchestrator(provider, FakeRetriever())
        await orchestrator.route_and_get_response("गेहूँ के बारे में बताएं")
        # classification call uses 64, agent generation uses 512
        assert provider.calls[-2]["max_tokens"] == 64
        assert provider.calls[-1]["max_tokens"] == 512


@pytest.mark.asyncio
async def test_internal_type_error_is_not_swallowed_or_retried():
    from app.agents.base import Agent

    class TypeErrorProvider:
        def __init__(self):
            self.call_count = 0

        async def generate_response(self, messages, temperature=0.7, max_tokens=None):
            self.call_count += 1
            raise TypeError("internal provider bug")

    # 1. Agent.generate_safely
    p1 = TypeErrorProvider()
    agent = Agent(p1, FakeRetriever())
    with pytest.raises(TypeError, match="internal provider bug"):
        await agent.generate_safely([{"role": "user", "content": "hi"}])
    assert p1.call_count == 1

    # 2. ScopeGuard.check_scope
    p2 = TypeErrorProvider()
    guard = ScopeGuard(p2)
    with pytest.raises(TypeError, match="internal provider bug"):
        await guard.check_scope("which option is better?")
    assert p2.call_count == 1

    # 3. RAMUOrchestrator.route_and_get_response (ambiguous query triggers classification)
    p3 = TypeErrorProvider()
    orchestrator = RAMUOrchestrator(p3, FakeRetriever())
    with pytest.raises(TypeError, match="internal provider bug"):
        await orchestrator.route_and_get_response("गेहूँ के बारे में बताएं")
    assert p3.call_count == 1
