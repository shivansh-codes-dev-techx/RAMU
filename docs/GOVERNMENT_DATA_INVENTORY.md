# RAMU Government Data Inventory

Research date: 2026-12-25

## 1. Executive Summary

The strongest immediately relevant official source is the data.gov.in AGMARKNET mandi resource supplied for this task. The repository should not treat it as live until its actual resource ID and API key are configured. The user-provided manual test reports a successful Bareilly, Uttar Pradesh wheat record for 2026-12-24 for resource `35985678-0d79-46b4-9ed6-6f13308a1d24`. This task did not print or retrieve a key, and no key is configured in the local `.env` according to a secret-safe presence check.

No other source below should be promoted to VERIFIED API without an independently confirmed endpoint, authentication method, fields and successful response.

## 2. Existing RAMU Data Integrations

- **Market:** `backend/app/services/market_provider.py` uses `DATA_GOV_API_KEY`, `DATA_GOV_MANDI_RESOURCE_ID`, and defaults to `9ef84268-d588-465a-a308-a864a43d0060`.
- **Verified resource supplied:** `35985678-0d79-46b4-9ed6-6f13308a1d24`.
- **Finding:** the adapter does **not** use the supplied verified resource ID unless `DATA_GOV_MANDI_RESOURCE_ID` is explicitly configured.
- `.env.example` is not a credential and contains no key.
- The key is read from the process environment and is not logged by the adapter.
- Pydantic core settings do not declare data.gov variables, but `MarketDataProvider` reads `os.getenv` directly. `extra="ignore"` does not expose the key.
- State, district, commodity and date filters are assembled as data.gov `filters[...]` parameters. Exact field names and behavior in the verified resource remain to be confirmed against a live keyed response.
- Multiple commodities are supported through a crop/commodity mapping and explicit commodity parameter, but no broad commodity catalogue is implemented.
- Pagination is not implemented.
- No cache is implemented.
- Empty/malformed/upstream responses are handled.
- Returned records require timestamp, market and commodity; price fields are normalized when recognized.
- Validation, stale checks and price range checks are limited and should not be considered complete.
- The original response is not retained; selected normalized fields and source URL are returned.

## 3. data.gov.in Dataset Findings

| Dataset | Department/Source | Resource ID | API Available? | API Key Required? | UP Coverage | District Coverage | Update Frequency | RAMU Agent | Verification Status |
|---|---|---|---|---|---|---|---|---|---|
| Variety-wise Daily Market Prices Data of Commodity | data.gov.in / AGMARKNET | `35985678-0d79-46b4-9ed6-6f13308a1d24` | Yes | Yes, indicated | User manual test: Bareilly, UP | User manual test: district-level | Reported as daily; live update cadence not independently confirmed | Market Intelligence | VERIFIED API |
| AGMARKNET daily market arrival/prices candidate | data.gov.in / AGMARKNET | `9ef84268-d588-465a-a308-a864a43d0060` | Appears to be an API resource; not live-verified in this task | Yes, indicated | Unknown | Unknown | Unknown | Market Intelligence | CANDIDATE |

Additional exact resource IDs and fields for production/yield/soil/rainfall/fertilizer/disease datasets were not verified from accessible official catalog responses in this environment and are intentionally not invented.

## 4. Other Official Government Data Sources

