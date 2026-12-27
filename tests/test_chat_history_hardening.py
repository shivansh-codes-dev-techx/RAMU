from collections import deque
from types import SimpleNamespace

from app.api import chat as chat_module


def test_history_sanitizer_preserves_valid_turns_without_rewriting():
    entry = "User: गेहूँ कब बोएँ?\nRAMU: नवंबर में बोआई करें।"
    assert chat_module._sanitize_history_entry(entry) == entry


def test_history_sanitizer_excludes_empty_assistant_but_keeps_user_question():
    assert chat_module._sanitize_history_entry("User: गेहूँ कब बोएँ?\nRAMU: ") == "User: गेहूँ कब बोएँ?"
    assert chat_module._sanitize_history_entry("RAMU: ") is None
    assert chat_module._sanitize_history_entry("") is None


def test_history_loader_filters_invalid_assistant_turns_and_keeps_valid_history():
    class Query:
        def __init__(self, rows):
            self.rows = rows

        def filter(self, *_args):
            return self

        def order_by(self, *_args):
            return self

        def limit(self, *_args):
            return self

        def all(self):
            return self.rows

    rows = [
        SimpleNamespace(entry="RAMU: "),
        SimpleNamespace(entry="User: दूसरा सवाल\nRAMU: "),
        SimpleNamespace(entry="User: पहला सवाल\nRAMU: पहला उत्तर"),
    ]
    db = SimpleNamespace(query=lambda _model: Query(rows))
    chat_module.chat_history.clear()
    try:
        history = list(chat_module._history_for(db, "history-test"))
        assert history == ["User: पहला सवाल\nRAMU: पहला उत्तर", "User: दूसरा सवाल"]
    finally:
        chat_module.chat_history.clear()
