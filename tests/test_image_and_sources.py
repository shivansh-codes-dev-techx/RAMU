import io
import os
import sys

from fastapi.testclient import TestClient
from PIL import Image

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.api.chat import _source_metadata
from app.main import app
from app.services.ai_factory import get_ai_provider


class UnsupportedProvider:
    pass


def provider_override():
    return UnsupportedProvider()


def png_bytes(size=(64, 64)):
    output = io.BytesIO()
    Image.new("RGB", size, (10, 120, 20)).save(output, format="PNG")
    return output.getvalue()


def test_source_metadata_preserves_rag_document_and_page():
    metadata = _source_metadata([{
        "title": "Wheat Manual.pdf",
        "filename": "Wheat Manual.pdf",
        "page": 12,
        "text": "evidence",
    }])
    assert metadata[0]["kind"] == "rag"
    assert metadata[0]["name"] == "Wheat Manual.pdf"
    assert metadata[0]["page"] == 12


def test_image_upload_validation_and_session_ownership():
    client = TestClient(app)
    app.dependency_overrides[get_ai_provider] = provider_override
    issued = client.post("/api/v1/sessions")
    session_id = issued.json()["session_id"]
    token = issued.json()["session_token"]

    valid = png_bytes()
    unsupported = client.post(
        "/api/v1/chat/image",
        headers={"X-Session-Token": token},
        data={"session_id": session_id, "question": "जांच"},
        files={"file": ("crop.png", valid, "image/png")},
    )
    assert unsupported.status_code == 422

    missing_token = client.post(
        "/api/v1/chat/image",
        data={"session_id": session_id, "question": "जांच"},
        files={"file": ("crop.png", valid, "image/png")},
    )
    assert missing_token.status_code == 401

    invalid_mime = client.post(
        "/api/v1/chat/image",
        headers={"X-Session-Token": token},
        data={"session_id": session_id},
        files={"file": ("crop.txt", b"hello", "text/plain")},
    )
    assert invalid_mime.status_code == 415

    corrupted = client.post(
        "/api/v1/chat/image",
        headers={"X-Session-Token": token},
        data={"session_id": session_id},
        files={"file": ("crop.png", b"not an image", "image/png")},
    )
    assert corrupted.status_code == 400

    oversized = client.post(
        "/api/v1/chat/image",
        headers={"X-Session-Token": token},
        data={"session_id": session_id},
        files={"file": ("crop.png", b"x" * (10 * 1024 * 1024 + 1), "image/png")},
    )
    assert oversized.status_code == 413
    app.dependency_overrides.clear()
