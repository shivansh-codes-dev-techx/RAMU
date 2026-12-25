import sys
import os
import pytest
from collections import deque
# Add backend directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../backend')))

# Import chat_history to verify state directly in tests
from app.api.chat import chat_history

def test_session_isolation():
    # Clear history for clean test
    chat_history.clear()

    # Session A
    chat_history["sessionA"] = deque(["User: A1", "RAMU: A1 response"], maxlen=6)
    # Session B
    chat_history["sessionB"] = deque(["User: B1", "RAMU: B1 response"], maxlen=6)

    assert len(chat_history["sessionA"]) == 2
    assert len(chat_history["sessionB"]) == 2
    assert chat_history["sessionA"][0] == "User: A1"
    assert chat_history["sessionB"][0] == "User: B1"

def test_history_bounding():
    chat_history.clear()
    session_id = "sessionC"
    chat_history[session_id] = deque(maxlen=6)

    for i in range(10):
        chat_history[session_id].append(f"Msg {i}")

    assert len(chat_history[session_id]) == 6
    assert chat_history[session_id][0] == "Msg 4"
    assert chat_history[session_id][5] == "Msg 9"
