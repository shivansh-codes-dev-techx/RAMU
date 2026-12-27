# RAMU Complete Website & Feature Audit

Audit date: 2026-12-26
Scope: read-only repository inspection and live public-site walkthrough
Live site: https://ramu-web.onrender.com/

## A. Executive Summary

RAMU is a visually polished Hindi-first capstone prototype with a working React/Vite dashboard, FastAPI backend, agricultural RAG pipeline, chat flow, image-analysis endpoint, weather/market providers, and a service-directory API. The public deployment currently presents the anonymous dashboard rather than the newer login/registration experience in the working tree.

The strongest working areas are the dashboard shell, module navigation, chat UI, voice/image controls, agriculture-only guard, RAG retrieval, and backend agent/provider structure. The largest gaps are that several standalone modules are presentation forms whose main action redirects to Chat, live weather/mandi results are not shown inside those modules, the services directory is empty in the live UI, and the live deployment is not visibly running the current account/profile changes.

## B. Feature-by-Feature Audit

| Module | Requirement | Current Status | Evidence | Missing Work | Priority |
|---|---|---|---|---|---|
| Login/registration | Public site should show account entry flow | NOT VERIFIED | Live site opened directly to “नमस्ते किसान भाई!” dashboard | Verify deployment contains current frontend build | P0 |
| Farmer profile | Profile fields and persistence | PARTIAL | Live dashboard shows “अपने जिले और फसल की जानकारी जोड़ें (0/5 पूर्ण)”; backend has profile APIs | Live authenticated flow not verified | P0 |
| Dashboard | Personalized greeting/location/crops | PARTIAL | Current live greeting is generic; profile button exists | Confirm deployed profile restoration and all fields | P0 |
| Weather & irrigation | Independent weather data and guidance | PARTIAL | Live page has district/crop/stage controls and a button that asks Chat | Weather values, forecast, source/time, and in-module guidance are absent | P0 |
| Crop planning | Variety and cultivation planning | PARTIAL | Crop, sowing window, district and checklist controls exist | No visible variety dataset, comparison, cost/yield calculation, or detailed result | P1 |
| Disease detection | Image and symptom workflow | PARTIAL | Live page exposes photo selection, wheat/rice, symptoms, and Chat action; backend `/api/v1/chat/image` exists | Live image submission and model result not verified; structured disease KB not evident | P1 |
| Mandi prices | Live/dated market data and comparison | PARTIAL | Live page has crop/district selectors and Chat action; offline calculator uses a hardcoded ₹2425/q value | No in-module API result, mandi comparison, visible source/date, or freshness status | P0 |
| Soil/sustainable farming | Soil-aware standalone advice | PARTIAL | Live page has soil, pH and residue controls with generic rules | Saved profile soil/irrigation is not visibly preloaded; main advice action redirects to Chat | P1 |
| Services directory | Useful district-relevant services | FAIL | Live page opened but rendered no service cards or entries | Populate/verify data and show source/contact/link status | P1 |
| Chat | Hindi agricultural assistant | PARTIAL | Chat controls, voice button, image button and backend route exist | Live question/response/source test not performed in this audit | P0 |
| Voice | Voice input and spoken output | NOT VERIFIED | Live UI exposes voice controls and instructions | Real microphone/recognition test not performed | P1 |
| RAG | Agricultural source retrieval | PASS | Repository contains `agricultural_data/index/index.json`, metadata and processed chunks; focused RAG tests pass in prior validation | Wheat corpus coverage remains limited | P1 |
| Agriculture-only guard | Reject unrelated/injection requests | PASS | `scope_guard.py` and regression tests exist; 11 focused routing/scope/RAG tests passed in prior validation | Live API guard test not performed | P1 |

## C. Live Testing Results

### Pages opened

- Home dashboard: PASS — rendered successfully.
- Weather and irrigation: PASS — page rendered with district, crop and stage controls.
- Crop planning: PASS — page rendered with crop, sowing-window, district and checklist controls.
- Mandi: PASS — page rendered with crop/district controls and calculator.
- Soil and sustainable farming: PASS — page rendered with soil, pH and residue controls.
- Disease and pest detection: PASS — page rendered with image control, crop and symptom controls.
- Agricultural services: FAIL — page rendered but contained no service entries.

### Observed live behavior

- Home showed `Backend status: बंद` initially, then the disease page later showed `Backend status: चालू`; the status should be rechecked because it changed during navigation.
- The live home page showed generic text and `0/5 पूर्ण`, indicating no active saved profile in that browser session.
- Weather page contained no displayed temperature, rainfall, humidity, wind, forecast timestamp or source; its main action was “कानपुर का लाइव मौसम और सिंचाई पूछें”, which routes the request to Chat.
- Crop planning contained a checklist but no visible variety result or calculation.
- Mandi contained an “ऑफ़लाइन” calculator with a hardcoded default rate of ₹2425/quintal and explicitly told the user to ask Chat for the real price.
- Soil page contained generic safe residue-management rules and a Chat action.
- Disease page exposed image/symptom controls; no image was uploaded because this was a read-only audit and no test file was supplied.
- No browser console log or backend error log was used as a basis for claiming success; live network/API responses were not directly inspected in this walkthrough.

