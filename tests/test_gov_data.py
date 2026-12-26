import os
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.session import Base
from app.models import gov_data  # noqa: F401
from app.models.gov_data import CropProductionStat, DataSyncLog, DistrictRainfallMonthly, MandiPriceRecord
from app.services import gov_context, gov_data_service as svc
from app.services.datagov_client import DataGovClient, DataGovError
from app.services.district_names import district_key, find_district_in_text, hindi_name, key_from_text
from app.services.market_provider import MarketDataProvider


@pytest.fixture
def db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'gov.sqlite3'}")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


def make_client(handler, **kw):
    return DataGovClient(api_key="secret-test-key", base="https://example.test", transport=httpx.MockTransport(handler),
                         sleep=lambda s: None, **kw)


def page(records, total=None):
    return {"records": records, "total": len(records) if total is None else total}


# ---------------------------------------------------------------- districts

def test_district_spellings_map_to_one_key():
    assert district_key("Kanpur") == district_key("KANPUR NAGAR") == district_key("Kanpur Nagar") == "kanpurnagar"
    assert district_key("Raebarelli") == district_key("Rae Bareli") == "raebareli"
    assert district_key("ALLAHABAD") == district_key("Prayagraj")
    assert district_key("Khiri (Lakhimpur)") == "kheri"
    assert key_from_text("कानपुर") == "kanpurnagar"
    assert key_from_text("कानपुर देहात") == "kanpurdehat"
    assert find_district_in_text("कानपुर देहात में गेहूँ का भाव") == "kanpurdehat"
    assert find_district_in_text("लखनऊ में बारिश") == "lucknow"
    assert find_district_in_text("मौसम कैसा रहेगा") is None
    assert hindi_name("lucknow") == "लखनऊ"


# ------------------------------------------------------------- normalizers

def test_normalize_mandi_parses_and_rejects_bad_rows():
    row = {"State": "Uttar Pradesh", "District": "Kanpur", "Market": "Choubepur APMC", "Commodity": "Wheat",
           "Variety": "Dara", "Grade": "FAQ", "Arrival_Date": "24/12/2026", "Min_Price": "2300", "Max_Price": 2500, "Modal_Price": "2400"}
    n = svc.normalize_mandi(row)
    assert n["arrival_date"] == date(2026, 12, 24) and n["modal_price"] == 2400.0 and n["district_key"] == "kanpurnagar"
    assert svc.normalize_mandi({**row, "Arrival_Date": "bad"}) is None
    assert svc.normalize_mandi({**row, "Min_Price": "", "Max_Price": "", "Modal_Price": ""}) is None
    inverted = svc.normalize_mandi({**row, "Min_Price": "3000", "Max_Price": "2000", "Modal_Price": "2400"})
    assert inverted is None or inverted["min_price"] is None  # inconsistent min/max never published as-is


def test_normalize_crop_production_and_rainfall_aggregate():
    n = svc.normalize_crop_production({"state_name": "Uttar Pradesh", "district_name": "KANPUR NAGAR", "crop_year": "2014",
                                       "season": "Rabi     ", "crop": "Wheat", "area_": "100", "production_": "300"})
    assert n["district_key"] == "kanpurnagar" and n["crop_year"] == 2014 and n["area"] == 100.0
    assert svc.normalize_crop_production({"district_name": "X", "crop": "Wheat", "crop_year": "x"}) is None

    rows = [
        {"State": "Uttar Pradesh", "District": "Kanpur Nagar", "Date": "2024-07-01", "Avg_rainfall": "10", "Agency_name": "NRSC VIC MODEL"},
        {"State": "Uttar Pradesh", "District": "Kanpur Nagar", "Date": "2024-07-01", "Avg_rainfall": "4", "Agency_name": "IMD GRID MODEL"},
        {"State": "Uttar Pradesh", "District": "Kanpur Nagar", "Date": "2024-07-02", "Avg_rainfall": "6", "Agency_name": "NRSC VIC MODEL"},
        {"State": "Uttar Pradesh", "District": "Kanpur Nagar", "Date": "2024-07-03", "Avg_rainfall": "NA", "Agency_name": "NRSC VIC MODEL"},
    ]
    (m,) = svc.aggregate_daily_rainfall(rows)
    assert (m["year"], m["month"], m["days"], m["total_mm"]) == (2024, 7, 2, 10.0)  # IMD preferred on 07-01


# ------------------------------------------------------------------ client

def test_client_sends_browser_user_agent_and_never_caches_by_key():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=page([{"a": 1}]))

    c = make_client(handler)
    assert c.fetch("mandi_prices", {"State": "Uttar Pradesh"})["count"] == 1
    assert seen[0].headers["user-agent"].startswith("Mozilla")
    assert c.fetch("mandi_prices", {"State": "Uttar Pradesh"})["count"] == 1
    assert len(seen) == 1  # second call served from cache
    assert all("secret-test-key" not in str(k) for k in c._cache)


