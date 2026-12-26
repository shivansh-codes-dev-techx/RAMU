"""Normalise, store and query data.gov.in datasets (mandi prices, crop production, district rainfall).

Everything stored keeps its source resource id and a fetch timestamp. Query helpers only
return what the data supports; callers must label historical data as historical.
"""
import calendar
import logging
import os
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Dict, Iterable, List, Optional

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models.gov_data import CropProductionStat, DataSyncLog, DistrictRainfallMonthly, MandiPriceRecord
from app.services.datagov_client import DataGovClient, DataGovError, resource_id
from app.services.district_names import district_key

logger = logging.getLogger(__name__)
UP = "Uttar Pradesh"

# agent crop name (Hindi/English) -> dataset spellings (verified against live UP data)
MANDI_COMMODITY = {
    "wheat": "Wheat", "गेहूँ": "Wheat", "गेहूं": "Wheat", "गेंहू": "Wheat",
    "rice": "Paddy(Common)", "paddy": "Paddy(Common)", "धान": "Paddy(Common)", "चावल": "Rice",
    "potato": "Potato", "आलू": "Potato", "onion": "Onion", "प्याज": "Onion",
    "tomato": "Tomato", "टमाटर": "Tomato", "mustard": "Mustard", "सरसों": "Mustard",
    "maize": "Maize", "मक्का": "Maize", "अरहर": "Red gram/Arhar/Tur(whole)",
    "मसूर": "Lentil(Masur)(Whole)", "जौ": "Barley(Jau)", "मूंग": "Green Gram(Moong)(Whole)",
    "बाजरा": "Bajra(Pearl Millet/Cumbu)", "मूंगफली": "Groundnut", "लहसुन": "Garlic",
    "groundnut": "Groundnut", "garlic": "Garlic", "barley": "Barley(Jau)",
}

# agent crop name -> crop spelling in the crop-production dataset (lower-case)
PRODUCTION_CROP = {
    "wheat": "wheat", "गेहूँ": "wheat", "गेहूं": "wheat",
    "rice": "rice", "paddy": "rice", "धान": "rice", "चावल": "rice",
    "maize": "maize", "मक्का": "maize", "potato": "potato", "आलू": "potato",
    "mustard": "rapeseed &mustard", "सरसों": "rapeseed &mustard",
    "arhar": "arhar/tur", "अरहर": "arhar/tur", "चना": "gram", "gram": "gram",
    "बाजरा": "bajra", "bajra": "bajra", "मसूर": "masoor", "जौ": "barley", "barley": "barley",
    "मूंगफली": "groundnut", "groundnut": "groundnut",
    "मूंग": "moong(green gram)", "उड़द": "urad", "urad": "urad", "moong": "moong(green gram)",
}


def mandi_commodity(crop: str) -> str:
    text = (crop or "").strip()
    return MANDI_COMMODITY.get(text.lower(), MANDI_COMMODITY.get(text, text))


def _num(value) -> Optional[float]:
    if value in (None, "", "NA", "-"):
        return None
    try:
        number = float(str(value).strip().replace(",", ""))
    except ValueError:
        return None
    return number if number >= 0 else None


def _date(value: str, *formats: str) -> Optional[date]:
    for fmt in formats:
        try:
            return datetime.strptime(str(value).strip()[:10], fmt).date()
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------- normalisers

def normalize_mandi(record: Dict) -> Optional[Dict]:
    arrival = _date(record.get("Arrival_Date", ""), "%d/%m/%Y", "%Y-%m-%d")
    market, commodity, district = (str(record.get(k) or "").strip() for k in ("Market", "Commodity", "District"))
    if not (arrival and market and commodity and district):
        return None
    prices = {k: _num(record.get(f"{k.title()}_Price")) for k in ("min", "max", "modal")}
    if all(v is None for v in prices.values()):
        return None
    if prices["min"] is not None and prices["max"] is not None and prices["min"] > prices["max"]:
        prices["min"] = prices["max"] = None
    if prices["modal"] is not None and (
        (prices["min"] is not None and prices["modal"] < prices["min"])
        or (prices["max"] is not None and prices["modal"] > prices["max"])
    ):
        prices["modal"] = None
    if all(v is None for v in prices.values()):
        return None
    return {
        "state": str(record.get("State") or UP).strip(),
        "district": district,
        "district_key": district_key(district),
        "market": market,
        "commodity": commodity,
        "variety": str(record.get("Variety") or "").strip(),
        "grade": str(record.get("Grade") or "").strip(),
        "arrival_date": arrival,
        "min_price": prices["min"],
        "max_price": prices["max"],
        "modal_price": prices["modal"],
    }


