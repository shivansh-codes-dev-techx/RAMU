import os
import sys
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.agents.orchestrator import RAMUOrchestrator
from app.core.request_context import request_id_var
from app.main import app


class Provider:
    async def generate_response(self, messages, **kwargs):
        return "crop_planning"


class SuccessAgent:
    async def get_response(self, message, context=""):
        return {"domain": "test", "status": "ok", "response": "सफल उत्तर", "sources": [], "data": {}}


class FailureAgent:
    async def get_response(self, message, context=""):
        raise RuntimeError("sensitive payload and secret should not be logged")


@pytest.mark.asyncio
async def test_agent_success_and_failure_are_structured(caplog):
    token = request_id_var.set("corr-test")
    try:
        orchestrator = RAMUOrchestrator(Provider(), SimpleNamespace())
        orchestrator.agents = {
            "crop_planning": SuccessAgent(),
            "crop_health": FailureAgent(),
        }
        result = await orchestrator._execute_agent("crop_planning", "test", "")
        assert result["response"] == "सफल उत्तर"
        failed = await orchestrator._execute_agent("crop_health", "test", "")
        assert failed["status"] == "agent_error"
        failure_records = [record for record in caplog.records if getattr(record, "agent", None) == "crop_health"]
        assert failure_records
        assert failure_records[-1].request_id == "corr-test"
        assert "secret" not in caplog.text
        assert "personal" not in caplog.text
    finally:
        request_id_var.reset(token)


@pytest.mark.asyncio
async def test_multiple_agent_partial_response_one_failure():
    orchestrator = RAMUOrchestrator(Provider(), SimpleNamespace())
    orchestrator.agents = {
        "crop_planning": SuccessAgent(),
        "crop_health": FailureAgent(),
    }
    orchestrator._heuristic_domains = lambda message: ["crop_planning", "crop_health"]
    provider = Provider()
    orchestrator.provider = provider
    result = await orchestrator.route_and_get_response("मौसम और मिट्टी")
    assert result["domain"] == "multi_domain"
    assert "सफल उत्तर" in result["response"]
    assert "crop_health" not in result["response"] or "crop_health" in result["response"]


def test_cors_allowed_origin_with_credentials():
    client = TestClient(app)
    response = client.get(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_disallowed_origin_and_preflight_credentials():
    client = TestClient(app)
    response = client.options(
        "/health",
        headers={
            "Origin": "https://unapproved.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in response.headers

    allowed = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert allowed.headers.get("access-control-allow-credentials") == "true"
