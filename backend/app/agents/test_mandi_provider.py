from types import SimpleNamespace
from unittest.mock import patch

import pytest
import httpx

from app.services.market_provider import MarketDataProvider


class FakeAsyncClient:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def get(self, *args, **kwargs):
        if self.error:
            raise self.error
        return self.response


def fake_response(payload):
    response = SimpleNamespace(
        json=lambda: payload,
        raise_for_status=lambda: None,
    )
    return response


@pytest.mark.asyncio
async def test_mandi_provider_normalizes_official_records(monkeypatch):
    monkeypatch.setenv("DATA_GOV_API_KEY", "test-key")
    monkeypatch.setenv("DATA_GOV_MANDI_RESOURCE_ID", "test-resource")
    provider = MarketDataProvider()
    payload = {
        "records": [{
            "State": "Uttar Pradesh",
            "District": "Kanpur",
            "Market": "Kanpur",
            "Commodity": "Wheat",
            "Arrival_Date": "25/12/2026",
            "Min_Price": "2100",
            "Max_Price": "2400",
            "Modal_Price": "2250",
        }]
    }
    with patch(
        "app.services.market_provider.httpx.AsyncClient",
        return_value=FakeAsyncClient(fake_response(payload)),
    ):
        records = await provider.get_prices("wheat", district="Kanpur")

    assert len(records) == 1
    assert records[0]["min_price"] == "2100"
    assert records[0]["source"] == "data.gov.in / AGMARKNET"


@pytest.mark.asyncio
async def test_mandi_provider_handles_malformed_response(monkeypatch):
    monkeypatch.setenv("DATA_GOV_API_KEY", "test-key")
    provider = MarketDataProvider()
    with patch(
        "app.services.market_provider.httpx.AsyncClient",
        return_value=FakeAsyncClient(fake_response({"unexpected": []})),
    ):
        records = await provider.get_prices("wheat")

    assert records == []
    assert provider.get_status() == "malformed_response"


@pytest.mark.asyncio
async def test_mandi_provider_is_safe_when_not_configured(monkeypatch):
    monkeypatch.delenv("DATA_GOV_API_KEY", raising=False)
    provider = MarketDataProvider()
    assert await provider.get_prices("wheat") == []
    assert provider.get_status() == "not_configured"


@pytest.mark.asyncio
async def test_mandi_provider_handles_upstream_failure(monkeypatch):
    monkeypatch.setenv("DATA_GOV_API_KEY", "test-key")
    provider = MarketDataProvider()
    with patch(
        "app.services.market_provider.httpx.AsyncClient",
        return_value=FakeAsyncClient(error=httpx.HTTPError("upstream down")),
    ):
        records = await provider.get_prices("wheat")

    assert records == []
    assert provider.get_status() == "upstream_unavailable"


@pytest.mark.asyncio
async def test_mandi_provider_handles_timeout(monkeypatch):
    monkeypatch.setenv("DATA_GOV_API_KEY", "test-key")
    provider = MarketDataProvider()
    with patch(
        "app.services.market_provider.httpx.AsyncClient",
        return_value=FakeAsyncClient(error=httpx.TimeoutException("timeout")),
    ):
        records = await provider.get_prices("wheat")

    assert records == []
    assert provider.get_status() == "timeout"
