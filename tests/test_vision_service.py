import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.services.ai_provider import OpenAICompatibleProvider
from app.services.vision_service import VisionService


class FakeModelsClient:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def get(self, *args, **kwargs):
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "data": [{
                    "id": "vision-model",
                    "modalities": ["text", "image"],
                }]
            },
        )


@pytest.mark.asyncio
async def test_vision_service_detects_advertised_vision_model():
    provider = OpenAICompatibleProvider("http://test/v1", "unused", "vision-model")
    with patch("app.services.vision_service.httpx.AsyncClient", return_value=FakeModelsClient()):
        assert await VisionService(provider).model_supports_vision()


@pytest.mark.asyncio
async def test_vision_service_does_not_assume_auto_chat_support():
    provider = OpenAICompatibleProvider("http://test/v1", "unused", "auto/best-chat")
    with patch("app.services.vision_service.httpx.AsyncClient", return_value=FakeModelsClient()):
        assert not await VisionService(provider).model_supports_vision()
