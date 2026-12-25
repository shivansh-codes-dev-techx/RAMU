import sys
import os

# Add the backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../backend')))

import pytest
from unittest.mock import AsyncMock, MagicMock
import httpx
import json
from app.services.ai_provider import (
    OpenAICompatibleProvider,
    OllamaProvider,
    ChatMessage,
    ProviderResponseError,
    ProviderAuthenticationError,
    ProviderHTTPError,
    ProviderTimeoutError,
    ProviderConfigurationError,
)

@pytest.mark.asyncio
async def test_generate_response_success():
    mock_client = AsyncMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"choices": [{"message": {"content": "Hello!"}}]}
    mock_client.post.return_value = mock_response

    provider = OpenAICompatibleProvider(base_url="http://test", api_key="key", model_name="model")
    provider.client = mock_client

    response = await provider.generate_response([ChatMessage(role="user", content="Hi")])
    assert response == "Hello!"

@pytest.mark.asyncio
async def test_generate_response_failure():
    mock_client = AsyncMock()
    mock_response = MagicMock()
    # Ensure raise_for_status is called and it raises
    mock_response.raise_for_status.side_effect = Exception("API Error")
    mock_client.post.return_value = mock_response

    provider = OpenAICompatibleProvider(base_url="http://test", api_key="key", model_name="model")
    provider.client = mock_client

    with pytest.raises(ProviderResponseError):
        await provider.generate_response([ChatMessage(role="user", content="Hi")])


@pytest.mark.asyncio
async def test_openai_authentication_failure_is_normalized(caplog):
    request = httpx.Request("POST", "http://test/chat/completions")
    response = httpx.Response(401, request=request)
    mock_client = AsyncMock()
    mock_response = MagicMock()
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "unauthorized", request=request, response=response
    )
    mock_client.post.return_value = mock_response

    provider = OpenAICompatibleProvider(base_url="http://test/v1", api_key="secret-value", model_name="model")
    provider.client = mock_client

    with pytest.raises(ProviderAuthenticationError):
        await provider.generate_response([{"role": "user", "content": "Hi"}])
    assert "secret-value" not in caplog.text


@pytest.mark.asyncio
async def test_openai_timeout_is_normalized():
    mock_client = AsyncMock()
    mock_client.post.side_effect = httpx.TimeoutException("timeout")
    provider = OpenAICompatibleProvider(base_url="http://test/v1", api_key="key", model_name="model")
    provider.client = mock_client

    with pytest.raises(ProviderTimeoutError):
        await provider.generate_response([{"role": "user", "content": "Hi"}])


@pytest.mark.asyncio
async def test_openai_malformed_response_is_normalized():
    mock_client = AsyncMock()
    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {"unexpected": "data"}
    mock_client.post.return_value = mock_response
    provider = OpenAICompatibleProvider(base_url="http://test/v1", api_key="key", model_name="model")
    provider.client = mock_client

    with pytest.raises(ProviderResponseError):
        await provider.generate_response([{"role": "user", "content": "Hi"}])


def test_openai_missing_key_is_configuration_error():
    provider = OpenAICompatibleProvider(base_url="http://test/v1", api_key="", model_name="model")
    with pytest.raises(ProviderConfigurationError):
        import asyncio
        asyncio.run(provider.generate_response([{"role": "user", "content": "Hi"}]))


@pytest.mark.asyncio
async def test_ollama_authentication_and_malformed_failures():
    request = httpx.Request("POST", "http://test/api/chat")
    auth_response = httpx.Response(403, request=request)
    mock_client = AsyncMock()
    mock_client.post.return_value = auth_response
    provider = OllamaProvider(base_url="http://test", model_name="model")
    provider.client = mock_client

    with pytest.raises(Exception) as auth_error:
        await provider.generate_response([{"role": "user", "content": "Hi"}])
    assert auth_error.type.__name__ == "ProviderAuthenticationError"

    malformed = MagicMock(status_code=200)
    malformed.json.return_value = {"unexpected": "data"}
    mock_client.post.return_value = malformed
    provider.client = mock_client
    with pytest.raises(ProviderResponseError):
        await provider.generate_response([{"role": "user", "content": "Hi"}])


@pytest.mark.asyncio
async def test_openai_provider_accepts_dict_messages():
    mock_client = AsyncMock()
    mock_response = MagicMock()
    mock_response.json.return_value = {"choices": [{"message": {"content": "Hello!"}}]}
    mock_client.post.return_value = mock_response

    provider = OpenAICompatibleProvider(base_url="http://test", api_key="key", model_name="model")
    provider.client = mock_client

    await provider.generate_response([
        {"role": "system", "content": "Context"},
        {"role": "user", "content": "Hi"},
    ])
    sent_payload = mock_client.post.call_args.kwargs["json"]
    assert sent_payload["messages"] == [
        {"role": "system", "content": "Context"},
        {"role": "user", "content": "Hi"},
    ]


@pytest.mark.asyncio
async def test_ollama_provider_accepts_chat_messages_and_dicts():
    mock_client = AsyncMock()
    mock_response = MagicMock(status_code=200)
    mock_response.json.return_value = {"message": {"content": "Hello!"}}
    mock_client.post.return_value = mock_response

    provider = OllamaProvider(base_url="http://test", model_name="model")
    provider.client = mock_client

    await provider.generate_response([
        ChatMessage(role="system", content="Context"),
        {"role": "user", "content": "Hi"},
    ])
    sent_payload = mock_client.post.call_args.kwargs["json"]
    assert sent_payload["messages"] == [
        {"role": "system", "content": "Context"},
        {"role": "user", "content": "Hi"},
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("provider_factory", [
    lambda: OllamaProvider(base_url="http://test", model_name="model"),
    lambda: OpenAICompatibleProvider(base_url="http://test", api_key="key", model_name="model"),
])
async def test_provider_rejects_malformed_messages(provider_factory):
    provider = provider_factory()
    with pytest.raises(ProviderResponseError, match="role must be"):
        await provider.generate_response([{"role": "", "content": "Hi"}])
