"""Deployment-hardening checks: production docs lockdown, rate limiting, database URL handling."""
import json
import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy.dialects import postgresql

from app.core.rate_limit import RateLimiter
from app.database.session import resolve_database_url
from app.models.gov_data import MandiPriceRecord

REPO = Path(__file__).resolve().parents[1]

_PROBE = r"""
import json
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app)
origin = "https://ramu-frontend.example"
out = {
    "docs": c.get("/docs").status_code,
    "redoc": c.get("/redoc").status_code,
    "openapi": c.get("/openapi.json").status_code,
    "health": c.get("/health").status_code,
}
codes = [c.post("/api/v1/sessions", headers={"Origin": origin}) for _ in range(5)]
out["session_codes"] = [r.status_code for r in codes]
out["limited_cors"] = codes[-1].headers.get("access-control-allow-origin")
out["limited_retry_after"] = codes[-1].headers.get("retry-after")
out["limited_body"] = codes[-1].text
bad = c.get("/api/v1/chat/history/nope", headers={"Origin": "https://evil.example"})
out["evil_origin_cors"] = bad.headers.get("access-control-allow-origin")
print("PROBE" + json.dumps(out))
"""


def _run_probe(tmp_path, **extra_env):
    env = dict(os.environ)
    env.update({
        "PYTHONPATH": str(REPO / "backend"),
        "DATABASE_URL": f"sqlite:///{(tmp_path / 'probe.sqlite3').as_posix()}",
        "CORS_ALLOWED_ORIGINS": "https://ramu-frontend.example",
        "PYTHONIOENCODING": "utf-8",
    })
    env.update(extra_env)
    proc = subprocess.run([sys.executable, "-c", _PROBE], env=env, capture_output=True, text=True,
                          encoding="utf-8", cwd=str(REPO), timeout=120)
    line = next(l for l in proc.stdout.splitlines() if l.startswith("PROBE"))
    return json.loads(line[len("PROBE"):])


def test_production_hides_docs_and_rate_limits(tmp_path):
    out = _run_probe(tmp_path, APP_ENV="production", RATE_LIMIT_SESSIONS_PER_MINUTE="3")
    assert out["docs"] == out["redoc"] == out["openapi"] == 404
    assert out["health"] == 200
    assert out["session_codes"][:3] == [200, 200, 200] or all(c in (200, 201) for c in out["session_codes"][:3])
    assert out["session_codes"][3:] == [429, 429]
    assert out["limited_cors"] == "https://ramu-frontend.example"  # 429 still readable by the frontend
    assert int(out["limited_retry_after"]) >= 1
    assert out["evil_origin_cors"] is None


def test_development_keeps_docs_and_no_rate_limit(tmp_path):
    out = _run_probe(tmp_path, APP_ENV="development", RATE_LIMIT_SESSIONS_PER_MINUTE="0")
    assert out["docs"] == out["openapi"] == 200
    assert 429 not in out["session_codes"]


def test_rate_limiter_window_and_buckets():
    limiter = RateLimiter(chat_per_minute=2, sessions_per_minute=0)
    assert limiter.bucket_for("POST", "/api/v1/chat") == "chat"
    assert limiter.bucket_for("POST", "/api/v1/chat/image") == "chat"
    assert limiter.bucket_for("GET", "/api/v1/chat/history/x") is None
    assert limiter.bucket_for("POST", "/api/v1/sessions") == "sessions"
    assert limiter.check("1.1.1.1", "chat")[0] and limiter.check("1.1.1.1", "chat")[0]
    assert limiter.check("1.1.1.1", "chat")[0] is False
    assert limiter.check("2.2.2.2", "chat")[0] is True  # other clients unaffected
    assert limiter.check("1.1.1.1", "sessions")[0] is True  # 0 = disabled


def test_postgres_url_normalised_for_psycopg3():
    assert resolve_database_url("postgres://u:p@h/db?sslmode=require") == "postgresql+psycopg://u:p@h/db?sslmode=require"
    assert resolve_database_url("postgresql://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert resolve_database_url("postgresql+psycopg://u:p@h/db") == "postgresql+psycopg://u:p@h/db"


def test_postgres_upsert_statement_compiles():
    from sqlalchemy.dialects.postgresql import insert as pg_insert

    stmt = pg_insert(MandiPriceRecord).values([{"state": "UP", "district": "A", "market": "m", "commodity": "Wheat",
                                                  "variety": "", "grade": "", "modal_price": 1.0}])
    stmt = stmt.on_conflict_do_update(
        index_elements=["state", "district", "market", "commodity", "variety", "grade", "arrival_date"],
        set_={"modal_price": stmt.excluded.modal_price},
    )
    sql = str(stmt.compile(dialect=postgresql.dialect()))
    assert "ON CONFLICT" in sql and "DO UPDATE" in sql
