# RAMU Project Completion Tracker

Audit date: 2026-12-24

## Overall status

Estimated overall completion: **22%**. The repository contains a frontend shell and backend/RAG/chat modules, but baseline tests and external integrations are incomplete and several features are not demonstrated end-to-end.

## Feature matrix

| Area | Status | Completion | Missing work / blockers |
|---|---|---:|---|
| Repository/backend/frontend structure | Present | 80% | Architecture is fragmented; diagnostics and tests inside application package |
| FastAPI health/chat API | Partially implemented | 45% | Provider error contract inconsistent; request validation/sanitization; CORS too permissive |
| AI/Ollama/OmniRoute-compatible provider | Partially implemented | 45% | Live provider/model availability not verified; provider unavailable behavior needs tests |
| Scope guard | Partially implemented | 50% | Keyword/LLM fallback behavior needs robust tests; provider failure defaults clarification |
| RAG retrieval | Present but baseline not reliable | 25% | Restricted retriever/normalizer changes require approval; 2 lexical tests fail |
| Wheat source verification | Partially complete | 55% | IIWBR bilingual discrepancy and missing official packages require IIWBR/source clarification |
| Agricultural agents/orchestrator | Not implemented in inspected directories | 0% | `app/agents` and `app/orchestrator` are empty |
| Crop recommendation | Not demonstrated | 10% | No verified end-to-end flow or dataset/API identified |
| Crop health | Not demonstrated | 10% | Image/diagnosis safety and verified clinical workflow needed |
| Weather | Not demonstrated | 10% | Live API/source, keys and staleness policy unknown |
| Mandi prices | Not demonstrated | 5% | No verified live source/freshness integration identified |
| Voice | Not demonstrated | 5% | Implementation/API availability unknown |
| React frontend | Shell implemented | 35% | Responsive dashboard, chat states and feature interfaces incomplete |
| Tests | Partial | 30% | 5 pass / 3 fail in `tests/`; full repository collection has import-collection failure |
| Demo readiness | Planned | 10% | Runtime dependencies/providers and live integrations must be demonstrated |

## Baseline test results

- `python -m pytest -q tests`: **5 passed, 3 failed**.
- Failures:
  - `test_generate_response_failure`: provider catches only `httpx.HTTPError`, while test raises generic `Exception`.
  - Hindi normalizer test: `ँ` remains after normalization rather than the test's expected `ं` result.
  - BM25/lexical test: test scores both documents 0.0.
- Full repository pytest collection: fails because `backend/app/test_index_resolution_fixed.py` imports `rag.retriever` from repository root rather than application-package context.
- Frontend `npm run build` via `cmd /c npm run build`: **succeeded**.
- Backend `.venv` and `venv_rag` lack pytest in their environments.

## Restricted RAG status

No RAG index rebuild, ingestion, reindexing or retriever/normalizer/embedding/pipeline modifications were performed. Existing failures require explicit approval before restricted code changes.

## Wheat source status

Verified official 2026 PDFs:

- IIWBR English Dec 16-31, 2026: visible `Major advisory (Dec 16-31, 2026)`, Crop Season 2026-27.
- IIWBR Hindi Dec 1-15, 2026: visible Hindi period and Crop Season 2026-27.
- CSAUAT Kanpur Nagar district advisory: visible date 2026-12-22.

Visual-inspection findings:

- IIWBR English p.1 visibly prints `HD3118HI1563` merged.
- IIWBR Hindi p.1 visibly separates HD 3118, HD 1563 and HI 1621.
- English and Hindi discrepancies require IIWBR clarification; no source correction was inferred.
- CSAUAT p.2 states 20-25 days for wheat and 28-30 days in a grassland/crown-root-initiation context; source clarification may be required.
- Chemical doses remain quarantined.

## Major blockers and human approvals

1. Approve proposed RAG normalizer/retriever changes and test plan before modification.
2. Supply or confirm live AI provider/model for end-to-end chat tests.
3. Confirm reliable free weather API/source and credentials.
4. Confirm reliable mandi source/API and freshness policy.
5. Confirm voice/STT/TTS provider/model available for this project.
6. Confirm whether Hindi/English IIWBR discrepancy should be corrected or separately retained as source ambiguity.

## Dependencies

- Backend: FastAPI, SQLAlchemy, Pydantic Settings, provider HTTP client.
- Frontend: React/Vite.
- RAG: existing local index/retriever and test dependencies.
- External: AI provider/model, weather and mandi source, optional voice/STT/TTS.

## Required tests

- Chat: Hindi greetings, Hindi/English/mixed questions, out-of-scope, prompt injection, missing context, invalid requests.
- Provider: success, timeout, HTTP failure and unavailable provider.
- RAG: no relevant results, source citations, restricted approval-gated changes.
- Frontend: API integration and loading/error/empty states.
- Voice: permission denied, recording failure, STT/TTS failure, mobile behavior.
- Weather/mandi: unavailable/stale/missing data and source/date display.

## Final status

This tracker records the audit baseline. Completion claims should be updated only after runnable, observed tests/demos.
