from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pathlib import Path
import re
from app.core.config import get_settings

settings = get_settings()
BACKEND_ROOT = Path(__file__).resolve().parents[2]


def resolve_database_url(database_url: str) -> str:
    if not database_url.startswith("sqlite"):
        # Hosted Postgres providers hand out postgres:// or postgresql:// URLs; use the psycopg 3 driver.
        for prefix in ("postgres://", "postgresql://"):
            if database_url.startswith(prefix):
                return "postgresql+psycopg://" + database_url[len(prefix):]
        return database_url

    match = re.match(r"^sqlite:(?:/{3}|/{4})(.+)$", database_url)
    if not match:
        return database_url
    database_path = match.group(1)

    if database_path.startswith("/") or re.match(r"^[A-Za-z]:[/\\]", database_path):
        return database_url

    resolved = (BACKEND_ROOT / database_path).resolve()
    resolved_posix = resolved.as_posix()
    if re.match(r"^[A-Za-z]:/", resolved_posix):
        return f"sqlite:///{resolved_posix}"
    return f"sqlite:///{resolved_posix}"


DATABASE_URL = resolve_database_url(settings.DATABASE_URL)
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    # pre_ping/recycle: serverless Postgres (e.g. Neon) closes idle connections when it scales to zero.
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=240, pool_size=3, max_overflow=2)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
