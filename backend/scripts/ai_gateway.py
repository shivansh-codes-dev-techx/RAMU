"""Minimal, locked-down reverse proxy that lets the deployed RAMU backend reach a local OmniRoute.

Intended to sit behind a temporary Cloudflare Quick Tunnel. It is NOT a general proxy:

  * binds to 127.0.0.1 only
  * every request needs `Authorization: Bearer <AI_GATEWAY_TOKEN>` (constant-time compare) -> else 401
  * only two routes are forwarded, to fixed upstream URLs (no client-controlled URL, host or path):
        POST /v1/chat/completions   (what RAMU's OpenAICompatibleProvider and vision analysis send)
        GET  /v1/models             (what RAMU's VisionService sends; response is filtered to allowed models)
  * the gateway token is replaced with the real OmniRoute key; client headers are never forwarded
  * the JSON body is validated against the exact shape RAMU sends; streaming is rejected explicitly
  * request/response size limits, timeouts, bounded concurrency; upstream error bodies are never relayed
  * logs contain method, path, status and timing only (never headers, bodies or keys)

Streaming/SSE, embeddings and every other OmniRoute endpoint (dashboard, /api/*, management) are blocked.

Start (from the repo root, PowerShell):
    python backend/scripts/ai_gateway.py

Environment variables (process env wins over the git-ignored root .env):
    AI_GATEWAY_TOKEN                 required, >= 32 chars; the value RAMU's AI_API_KEY must be set to on Render
    OMNIROUTE_API_KEY                real OmniRoute key (falls back to AI_API_KEY from the root .env file)
    OMNIROUTE_BASE_URL               default http://127.0.0.1:20128 (must be loopback)
    AI_GATEWAY_ALLOWED_MODELS        comma list; default = AI_MODEL_NAME from the root .env
    AI_GATEWAY_PORT                  default 8787
    AI_GATEWAY_MAX_BODY_BYTES        default 16777216 (16 MB: a 10 MB photo becomes ~13.4 MB of base64)
    AI_GATEWAY_UPSTREAM_TIMEOUT_SECONDS  default 60
"""
import asyncio
import hmac
import json
import logging
import os
import sys
import time
from contextlib import asynccontextmanager
from ipaddress import ip_address
from pathlib import Path
from typing import Dict, Optional
from urllib.parse import urlsplit

import httpx
from dotenv import dotenv_values
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

logger = logging.getLogger("ramu.ai_gateway")

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
CHAT_PATH = "/v1/chat/completions"
MODELS_PATH = "/v1/models"
ALLOWED_TOP_LEVEL = {"model", "messages", "temperature", "max_tokens", "stream"}
ALLOWED_ROLES = {"system", "user", "assistant"}
MAX_MESSAGES = 60
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
MAX_CONCURRENT = 8
MIN_TOKEN_LENGTH = 32


class GatewayConfig:
    def __init__(self, token: str, upstream_key: str, upstream_base: str, allowed_models,
                 max_body: int = 16 * 1024 * 1024, upstream_timeout: float = 60.0):
        if len(token or "") < MIN_TOKEN_LENGTH:
            raise ValueError(f"AI_GATEWAY_TOKEN must be set and at least {MIN_TOKEN_LENGTH} characters long.")
        if not upstream_key:
            raise ValueError("OmniRoute API key is not configured (OMNIROUTE_API_KEY or AI_API_KEY in .env).")
        if not allowed_models:
            raise ValueError("No allowed models configured (AI_GATEWAY_ALLOWED_MODELS or AI_MODEL_NAME).")
        _require_loopback(urlsplit(upstream_base).hostname)
        self.token = token
        self.upstream_key = upstream_key
        self.upstream_base = upstream_base.rstrip("/")
        self.allowed_models = frozenset(allowed_models)
        self.max_body = max_body
        self.upstream_timeout = upstream_timeout


def _require_loopback(host: Optional[str]) -> None:
    try:
        ok = host == "localhost" or (host is not None and ip_address(host).is_loopback)
    except ValueError:
        ok = False
    if not ok:
        raise ValueError("The OmniRoute upstream must be a loopback address.")


