from datetime import datetime, timezone

from sqlalchemy import Column, Date, DateTime, Float, Integer, String, UniqueConstraint

from app.database.session import Base


def _now():
    return datetime.now(timezone.utc)


class MandiPriceRecord(Base):
    """One day's AGMARKNET price row (data.gov.in). Prices are Rs/quintal as published."""

    __tablename__ = "gov_mandi_prices"
    __table_args__ = (
        UniqueConstraint("state", "district", "market", "commodity", "variety", "grade", "arrival_date", name="uq_gov_mandi_nat_key"),
    )

    id = Column(Integer, primary_key=True)
    state = Column(String(64), nullable=False)
    district = Column(String(96), nullable=False)
    district_key = Column(String(96), index=True)
    market = Column(String(128), nullable=False)
    commodity = Column(String(96), index=True, nullable=False)
    variety = Column(String(96), nullable=False, default="")
    grade = Column(String(48), nullable=False, default="")
    arrival_date = Column(Date, index=True, nullable=False)
    min_price = Column(Float)
    max_price = Column(Float)
    modal_price = Column(Float)
    resource_id = Column(String(64))
    fetched_at = Column(DateTime, default=_now)


class CropProductionStat(Base):
    """District-wise crop area/production (Ministry of Agriculture, 1997-2014). Units are not stated by the source."""

    __tablename__ = "gov_crop_production"
    __table_args__ = (
        UniqueConstraint("state", "district_key", "crop_year", "season", "crop", name="uq_gov_crop_nat_key"),
    )

    id = Column(Integer, primary_key=True)
    state = Column(String(64), nullable=False)
    district = Column(String(96), nullable=False)
    district_key = Column(String(96), index=True)
    crop_year = Column(Integer, index=True, nullable=False)
    season = Column(String(32), nullable=False, default="")
    crop = Column(String(96), index=True, nullable=False)
    area = Column(Float)
    production = Column(Float)
    resource_id = Column(String(64))
    fetched_at = Column(DateTime, default=_now)


class DistrictRainfallMonthly(Base):
    """Monthly rainfall total built from daily district rainfall (NRSC VIC / IMD grid model, mm)."""

    __tablename__ = "gov_rainfall_monthly"
    __table_args__ = (
        UniqueConstraint("state", "district_key", "year", "month", name="uq_gov_rain_nat_key"),
    )

    id = Column(Integer, primary_key=True)
    state = Column(String(64), nullable=False)
    district = Column(String(96), nullable=False)
    district_key = Column(String(96), index=True)
    year = Column(Integer, index=True, nullable=False)
    month = Column(Integer, nullable=False)
    total_mm = Column(Float, nullable=False)
    days = Column(Integer, nullable=False)
    resource_id = Column(String(64))
    fetched_at = Column(DateTime, default=_now)


class DataSyncLog(Base):
    __tablename__ = "gov_sync_log"

    id = Column(Integer, primary_key=True)
    dataset = Column(String(48), index=True, nullable=False)
    scope = Column(String(128), default="")
    status = Column(String(24), nullable=False)
    rows_fetched = Column(Integer, default=0)
    rows_stored = Column(Integer, default=0)
    detail = Column(String(255), default="")
    synced_at = Column(DateTime, default=_now)