## D. Personalization Audit

| Area | Current evidence | Assessment |
|---|---|---|
| Header/home greeting | `App.jsx` uses `profile.name`, `profile.district`, and `profile.village` | Implemented in code; live account restoration not verified |
| Weather page | Initializes district from `profile.district`, then offers a hardcoded 10-district list | Partial; location selector is personalized initially, but live weather is not displayed in module |
| Crop planning | Starts with hardcoded गेहूँ and hardcoded district list | Partial; profile district is used as initial region, but selected crops/soil/irrigation are not used for visible recommendations |
| Disease page | Uses hardcoded wheat/rice choices and symptoms | Partial; saved crops/location are not visibly preselected |
| Mandi page | Starts with hardcoded district/crop lists | Partial; profile district is used in the current working tree for some prompts, but live module result is Chat-based |
| Soil page | Starts with generic soil choices | Partial; saved soil/irrigation is not visibly applied to initial controls |
| Chat backend | Loads profile context and passes `farmer_info` to the orchestrator; authenticated lookup was added in the working tree | Implemented in code, not live-verified |
| Five agents | All five agent classes exist and accept textual `context`; a structured `farmer_context.py` service exists | Partial; structured context is not clearly wired into each agent as a typed, agent-specific object |

## E. Data Gap Analysis

| Data Category | Available Data | Missing Data | Required Format | Suggested Source | Priority |
|---|---|---|---|---|---|
| RAG documents | PDFs/chunks/index metadata under `agricultural_data` | Broader crop/disease/soil coverage and reliable wheat depth | Cited PDF/page chunks with crop metadata | ICAR, IIWBR, KVK, state agriculture department | P1 |
| Location hierarchy | Small hardcoded district lists in frontend; district helper in backend | All 75 UP districts, blocks/tehsils, villages | Versioned JSON/CSV with source/date | Census/official UP datasets | P1 |
| Crop varieties | Some advisory/reference content | Structured variety-by-district/season/soil/irrigation records | JSON/CSV relational records | ICAR/SAU/state agriculture recommendations | P1 |
| Crop calendars | Guidance appears in prompts/pages | Structured crop-stage dates and duration | Crop/variety/stage calendar | ICAR/SAU/KVK | P1 |
| Disease/pest | RAG and symptom prompt support | Structured crop-disease-pest-symptom-source records | JSON/CSV with official citations | ICAR/PPQS/state agriculture sources | P1 |
| Soil | Soil labels and generic advice | Soil-test values, pH, OC, nutrients and district context | Farmer measurements plus district reference data | Soil Health Card / agriculture department | P2 |
| Weather | Weather provider exists in backend | Live module display, source/time and graceful UI states | Provider response with timestamp/location | Existing weather provider/Open-Meteo | P0 |
| Mandi | Market provider/data.gov integration exists | In-module result, nearby filtering, comparison and freshness | Market/date/commodity/variety/price records | AGMARKNET/data.gov.in | P0 |
| Government services | Marketplace endpoint and static government dataset exist | Live page currently empty | Verified name/contact/link/district/source | Official KVK, ICAR, agriculture department | P1 |
| Farm economics | Offline calculator UI | Costs, yields, assumptions and historical price inputs | Explicit assumptions and ranges | Official cost/yield data plus market API | P3 |

## F. Backend and Integration Gaps

1. The working tree contains account, farm, crop and migration additions, but the live site clearly does not expose the current login flow. Deployment/build synchronization needs verification.
2. `Base.metadata.create_all()` is still present in `backend/app/main.py`; Alembic files exist in the working tree, but a production migration has not been verified and must not be run automatically.
3. The standalone weather, planning, mandi and soil pages mainly collect selections and generate a Chat prompt. They are not independent data/result modules.
4. The live marketplace/services page rendered empty, so the frontend/API data path is incomplete or the deployed backend has no usable records.
5. The Mandi calculator contains a static default price. It is explicitly labeled as manual, but this can be mistaken for a live price without stronger visual separation.
6. Frontend location data is limited to approximately ten districts, not all 75 UP districts. No reliable block/village dataset is wired into registration.
7. The chat API receives a farmer-information dictionary and the orchestrator appends it to textual context. This is useful but not a fully typed, per-agent context contract.
8. Live browser registration, authenticated profile persistence, cross-user isolation, and cross-device restoration were not verified in this audit.
9. Existing RAG metadata/indexes are present and protected by tests, but the wheat corpus remains a known coverage limitation.

## G. UI/UX Problems