def mandi_key(row: Dict) -> tuple:
    return tuple(str(row.get(k) or "").strip() for k in ("District", "Market", "Commodity", "Variety", "Grade", "Arrival_Date"))


def normalize_crop_production(record: Dict) -> Optional[Dict]:
    district = str(record.get("district_name") or "").strip()
    crop = str(record.get("crop") or "").strip()
    try:
        year = int(str(record.get("crop_year")).strip()[:4])
    except (TypeError, ValueError):
        return None
    if not (district and crop):
        return None
    area, production = _num(record.get("area_")), _num(record.get("production_"))
    if area is None and production is None:
        return None
    return {
        "state": str(record.get("state_name") or UP).strip().title(),
        "district": district.title(),
        "district_key": district_key(district),
        "crop_year": year,
        "season": str(record.get("season") or "").strip(),
        "crop": crop,
        "area": area,
        "production": production,
    }


def aggregate_daily_rainfall(rows: Iterable[Dict]) -> List[Dict]:
    """Daily district rows -> monthly totals. Where both models report a day, IMD GRID is preferred."""
    per_day: Dict[tuple, Dict] = {}
    for r in rows:
        mm = _num(r.get("Avg_rainfall"))
        day = _date(r.get("Date", ""), "%Y-%m-%d")
        district = str(r.get("District") or "").strip()
        if mm is None or not day or not district:
            continue
        key = (district_key(district), day)
        prefer = "IMD" in str(r.get("Agency_name") or "").upper()
        current = per_day.get(key)
        if current is None or (prefer and not current["imd"]):
            per_day[key] = {"mm": mm, "imd": prefer, "district": district, "state": str(r.get("State") or UP).strip()}
    months: Dict[tuple, Dict] = {}
    for (dkey, day), v in per_day.items():
        m = months.setdefault(
            (dkey, day.year, day.month),
            {"state": v["state"].title(), "district": v["district"], "district_key": dkey,
             "year": day.year, "month": day.month, "total_mm": 0.0, "days": 0},
        )
        m["total_mm"] += v["mm"]
        m["days"] += 1
    for m in months.values():
        m["total_mm"] = round(m["total_mm"], 2)
    return list(months.values())


# ------------------------------------------------------------------ storage

def _upsert(db: Session, model, rows: List[Dict], conflict_cols: List[str], update_cols: List[str], chunk: int = 40) -> int:
    if not rows:
        return 0
    stored = 0
    dialect_insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    for i in range(0, len(rows), chunk):
        stmt = dialect_insert(model).values(rows[i:i + chunk])
        stmt = stmt.on_conflict_do_update(
            index_elements=conflict_cols,
            set_={c: getattr(stmt.excluded, c) for c in update_cols},
        )
        db.execute(stmt)
        stored += len(rows[i:i + chunk])
    db.commit()
    return stored


def store_mandi(db: Session, rows: List[Dict], rid: Optional[str] = None) -> int:
    rid = rid or resource_id("mandi_prices")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    clean = {}
    for r in rows:
        key = (r["state"], r["district"], r["market"], r["commodity"], r["variety"], r["grade"], r["arrival_date"])
        clean[key] = {**r, "resource_id": rid, "fetched_at": now}
    return _upsert(
        db, MandiPriceRecord, list(clean.values()),
        ["state", "district", "market", "commodity", "variety", "grade", "arrival_date"],
        ["min_price", "max_price", "modal_price", "district_key", "resource_id", "fetched_at"],
        chunk=50,
    )


