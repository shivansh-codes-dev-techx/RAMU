import httpx
import pytest
import pytest_asyncio
import logging
from unittest.mock import AsyncMock

from app.services.ai_provider import (
    GeminiProvider,
    ProviderAuthenticationError,
    ProviderConfigurationError,
    ProviderModelNotFoundError,
    ProviderRateLimitError,
    ProviderResponseError,
    ProviderIncompleteResponseError,
    ProviderTimeoutError,
    close_shared_gemini_clients,
)
import app.services.ai_provider as ai_provider_module


class FakeResponse:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload


@pytest_asyncio.fixture(autouse=True)
async def close_shared_client_after_test():
    yield
    await close_shared_gemini_clients()


def provider_with(responses):
    client = AsyncMock()
    client.post.side_effect = responses
    return GeminiProvider("test-key", client=client), client


@pytest.mark.asyncio
async def test_gemini_requires_api_key():
    provider = GeminiProvider("")
    with pytest.raises(ProviderConfigurationError):
        await provider.generate_response([{"role": "user", "content": "नमस्ते"}])


@pytest.mark.asyncio
async def test_gemini_success_preserves_hindi_and_payload_contract():
    provider, client = provider_with([FakeResponse(200, {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "सरल हिंदी उत्तर"}]}}], "usageMetadata": {"promptTokenCount": 4, "candidatesTokenCount": 3, "totalTokenCount": 7}})])
    result = await provider.generate_response([
        {"role": "system", "content": "सरल हिंदी में उत्तर दें।"},
        {"role": "user", "content": "गेहूँ कब बोएँ?"},
    ], max_tokens=120)
    assert result == "सरल हिंदी उत्तर"
    payload = client.post.await_args.kwargs["json"]
    assert payload["systemInstruction"]["parts"][0]["text"] == "सरल हिंदी में उत्तर दें।"
    assert payload["contents"][0]["role"] == "user"
    assert payload["generationConfig"]["maxOutputTokens"] == 120


@pytest.mark.asyncio
async def test_gemini_malformed_or_empty_response_is_rejected():
    for response in (FakeResponse(200, {}), FakeResponse(200, {"candidates": [{"content": {"parts": []}}]})):
        provider, _ = provider_with([response])
        with pytest.raises(ProviderResponseError):
            await provider.generate_response([{"role": "user", "content": "नमस्ते"}])


@pytest.mark.asyncio
async def test_gemini_rate_limit_is_not_retried():
    provider, client = provider_with([FakeResponse(429)])
    with pytest.raises(ProviderRateLimitError):
        await provider.generate_response([{"role": "user", "content": "नमस्ते"}])
    assert client.post.await_count == 1


@pytest.mark.asyncio
async def test_gemini_authentication_and_model_errors_are_normalized():
    for status, error_type in ((403, ProviderAuthenticationError), (404, ProviderModelNotFoundError)):
        provider, _ = provider_with([FakeResponse(status)])
        with pytest.raises(error_type):
            await provider.generate_response([{"role": "user", "content": "नमस्ते"}])


@pytest.mark.asyncio
async def test_gemini_retries_temporary_503_once():
    success = FakeResponse(200, {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "उत्तर"}]}}]})
    provider, client = provider_with([FakeResponse(503), success])
    result = await provider.generate_response([{"role": "user", "content": "नमस्ते"}])
    assert result == "उत्तर"
    assert client.post.await_count == 2


@pytest.mark.asyncio
async def test_gemini_timeout_is_normalized_without_retry_loop():
    request = httpx.Request("POST", "https://generativelanguage.googleapis.com")
    provider, client = provider_with([httpx.ReadTimeout("timed out", request=request)])
    with pytest.raises(ProviderTimeoutError) as error:
        await provider.generate_response([{"role": "user", "content": "नमस्ते"}])
    assert client.post.await_count == 1
    assert error.value.timeout_type == "ReadTimeout"


@pytest.mark.asyncio
@pytest.mark.parametrize("timeout_type", ["ConnectTimeout", "ReadTimeout", "WriteTimeout", "PoolTimeout"])
async def test_gemini_timeout_subtype_is_preserved(timeout_type, caplog):
    request = httpx.Request("POST", "https://generativelanguage.googleapis.com")
    timeout_error = getattr(httpx, timeout_type)("timed out", request=request)
    provider, _ = provider_with([timeout_error])
    with pytest.raises(ProviderTimeoutError) as error, caplog.at_level(logging.WARNING):
        await provider.generate_response([{"role": "user", "content": "नमस्ते"}])
    assert error.value.timeout_type == timeout_type
    record = next(record for record in caplog.records if record.getMessage().startswith("provider_request_failed"))
    assert record.exception_class == timeout_type
    assert record.timeout_type == timeout_type
    assert record.elapsed_ms >= 0
    assert record.request_stage in {"connection", "request", "response", "connection_pool"}


@pytest.mark.asyncio
async def test_gemini_providers_reuse_one_shared_http_client(monkeypatch):
    shared_client = AsyncMock()
    shared_client.is_closed = False
    shared_client.post.return_value = FakeResponse(200, {
        "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "उत्तर"}]}}]
    })
    monkeypatch.setattr(ai_provider_module.httpx, "AsyncClient", lambda timeout: shared_client)

    first = GeminiProvider("test-key")
    second = GeminiProvider("test-key")
    await first.generate_response([{"role": "user", "content": "पहला"}])
    await second.generate_response([{"role": "user", "content": "दूसरा"}])

    assert first.client is shared_client
    assert second.client is shared_client
    assert shared_client.post.await_count == 2


@pytest.mark.asyncio
async def test_fastapi_lifespan_closes_shared_gemini_client(monkeypatch):
    shared_client = AsyncMock()
    shared_client.is_closed = False
    shared_client.post.return_value = FakeResponse(200, {
        "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "उत्तर"}]}}]
    })
    monkeypatch.setattr(ai_provider_module.httpx, "AsyncClient", lambda timeout: shared_client)
    from app.main import lifespan

    async with lifespan(None):
        provider = GeminiProvider("test-key")
        await provider.generate_response([{"role": "user", "content": "नमस्ते"}])

    shared_client.aclose.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("finish_reason", ["MAX_TOKENS", "SAFETY", "RECITATION", "OTHER"])
async def test_gemini_incomplete_candidate_is_rejected(finish_reason):
    provider, client = provider_with([FakeResponse(200, {
        "candidates": [{"finishReason": finish_reason, "content": {"parts": [{"text": "आधा उत्तर"}]}}],
        "usageMetadata": {"promptTokenCount": 5, "candidatesTokenCount": 2, "totalTokenCount": 7},
    })])
    with pytest.raises(ProviderIncompleteResponseError):
        await provider.generate_response([{"role": "user", "content": "नमस्ते"}])
    assert client.post.await_count == 1


@pytest.mark.asyncio
async def test_gemini_blocked_prompt_is_rejected():
    provider, _ = provider_with([FakeResponse(200, {"promptFeedback": {"blockReason": "SAFETY"}})])
    with pytest.raises(ProviderResponseError, match="blocked"):
        await provider.generate_response([{"role": "user", "content": "नमस्ते"}])


@pytest.mark.asyncio
async def test_gemini_missing_finish_reason_is_rejected():
    provider, _ = provider_with([FakeResponse(200, {"candidates": [{"content": {"parts": [{"text": "उत्तर"}]}}]})])
    with pytest.raises(ProviderIncompleteResponseError):
        await provider.generate_response([{"role": "user", "content": "नमस्ते"}])
