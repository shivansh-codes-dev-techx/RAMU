from logging.config import fileConfig
import configparser
from pathlib import Path
import os
import sys

from alembic import context
from dotenv import dotenv_values
from sqlalchemy import engine_from_config, pool

# Alembic may be invoked from the repository root or from backend/. Make the
# backend package importable independently of the caller's current directory.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database.session import Base
from app.models import account, farmer_profile, gov_data, session  # noqa: F401

config = context.config
if config.config_file_name:
    logging_config = configparser.ConfigParser()
    logging_config.read(config.config_file_name)
    required_logging_sections = {"loggers", "handlers", "formatters"}
    if required_logging_sections.issubset(logging_config.sections()):
        fileConfig(config.config_file_name, disable_existing_loggers=False)
target_metadata = Base.metadata


def runtime_database_url() -> str:
    """Read and normalize the app's configured database URL without connecting."""
    file_values = dotenv_values(PROJECT_ROOT / ".env")
    raw_url = os.environ.get("DATABASE_URL") or file_values.get("DATABASE_URL")
    if not raw_url:
        raise RuntimeError("DATABASE_URL is required for Alembic.")

    raw_url = str(raw_url)
    if raw_url.startswith("postgres://"):
        return "postgresql+psycopg://" + raw_url[len("postgres://"):]
    if raw_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + raw_url[len("postgresql://"):]
    return raw_url


def configure_runtime_url() -> str:
    url = runtime_database_url()
    # ConfigParser interpolation treats '%' specially. Alembic's
    # set_main_option requires percent signs in passwords to be escaped.
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return url


def run_migrations_offline():
    configure_runtime_url()
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction(): context.run_migrations()

def run_migrations_online():
    configure_runtime_url()
    connectable = engine_from_config(config.get_section(config.config_ini_section), prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction(): context.run_migrations()

if context.is_offline_mode(): run_migrations_offline()
else: run_migrations_online()