def load_config(env: Optional[Dict[str, str]] = None) -> GatewayConfig:
    env = os.environ if env is None else env
    file_values = dotenv_values(ROOT_ENV) if ROOT_ENV.exists() else {}

    def pick(name: str, default: str = "") -> str:
        return env.get(name) or file_values.get(name) or default

    models = pick("AI_GATEWAY_ALLOWED_MODELS") or file_values.get("AI_MODEL_NAME") or ""
    return GatewayConfig(
        token=pick("AI_GATEWAY_TOKEN"),
        upstream_key=env.get("OMNIROUTE_API_KEY") or file_values.get("OMNIROUTE_API_KEY") or file_values.get("AI_API_KEY") or "",
        upstream_base=pick("OMNIROUTE_BASE_URL", "http://127.0.0.1:20128"),
        allowed_models=[m.strip() for m in models.split(",") if m.strip()],
        max_body=int(pick("AI_GATEWAY_MAX_BODY_BYTES", str(16 * 1024 * 1024))),
        upstream_timeout=float(pick("AI_GATEWAY_UPSTREAM_TIMEOUT_SECONDS", "60")),
    )


def _error(status: int, code: str, message: str, headers: Optional[Dict[str, str]] = None) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status, headers=headers)


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_chat_payload(payload, allowed_models) -> Optional[str]:
    """Return an error message, or None when the payload has exactly the shape RAMU sends."""
    if not isinstance(payload, dict):
        return "JSON body must be an object."
    extra = set(payload) - ALLOWED_TOP_LEVEL
    if extra:
        # tools, functions, response_format, ... are explicitly not supported
        return "Unsupported field(s): " + ", ".join(sorted(str(k) for k in extra))
    if "stream" in payload and payload["stream"] is not False:
        # Standard OpenAI clients may send stream=false; streaming (SSE) itself stays unsupported.
        return "Streaming is not supported; stream must be false or omitted."
    if payload.get("model") not in allowed_models:
        return "Model is not allowed."
    messages = payload.get("messages")
    if not isinstance(messages, list) or not 1 <= len(messages) <= MAX_MESSAGES:
        return f"messages must be a list of 1-{MAX_MESSAGES} items."
    for message in messages:
        if not isinstance(message, dict) or set(message) != {"role", "content"} or message["role"] not in ALLOWED_ROLES:
            return "Each message must be {role, content} with role system/user/assistant."
        content = message["content"]
        if isinstance(content, str):
            if not content:
                return "Message content must not be empty."
            continue
        if not isinstance(content, list) or not content:
            return "Message content must be a string or a list of parts."
        for part in content:
            if not isinstance(part, dict):
                return "Invalid content part."
            if part.get("type") == "text" and set(part) == {"type", "text"} and isinstance(part["text"], str):
                continue
            if part.get("type") == "image_url" and set(part) == {"type", "image_url"} and isinstance(part["image_url"], dict):
                image = part["image_url"]
                url = image.get("url")
                # data: URLs only: stops OmniRoute / providers from fetching attacker-chosen remote URLs.
                if set(image) == {"url"} and isinstance(url, str) and url.startswith("data:image/"):
                    continue
            return "Invalid content part."
    if "temperature" in payload and not (_is_number(payload["temperature"]) and 0 <= payload["temperature"] <= 2):
        return "temperature must be a number between 0 and 2."
    if "max_tokens" in payload:
        value = payload["max_tokens"]
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 4096:
            return "max_tokens must be an integer between 1 and 4096."
    return None