def test_client_paginates_and_dedupes():
    calls = []

    def handler(request):
        off = int(request.url.params["offset"])
        calls.append(off)
        rows = [{"id": i} for i in range(off, min(off + 3, 7))]
        if off == 3:
            rows[0] = {"id": 2}  # source-side duplicate across pages
        return httpx.Response(200, json=page(rows, total=7))

    res = make_client(handler).fetch_all("crop_production", key=lambda r: r["id"], page_size=3)
    assert calls == [0, 3, 6]
    assert res["complete"] is True and len(res["records"]) == 6  # 7 slots, one duplicate dropped


def test_client_retries_server_errors_and_rate_limits():
    statuses = iter([500, 429, 200])

    def handler(request):
        s = next(statuses)
        if s == 200:
            return httpx.Response(200, json=page([{"a": 1}]))
        return httpx.Response(s, headers={"Retry-After": "1"} if s == 429 else {})

    assert make_client(handler).fetch("mandi_prices")["count"] == 1


def test_client_error_kinds():
    with pytest.raises(DataGovError) as e:
        DataGovClient(api_key="", base="https://example.test").fetch("mandi_prices")
    assert e.value.kind == "not_configured"
    with pytest.raises(DataGovError) as e:
        make_client(lambda r: httpx.Response(200, json={"nope": 1})).fetch("mandi_prices")
    assert e.value.kind == "malformed"
    with pytest.raises(DataGovError) as e:
        make_client(lambda r: httpx.Response(429), max_retries=1).fetch("mandi_prices")
    assert e.value.kind == "rate_limited"
    with pytest.raises(DataGovError) as e:
        make_client(lambda r: httpx.Response(403)).fetch("mandi_prices")
    assert e.value.kind == "http_error"

    def boom(request):
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(DataGovError) as e:
        make_client(boom, max_retries=1).fetch("mandi_prices")
    assert e.value.kind == "timeout"


# ---------------------------------------------------------- persistence/sync

def _mandi_rows(day="24/12/2026", modal="2400"):
    return [
        {"State": "Uttar Pradesh", "District": "Kanpur", "Market": "Choubepur APMC", "Commodity": "Wheat", "Variety": "Dara",
         "Grade": "FAQ", "Arrival_Date": day, "Min_Price": "2300", "Max_Price": "2500", "Modal_Price": modal},
        {"State": "Uttar Pradesh", "District": "Lucknow", "Market": "Lucknow", "Commodity": "Wheat", "Variety": "Other",
         "Grade": "FAQ", "Arrival_Date": day, "Min_Price": "2200", "Max_Price": "2450", "Modal_Price": "2350"},
    ]


def test_mandi_sync_is_idempotent_and_updates_in_place(db):
    c = make_client(lambda r: httpx.Response(200, json=page(_mandi_rows())))
    out = svc.sync_mandi_days(db, c, 1, end=date(2026, 12, 24))
    assert out == {"fetched": 2, "stored": 2}
    c2 = make_client(lambda r: httpx.Response(200, json=page(_mandi_rows(modal="2450"))))
    svc.sync_mandi_days(db, c2, 1, end=date(2026, 12, 24))
    assert db.query(MandiPriceRecord).count() == 2
    kanpur = db.query(MandiPriceRecord).filter_by(district_key="kanpurnagar").one()
    assert kanpur.modal_price == 2450.0 and kanpur.resource_id and kanpur.fetched_at
    assert db.query(DataSyncLog).filter_by(dataset="mandi_prices", status="ok").count() == 2


def test_sync_failure_is_logged_not_raised(db):
    c = make_client(lambda r: httpx.Response(200, json={"bad": 1}))
    assert svc.sync_mandi_days(db, c, 1, end=date(2026, 12, 24)) == {"fetched": 0, "stored": 0}
    assert db.query(DataSyncLog).one().status == "malformed"


def _seed_production(db):
    rows = []
    for y in range(2005, 2015):
        rows.append({"state": "Uttar Pradesh", "district": "Kanpur Nagar", "district_key": "kanpurnagar", "crop_year": y,
                     "season": "Rabi", "crop": "Wheat", "area": 100.0, "production": 200.0 + 10 * (y - 2005)})
        rows.append({"state": "Uttar Pradesh", "district": "Lucknow", "district_key": "lucknow", "crop_year": y,
                     "season": "Rabi", "crop": "Wheat", "area": 100.0, "production": 250.0})
    svc.store_crop_production(db, rows)
    svc.store_crop_production(db, rows)  # idempotent


