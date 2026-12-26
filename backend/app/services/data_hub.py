import time
from datetime import datetime, timezone
from typing import Dict, Optional
from json import JSONDecodeError

import httpx

from app.services.market_provider import MarketDataProvider
from app.services.weather_provider import WeatherProvider


class DataIntegrationHub:
    def __init__(self, retriever):
        self.retriever = retriever
        self.market = MarketDataProvider()
        self.weather = WeatherProvider()
        self._cache = {}
        self._ttl = 300

    def _cached(self, key):
        item = self._cache.get(key)
        if item:
            if item[0] > time.monotonic():
                return item[1], True
            self._cache.pop(key, None)
        return None, False

    def _store(self, key, value):
        if len(self._cache) >= 64:
            self._cache.pop(next(iter(self._cache)), None)
        self._cache[key] = (time.monotonic() + self._ttl, value)

    @staticmethod
    def _parse_timestamp(value) -> Optional[datetime]:
        if value in (None, ""):
            return None
        text = str(value).strip()
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S"):
            try:
                parsed = datetime.strptime(text, fmt)
                return parsed.replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        iso = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
        try:
            parsed = datetime.fromisoformat(iso)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        except ValueError:
            return None

    def _newest_record_timestamp(self, records):
        candidates = []
        for record in records:
            parsed = self._parse_timestamp(record.get("updated_at"))
            if parsed:
                candidates.append((parsed, str(record.get("updated_at")).strip()))
        if not candidates:
            return None
        return max(candidates, key=lambda item: item[0])[1]

    async def get_market(
        self,
        crop: str,
        district: Optional[str] = None,
        state: Optional[str] = None,
        mandi: Optional[str] = None,
        commodity: Optional[str] = None,
        date: Optional[str] = None,
    ) -> Dict:
        key = ("market", crop, district, state, mandi, commodity, date)
        cached, is_cached = self._cached(key)
        if is_cached:
            return {
                **cached,
                "source_type": "cached",
                "freshness": "cached",
            }

        records = await self.market.get_prices(
            crop,
            district=district,
            state=state,
            mandi=mandi,
            commodity=commodity,
            date=date,
        )
        status = self.market.get_status()
        result = {
            "status": "available" if records else status,
            "source": "data.gov.in / AGMARKNET",
            "source_url": self.market.base_url + "/" + self.market.resource_id,
            "source_type": "live" if records else "unavailable",
            "updated_at": self._newest_record_timestamp(records),
            "freshness": "available" if records else "unknown",
            "data": records,
            "history": list(getattr(self.market, "last_history", []) or []) if records else [],
        }
        if records:
            self._store(key, result)
        return result

    async def get_weather(self, location: str) -> Dict:
        key = ("weather", location)
        cached, is_cached = self._cached(key)
        if is_cached:
            return {
                **cached,
                "source_type": "cached",
                "freshness": "cached",
            }
        try:
            data = await self.weather.get_location_weather(location)
            if not data:
                result = {
                    "status": "unavailable",
                    "source": "Open-Meteo",
                    "source_url": self.weather.base_url,
                    "source_type": "unavailable",
                    "updated_at": None,
                    "freshness": "unknown",
                    "data": {},
                }
            else:
                current = data.get("current", {})
                result = {
                    "status": "available",
                    "source": "Open-Meteo",
                    "source_url": self.weather.base_url,
                    "source_type": "live",
                    "updated_at": current.get("time"),
                    "freshness": "available",
                    "data": data,
                }
                self._store(key, result)
            return result
        except (httpx.HTTPError, JSONDecodeError, ValueError) as exc:
            return {
                "status": "error",
                "source": "Open-Meteo",
                "source_url": self.weather.base_url,
                "source_type": "unavailable",
                "updated_at": None,
                "freshness": "unknown",
                "data": {},
                "error": type(exc).__name__,
            }

    def get_knowledge(self, query: str, crop: Optional[str] = None, region: Optional[str] = None) -> Dict:
        if not self.retriever:
            return {
                "status": "unavailable",
                "source": "RAMU knowledge base",
                "source_type": "knowledge",
                "updated_at": None,
                "freshness": "unknown",
                "region_filter_applied": False if region else None,
                "data": [],
            }
        data = self.retriever.search(query, top_k=5, filter_crop=crop, filter_region=region)
        if region:
            if data:
                region_filter_applied = all(item.get("region_filter_applied") is True for item in data)
            else:
                region_filter_applied = bool(getattr(self.retriever, "has_region_metadata", False))
        else:
            region_filter_applied = None
        return {
            "status": "available" if data else "no_records",
            "source": "RAMU agricultural knowledge base",
            "source_type": "knowledge",
            "updated_at": None,
            "freshness": "document",
            "region_filter_applied": region_filter_applied,
            "data": data,
        }
