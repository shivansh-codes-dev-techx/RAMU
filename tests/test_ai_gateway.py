"""Security tests for backend/scripts/ai_gateway.py (upstream is mocked; no OmniRoute needed)."""
import importlib.util
import json
import logging
from pathlib import Path

import httpx
import pytest
from starlette.testclient import TestClient

_spec = importlib.util.spec_from_file_location(
    "ai_gateway", Path(__file__).resolve().parents[1] / "backend" / "scripts" / "ai_gateway.py"
)
gw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gw)

TOKEN = "t" * 40
UPSTREAM_KEY = "omniroute-secret-key-for-tests"
MODEL = "auto/gemini"
OK_BODY = {"choices": [{"message": {"role": "assistant", "content": "नमस्ते"}}]}


def make_client(handler=None, max_body=64 * 1024):
    calls = []

    def default(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": MODEL}, {"id": "other/private-model"}]})
        return httpx.Response(200, json=OK_BODY)

    def recording(request):
        if handler:
            calls.append(request)
            return handler(request)
        return default(request)

    config = gw.GatewayConfig(TOKEN, UPSTREAM_KEY, "http://127.0.0.1:20128", [MODEL], max_body=max_body)
    app = gw.create_app(config, transport=httpx.MockTransport(recording))
    return TestClient(app), calls


AUTH = {"Authorization": f"Bearer {TOKEN}"}
VALID = {"model": MODEL, "messages": [{"role": "user", "content": "गेहूं में पीला रतुआ क्या है?"}],
         "temperature": 0.7, "max_tokens": 700}


def post(client, body=VALID, headers=AUTH, **kw):
    return client.post("/v1/chat/completions", json=body, headers=headers, **kw)


def test_valid_chat_request_is_forwarded_with_swapped_credentials():
    client, calls = make_client()
    with client:
        r = post(client, headers={**AUTH, "X-Evil": "1", "Cookie": "a=b", "X-Forwarded-For": "6.6.6.6"})
    assert r.status_code == 200 and r.json() == OK_BODY
    assert len(calls) == 1
    up = calls[0]
    assert str(up.url) == "http://127.0.0.1:20128/v1/chat/completions"
    assert up.headers["authorization"] == f"Bearer {UPSTREAM_KEY}"
    assert TOKEN not in str(up.headers) and "x-evil" not in up.headers and "cookie" not in up.headers
    assert json.loads(up.content) == VALID


def test_standard_openai_payload_with_stream_false_reaches_upstream():
    """Regression: `stream: false` used to be rejected with 400 before reaching OmniRoute."""
    client, calls = make_client()
    body = {"model": MODEL, "messages": [{"role": "user", "content": "Reply only: RAMU connection successful"}],
            "stream": False}
    with client:
        r = post(client, body)
    assert r.status_code == 200 and r.json() == OK_BODY
    assert len(calls) == 1 and str(calls[0].url) == "http://127.0.0.1:20128/v1/chat/completions"
    assert calls[0].headers["authorization"] == f"Bearer {UPSTREAM_KEY}"
    assert json.loads(calls[0].content)["stream"] is False


def test_vision_request_with_data_url_is_allowed():
    client, _ = make_client()
    body = {"model": MODEL, "temperature": 0.2, "messages": [{"role": "user", "content": [
        {"type": "text", "text": "देखिए"},
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,AAAA"}}]}]}
    with client:
        assert post(client, body).status_code == 200


@pytest.mark.parametrize("headers", [
    {}, {"Authorization": "Bearer wrong-token-wrong-token-wrong-token-xx"}, {"Authorization": TOKEN},
    {"Authorization": "Basic " + TOKEN}, {"Authorization": "Bearer "}, {"Authorization": f"Bearer {TOKEN}x"},
    {"Authorization": f"Bearer {UPSTREAM_KEY}"},
])
def test_missing_or_wrong_token_is_401_everywhere(headers):
    client, calls = make_client()
    with client:
        for method, path in (("POST", "/v1/chat/completions"), ("GET", "/v1/models"), ("GET", "/"),
                             ("GET", "/api/settings"), ("DELETE", "/v1/chat/completions")):
            r = client.request(method, path, headers=headers, json=VALID if method == "POST" else None)
            assert r.status_code == 401, (method, path)
            assert TOKEN not in r.text and UPSTREAM_KEY not in r.text
    assert calls == []


@pytest.mark.parametrize("path", [
    "/", "/dashboard", "/v1/embeddings", "/v1/completions", "/v1/audio/speech", "/v1/images/generations",
    "/api/settings", "/api/keys", "/api/providers", "/management", "/v1/chat/completions/", "/v1/models/x",
    "//v1/chat/completions", "/v1/../api/settings", "/V1/chat/completions", "/v1/chat/completions%2f",
    "/http://evil.example/v1/chat/completions",
])
def test_unapproved_paths_are_404_and_never_forwarded(path):
    client, calls = make_client()
    with client:
        for method in ("GET", "POST", "PUT", "DELETE"):
            r = client.request(method, path, headers=AUTH, json={} if method != "GET" else None)
            assert r.status_code == 404, (method, path, r.status_code)
    assert calls == []


def test_wrong_methods_and_query_strings_rejected():
    client, calls = make_client()
    with client:
        assert client.get("/v1/chat/completions", headers=AUTH).status_code == 405
        for method in ("PUT", "DELETE", "PATCH"):
            assert client.request(method, "/v1/chat/completions", headers=AUTH).status_code == 405
        assert client.post("/v1/models", headers=AUTH, json={}).status_code == 405
        assert client.get("/v1/models?x=1", headers=AUTH).status_code == 400
        assert client.post("/v1/chat/completions?url=http://evil", headers=AUTH, json=VALID).status_code == 400
    assert calls == []


def test_models_endpoint_only_exposes_allowed_models():
    client, _ = make_client()
    with client:
        r = client.get("/v1/models", headers=AUTH)
    assert r.status_code == 200
    assert [m["id"] for m in r.json()["data"]] == [MODEL]


@pytest.mark.parametrize("body", [
    {**VALID, "stream": True},
    {**VALID, "stream": "false"},
    {**VALID, "stream": 0},
    {**VALID, "stream": None},
    {**VALID, "tools": []},
    {**VALID, "model": "other/private-model"},
    {k: v for k, v in VALID.items() if k != "model"},
    {**VALID, "messages": []},
    {**VALID, "messages": "hi"},
    {**VALID, "messages": [{"role": "tool", "content": "x"}]},
    {**VALID, "messages": [{"role": "user", "content": ""}]},
    {**VALID, "messages": [{"role": "user", "content": "x", "name": "n"}]},
    {**VALID, "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "http://evil.example/x.png"}}]}]},
    {**VALID, "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "file:///etc/passwd"}}]}]},
    {**VALID, "temperature": 9},
    {**VALID, "temperature": "hot"},
    {**VALID, "max_tokens": 10 ** 6},
    {**VALID, "max_tokens": True},
    [VALID],
    "text",
])
def test_invalid_payloads_rejected_without_forwarding(body):
    client, calls = make_client()
    with client:
        r = post(client, body)
    assert r.status_code == 400, body
    assert calls == []


def test_malformed_json_and_wrong_content_type():
    client, calls = make_client()
    with client:
        r = client.post("/v1/chat/completions", content=b"{not json", headers={**AUTH, "Content-Type": "application/json"})
        assert r.status_code == 400
        r = client.post("/v1/chat/completions", content=json.dumps(VALID),
                        headers={**AUTH, "Content-Type": "text/plain"})
        assert r.status_code == 415
    assert calls == []


def test_oversized_request_is_413():
    client, calls = make_client(max_body=2048)
    big = {**VALID, "messages": [{"role": "user", "content": "क" * 5000}]}
    with client:
        assert post(client, big).status_code == 413
        # chunked upload without Content-Length is capped too
        r = client.post("/v1/chat/completions", content=iter([b"x" * 1500, b"y" * 1500]),
                        headers={**AUTH, "Content-Type": "application/json"})
        assert r.status_code == 413
    assert calls == []


def test_upstream_failures_are_sanitised():
    def leaky(request):
        return httpx.Response(401, text=f"bad key {UPSTREAM_KEY} traceback...")

    client, _ = make_client(leaky)
    with client:
        r = post(client)
    assert r.status_code == 502  # never 401: that would look like a bad gateway token
    assert UPSTREAM_KEY not in r.text and "traceback" not in r.text

    for upstream_status, expected in ((429, 429), (500, 502), (400, 400)):
        client, _ = make_client(lambda req, s=upstream_status: httpx.Response(s, text="internal details"))
        with client:
            r = post(client)
        assert r.status_code == expected and "internal details" not in r.text

    def timeout(request):
        raise httpx.ReadTimeout("slow", request=request)

    def down(request):
        raise httpx.ConnectError("refused", request=request)

    for fn, expected in ((timeout, 504), (down, 502)):
        client, _ = make_client(fn)
        with client:
            assert post(client).status_code == expected


def test_streaming_or_non_json_upstream_reply_is_refused():
    client, _ = make_client(lambda req: httpx.Response(200, text="data: {}\n\n", headers={"content-type": "text/event-stream"}))
    with client:
        r = post(client)
    assert r.status_code == 502


def test_logs_contain_no_secrets_or_bodies(caplog):
    client, _ = make_client()
    with caplog.at_level(logging.DEBUG):
        with client:
            post(client)
            client.get("/v1/models", headers={"Authorization": "Bearer nope"})
            client.get("/api/keys", headers=AUTH)
    text = caplog.text
    assert "ramu.ai_gateway" in text
    for secret in (TOKEN, UPSTREAM_KEY, "रतुआ"):
        assert secret not in text


def test_configuration_guards():
    with pytest.raises(ValueError):
        gw.GatewayConfig("short", UPSTREAM_KEY, "http://127.0.0.1:20128", [MODEL])
    with pytest.raises(ValueError):
        gw.GatewayConfig(TOKEN, UPSTREAM_KEY, "https://api.openai.com", [MODEL])  # no open proxy to the internet
    with pytest.raises(ValueError):
        gw.GatewayConfig(TOKEN, "", "http://127.0.0.1:20128", [MODEL])
    with pytest.raises(ValueError):
        gw.GatewayConfig(TOKEN, UPSTREAM_KEY, "http://127.0.0.1:20128", [])
    gw.GatewayConfig(TOKEN, UPSTREAM_KEY, "http://localhost:20128", [MODEL])
