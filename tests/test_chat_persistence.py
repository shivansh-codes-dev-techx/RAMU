from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api import chat as chat_module
from app.database.session import Base, get_db
from app.main import app
from app.models.chat_turn import ChatTurn
from app.services.ai_factory import get_ai_provider


def _client(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False)

    def override_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_ai_provider] = lambda: None  # keyword scope check never calls the provider
    return TestClient(app), Session


def _new_session(client):
    s = client.post("/api/v1/sessions").json()
    return s["session_id"], {"X-Session-Token": s["session_token"]}


def test_chat_context_survives_restart_and_stays_isolated(tmp_path):
    client, Session = _client(tmp_path)
    try:
        sid_a, headers_a = _new_session(client)
        sid_b, headers_b = _new_session(client)
        chat_module.chat_history.clear()

        client.post("/api/v1/chat", json={"message": "क्रिकेट का स्कोर बताओ", "session_id": sid_a}, headers=headers_a)

        chat_module.chat_history.clear()  # simulate backend restart (memory lost)
        db = Session()
        restored = list(chat_module._history_for(db, sid_a))
        other = list(chat_module._history_for(db, sid_b))
        db.close()

        assert restored and restored[0] == "User: क्रिकेट का स्कोर बताओ"
        assert other == []
    finally:
        app.dependency_overrides.clear()
        chat_module.chat_history.clear()


def test_deleting_profile_removes_stored_chat_turns(tmp_path):
    client, Session = _client(tmp_path)
    try:
        sid, headers = _new_session(client)
        client.post("/api/v1/chat", json={"message": "क्रिकेट का स्कोर बताओ", "session_id": sid}, headers=headers)
        client.post(f"/api/v1/profiles/{sid}", json={"district": "कानपुर"}, headers=headers)

        assert client.delete(f"/api/v1/profiles/{sid}", headers=headers).status_code == 204

        db = Session()
        assert db.query(ChatTurn).filter(ChatTurn.session_id == sid).count() == 0
        db.close()
        assert sid not in chat_module.chat_history
    finally:
        app.dependency_overrides.clear()


def test_history_endpoint_returns_own_messages_in_order_and_survives_restart(tmp_path):
    client, Session = _client(tmp_path)
    try:
        sid, headers = _new_session(client)
        # empty history for a fresh session
        empty = client.get(f"/api/v1/chat/history/{sid}", headers=headers)
        assert empty.status_code == 200 and empty.json()["messages"] == []

        client.post("/api/v1/chat", json={"message": "क्रिकेट का स्कोर बताओ", "session_id": sid}, headers=headers)
        db = Session()
        db.add(ChatTurn(session_id=sid, entry="User: गेहूँ कब बोएँ?\nRAMU: नवंबर में।\nदूसरी पंक्ति"))
        db.add(ChatTurn(session_id=sid, entry="User: धन्यवाद"))
        db.commit()
        db.close()

        chat_module.chat_history.clear()  # backend restart
        data = client.get(f"/api/v1/chat/history/{sid}", headers=headers).json()
        roles = [m["role"] for m in data["messages"]]
        texts = [m["text"] for m in data["messages"]]
        assert roles == ["user", "assistant", "user", "assistant", "user"]
        assert texts[0] == "क्रिकेट का स्कोर बताओ"
        assert texts[2:] == ["गेहूँ कब बोएँ?", "नवंबर में।\nदूसरी पंक्ति", "धन्यवाद"]
        assert len({m["id"] for m in data["messages"]}) == len(texts)
        assert all(m["created_at"] for m in data["messages"])

        limited = client.get(f"/api/v1/chat/history/{sid}?limit=2", headers=headers).json()["messages"]
        assert [m["text"] for m in limited] == ["नवंबर में।\nदूसरी पंक्ति", "धन्यवाद"]  # newest N, still chronological

        # conversation continues after restoration
        client.post("/api/v1/chat", json={"message": "फिर क्रिकेट बताओ", "session_id": sid}, headers=headers)
        assert client.get(f"/api/v1/chat/history/{sid}", headers=headers).json()["messages"][-2]["text"] == "फिर क्रिकेट बताओ"
    finally:
        app.dependency_overrides.clear()
        chat_module.chat_history.clear()


def test_history_endpoint_enforces_session_ownership(tmp_path):
    client, Session = _client(tmp_path)
    try:
        sid_a, headers_a = _new_session(client)
        sid_b, headers_b = _new_session(client)
        client.post("/api/v1/chat", json={"message": "क्रिकेट का स्कोर बताओ", "session_id": sid_a}, headers=headers_a)

        assert client.get(f"/api/v1/chat/history/{sid_a}").status_code == 401                      # no token
        assert client.get(f"/api/v1/chat/history/{sid_a}", headers=headers_b).status_code == 403   # other user's token
        assert client.get(f"/api/v1/chat/history/{sid_a}", headers={"X-Session-Token": "x"}).status_code == 403
        assert client.get("/api/v1/chat/history/does-not-exist", headers=headers_a).status_code == 403
        assert client.get(f"/api/v1/chat/history/{sid_b}", headers=headers_b).json()["messages"] == []  # no leakage
        assert client.get(f"/api/v1/chat/history/{sid_a}?limit=0", headers=headers_a).status_code == 422
    finally:
        app.dependency_overrides.clear()
        chat_module.chat_history.clear()


def test_deleted_profile_leaves_empty_history(tmp_path):
    client, Session = _client(tmp_path)
    try:
        sid, headers = _new_session(client)
        client.post("/api/v1/chat", json={"message": "क्रिकेट का स्कोर बताओ", "session_id": sid}, headers=headers)
        client.post(f"/api/v1/profiles/{sid}", json={"district": "कानपुर"}, headers=headers)
        client.delete(f"/api/v1/profiles/{sid}", headers=headers)
        res = client.get(f"/api/v1/chat/history/{sid}", headers=headers)
        assert res.status_code in (200, 403)
        if res.status_code == 200:
            assert res.json()["messages"] == []
    finally:
        app.dependency_overrides.clear()
        chat_module.chat_history.clear()