def test_crop_yield_summary_is_district_filtered_and_unit_free(db):
    _seed_production(db)
    assert db.query(CropProductionStat).count() == 20
    s = svc.crop_yield_summary(db, "kanpurnagar", "गेहूँ")
    assert s["district"] == "Kanpur Nagar" and s["season"] == "Rabi" and s["last_year"] == 2014
    assert s["recent_years"] == [2010, 2011, 2012, 2013, 2014]
    assert s["recent_yield"] == pytest.approx(2.7, abs=0.01)   # mean(2.5..2.9)
    assert s["state_yield_same_years"] == pytest.approx((2.7 * 100 * 5 + 250 * 5) / 1000, abs=0.01)
    assert svc.crop_yield_summary(db, "agra", "wheat") is None          # no data for district -> nothing invented
    assert svc.crop_yield_summary(db, "kanpurnagar", "dragonfruit") is None


def test_gov_context_text_is_labelled_historical(db):
    _seed_production(db)
    text = gov_context.crop_history_text("kanpurnagar", "wheat", session_factory=lambda: db)
    assert "आज की स्थिति नहीं" in text and "इकाइयाँ नहीं दी गई" in text and "कानपुर" in text
    assert gov_context.crop_history_text("agra", "wheat", session_factory=lambda: db) is None
    assert gov_context.crop_history_text(None, "wheat") is None


def test_rainfall_sync_and_climatology_skip_incomplete_months(db):
    def handler(request):
        month = int(request.url.params["filters[Month]"])
        year = int(request.url.params["filters[Year]"])
        days = 30 if month == 6 else 5   # June complete, July only 5 days
        rows = [{"State": "Uttar Pradesh", "District": "Kanpur Nagar", "Date": f"{year}-{month:02d}-{d:02d}",
                 "Avg_rainfall": "2", "Agency_name": "IMD GRID MODEL"} for d in range(1, days + 1)]
        return httpx.Response(200, json=page(rows))

    svc.sync_rainfall(db, make_client(handler), years=[2023, 2024], months=[6, 7])
    assert db.query(DistrictRainfallMonthly).count() == 4
    out = svc.rainfall_climatology(db, "kanpurnagar", [6, 7])
    assert [r["month"] for r in out] == [6]
    assert out[0]["mean_mm"] == 60.0 and out[0]["n_years"] == 2
    text = gov_context.rainfall_history_text("kanpurnagar", [6, 7], session_factory=lambda: db)
    assert "आज का पूर्वानुमान नहीं" in text and "जून" in text and "जुलाई" not in text
    assert gov_context.rainfall_history_text("agra", [6], session_factory=lambda: db) is None


def test_trend_from_history_needs_comparable_days():
    def row(day, price):
        return {"updated_at": day, "modal_price": str(price)}

    hist = [row("24/12/2026", p) for p in (2400, 2500, 2300)] + [row("15/12/2026", p) for p in (2000, 2100, 2200)]
    t = svc.trend_from_history(hist)
    assert t["latest_avg"] == pytest.approx(2400) and t["earlier_avg"] == pytest.approx(2100)
    assert t["change_pct"] == pytest.approx(14.29, abs=0.01)
    assert svc.trend_from_history(hist[:3]) is None                                  # one day only
    assert svc.trend_from_history(hist[:3] + [row("15/12/2026", 2000)]) is None      # too few rows to compare
    assert svc.trend_from_history([row("24/12/2026", 1)] * 3 + [row("23/12/2026", 1)] * 3) is None  # gap < 3 days


# ---------------------------------------------------------- market provider

class RecordingAsyncClient:
    last = None

    def __init__(self, payload, **kwargs):
        self.payload, self.init_kwargs, self.params = payload, kwargs, None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get(self, url, params=None, **kw):
        self.params = params
        RecordingAsyncClient.last = self
        return SimpleNamespace(json=lambda: self.payload, raise_for_status=lambda: None)


@pytest.mark.asyncio
async def test_provider_requests_newest_first_filters_district_and_returns_latest_day(monkeypatch):
    monkeypatch.setenv("DATA_GOV_API_KEY", "test-key")
    rows = _mandi_rows("24/12/2026") + _mandi_rows("20/12/2026", modal="2300")
    holder = {}

    def factory(**kwargs):
        holder["client"] = RecordingAsyncClient({"records": rows}, **kwargs)
        return holder["client"]

    with patch("app.services.market_provider.httpx.AsyncClient", side_effect=factory):
        provider = MarketDataProvider()
        out = await provider.get_prices("गेहूँ", district="कानपुर", state="Uttar Pradesh")

    client = holder["client"]
    assert client.init_kwargs["headers"]["User-Agent"].startswith("Mozilla")
    assert client.params["filters[Commodity]"] == "Wheat"
    assert client.params["sort[Arrival_Date]"] == "desc"
    assert "filters[District]" not in client.params          # spelling differs per source; matched client-side
    assert [r["mandi"] for r in out] == ["Choubepur APMC"] and out[0]["updated_at"] == "24/12/2026"
    assert len(provider.last_history) == 2                   # both days kept for the trend line