def store_crop_production(db: Session, rows: List[Dict], rid: Optional[str] = None) -> int:
    rid = rid or resource_id("crop_production")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    clean = {}
    for r in rows:
        clean[(r["state"], r["district_key"], r["crop_year"], r["season"], r["crop"])] = {**r, "resource_id": rid, "fetched_at": now}
    return _upsert(
        db, CropProductionStat, list(clean.values()),
        ["state", "district_key", "crop_year", "season", "crop"],
        ["area", "production", "district", "resource_id", "fetched_at"],
        chunk=60,
    )


def store_rainfall(db: Session, rows: List[Dict], rid: Optional[str] = None) -> int:
    rid = rid or resource_id("district_rainfall")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    clean = {(r["state"], r["district_key"], r["year"], r["month"]): {**r, "resource_id": rid, "fetched_at": now} for r in rows}
    return _upsert(
        db, DistrictRainfallMonthly, list(clean.values()),
        ["state", "district_key", "year", "month"],
        ["total_mm", "days", "district", "resource_id", "fetched_at"],
        chunk=80,
    )


def persist_mandi_records(rows: List[Dict]) -> int:
    """Best-effort storage of live-fetched normalised mandi rows into the app DB; never raises."""
    if os.getenv("RAMU_PERSIST_GOV_DATA", "1") == "0" or not rows:
        return 0
    try:
        from app.database.session import SessionLocal

        db = SessionLocal()
        try:
            return store_mandi(db, rows)
        finally:
            db.close()
    except Exception as exc:  # storage must never break an answer
        logger.warning("mandi persistence skipped: %s", type(exc).__name__)
        return 0


def _log(db: Session, dataset: str, scope: str, status: str, fetched: int, stored: int, detail: str = ""):
    db.add(DataSyncLog(dataset=dataset, scope=scope, status=status, rows_fetched=fetched, rows_stored=stored, detail=detail[:255]))
    db.commit()


# ---------------------------------------------------------------- ingestion

def sync_crop_production(db: Session, client: DataGovClient, years: Iterable[int], state: str = UP) -> Dict:
    fetched = stored = 0
    for year in years:
        scope = f"{state}/{year}"
        try:
            res = client.fetch_all(
                "crop_production", {"state_name": state, "crop_year": year},
                key=lambda r: (r.get("district_name"), r.get("crop_year"), r.get("season"), r.get("crop")),
            )
        except DataGovError as exc:
            _log(db, "crop_production", scope, exc.kind, 0, 0, str(exc))
            continue
        rows = [n for n in (normalize_crop_production(r) for r in res["records"]) if n]
        n = store_crop_production(db, rows)
        fetched += len(res["records"])
        stored += n
        _log(db, "crop_production", scope, "ok" if res["complete"] else "partial", len(res["records"]), n)
    return {"fetched": fetched, "stored": stored}


def sync_rainfall(db: Session, client: DataGovClient, years: Iterable[int], months: Iterable[int] = range(1, 13), state: str = UP) -> Dict:
    fetched = stored = 0
    for year in years:
        for month in months:
            scope = f"{state}/{year}-{month:02d}"
            try:
                res = client.fetch_all(
                    "district_rainfall", {"State": state, "Year": year, "Month": month},
                    key=lambda r: (r.get("District"), r.get("Date"), r.get("Agency_name")),
                )
            except DataGovError as exc:
                _log(db, "district_rainfall", scope, exc.kind, 0, 0, str(exc))
                continue
            if not res["records"]:
                continue
            n = store_rainfall(db, aggregate_daily_rainfall(res["records"]))
            fetched += len(res["records"])
            stored += n
            _log(db, "district_rainfall", scope, "ok" if res["complete"] else "partial", len(res["records"]), n)
    return {"fetched": fetched, "stored": stored}


