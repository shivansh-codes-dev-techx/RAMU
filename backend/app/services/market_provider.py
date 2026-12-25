import os
import re
import time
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


class MarketDataProvider:
    """
    Data.gov.in AGMARKNET adapter.

    Live access requires a data.gov.in API key and resource ID. The adapter
    returns no prices for missing configuration or invalid upstream data.
    """

    def __init__(self):
        self.api_key = os.getenv("DATA_GOV_API_KEY", "")
        self.resource_id = os.getenv(
            "DATA_GOV_MANDI_RESOURCE_ID",
            "35985678-0d79-46b4-9ed6-6f13308a1d24",
        )
        self.base_url = "https://api.data.gov.in/resource"
        self.last_status = "not_configured"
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
        if not self.is_api_available():
            self.last_status = "not_configured"
            return []

        commodity_name = commodity or self._commodity_name(crop)
        filters = {
            "Commodity": commodity_name,
            "State": state,
            "District": district,
            "Market": mandi,
            "Arrival_Date": date,
        }
        cache_key = (
            self.resource_id,
            commodity_name,
            state,
            district,
            mandi,
            date,
        )
        cached = self._cache.get(cache_key)
        if cached and cached[0] > time.monotonic():
            self.last_status = "ok"
            return cached[1]

        all_records = []
        limit = 100
        for offset in range(0, 300, limit):
            params = {
                "api-key": self.api_key,
                "format": "json",
                "limit": str(limit),
                "offset": str(offset),
            }
            for name, value in filters.items():
                if value:
                    params[f"filters[{name}]"] = value

            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    response = await client.get(
                        f"{self.base_url}/{self.resource_id}",
                        params=params,
                    )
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
            if not records:
                break

            all_records.extend(records)
            total = payload.get("total")
            if len(records) < limit:
                break
            try:
                if offset + len(records) >= int(total):
                    break
            except (TypeError, ValueError):
                continue

        normalized = []
        seen = set()
        for record in all_records:
            if not isinstance(record, dict):
                continue
            item = self._normalize_record(record)
            if not item:
                continue
            identity = (
                item["commodity"],
                item["mandi"],
                item["updated_at"],
                tuple(sorted((k, str(v)) for k, v in item.items() if k.endswith("_price"))),
            )
            if identity not in seen:
                seen.add(identity)
                normalized.append(item)

        self.last_status = "ok" if normalized else "no_records"
        if normalized:
            if len(self._cache) >= self._cache_max_entries:
                oldest_key = next(iter(self._cache))
                self._cache.pop(oldest_key, None)
            self._cache[cache_key] = (
                time.monotonic() + self._cache_ttl_seconds,
                normalized,
            )
        return normalized

    def get_status(self) -> str:
        return self.last_status

    @staticmethod
    def _commodity_name(crop: str) -> str:
        crop_lower = crop.lower()
        if crop_lower in {"wheat", "गेहूँ", "गेहूं"}:
            return "Wheat"
        if crop_lower in {"rice", "paddy", "धान"}:
            return "Paddy"
        return crop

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
            "updated_at": str(timestamp).strip(),
            "source": "data.gov.in / AGMARKNET",
            "source_url": f"{self.base_url}/{self.resource_id}",
            **prices,
        }