def create_app(config: GatewayConfig, transport: Optional[httpx.AsyncBaseTransport] = None) -> Starlette:
    semaphore = asyncio.Semaphore(MAX_CONCURRENT)
    upstream_headers = {"Authorization": f"Bearer {config.upstream_key}", "Accept": "application/json"}
    timeout = httpx.Timeout(config.upstream_timeout, connect=5.0)
    # No connection reuse to OmniRoute: loopback connects are cheap and it avoids stale keep-alive sockets.
    client = httpx.AsyncClient(transport=transport, timeout=timeout, follow_redirects=False,
                               limits=httpx.Limits(max_keepalive_connections=0))

    def authorised(request: Request) -> bool:
        header = request.headers.get("authorization", "")
        scheme, _, supplied = header.partition(" ")
        if scheme.lower() != "bearer" or not supplied:
            return False
        return hmac.compare_digest(supplied.strip().encode(), config.token.encode())

    async def read_body(request: Request) -> Optional[bytes]:
        declared = request.headers.get("content-length")
        if declared is not None and (not declared.isdigit() or int(declared) > config.max_body):
            return None
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > config.max_body:
                return None
        return bytes(body)

    async def forward(method: str, path: str, body: Optional[bytes]):
        headers = dict(upstream_headers)
        if body is not None:
            headers["Content-Type"] = "application/json"
        async with semaphore:
            return await client.request(method, config.upstream_base + path, content=body, headers=headers)

    def upstream_failure(exc_or_status) -> JSONResponse:
        if isinstance(exc_or_status, httpx.TimeoutException):
            return _error(504, "upstream_timeout", "The AI service timed out.")
        if isinstance(exc_or_status, httpx.HTTPError):
            return _error(502, "upstream_unavailable", "The AI service is unavailable.")
        if exc_or_status == 429:
            return _error(429, "upstream_rate_limited", "The AI service is rate limited.", {"Retry-After": "10"})
        if exc_or_status in (400, 413, 422):
            return _error(400, "upstream_rejected", "The AI service rejected the request.")
        # includes upstream 401/403: never relay these as 401 (that means "bad gateway token").
        return _error(502, "upstream_error", "The AI service returned an error.")

    async def handle(request: Request) -> Response:
        started = time.monotonic()
        response = await _dispatch(request)
        logger.info("%s %s -> %s (%d ms)", request.method, request.url.path[:80], response.status_code,
                    int((time.monotonic() - started) * 1000))
        return response

    async def _dispatch(request: Request) -> Response:
        if not authorised(request):
            return _error(401, "unauthorized", "Missing or invalid gateway token.", {"WWW-Authenticate": "Bearer"})
        path, method = request.url.path, request.method
        if path not in (CHAT_PATH, MODELS_PATH):
            return _error(404, "not_found", "Not found.")
        if request.url.query:
            return _error(400, "bad_request", "Query strings are not supported.")

        if path == MODELS_PATH:
            if method != "GET":
                return _error(405, "method_not_allowed", "Method not allowed.", {"Allow": "GET"})
            try:
                upstream = await forward("GET", MODELS_PATH, None)
            except httpx.HTTPError as exc:
                return upstream_failure(exc)
            if upstream.status_code != 200:
                return upstream_failure(upstream.status_code)
            try:
                data = upstream.json()["data"]
                visible = [m for m in data if isinstance(m, dict) and m.get("id") in config.allowed_models]
            except (ValueError, KeyError, TypeError):
                return _error(502, "upstream_error", "The AI service returned an invalid response.")
            return JSONResponse({"object": "list", "data": visible})

        if method != "POST":
            return _error(405, "method_not_allowed", "Method not allowed.", {"Allow": "POST"})
        if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
            return _error(415, "unsupported_media_type", "Content-Type must be application/json.")
        body = await read_body(request)
        if body is None:
            return _error(413, "payload_too_large", "Request body is too large.")
        try:
            payload = json.loads(body)
        except (ValueError, UnicodeDecodeError):
            return _error(400, "invalid_json", "Request body is not valid JSON.")
        problem = validate_chat_payload(payload, config.allowed_models)
        if problem:
            return _error(400, "invalid_request", problem)
        try:
            upstream = await forward("POST", CHAT_PATH, body)
        except httpx.HTTPError as exc:
            return upstream_failure(exc)
        if upstream.status_code != 200:
            return upstream_failure(upstream.status_code)
        if len(upstream.content) > MAX_RESPONSE_BYTES:
            return _error(502, "upstream_error", "The AI service returned an oversized response.")
        if "json" not in upstream.headers.get("content-type", "").lower():
            # e.g. an SSE or HTML reply: streaming is deliberately unsupported
            return _error(502, "upstream_error", "The AI service returned an unsupported response type.")
        return Response(upstream.content, status_code=200, media_type="application/json")

    @asynccontextmanager
    async def lifespan(_app):
        yield
        await client.aclose()

    methods = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]
    return Starlette(routes=[Route("/{full_path:path}", handle, methods=methods)], lifespan=lifespan)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    try:
        config = load_config()
        port = int(os.environ.get("AI_GATEWAY_PORT") or dotenv_values(ROOT_ENV).get("AI_GATEWAY_PORT") or 8787)
    except ValueError as exc:
        print(f"Gateway configuration error: {exc}")
        return 2
    import uvicorn

    logger.info("AI gateway listening on 127.0.0.1:%d -> %s (models: %s)", port, config.upstream_base,
                ", ".join(sorted(config.allowed_models)))
    uvicorn.run(create_app(config), host="127.0.0.1", port=port, access_log=False, log_level="warning",
                server_header=False, date_header=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