def sync_mandi_days(db: Session, client: DataGovClient, days: int, end: Optional[date] = None, state: str = UP) -> Dict:
    fetched = stored = 0
    end = end or date.today()
    for back in range(days):
        day = end - timedelta(days=back)
        scope = f"{state}/{day.isoformat()}"
        try:
            res = client.fetch_all("mandi_prices", {"State": state, "Arrival_Date": day.strftime("%d/%m/%Y")}, key=mandi_key)
        except DataGovError as exc:
            _log(db, "mandi_prices", scope, exc.kind, 0, 0, str(exc))
            continue
        rows = [n for n in (normalize_mandi(r) for r in res["records"]) if n]
        n = store_mandi(db, rows)
        fetched += len(res["records"])
        stored += n
        if res["records"]:
            _log(db, "mandi_prices", scope, "ok" if res["complete"] else "partial", len(res["records"]), n)
    return {"fetched": fetched, "stored": stored}


# ------------------------------------------------------------------ queries

def _mean(values: List[float]) -> Optional[float]:
    return sum(values) / len(values) if values else None


def crop_yield_summary(db: Session, dkey: str, crop: str) -> Optional[Dict]:
    """Historical area/production for a district and crop. Yield = production / area (units not stated by source)."""
    dataset_crop = PRODUCTION_CROP.get((crop or "").strip().lower(), PRODUCTION_CROP.get((crop or "").strip()))
    if not dataset_crop or not dkey:
        return None
    rows = (
        db.query(CropProductionStat)
        .filter(CropProductionStat.district_key == dkey, func.lower(CropProductionStat.crop) == dataset_crop)
        .all()
    )
    rows = [r for r in rows if r.area and r.area > 0 and r.production is not None]
    if not rows:
        return None
    by_season: Dict[str, List] = defaultdict(list)
    for r in rows:
        by_season[r.season].append(r)
    season = max(by_season, key=lambda s: len(by_season[s]))  # dominant season for this crop
    rows = sorted(by_season[season], key=lambda r: r.crop_year)
    years = [r.crop_year for r in rows]
    yields = [r.production / r.area for r in rows]
    recent = rows[-5:]
    recent_yield = _mean([r.production / r.area for r in recent])
    # state-wide comparison for the same crop, season and years
    state_rows = (
        db.query(
            func.sum(CropProductionStat.production), func.sum(CropProductionStat.area)
        )
        .filter(
            func.lower(CropProductionStat.crop) == dataset_crop,
            CropProductionStat.season == season,
            CropProductionStat.crop_year.in_([r.crop_year for r in recent]),
            CropProductionStat.area > 0,
        )
        .one()
    )
    state_yield = state_rows[0] / state_rows[1] if state_rows[0] is not None and state_rows[1] else None
    trend = None
    if len(yields) >= 6:
        early, late = _mean(yields[:3]), _mean(yields[-3:])
        if early:
            trend = round((late - early) / early * 100, 1)
    return {
        "district": recent[-1].district,
        "crop": dataset_crop,
        "season": season,
        "first_year": years[0],
        "last_year": years[-1],
        "n_years": len(rows),
        "recent_years": [r.crop_year for r in recent],
        "recent_yield": round(recent_yield, 3),
        "state_yield_same_years": round(state_yield, 3) if state_yield else None,
        "trend_pct_first3_vs_last3": trend,
        "latest": {"year": rows[-1].crop_year, "area": rows[-1].area, "production": rows[-1].production},
        "source": "data.gov.in — District-wise, Season-wise Crop Production Statistics (Ministry of Agriculture & Farmers Welfare)",
    }


def top_crops_in_district(db: Session, dkey: str, season: str, limit: int = 5) -> List[Dict]:
    """Crops with the largest area in the district's most recent year for a season (historical)."""
    last_year = (
        db.query(func.max(CropProductionStat.crop_year))
        .filter(CropProductionStat.district_key == dkey, CropProductionStat.season == season)
        .scalar()
    )
    if not last_year:
        return []
    rows = (
        db.query(CropProductionStat)
        .filter(CropProductionStat.district_key == dkey, CropProductionStat.season == season, CropProductionStat.crop_year == last_year)
        .order_by(CropProductionStat.area.desc())
        .limit(limit)
        .all()
    )
    return [{"crop": r.crop, "area": r.area, "year": r.crop_year} for r in rows if r.area]


