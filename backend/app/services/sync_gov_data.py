"""Sync data.gov.in datasets into the app database.

Usage (from repo root):
  $env:PYTHONPATH="backend"; python -m app.services.sync_gov_data crop_production
  $env:PYTHONPATH="backend"; python -m app.services.sync_gov_data rainfall --from-year 2018 --to-year 2025
  $env:PYTHONPATH="backend"; python -m app.services.sync_gov_data mandi --days 30
"""
import argparse
from datetime import date

from app.database.session import Base, SessionLocal, engine
from app.models import gov_data  # noqa: F401
from app.services import gov_data_service as svc
from app.services.datagov_client import DataGovClient


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=["crop_production", "rainfall", "mandi"])
    parser.add_argument("--from-year", type=int)
    parser.add_argument("--to-year", type=int)
    parser.add_argument("--days", type=int, default=30)
    args = parser.parse_args(argv)

    client = DataGovClient()
    if not client.is_configured():
        print("DATA_GOV_API_KEY is not set; nothing synced.")
        return 2
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if args.dataset == "crop_production":
            result = svc.sync_crop_production(db, client, range(args.from_year or 1997, (args.to_year or 2016) + 1))
        elif args.dataset == "rainfall":
            result = svc.sync_rainfall(db, client, range(args.from_year or 2018, (args.to_year or 2025) + 1))
        else:
            result = svc.sync_mandi_days(db, client, args.days, end=date.today())
        print(args.dataset, result)
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
