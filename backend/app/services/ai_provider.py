import abc
import asyncio
import httpx
import json
import logging
import time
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
    def __init__(self, message: str, timeout_type: Optional[str] = None):
        super().__init__(message)
        self.timeout_type = timeout_type

class ProviderModelNotFoundError(ProviderError):
    pass

class ProviderResponseError(ProviderError):
    pass

class ProviderIncompleteResponseError(ProviderResponseError):
    """The provider returned text but did not finish a normal candidate."""
    pass


_shared_gemini_clients = {}


def get_shared_gemini_client(base_url: str, timeout: float):
    """Return one reusable HTTP client for each Gemini endpoint configuration."""
    key = (base_url.rstrip("/"), float(timeout))
    client = _shared_gemini_clients.get(key)
    if client is None or client.is_closed:
        client = httpx.AsyncClient(timeout=timeout)
        _shared_gemini_clients[key] = client
    return client


async def close_shared_gemini_clients():
    """Close all application-scoped Gemini clients during application shutdown."""
    clients = list(_shared_gemini_clients.values())
    _shared_gemini_clients.clear()
    for client in clients:
        if not client.is_closed:
            await client.aclose()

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


class GeminiProvider(AIProvider):
    """Google Gemini Developer API provider using the official REST contract."""

    def __init__(
        self,
        api_key: str,
        model_name: str = "gemini-3.5-flash-lite",
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        timeout: float = 45.0,
        temperature: float = 0.2,
        top_p: float = 0.9,
        client=None,
    ):
        self.api_key = api_key
        self.model_name = model_name
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.temperature = temperature
        self.top_p = top_p
        self.client = client

    @staticmethod
    def _payload(messages, temperature, top_p, max_tokens):
        normalized = normalize_chat_messages(messages)
        system_parts = [{"text": item["content"]} for item in normalized if item["role"] == "system"]
        contents = [
            {
                "role": "model" if item["role"] == "assistant" else "user",
                "parts": [{"text": item["content"]}],
            }
            for item in normalized
            if item["role"] != "system"
        ]
        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "topP": top_p,
            },
        }
        if system_parts:
            payload["systemInstruction"] = {"parts": system_parts}
        if max_tokens:
            payload["generationConfig"]["maxOutputTokens"] = max_tokens
        return payload

    async def generate_response(self, messages, temperature: float = None, max_tokens: Optional[int] = None) -> str:
        if not self.api_key or self.api_key.strip().lower() in {"unused", "changeme"}:
            raise ProviderConfigurationError("Gemini API key is required.")
        if not self.model_name:
            raise ProviderConfigurationError("Gemini model is required.")
        if not self.base_url:
            raise ProviderConfigurationError("Gemini API base URL is required.")
        if self.client is None:
            self.client = get_shared_gemini_client(self.base_url, self.timeout)

        payload = self._payload(
            messages,
            self.temperature if temperature is None else temperature,
            self.top_p,
            max_tokens,
        )
        url = f"{self.base_url}/models/{self.model_name}:generateContent"
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}
        started = time.monotonic()
        for attempt in range(2):
            try:
                response = await self.client.post(url, json=payload, headers=headers)
                if response.status_code == 429:
                    logger.warning("provider_request_failed", extra={"provider": "gemini", "model": self.model_name, "category": "rate_limit", "attempt": attempt + 1})
                    raise ProviderRateLimitError("Gemini free-tier quota or rate limit exceeded.")
                if response.status_code in (401, 403):
                    raise ProviderAuthenticationError("Gemini API authentication or permission failed.")
                if response.status_code == 404:
                    raise ProviderModelNotFoundError("Configured Gemini model was not found or is unavailable.")
                if response.status_code in (500, 503) and attempt == 0:
                    logger.warning("provider_retry", extra={"provider": "gemini", "model": self.model_name, "category": "temporary_service", "attempt": 1})
                    await asyncio.sleep(0.5)
                    continue
                if response.status_code >= 400:
                    raise ProviderHTTPError("Gemini returned an HTTP error.")
                try:
                    data = response.json()
                except (JSONDecodeError, ValueError) as exc:
                    raise ProviderResponseError("Gemini returned malformed JSON.") from exc

                usage = data.get("usageMetadata") or {}
                prompt_feedback = data.get("promptFeedback") or {}
                block_reason = prompt_feedback.get("blockReason")
                if block_reason:
                    logger.warning(
                        "provider_response_rejected",
                        extra={
                            "provider": "gemini",
                            "model": self.model_name,
                            "category": "prompt_blocked",
                            "finish_reason": "BLOCKED",
                            "prompt_tokens": usage.get("promptTokenCount"),
                            "candidate_tokens": usage.get("candidatesTokenCount"),
                            "total_tokens": usage.get("totalTokenCount"),
                        },
                    )
                    raise ProviderResponseError("Gemini prompt was blocked: " + str(block_reason))

                candidates = data.get("candidates")
                if not isinstance(candidates, list) or not candidates:
                    raise ProviderResponseError("Gemini returned no candidates.")
                candidate = candidates[0]
                finish_reason = candidate.get("finishReason") if isinstance(candidate, dict) else None
                if finish_reason != "STOP":
                    logger.warning(
                        "provider_response_rejected",
                        extra={
                            "provider": "gemini",
                            "model": self.model_name,
                            "category": "incomplete_candidate",
                            "finish_reason": finish_reason or "MISSING",
                            "prompt_tokens": usage.get("promptTokenCount"),
                            "candidate_tokens": usage.get("candidatesTokenCount"),
                            "total_tokens": usage.get("totalTokenCount"),
                        },
                    )
                    raise ProviderIncompleteResponseError(
                        f"Gemini candidate did not finish normally: {finish_reason or 'MISSING'}."
                    )
                parts = (candidate.get("content") or {}).get("parts", [])
                content = "".join(str(part.get("text", "")) for part in parts if isinstance(part, dict))
                if not content.strip():
                    raise ProviderResponseError("Gemini returned no text content.")
                logger.info(
                    "provider_request_succeeded",
                    extra={
                        "provider": "gemini",
                        "model": self.model_name,
                        "finish_reason": finish_reason,
                        "prompt_tokens": usage.get("promptTokenCount"),
                        "candidate_tokens": usage.get("candidatesTokenCount"),
                        "total_tokens": usage.get("totalTokenCount"),
                        "duration_ms": round((time.monotonic() - started) * 1000, 2),
                    },
                )
                return content
            except httpx.TimeoutException as exc:
                timeout_type = type(exc).__name__
                request_stage = {
                    "ConnectTimeout": "connection",
                    "WriteTimeout": "request",
                    "ReadTimeout": "response",
                    "PoolTimeout": "connection_pool",
                }.get(timeout_type, "request")
                logger.warning(
                    "provider_request_failed provider=%s model=%s category=timeout exception_class=%s timeout_type=%s elapsed_ms=%.2f attempt=%d request_stage=%s",
                    "gemini",
                    self.model_name,
                    timeout_type,
                    timeout_type,
                    (time.monotonic() - started) * 1000,
                    attempt + 1,
                    request_stage,
                    extra={
                        "provider": "gemini",
                        "model": self.model_name,
                        "category": "timeout",
                        "exception_class": timeout_type,
                        "timeout_type": timeout_type,
                        "elapsed_ms": round((time.monotonic() - started) * 1000, 2),
                        "attempt": attempt + 1,
                        "request_stage": request_stage,
                    },
                )
                raise ProviderTimeoutError("Gemini request timed out.", timeout_type=timeout_type) from exc
            except httpx.HTTPError as exc:
                logger.warning("provider_request_failed", extra={"provider": "gemini", "model": self.model_name, "category": "network", "attempt": attempt + 1})
                raise ProviderUnavailableError("Gemini network connection failed.") from exc

        raise ProviderUnavailableError("Gemini service is temporarily unavailable.")