def rainfall_climatology(db: Session, dkey: str, months: Iterable[int]) -> List[Dict]:
    """Average monthly rainfall (mm) across stored years for a district; only complete months count."""
    out = []
    for month in months:
        rows = (
            db.query(DistrictRainfallMonthly)
            .filter(DistrictRainfallMonthly.district_key == dkey, DistrictRainfallMonthly.month == month)
            .order_by(DistrictRainfallMonthly.year)
            .all()
        )
        rows = [r for r in rows if r.days >= calendar.monthrange(r.year, month)[1] - 2]
        if not rows:
            continue
        totals = [r.total_mm for r in rows]
        out.append({
            "month": month,
            "district": rows[-1].district,
            "mean_mm": round(_mean(totals), 1),
            "min_mm": round(min(totals), 1),
            "max_mm": round(max(totals), 1),
            "years": [rows[0].year, rows[-1].year],
            "n_years": len(rows),
        })
    return out


def mandi_price_trend(db: Session, dkey: Optional[str], commodity: str, min_gap_days: int = 5) -> Optional[Dict]:
    """Average modal price per day (district, or UP when no district) and change vs an earlier stored day."""
    q = db.query(MandiPriceRecord.arrival_date, func.avg(MandiPriceRecord.modal_price), func.count()).filter(
        func.lower(MandiPriceRecord.commodity) == commodity.lower(), MandiPriceRecord.modal_price.isnot(None)
    )
    if dkey:
        q = q.filter(MandiPriceRecord.district_key == dkey)
    series = q.group_by(MandiPriceRecord.arrival_date).order_by(MandiPriceRecord.arrival_date).all()
    if len(series) < 2:
        return None
    latest_day, latest_avg, latest_n = series[-1]
    earlier = [s for s in series if (latest_day - s[0]).days >= min_gap_days]
    if not earlier:
        return None
    prev_day, prev_avg, prev_n = earlier[-1]
    return {
        "scope": "district" if dkey else "state",
        "latest_date": latest_day, "latest_avg": round(latest_avg, 0), "latest_rows": latest_n,
        "earlier_date": prev_day, "earlier_avg": round(prev_avg, 0), "earlier_rows": prev_n,
        "change_pct": round((latest_avg - prev_avg) / prev_avg * 100, 1) if prev_avg else None,
        "days_with_data": len(series),
    }


def trend_from_history(history: List[Dict], min_gap_days: int = 3, min_rows: int = 3) -> Optional[Dict]:
    """Average modal price on the newest day vs the latest day at least ``min_gap_days`` earlier.

    Uses normalised provider rows (string prices, ``updated_at`` dd/mm/yyyy). Returns None unless both
    days have at least ``min_rows`` rows, because averages over a few markets are not comparable.
    """
    per_day: Dict[date, List[float]] = defaultdict(list)
    for row in history or []:
        day = _date(row.get("updated_at", ""), "%d/%m/%Y", "%Y-%m-%d")
        price = _num(row.get("modal_price"))
        if day and price is not None:
            per_day[day].append(price)
    if len(per_day) < 2:
        return None
    days = sorted(per_day)
    latest = days[-1]
    earlier = [d for d in days[:-1] if (latest - d).days >= min_gap_days]
    if not earlier or len(per_day[latest]) < min_rows:
        return None
    prev = earlier[-1]
    if len(per_day[prev]) < min_rows:
        return None
    latest_avg, prev_avg = _mean(per_day[latest]), _mean(per_day[prev])
    if not prev_avg:
        return None
    return {
        "latest_date": latest.strftime("%d/%m/%Y"), "latest_avg": latest_avg, "latest_rows": len(per_day[latest]),
        "earlier_date": prev.strftime("%d/%m/%Y"), "earlier_avg": prev_avg, "earlier_rows": len(per_day[prev]),
        "change_pct": (latest_avg - prev_avg) / prev_avg * 100,
    }