- The live dashboard shows a generic greeting and an incomplete-profile indicator, even though the working tree contains a newer authentication/profile flow.
- The live home header reports backend status inconsistently during navigation.
- Weather and mandi pages imply live information but do not display live results inside the page.
- The main module action frequently sends the farmer to Chat instead of completing the task in the module.
- The district lists are short and repeated across modules.
- The services directory has an empty state without an explanatory message or fallback contact information.
- Crop and soil choices are limited and mostly hardcoded.
- The offline mandi calculator’s default price needs stronger “manual estimate only” emphasis.
- There is no visible source/date panel for the live-style weather or mandi actions.

## H. Required Changes Checklist

### Critical bugs / P0

- Verify and redeploy the intended current frontend/backend build so the live site matches the working tree.
- Make weather module fetch and display actual provider data or clearly show unavailable status.
- Make mandi module fetch and display actual data with date, source, unit and freshness.
- Fix or populate the services directory so it does not render blank.
- Verify authenticated profile lookup and chat personalization with an isolated test account.

### Existing feature improvements

- Replace repeated hardcoded district arrays with one sourced location dataset.
- Preload saved district, crops, soil and irrigation in each module.
- Keep manual location/crop override actions.
- Add explicit loading, empty, unavailable and source states.

### Missing features

- Structured variety recommendations and comparisons.
- Independent disease-result workflow with safe uncertainty handling.
- Crop-stage-specific irrigation result presentation.
- Mandi comparison across multiple markets.
- District-relevant service filtering.

### Data collection

- UP district/block/village hierarchy.
- Structured crop-variety-calendar data.
- Crop disease/pest evidence matrix.
- Soil test/profile schema and official reference values.

### External integrations

- Confirm weather provider credentials/availability and expose response timestamps.
- Confirm AGMARKNET/data.gov credentials/limits and expose data freshness.

### UI/UX

- Fix empty service screen.
- Add module-local results instead of Chat-only actions.
- Expand crop/location selection without inventing data.
- Clarify live versus manual/historical values.

### Testing

- Browser test with two isolated demo farmers.
- Profile persistence after refresh/logout/login.
- Weather and mandi API mocks plus unavailable-provider states.
- Image upload test with a safe sample image.
- Voice test on supported Chrome desktop and Android.

## I. Recommended Implementation Roadmap

| Phase | Task | Priority | Complexity | Dependencies | Acceptance criterion |
|---|---|---:|---:|---|---|
| 1 | Align deployed build with current intended auth/profile code | P0 | Low | Render build/deploy review | Live site shows intended login/profile flow |
| 1 | Add module loading/error/source states | P0 | Low | Existing APIs | Farmer can tell live, stale and unavailable data apart |
| 1 | Fix services directory data path/empty state | P0 | Low | Marketplace endpoint/data | At least verified service entries or clear unavailable state |
| 2 | Build sourced UP location hierarchy | P1 | Medium | Official dataset | District/block/village selections are sourced and searchable |
| 3 | Create structured crop/variety/calendar data | P1 | High | Official agronomy sources | Planning returns cited, filterable recommendations |
| 4 | Make weather and mandi modules independent | P0 | Medium | Provider/API reliability | Values and source/date display without opening Chat |
| 4 | Add standalone disease investigation result flow | P1 | High | Disease data/model | Result states uncertainty and cites evidence |
| 5 | Wire sanitized FarmerContext into each agent | P1 | Medium | Profile/farm schema | Per-agent tests confirm relevant fields and no secrets |
| 6 | Expand RAG coverage and validate crop isolation | P1 | Medium | Official documents | Coverage report and crop-specific regression suite pass |
| 7 | Browser E2E rehearsal | P0 | Medium | All above | Two farmers remain isolated; core demo flows pass |

## J. What We Should NOT Build Yet

- Enterprise authentication and OTP/SMS infrastructure.
- Complex profit prediction or guaranteed yield claims.
- A nationwide location hierarchy before the UP source is selected and verified.
- New paid AI, weather or market services.
- Automated pesticide dosage recommendations without official, crop-specific evidence.
- A large marketplace or commerce workflow.
- Production migration/deployment automation before the capstone flow is tested locally.

## K. Final Recommendation

Fix the deployment mismatch first. The live site must show the version being audited; otherwise the account and personalization work cannot be demonstrated reliably.

Next, make weather and mandi provide visible in-module results with source/date/unavailable states, then populate the services directory. These are the most visible demo gaps and do not require a full rewrite.

For data, collect official UP location hierarchy, crop variety/calendar recommendations, and crop disease evidence from ICAR, SAUs, KVKs and state agriculture sources. Keep RAG PDFs for cited explanation, but use structured JSON/CSV for dropdowns, filters and comparisons.

Current capstone assessment: **PARTIAL**. RAMU has a credible interface and substantial backend foundation, but the live standalone modules are not yet complete agricultural workflows and live personalization/authentication could not be confirmed from the deployed site.