@pytest.mark.asyncio
async def test_provider_maps_paddy_and_converts_date(monkeypatch):
    monkeypatch.setenv("DATA_GOV_API_KEY", "test-key")
    holder = {}

    def factory(**kwargs):
        holder["client"] = RecordingAsyncClient({"records": []}, **kwargs)
        return holder["client"]

    with patch("app.services.market_provider.httpx.AsyncClient", side_effect=factory):
        provider = MarketDataProvider()
        assert await provider.get_prices("धान", date="2026-12-24") == []
    assert holder["client"].params["filters[Commodity]"] == "Paddy(Common)"
    assert holder["client"].params["filters[Arrival_Date]"] == "24/12/2026"
    assert "sort[Arrival_Date]" not in holder["client"].params
    assert provider.get_status() == "no_records"


# ------------------------------------------------------------------- agents

class FakeHub:
    def __init__(self, by_district):
        self.by_district, self.calls = by_district, []

    async def get_market(self, crop, district=None, state=None, mandi=None, commodity=None, date=None):
        self.calls.append(district)
        data = self.by_district.get(district, [])
        return {"status": "available" if data else "no_records", "data": data, "history": data}


@pytest.mark.asyncio
async def test_market_agent_falls_back_to_state_and_says_so():
    from app.agents.market_intelligence import MarketIntelligenceAgent

    item = {"mandi": "Lucknow", "updated_at": "24/12/2026", "source": "data.gov.in / AGMARKNET",
            "min_price": "2200", "max_price": "2450", "modal_price": "2350"}
    hub = FakeHub({None: [item]})
    agent = MarketIntelligenceAgent(SimpleNamespace(), SimpleNamespace(), data_hub=hub)
    res = await agent.get_response("कानपुर देहात में गेहूँ का भाव बताओ")
    assert hub.calls == ["कानपुर देहात", None]
    assert "ज़िले का हाल का भाव डेटा में नहीं मिला" in res["response"]
    assert res["data"]["scope"] == "state"


@pytest.mark.asyncio
async def test_market_agent_district_hit_has_unit_and_no_fake_trend():
    from app.agents.market_intelligence import MarketIntelligenceAgent

    item = {"mandi": "Choubepur APMC", "updated_at": "24/12/2026", "source": "data.gov.in / AGMARKNET", "modal_price": "2400"}
    hub = FakeHub({"कानपुर नगर": [item]})
    agent = MarketIntelligenceAgent(SimpleNamespace(), SimpleNamespace(), data_hub=hub)
    res = await agent.get_response("कानपुर नगर में गेहूँ का भाव")
    assert "₹ प्रति क्विंटल" in res["response"] and "Choubepur APMC" in res["response"]
    assert "रुझान" not in res["response"] and res["data"]["scope"] == "district"
    assert hub.calls == ["कानपुर नगर"]


# -------------------------------------------------------------- live smoke

def _live_key():
    env = Path(__file__).resolve().parents[1] / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("DATA_GOV_API_KEY="):
                return line.split("=", 1)[1].strip().strip("'\"")
    return os.environ.get("RAMU_LIVE_DATA_GOV_KEY", "")


@pytest.mark.skipif(not _live_key(), reason="no data.gov.in API key in .env")
def test_live_data_gov_smoke_all_three_resources():
    client = DataGovClient(api_key=_live_key())
    try:
        mandi = client.fetch("mandi_prices", {"State": "Uttar Pradesh", "Commodity": "Wheat"}, limit=5, sort={"Arrival_Date": "desc"})
    except DataGovError as exc:
        pytest.skip(f"data.gov.in unreachable: {exc.kind}")
    assert mandi["count"] == 5 and svc.normalize_mandi(mandi["records"][0]) is not None
    crop = client.fetch("crop_production", {"state_name": "Uttar Pradesh", "crop_year": 2014, "crop": "Wheat"})
    assert crop["count"] >= 70 and svc.normalize_crop_production(crop["records"][0])["district_key"]
    rain = client.fetch("district_rainfall", {"State": "Uttar Pradesh", "Year": 2024, "Month": 6, "District": "Kanpur Nagar"})
    assert rain["count"] >= 25 and svc.aggregate_daily_rainfall(rain["records"])
