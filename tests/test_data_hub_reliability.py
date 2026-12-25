import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.services.data_hub import DataIntegrationHub
from app.services.weather_provider import WeatherProvider


class FakeMarket:
    base_url = "https://api.test/resource"
    resource_id = "test-resource"

    def __init__(self, records):
        self.records = records
        self.calls = 0

    async def get_prices(self, *args, **kwargs):
        self.calls += 1
        return self.records

    def get_status(self):
        return "ok" if self.records else "no_records"


@pytest.mark.asyncio
async def test_hub_selects_newest_valid_timestamp_not_lexicographic():
    hub = DataIntegrationHub(SimpleNamespace(search=lambda *args, **kwargs: []))
    hub.market = FakeMarket([
        {"updated_at": "31/12/2025", "commodity": "Wheat", "mandi": "A"},
        {"updated_at": "2026-01-02", "commodity": "Wheat", "mandi": "B"},
        {"updated_at": "not-a-date", "commodity": "Wheat", "mandi": "C"},
        {"commodity": "Wheat", "mandi": "D"},
    ])

    result = await hub.get_market("wheat")
    assert result["updated_at"] == "2026-01-02"


@pytest.mark.asyncio
async def test_hub_timestamp_missing_or_invalid_returns_none():
    hub = DataIntegrationHub(SimpleNamespace(search=lambda *args, **kwargs: []))
    hub.market = FakeMarket([
        {"updated_at": "bad", "commodity": "Wheat", "mandi": "A"},
        {"commodity": "Wheat", "mandi": "B"},
    ])
    result = await hub.get_market("wheat")
    assert result["updated_at"] is None


@pytest.mark.asyncio
async def test_hub_cache_hit_and_expiry(monkeypatch):
    hub = DataIntegrationHub(SimpleNamespace(search=lambda *args, **kwargs: []))
    hub.market = FakeMarket([
        {"updated_at": "2026-01-02", "commodity": "Wheat", "mandi": "A"},
    ])
    clock = [100.0]
    monkeypatch.setattr("app.services.data_hub.time.monotonic", lambda: clock[0])

    first = await hub.get_market("wheat")
    second = await hub.get_market("wheat")
    assert first["source_type"] == "live"
    assert second["source_type"] == "cached"
    assert hub.market.calls == 1

    clock[0] += hub._ttl + 1
    refreshed = await hub.get_market("wheat")
    assert refreshed["source_type"] == "live"
    assert hub.market.calls == 2


@pytest.mark.asyncio
async def test_weather_provider_rejects_malformed_current_payload(monkeypatch):
    provider = WeatherProvider()

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"daily": {"temperature_2m_max": [30]}}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr("app.services.weather_provider.httpx.AsyncClient", lambda *args, **kwargs: FakeClient())
    assert await provider.get_weather(26.4, 80.3) == {}
