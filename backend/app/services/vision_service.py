from typing import Dict

import httpx

from app.services.ai_provider import OpenAICompatibleProvider, ProviderResponseError


class VisionService:
    def __init__(self, provider):
        self.provider = provider

    async def model_supports_vision(self) -> bool:
        if not isinstance(self.provider, OpenAICompatibleProvider):
            return False

        headers = {"Authorization": f"Bearer {self.provider.api_key}"}
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(f"{self.provider.base_url}/models", headers=headers)
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError):
            return False

        models = payload.get("data", []) if isinstance(payload, dict) else []
        selected = next(
            (model for model in models if isinstance(model, dict) and model.get("id") == self.provider.model_name),
            None,
        )
        if not selected:
            return False

        for field in ("modalities", "input_modalities", "supported_modalities"):
            values = selected.get(field)
            if isinstance(values, list) and any(str(value).lower() in {"image", "vision", "multimodal"} for value in values):
                return True
        capabilities = selected.get("capabilities")
        if isinstance(capabilities, dict):
            if capabilities.get("vision") is True or capabilities.get("image") is True:
                return True
        model_id = str(selected.get("id", "")).lower()
        return any(marker in model_id for marker in ("vision", "multimodal", "image"))

    async def analyze(self, prompt: str, image_data_url: str) -> str:
        if not await self.model_supports_vision():
            raise ProviderResponseError(
                "Configured AI model does not advertise image/vision support."
            )
        if not isinstance(self.provider, OpenAICompatibleProvider):
            raise ProviderResponseError("Configured provider does not support vision analysis.")
        return await self.provider.analyze_image(prompt, image_data_url)
