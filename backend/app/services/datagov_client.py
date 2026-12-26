"""Generic data.gov.in resource client (sync).

Notes verified against the live gateway:
- It stalls on the default ``python-httpx`` User-Agent, so a browser UA is sent.
- Offset paging returned duplicate rows; one large ``limit`` request is used
  whenever a partition fits, and rows are de-duplicated by the caller's key.
"""
import os
import time
from typing import Callable, Dict, Iterable, List, Optional

import httpx

from app.services.market_provider import DATA_GOV_HEADERS as REQUEST_HEADERS  # also loads root .env

DEFAULT_BASE_URL = "https://api.data.gov.in"

# name -> (env var, verified default resource id)
RESOURCES = {
    "mandi_prices": ("DATA_GOV_MANDI_RESOURCE_ID", "35985678-0d79-46b4-9ed6-6f13308a1d24"),
    "crop_production": ("DATA_GOV_CROP_PRODUCTION_RESOURCE_ID", "35be999b-0208-4354-b557-f6ca9a5355de"),
    "district_rainfall": ("DATA_GOV_DISTRICT_RAINFALL_RESOURCE_ID", "6c05cd1b-ed59-40c2-bc31-e314f39c6971"),
}


class DataGovError(Exception):
    """kind: not_configured | timeout | rate_limited | http_error | malformed"""

    def __init__(self, kind: str, message: str = ""):
        super().__init__(f"{kind}: {message}" if message else kind)
        self.kind = kind


def resource_id(name: str) -> str:
    env_name, default = RESOURCES[name]
    return os.getenv(env_name) or default


def base_url() -> str:
    return (os.getenv("DATA_GOV_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")


class DataGovClient:
    def __init__(
        self,
        api_key: Optional[str] = None,
        base: Optional[str] = None,
        transport: Optional[httpx.BaseTransport] = None,
        timeout: float = 40.0,
        max_retries: int = 3,
        cache_ttl: float = 300.0,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.api_key = api_key if api_key is not None else os.getenv("DATA_GOV_API_KEY", "")
        self.base = (base or base_url()).rstrip("/")
        self.transport = transport
        self.timeout = timeout
        self.max_retries = max_retries
        self.cache_ttl = cache_ttl
        self._sleep = sleep
        self._cache: Dict[tuple, tuple] = {}

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _request(self, rid: str, params: Dict[str, str]) -> Dict:
        if not self.api_key:
            raise DataGovError("not_configured", "DATA_GOV_API_KEY is not set")
        query = {"api-key": self.api_key, "format": "json", **params}
        last: Optional[DataGovError] = None
        for attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout, headers=REQUEST_HEADERS, transport=self.transport) as client:
                    response = client.get(f"{self.base}/resource/{rid}", params=query)
            except httpx.TimeoutException:
                last = DataGovError("timeout", rid)
            except httpx.HTTPError as exc:
                last = DataGovError("http_error", type(exc).__name__)
            else:
                code = response.status_code
                if code == 429:
                    last = DataGovError("rate_limited", rid)
                    try:
                        wait = min(float(response.headers.get("Retry-After", "")), 30.0)
                    except ValueError:
                        wait = 0.0
                    if attempt < self.max_retries:
                        self._sleep(wait or 2.0 * (attempt + 1))
                    continue
                if code >= 500:
                    last = DataGovError("http_error", f"HTTP {code}")
                elif code >= 400:
                    raise DataGovError("http_error", f"HTTP {code}")
                else:
                    try:
                        payload = response.json()
                    except ValueError:
                        raise DataGovError("malformed", "response is not JSON")
                    if not isinstance(payload, dict) or not isinstance(payload.get("records"), list):
                        raise DataGovError("malformed", "no records list")
                    return payload
            if attempt < self.max_retries:
                self._sleep(1.5 * (attempt + 1))
        raise last or DataGovError("http_error", "unknown")

    def fetch(
        self,
        name: str,
        filters: Optional[Dict[str, object]] = None,
        limit: int = 5000,
        offset: int = 0,
        sort: Optional[Dict[str, str]] = None,
    ) -> Dict:
        """One request. Returns ``{records, total, count}``; results are cached (key excludes the API key)."""
        rid = resource_id(name)
        params = {"limit": str(limit), "offset": str(offset)}
        for field, value in (filters or {}).items():
            if value not in (None, ""):
                params[f"filters[{field}]"] = str(value)
        for field, order in (sort or {}).items():
            params[f"sort[{field}]"] = order
        key = (self.base, rid, tuple(sorted(params.items())))
        hit = self._cache.get(key)
        if hit and hit[0] > time.monotonic():
            return hit[1]
        payload = self._request(rid, params)
        try:
            total = int(payload.get("total"))
        except (TypeError, ValueError):
            total = len(payload["records"])
        result = {
            "records": payload["records"],
            "total": total,
            "count": len(payload["records"]),
            "updated": payload.get("updated_date") or payload.get("updated"),
        }
        if len(self._cache) >= 128:
            self._cache.pop(next(iter(self._cache)))
        self._cache[key] = (time.monotonic() + self.cache_ttl, result)
        return result

    def fetch_all(
        self,
        name: str,
        filters: Optional[Dict[str, object]] = None,
        key: Optional[Callable[[Dict], object]] = None,
        page_size: int = 5000,
        max_rows: int = 50000,
        sort: Optional[Dict[str, str]] = None,
    ) -> Dict:
        """Fetch a partition, paging only when it exceeds ``page_size``; de-duplicate by ``key``.

        Returns ``{records, total, complete}``; ``complete`` is False when ``max_rows`` cut the fetch short.
        """
        records: List[Dict] = []
        seen = set()
        offset = 0
        total = 0
        while True:
            page = self.fetch(name, filters, limit=page_size, offset=offset, sort=sort)
            total = page["total"]
            for row in page["records"]:
                if key is not None:
                    k = key(row)
                    if k in seen:
                        continue
                    seen.add(k)
                records.append(row)
            offset += page["count"]
            if page["count"] == 0 or offset >= total or offset >= max_rows:
                break
        return {"records": records, "total": total, "complete": offset >= total}