| Source | Machine/API status | Likely RAMU use | Status/limitations |
|---|---|---|---|
| [AGMARKNET](https://agmarknet.gov.in/) | Official portal; data.gov.in API may expose records | Market | Portal/API details and schedules should be checked against official resource metadata |
| [IMD](https://mausam.imd.gov.in/) | Official forecasts/advisories; portal and data products vary | Weather & Water | No universal RAMU-ready district API established here |
| [India-WRIS](https://indiawris.gov.in/) | Portal/download/data services | Water & Sustainable | Groundwater/reservoir machine access and coverage require source-specific verification |
| [CGWB](https://cgwb.gov.in/) | Reports and portal datasets | Weather & Water, Sustainable | Primarily report/download workflows |
| [ICAR](https://icar.gov.in/) | Publications, advisories, research portals | Planning, Health, Sustainable | Usually documents rather than a single standardized API |
| [KVK network](https://kvk.icar.gov.in/) | Official webpages/advisories | Planning, Health, Sustainable | Location/content coverage varies |
| [UP Agriculture Department](https://agriculture.up.gov.in/) | Website/publications/services | Planning, Health, Sustainable | Machine-accessible datasets not established |
| [UP Agriculture portal](https://upagriculture.com/) | Website/services | Planning, Sustainable | Service/API status not established |
| [Soil Health Card](https://soilhealth.dac.gov.in/) | Portal/download services | Sustainable | Farmer-level access/privacy and district datasets require verification |
| [MoAFW](https://agricoop.gov.in/) | Policies, reports and portals | Planning, Sustainable | Not assumed to expose a unified API |
| [MyScheme](https://www.myscheme.gov.in/) | Government scheme discovery website/API details not established here | Sustainable | Scheme data suitability and official machine access need verification |

## 5. Dataset Mapping

- **Crop Planning:** district production/yield and crop statistics (candidate; exact datasets unverified), sowing calendars, soil/irrigation datasets and RAG publications.
- **Crop Health:** ICAR/KVK advisories and pest/disease surveillance (primarily verified/download publications unless an official machine API is established).
- **Market:** daily variety-wise mandi prices and arrivals (P0; data.gov.in).
- **Weather & Water:** IMD observations/forecasts, rainfall, India-WRIS groundwater/reservoir data and RAG agricultural interpretation.
- **Sustainable:** Soil Health Card/soil datasets, fertilizer and groundwater data, ICAR/UP schemes and conservation guidance.

District-level farmer recommendations require both district coverage and current/freshness metadata. National/state datasets are insufficient alone.

## 6. Uttar Pradesh and District-Level Coverage

The supplied mandi record confirms possible UP district coverage for Bareilly. The exact geographic coverage of other candidate datasets is unknown and must be confirmed before use.

## 7. API Availability and Authentication

data.gov.in resource APIs require an API key; the local `.env` has no configured key. The exact date/filter field names and supported parameters for resource `35985678-...` should be validated against keyed metadata/response. Other sources listed above are not established as usable RAMU APIs.

## 8. Update Frequency and Freshness

- Mandi: described as daily in the supplied task but the update cadence/latest availability should be validated from keyed live metadata and records.
- IMD/rainfall/water: source-specific and unknown until official documentation is verified.
- Publications/advisories: publication date, not a real-time freshness signal.

## 9. Limitations, Risks and Missing Information

1. This environment could not verify data.gov.in catalog or API live without a key.
2. Exact 359-resource field names, pagination, limit and filter syntax are unverified in repository code.
3. Resource `9ef84268-...` is not the supplied verified resource and should not be assumed equivalent.
4. No caching, rate-limit handling or source fallback exists in the mandi adapter.
5. No price plausibility/range and freshness policy is fully established.
6. Official datasets may be stale or lack district coverage.
7. PDFs/publications cannot substitute for live, machine-readable records.

## 10. Recommended Integration Priorities

- **P0:** Complete keyed 359-resource mandi adapter validation, district/commodity/date filters, pagination, freshness, source preservation.
- **P1:** Official IMD or government rainfall/forecast source; market trend/arrival data.
- **P1:** UP district crop statistics/production source if an exact verified resource is found.
- **P2:** Soil Health, groundwater and fertilizer datasets.
- **P2:** ICAR/KVK advisory ingestion for health/planning (not large PDF download as this task).
- **P3:** Broad schemes/organic/natural farming catalogues requiring provenance and update policy.

## 11. Sources and Verification References

- Task-provided manual verification for data.gov.in resource `35985678-0d79-46b4-9ed6-6f13308a1d24`, Bareilly UP wheat record dated 24-12-2026.
- [data.gov.in](https://data.gov.in/)
- [AGMARKNET](https://agmarknet.gov.in/)
- [IMD](https://mausam.imd.gov.in/)
- [India-WRIS](https://indiawris.gov.in/)
- [CGWB](https://cgwb.gov.in/)
- [ICAR](https://icar.gov.in/)
- [KVK](https://kvk.icar.gov.in/)
- [UP Agriculture](https://agriculture.up.gov.in/)
- [UP Agriculture portal](https://upagriculture.com/)
- [Soil Health Card](https://soilhealth.dac.gov.in/)
- [MoAFW](https://agricoop.gov.in/)

## Government Data Hub architecture (future proposal)

The hub should consist of: a Dataset Registry; source-specific adapters; shared normalization and validation; TTL caching; source/freshness metadata; retries/rate-limit handling; geographic/commodity mapping; source citations; and agent-specific access policies. Dataset-specific auth and schemas should remain adapter concerns rather than a universal endpoint. FastAPI can expose internal services and/or endpoints, while the existing agents call typed source interfaces. No implementation is included in this task.

## Existing mandi adapter audit

| Item | Audit result |
|---|---|
| Correct resource ID | No, unless environment overrides to 359 resource; code defaults to 9ef |
| Secure API key | Environment variable, not logged or committed; `.env` key should remain secret |
| State/district/commodity/date filters | Implemented as parameters, exact verified behavior unknown |
| Dynamic commodities | Basic crop/explicit commodity mapping only |
| Pagination | Missing |
| Errors/empty/malformed | Basic handling present |
| Caching | Missing |
| Price validation | Basic field recognition only |
| Original response/source | Original payload not preserved; normalized record/source URL returned |

