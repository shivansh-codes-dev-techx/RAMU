"""Copy RAMU data from a SQLite file into another database (e.g. Postgres on Neon).

Usage (from the repo root, PowerShell):
    $env:TARGET_DATABASE_URL = "postgresql://user:pass@host/db?sslmode=require"   # never commit this
    $env:PYTHONPATH = "backend"
    python backend/scripts/migrate_sqlite_to_db.py --source backend/db.sqlite3

Safe by design: the source is only read (a timestamped backup copy is made first), tables are created
on the target if missing, and the script aborts if any target table already contains rows.
"""
import argparse
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine, func, select, text

from app.database.session import Base, resolve_database_url
from app.models import chat_turn, farmer_profile, gov_data, session  # noqa: F401  (register tables)

BATCH = 2000


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", default="backend/db.sqlite3", help="path to the SQLite file")
    parser.add_argument("--target-env", default="TARGET_DATABASE_URL", help="env var holding the target URL")
    args = parser.parse_args()

    target_url = os.environ.get(args.target_env, "")
    if not target_url:
        print(f"Set {args.target_env} first.")
        return 2
    target_url = resolve_database_url(target_url)
    source_path = Path(args.source).resolve()
    if not source_path.exists():
        print(f"Source not found: {source_path}")
        return 2

    backup = source_path.with_name(f"{source_path.name}.bak_{datetime.now():%Y%m%d_%H%M%S}_pre_migrate")
    shutil.copy2(source_path, backup)
    print(f"Backed up source to {backup.name}")

    src = create_engine(f"sqlite:///{source_path.as_posix()}")
    dst = create_engine(target_url, pool_pre_ping=True)
    Base.metadata.create_all(bind=dst)

    tables = list(Base.metadata.sorted_tables)
    with dst.connect() as conn:
        for table in tables:
            if conn.execute(select(func.count()).select_from(table)).scalar():
                print(f"Target table {table.name} is not empty; aborting without changes.")
                return 3

    total = 0
    with src.connect() as sconn, dst.begin() as dconn:
        for table in tables:
            count = 0
            result = sconn.execute(select(table))
            while True:
                rows = result.fetchmany(BATCH)
                if not rows:
                    break
                dconn.execute(table.insert(), [dict(r._mapping) for r in rows])
                count += len(rows)
            total += count
            print(f"{table.name}: {count} rows")
            if dst.dialect.name == "postgresql" and "id" in table.c and count:
                dconn.execute(text(
                    f"SELECT setval(pg_get_serial_sequence('{table.name}', 'id'), (SELECT MAX(id) FROM {table.name}))"
                ))
    print(f"Done: {total} rows copied.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
