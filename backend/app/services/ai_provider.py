import abc
import httpx
import json
import logging
from json import JSONDecodeError
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

logger = logging.getLogger(__name__)

class ProviderError(RuntimeError):
    pass

class ProviderUnavailableError(ProviderError):
    pass

class ProviderConfigurationError(ProviderError):
    pass

class ProviderAuthenticationError(ProviderError):
    pass

class ProviderHTTPError(ProviderError):
    pass

class ProviderRateLimitError(ProviderHTTPError):
    pass

class ProviderTimeoutError(ProviderError):
    pass

class ProviderModelNotFoundError(ProviderError):
    pass

class ProviderResponseError(ProviderError):
    pass

class ChatMessage(BaseModel):
    role: str
    content: str


def normalize_chat_messages(messages) -> List[Dict[str, str]]:
    if not isinstance(messages, (list, tuple)) or not messages:
        raise ProviderResponseError("Messages must be a non-empty list.")

    normalized = []
    for index, message in enumerate(messages):
        if isinstance(message, ChatMessage):
            role = message.role
            content = message.content
        elif isinstance(message, dict):
            role = message.get("role")
            content = message.get("content")
        else:
            raise ProviderResponseError(
                f"Invalid message at index {index}: expected ChatMessage or dict."
            )

        if not isinstance(role, str) or not role.strip():
            raise ProviderResponseError(
                f"Invalid message at index {index}: role must be a non-empty string."
            )
        if not isinstance(content, str) or not content:
            raise ProviderResponseError(
                f"Invalid message at index {index}: content must be a string."
            )
        normalized.append({"role": role, "content": content})
    return normalized

class AIProvider(abc.ABC):
    @abc.abstractmethod
    async def generate_response(self, messages: List[ChatMessage], temperature: float = 0.7, max_tokens: Optional[int] = None) -> str:
        pass

class OllamaProvider(AIProvider):
    def __init__(self, base_url: str, model_name: str):
        self.base_url = base_url.rstrip('/')
        self.model_name = model_name
        self.client = httpx.AsyncClient(timeout=60.0)

    async def generate_response(self, messages: List[ChatMessage], temperature: float = 0.7, max_tokens: Optional[int] = None) -> str:
        if not self.base_url or not self.model_name:
            raise ProviderConfigurationError("Ollama base URL and model are required.")
        ollama_messages = normalize_chat_messages(messages)
        payload = {
            "model": self.model_name,
            "messages": ollama_messages,
            "stream": False,
            "options": {"temperature": temperature}
        }
        if self.model_name.startswith("qwen3.5"):
            payload["think"] = False
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens

        try:
            response = await self.client.post(f"{self.base_url}/api/chat", json=payload)
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError("Ollama request timed out.") from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError("Ollama network connection failed.") from exc

        if response.status_code in (401, 403):
            raise ProviderAuthenticationError("Ollama authentication failed.")
        if response.status_code == 404:
            raise ProviderModelNotFoundError("Configured Ollama model was not found.")
        if response.status_code >= 400:
            raise ProviderHTTPError("Ollama returned an HTTP error.")
        try:
            data = response.json()
        except (JSONDecodeError, ValueError) as exc:
            raise ProviderResponseError("Ollama returned malformed JSON.") from exc
        try:
            content = data["message"]["content"]
        except (KeyError, TypeError) as exc:
            raise ProviderResponseError("Ollama response did not contain message content.") from exc
        if not isinstance(content, str) or not content.strip():
            raise ProviderResponseError("Ollama returned an empty response.")
        return content.strip()

class OpenAICompatibleProvider(AIProvider):
    def __init__(self, base_url: str, api_key: str, model_name: str, timeout: float = 45.0):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.model_name = model_name
        self.client = httpx.AsyncClient(timeout=timeout)

    async def generate_response(self, messages: List[ChatMessage], temperature: float = 0.7, max_tokens: Optional[int] = None) -> str:
        if not self.base_url or not self.model_name:
            raise ProviderConfigurationError("OpenAI-compatible base URL and model are required.")
        if not self.api_key or self.api_key.strip().lower() in {"unused", "changeme"}:
            raise ProviderConfigurationError("OpenAI-compatible API key is required.")
        openai_messages = normalize_chat_messages(messages)
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {
            "model": self.model_name,
            "messages": openai_messages,
            "temperature": temperature,
        }
        if max_tokens:
            payload["max_tokens"] = max_tokens

        try:
            response = await self.client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ProviderResponseError("OpenAI-compatible provider returned empty content.")
            return content.strip()
        except httpx.TimeoutException as exc:
            logger.warning("provider_request_failed", extra={"category": "timeout", "provider": "openai-compatible"})
            raise ProviderTimeoutError("OpenAI-compatible request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            logger.warning("provider_request_failed", extra={"category": "http", "provider": "openai-compatible", "status": status})
            if status in (401, 403):
                raise ProviderAuthenticationError("OpenAI-compatible authentication failed.") from exc
            if status == 429:
                raise ProviderRateLimitError("OpenAI-compatible rate limit exceeded.") from exc
            raise ProviderHTTPError("OpenAI-compatible provider returned an HTTP error.") from exc
        except httpx.HTTPError as exc:
            logger.warning("provider_request_failed", extra={"category": "network", "provider": "openai-compatible"})
            raise ProviderUnavailableError("OpenAI-compatible network connection failed.") from exc
        except (KeyError, IndexError, TypeError, JSONDecodeError, ValueError) as exc:
            logger.warning("provider_response_malformed", extra={"category": "malformed_response", "provider": "openai-compatible"})
            raise ProviderResponseError("OpenAI-compatible provider returned malformed data.") from exc
        except Exception as exc:
            logger.warning("provider_response_malformed", extra={"category": "malformed_response", "provider": "openai-compatible"})
            raise ProviderResponseError("OpenAI-compatible provider returned malformed data.") from exc

    async def analyze_image(self, prompt: str, image_data_url: str) -> str:
        if not self.api_key or self.api_key.strip().lower() in {"unused", "changeme"}:
            raise ProviderConfigurationError("OpenAI-compatible API key is required.")
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {
            "model": self.model_name,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": image_data_url}},
                ],
            }],
            "temperature": 0.2,
        }
        try:
            response = await self.client.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ProviderResponseError("Vision provider returned an empty response.")
            return content.strip()
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError("Vision provider timed out.") from exc
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (401, 403):
                raise ProviderAuthenticationError("Vision provider authentication failed.") from exc
            raise ProviderHTTPError("Vision provider returned an HTTP error.") from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError("Vision provider is unavailable.") from exc
        except (KeyError, IndexError, TypeError, JSONDecodeError, ValueError) as exc:
            raise ProviderResponseError("Vision provider returned an invalid response.") from exc
