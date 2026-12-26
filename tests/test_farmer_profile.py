import os
import sys
import uuid

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.main import app
from app.services.ai_factory import get_ai_provider


class FakeProvider:
    async def generate_response(self, messages, **kwargs):
        return "crop_planning"


def fake_provider():
    return FakeProvider()


def test_farmer_profile_crud_and_session_isolation():
    client = TestClient(app)
    issued_a = client.post("/api/v1/sessions")
    issued_b = client.post("/api/v1/sessions")
    assert issued_a.status_code == 201
    assert issued_b.status_code == 201
    session_a = issued_a.json()["session_id"]
    token_a = issued_a.json()["session_token"]
    session_b = issued_b.json()["session_id"]
    token_b = issued_b.json()["session_token"]

    created = client.post(
        f"/api/v1/profiles/{session_a}",
        headers={"X-Session-Token": token_a},
        json={"district": "Bareilly", "soil_type": "दोमट", "primary_crops": ["गेहूँ"]},
    )
    assert created.status_code == 201
    assert created.json()["district"] == "Bareilly"

    retrieved = client.get(
        f"/api/v1/profiles/{session_a}",
        headers={"X-Session-Token": token_a},
    )
    assert retrieved.status_code == 200
    assert retrieved.json()["primary_crops"] == ["गेहूँ"]

    other = client.get(
        f"/api/v1/profiles/{session_a}",
        headers={"X-Session-Token": token_b},
    )
    assert other.status_code == 403

    create_b = client.post(
        f"/api/v1/profiles/{session_b}",
        headers={"X-Session-Token": token_b},
        json={"district": "Lucknow"},
    )
    assert create_b.status_code == 201
    cross_update = client.put(
        f"/api/v1/profiles/{session_b}",
        headers={"X-Session-Token": token_a},
        json={"district": "Meerut"},
    )
    assert cross_update.status_code == 403
    cross_delete = client.delete(
        f"/api/v1/profiles/{session_b}",
        headers={"X-Session-Token": token_a},
    )
    assert cross_delete.status_code == 403

    missing = client.get(f"/api/v1/profiles/{session_a}")
    assert missing.status_code == 401

    updated = client.put(
        f"/api/v1/profiles/{session_a}",
        headers={"X-Session-Token": token_a},
        json={"district": "बरेली", "irrigation_available": "हां"},
    )
    assert updated.status_code == 200
    assert updated.json()["district"] == "बरेली"

    deleted = client.delete(
        f"/api/v1/profiles/{session_a}",
        headers={"X-Session-Token": token_a},
    )
    assert deleted.status_code == 204


def test_authorized_chat_uses_issued_session():
    client = TestClient(app)
    app.dependency_overrides[get_ai_provider] = fake_provider
    issued = client.post("/api/v1/sessions")
    session_id = issued.json()["session_id"]
    token = issued.json()["session_token"]

    response = client.post(
        "/api/v1/chat",
        headers={"X-Session-Token": token},
        json={"session_id": session_id, "message": "नमस्ते"},
    )
    assert response.status_code == 200
    assert response.json()["session_id"] == session_id
    app.dependency_overrides.clear()
