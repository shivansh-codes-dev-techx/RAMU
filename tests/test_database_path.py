import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.database.session import BACKEND_ROOT, DATABASE_URL, resolve_database_url


def test_relative_database_url_is_anchored_to_backend_across_working_dirs(tmp_path, monkeypatch):
    expected = (BACKEND_ROOT / "db.sqlite3").resolve()

    monkeypatch.chdir(tmp_path)
    resolved_temp = resolve_database_url("sqlite:///./db.sqlite3")

    monkeypatch.chdir(BACKEND_ROOT)
    resolved_backend = resolve_database_url("sqlite:///./db.sqlite3")

    assert resolved_temp == resolved_backend
    assert str(expected.as_posix()) in resolved_temp


def test_application_database_url_uses_existing_backend_database():
    expected = (BACKEND_ROOT / "db.sqlite3").resolve()
    assert str(expected.as_posix()) in DATABASE_URL
