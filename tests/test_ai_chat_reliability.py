import os
import sys
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.core.config import PROJECT_ENV_FILE, Settings, get_settings
from app.services.ai_provider import (
    ChatMessage,
    OllamaProvider,
    ProviderModelNotFoundError,
    ProviderResponseError,
    ProviderTimeoutError,
)
from app.services.rag_service import RAGService


def test_project_env_resolves_from_any_working_directory(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    settings = Settings()
    assert PROJECT_ENV_FILE.exists()
    assert settings.AI_PROVIDER
    assert settings.AI_API_BASE_URL
    assert settings.AI_MODEL_NAME


def test_hindi_utf8_round_trip():
    text = "गेहूं की फसल में पहली सिंचाई कब करनी चाहिए?"
    encoded = text.encode("utf-8")
    assert encoded.decode("utf-8") == text


@pytest.mark.asyncio
async def test_hindi_rag_prompt_construction(monkeypatch):
    provider = AsyncMock()
    provider.generate_response.return_value = "सरल हिंदी उत्तर"
    service = RAGService(provider)
    service.retriever.search = lambda query: [{
        "metadata": {"title": "परीक्षण स्रोत", "text": "प्रमाण पाठ"}
    }]

    result = await service.get_response("गेहूं की सिंचाई कब करें?", context="")
    messages = provider.generate_response.call_args.args[0]
    assert "देवनागरी हिंदी" in messages[0].content
    assert "किसान का सवाल" in messages[1].content
    assert result["response"] == "सरल हिंदी उत्तर"


@pytest.mark.asyncio
async def test_ollama_timeout():
    provider = OllamaProvider("http://test", "model")
    provider.client = AsyncMock()
    provider.client.post.side_effect = httpx.TimeoutException("timeout")
    with pytest.raises(ProviderTimeoutError):
        await provider.generate_response([ChatMessage(role="user", content="नमस्ते")])


@pytest.mark.asyncio
async def test_ollama_model_missing():
    provider = OllamaProvider("http://test", "missing")
    provider.client = AsyncMock()
    response = MagicMock()
    response.status_code = 404
    provider.client.post.return_value = response
    with pytest.raises(ProviderModelNotFoundError):
        await provider.generate_response([ChatMessage(role="user", content="नमस्ते")])


@pytest.mark.asyncio
async def test_ollama_empty_response():
    provider = OllamaProvider("http://test", "model")
    provider.client = AsyncMock()
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {"message": {"content": "  "}}
    provider.client.post.return_value = response
    with pytest.raises(ProviderResponseError):
        await provider.generate_response([ChatMessage(role="user", content="नमस्ते")])


@pytest.mark.asyncio
async def test_ollama_valid_json_response():
    provider = OllamaProvider("http://test", "model")
    provider.client = AsyncMock()
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {"message": {"content": "नमस्ते किसान"}}
    provider.client.post.return_value = response
    result = await provider.generate_response([ChatMessage(role="user", content="नमस्ते")])
    assert result == "नमस्ते किसान"


@pytest.mark.asyncio
async def test_qwen35_disables_thinking():
    provider = OllamaProvider("http://test", "qwen3.5:4b")
    provider.client = AsyncMock()
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {"message": {"content": "नमस्ते"}}
    provider.client.post.return_value = response

    await provider.generate_response([ChatMessage(role="user", content="नमस्ते")])

    payload = provider.client.post.call_args.kwargs["json"]
    assert payload["think"] is False
