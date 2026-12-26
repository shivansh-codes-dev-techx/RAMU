import asyncio
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import httpx


def _load_root_env():
    root_env = Path(__file__).resolve().parents[3] / ".env"
    if not root_env.exists():
        return
    for line in root_env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        if key and key not in os.environ:
            os.environ[key] = value


_load_root_env()

# The data.gov.in gateway stalls on the default python-httpx User-Agent.
DATA_GOV_HEADERS = {"Accept": "application/json", "User-Agent": "Mozilla/5.0"}

# Source default is oldest-first, so the newest rows are requested explicitly.
_FETCH_LIMIT = 2000


def _api_date(value: Optional[str]) -> Optional[str]:
    """Accept dd/mm/yyyy, dd-mm-yyyy or yyyy-mm-dd; the API filter wants dd/mm/yyyy."""
    if not value:
        return None
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(value).strip(), fmt).strftime("%d/%m/%Y")
        except ValueError:
            continue
    return None


def _parse_day(value) -> Optional[datetime]:
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(str(value).strip()[:10], fmt)
        except ValueError:
            continue
    return None


class MarketDataProvider:
    """
    Data.gov.in AGMARKNET adapter.

    Live access requires a data.gov.in API key and resource ID. The adapter
    returns no prices for missing configuration or invalid upstream data.
    ``get_prices`` returns the newest day's rows; all fetched rows (newest first
    window) are exposed as ``last_history`` for trend lines.
    """

    def __init__(self):
        self.api_key = os.getenv("DATA_GOV_API_KEY", "")
        self.resource_id = os.getenv(
            "DATA_GOV_MANDI_RESOURCE_ID",
            "35985678-0d79-46b4-9ed6-6f13308a1d24",
        )
        self.base_url = (os.getenv("DATA_GOV_BASE_URL") or "https://api.data.gov.in").rstrip("/")
        if not self.base_url.endswith("/resource"):
            self.base_url += "/resource"
        self.last_status = "not_configured"
        self.last_history: List[Dict] = []
        self._cache = {}
        self._cache_ttl_seconds = 300
        self._cache_max_entries = 64

    def is_api_available(self) -> bool:
        return bool(self.api_key and self.resource_id)

    async def get_prices(
        self,
        crop: str,
        district: Optional[str] = None,
        state: Optional[str] = None,
        mandi: Optional[str] = None,
        commodity: Optional[str] = None,
        date: Optional[str] = None,
    ) -> List[Dict]:
        self.last_history = []
        if not self.is_api_available():
            self.last_status = "not_configured"
            return []

        from app.services.district_names import district_key, key_from_text

        commodity_name = commodity or self._commodity_name(crop)
        api_date = _api_date(date)
        wanted_key = key_from_text(district) or district_key(district) if district else None
        cache_key = (self.resource_id, commodity_name, state, wanted_key, mandi, api_date)
        cached = self._cache.get(cache_key)
        if cached and cached[0] > time.monotonic():
            self.last_status = "ok"
            self.last_history = cached[2]
            return cached[1]

        params = {
            "api-key": self.api_key,
            "format": "json",
            "limit": str(_FETCH_LIMIT),
            "offset": "0",
            "filters[Commodity]": commodity_name,
        }
        if state:
            params["filters[State]"] = state
        if mandi:
            params["filters[Market]"] = mandi
        if api_date:
            params["filters[Arrival_Date]"] = api_date
        else:
            params["sort[Arrival_Date]"] = "desc"

        try:
            async with httpx.AsyncClient(timeout=30.0, headers=DATA_GOV_HEADERS) as client:
                response = await client.get(f"{self.base_url}/{self.resource_id}", params=params)
                response.raise_for_status()
                payload = response.json()
        except httpx.TimeoutException:
            self.last_status = "timeout"
            return []
        except (httpx.HTTPError, ValueError):
            self.last_status = "upstream_unavailable"
            return []

        records = payload.get("records") if isinstance(payload, dict) else None
        if not isinstance(records, list):
            self.last_status = "malformed_response"
            return []

        normalized = []
        seen = set()
        for record in records:
            if not isinstance(record, dict):
                continue
            item = self._normalize_record(record)
            if not item:
                continue
            if wanted_key and district_key(item.get("district")) != wanted_key:
                continue
            identity = (
                item["commodity"],
                item.get("district"),
                item["mandi"],
                item.get("variety"),
                item.get("grade"),
                item["updated_at"],
            )
            if identity not in seen:
                seen.add(identity)
                normalized.append(item)

        if records and os.getenv("RAMU_PERSIST_GOV_DATA", "1") != "0":
            await asyncio.to_thread(self._persist, records)

        latest = self._latest_day(normalized)
        self.last_history = normalized
        self.last_status = "ok" if latest else "no_records"
        if latest:
            if len(self._cache) >= self._cache_max_entries:
                oldest_key = next(iter(self._cache))
                self._cache.pop(oldest_key, None)
            self._cache[cache_key] = (time.monotonic() + self._cache_ttl_seconds, latest, normalized)
        return latest

    @staticmethod
    def _persist(records: List[Dict]):
        from app.services.gov_data_service import normalize_mandi, persist_mandi_records

        persist_mandi_records([n for n in (normalize_mandi(r) for r in records if isinstance(r, dict)) if n])

    @staticmethod
    def _latest_day(items: List[Dict]) -> List[Dict]:
        days = [(_parse_day(i["updated_at"]), i) for i in items]
        valid = [d for d, _ in days if d]
        if not valid:
            return items
        newest = max(valid)
        return [i for d, i in days if d == newest]

    def get_status(self) -> str:
        return self.last_status

    @staticmethod
    def _commodity_name(crop: str) -> str:
        from app.services.gov_data_service import mandi_commodity

        return mandi_commodity(crop)

    @staticmethod
    def _normalized_key(name):
        return re.sub(r"[^a-z0-9]", "", str(name).lower())

    def _first(self, record: Dict, *names):
        normalized_names = {self._normalized_key(name) for name in names}
        for key, value in record.items():
            if self._normalized_key(key) in normalized_names and value not in (None, ""):
                return value
        return None

    @staticmethod
    def _canonical_price(value):
        if value in (None, ""):
            return None
        text = str(value).strip().replace(",", "")
        text = re.sub(r"(?i)^(rs\.?|inr)\s*", "", text)
        try:
            number = float(text)
        except ValueError:
            return None
        if number < 0:
            return None
        if number.is_integer():
            return str(int(number))
        return format(number, ".2f").rstrip("0").rstrip(".")

    def _normalize_record(self, record: Dict) -> Optional[Dict]:
        timestamp = self._first(record, "Arrival_Date", "arrival_date", "timestamp", "price_date")
        mandi_name = self._first(record, "Market", "market", "mandi")
        commodity = self._first(record, "Commodity", "commodity")
        if not timestamp or not mandi_name or not commodity:
            return None

        raw_prices = {
            "min_price": self._first(record, "Min Price", "Min_Price", "min_price", "Min_X-Price"),
            "max_price": self._first(record, "Max Price", "Max_Price", "max_price", "Max_X-Price"),
            "modal_price": self._first(record, "Modal Price", "Modal_Price", "modal_price", "Modal_x-Price"),
        }
        prices = {}
        numeric = {}
        for name, value in raw_prices.items():
            canonical = self._canonical_price(value)
            if canonical is not None:
                prices[name] = canonical
                numeric[name] = float(canonical)
        if not prices:
            return None

        if "min_price" in numeric and "max_price" in numeric and numeric["min_price"] > numeric["max_price"]:
            prices.pop("min_price", None)
            prices.pop("max_price", None)
        if "modal_price" in numeric:
            if "min_price" in numeric and numeric["modal_price"] < numeric["min_price"]:
                prices.pop("modal_price", None)
            elif "max_price" in numeric and numeric["modal_price"] > numeric["max_price"]:
                prices.pop("modal_price", None)

        if not prices:
            return None
        return {
            "commodity": str(commodity).strip(),
            "state": self._first(record, "State", "state"),
            "district": self._first(record, "District", "district"),
            "mandi": str(mandi_name).strip(),
            "variety": self._first(record, "Variety", "variety"),
            "grade": self._first(record, "Grade", "grade"),
            "updated_at": str(timestamp).strip(),
            "source": "data.gov.in / AGMARKNET",
            "source_url": f"{self.base_url}/{self.resource_id}",
            **prices,
        }
