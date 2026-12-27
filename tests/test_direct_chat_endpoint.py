from unittest.mock import AsyncMock
import logging

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base, get_db
from app.main import app
from app.api.chat import _build_direct_system_message
from app.services.ai_factory import get_ai_provider
from app.services.ai_provider import ProviderTimeoutError


def test_chat_endpoint_returns_provider_text_without_rag_or_orchestrator(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    provider = AsyncMock()
    original = "यह Gemini का मूल उत्तर है। इसे RAMU को बिना पुनर्लेखन के दिखाना चाहिए।"
    provider.generate_response.return_value = original

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_ai_provider] = lambda: provider
    try:
        with TestClient(app) as client:
            session = client.post("/api/v1/sessions")
            assert session.status_code == 201
            data = session.json()
            response = client.post(
                "/api/v1/chat",
                headers={"X-Session-Token": data["session_token"]},
                json={"session_id": data["session_id"], "message": "सामान्य खेती की जानकारी बताएं"},
            )
        assert response.status_code == 200
        assert response.json()["response"] == original
        assert response.json()["sources"] == []
        assert provider.generate_response.await_count == 1
        sent_messages = provider.generate_response.await_args.args[0]
        system_prompt = sent_messages[0]["content"]
        assert "क्राउन रूट इनिशिएशन (CRI) अवस्था" in system_prompt
        assert "जड़ें बनने और कल्ले निकलने की शुरुआती अवस्था" in system_prompt
        assert "नाम को बार-बार न दोहराएं" in system_prompt
        assert "मिट्टी, बुवाई की तारीख, फसल की अवस्था" in system_prompt
        assert "गैर-कृषि प्रश्न का भी सीधे, सही और संक्षिप्त उत्तर दें" in system_prompt
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_chat_endpoint_logs_timeout_metadata_before_504(caplog):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    provider = AsyncMock()
    provider.generate_response.side_effect = ProviderTimeoutError(
        "Gemini request timed out.", timeout_type="ReadTimeout"
    )

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_ai_provider] = lambda: provider
    try:
        with caplog.at_level(logging.WARNING), TestClient(app) as client:
            session = client.post("/api/v1/sessions")
            data = session.json()
            response = client.post(
                "/api/v1/chat",
                headers={"X-Session-Token": data["session_token"]},
                json={"session_id": data["session_id"], "message": "नमस्ते"},
            )
        assert response.status_code == 504
        record = next(record for record in caplog.records if record.getMessage().startswith("chat_provider_error"))
        assert record.category == "ProviderTimeoutError"
        assert record.timeout_type == "ReadTimeout"
        assert record.status_code == 504
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_chat_endpoint_blocks_clearly_non_agricultural_questions_before_gemini():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    provider = AsyncMock()
    provider.generate_response.return_value = "यह उत्तर नहीं चलना चाहिए।"

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_ai_provider] = lambda: provider
    try:
        with TestClient(app) as client:
            session = client.post("/api/v1/sessions")
            data = session.json()
            response = client.post(
                "/api/v1/chat",
                headers={"X-Session-Token": data["session_token"]},
                json={"session_id": data["session_id"], "message": "Python में tuple क्या होता है?"},
            )
        assert response.status_code == 200
        assert "केवल खेती" in response.json()["response"]
        assert provider.generate_response.await_count == 0
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_residue_prompt_is_practical_and_does_not_invent_local_opportunities():
    prompt = _build_direct_system_message("गेहूँ की पराली जलाने के बजाय क्या करें?")

    assert "अवशेष जलाने की सलाह कभी न दें" in prompt
    assert "Happy Seeder/Super Seeder" in prompt
    assert "Mulcher/Straw Management System" in prompt
    assert "कम्पोस्ट/जैविक अपघटन" in prompt
    assert "cattle fodder" in prompt
    assert "एक ही सरल follow-up सवाल" in prompt
    assert "ताजा अवशेष मिलाने की सलाह से पहले समय, मिट्टी की नमी" in prompt
    assert "पक्की आय न बताएं" in prompt
    assert "स्थानीय मशीन, खरीदार, collection centre, कीमत" in prompt


def test_non_residue_prompt_keeps_general_direct_gemini_instructions_only():
    prompt = _build_direct_system_message("What is 2+2?")

    assert "गैर-कृषि प्रश्न का भी सीधे, सही और संक्षिप्त उत्तर दें" in prompt
    assert "अवशेष जलाने की सलाह कभी न दें" not in prompt
