# RAMU AI Chat Diagnostic

Diagnostic date: 2026-12-24

This was a read-only diagnostic. No source/configuration files or environment variables were changed. No ingestion/reindexing or RAG/index/retriever/normalizer/embedding changes were performed.

## Status summary

| Check | Status | Evidence |
|---|---|---|
| Ollama service available | PASS | `http://localhost:11434/api/tags` returned HTTP 200 |
| Configured model installed | PASS | `qwen2.5:7b` was returned in `/api/tags` |
| Ollama-compatible integration exists | PASS | `OllamaProvider` POSTs to `/api/chat` |
| FastAPI chat route reachable | PASS | Existing service on port 8000 returned HTTP 200 |
| Provider connection established | PASS | Ollama tags and direct `/api/chat` calls responded |
| Useful Hindi agricultural answer | FAIL | Direct and FastAPI responses were English, unrelated, mojibake/encoding-corrupted or timed out |
| Environment loading is unambiguous | FAIL | Config uses relative `env_file=".env"`; backend/.env is absent, while root `.env` exists |
| Session/context handling reliable | FAIL | In-memory deque is used, but out-of-scope/clarification responses do not update history |
| Provider exception handling robust | FAIL | Ollama provider catches only `httpx.HTTPError`; JSON/response-shape failures are not explicitly handled |
| Source references returned | FAIL | Diagnostic FastAPI responses contained no usable `sources` entries |

## Configuration

- Provider setting: `ollama`
- Base URL: `http://localhost:11434`
- Model: `qwen2.5:7b`
- API key/secret: not disclosed; Ollama local setup does not require one for this diagnostic

The repository root `.env` contains the provider/base/model values above. `app/core/config.py` sets `env_file=".env"` relative to the process working directory. No `backend/.env` exists. If FastAPI is launched from `backend/`, root `.env` is not automatically used; the code defaults currently match the observed values, so the effective process configuration could not be distinguished from defaults without exposing process internals.

## Ollama API integration

`OllamaProvider` sends Ollama `/api/chat` requests with `stream=false`, the configured model and temperature options. It has a 60-second HTTP client timeout.

Connection findings:

- `/api/tags`: HTTP 200.
- Direct `/api/chat` greeting test: HTTP 200.
- Direct Hindi tests:
  - Greeting: returned non-Hindi/non-useful text.
  - Wheat irrigation: returned an English request for clarification rather than Hindi agriculture guidance.
  - Paddy cultivation: timed out after 90 seconds.

## FastAPI flow

The existing FastAPI service on port 8000 was reachable. Chat requests were sent to `/api/v1/chat/`.

| Message | HTTP status | Provider responded | Hindi | Agriculture-relevant | Sources | Error/timeout |
|---|---|---|---|---|---|---|
| नमस्ते | 200 | Inconclusive/likely provider-classifier or RAG path | No | No | None | Returned English clarification |
| गेहूं की फसल में पहली सिंचाई कब करनी चाहिए? | 200 | Inconclusive/likely provider-classifier or RAG path | No | English clarification only | None | No HTTP timeout; response was not useful Hindi agriculture guidance |
| धान की खेती के लिए कौन-सी जानकारी जरूरी है? | 200 | Could not confirm | Mojibake/encoding-corrupted text, not usable Hindi | Static-looking agriculture-domain content was recognizable only as corrupted text | None | No HTTP timeout, but unusable output |

FastAPI can communicate over HTTP with a running Ollama service in the sense that provider-backed paths can complete, but useful Hindi agricultural responses were not established.

## Session/context handling

- Each request without `session_id` receives a UUID.
- Conversation history is process-memory only and is capped at six entries.
- History is updated in the in-scope RAG success path.
- OUT_OF_SCOPE and NEEDS_CLARIFICATION responses do not update history.
- Sessions are lost on process restart and are not persistent.

## Exception handling

- Ollama transport/HTTP errors are converted to `RuntimeError`.
- The chat endpoint converts RAG/provider exceptions to HTTP 500 with `detail=str(e)`.
- Ollama request timeouts are covered by the 60-second client timeout, but direct diagnostic timeout behavior was observed at 90 seconds in the caller.
- JSON decoding, missing `message/content`, unexpected provider response shapes and non-httpx exceptions are not explicitly handled.

## Minimum restore/action steps if provider is unavailable

Ollama was available during this diagnostic, so restoration was not required. If unavailable later:

1. Start Ollama.
2. Confirm `http://localhost:11434/api/tags` responds.
3. Ensure `qwen2.5:7b` is installed.
4. Restart RAMU FastAPI after confirming provider settings.
5. Check firewall/process binding if `localhost:11434` is not reachable.

To achieve reliable Hindi behavior, the next configuration/application decision must also address model Hindi capability and response/encoding handling; this diagnostic did not alter either.

## Restricted areas

No RAG index, ingestion, retriever, normalizer, embeddings or ingestion pipeline was changed or executed.

## Reliability fix update (2026-12-24)

### Root causes

- Relative `env_file=".env"` was resolved from the process working directory. The project `.env` could be missed when uvicorn was started from repository locations other than the project root.
- Ollama response handling was limited to `httpx.HTTPError`; malformed JSON, missing fields and empty model content were not distinguished.
- Session IDs supplied by clients were not validated, and OUT_OF_SCOPE/NEEDS_CLARIFICATION turns were not consistently added to bounded history.
- The RAG retriever reconstructs an empty corpus in `_load_index` (it creates empty lists and never populates document tokens). Consequently searches return no evidence/sources and chat falls back to the no-evidence response. Changing retriever/index behavior is outside this approval and remains the citation blocker.
- The prior diagnostic's mojibake can come from the Windows PowerShell HTTP client decoding response bytes incorrectly; raw `curl.exe` with a UTF-8 temp request showed correct Devanagari JSON. Frontend should be verified in a browser for final rendering.
- Direct configured-model checks showed poor Hindi instruction following (English or timeout), which is a model limitation rather than a successful fabricated fix.

### Files modified

- `backend/app/core/config.py`
- `backend/app/services/ai_provider.py`
- `backend/app/services/rag_service.py`
- `backend/app/services/scope_guard.py`
- `backend/app/api/chat.py`
- `tests/test_ai_chat_reliability.py`

### Fixes implemented

- Project-relative `.env` resolution is based on `config.py`'s repository ancestry and no longer depends on uvicorn working directory.
- Required AI configuration fields now produce a clear diagnostic `RuntimeError` naming missing variables (secret values are not included).
- Ollama provider distinguishes timeout, unavailable service, missing model, malformed/invalid response and empty response.
- Chat endpoint returns consistent 504/503/502 responses and does not fabricate answers for provider failures.
- Hindi prompts for RAG responses request simple natural Devanagari.
- Supplied session IDs are validated as UUIDs; invalid/missing IDs receive a safely generated UUID.
- History remains per-session and bounded at six entries; clarification/out-of-scope turns are added.

### Tests executed

- Focused AI reliability tests: **11 passed**.
- Full `tests/` directory: **13 passed, 2 failed**.
- Remaining failures are existing restricted RAG lexical/normalizer tests:
  - Hindi normalizer expected result mismatch.
  - BM25 test scores both documents 0.0.
- No normalizer/retriever/index changes were made for those failures.

### Live checks

- Ollama `/api/tags`: HTTP 200 and configured `qwen2.5:7b` present.
- FastAPI: HTTP 200 for the requested Hindi messages, but responses were the no-evidence Hindi fallback because retrieval returned no evidence.
- Raw UTF-8 `curl.exe` request/response showed correct Devanagari JSON.
- Live two-message follow-up reused the same session ID.
- Direct Ollama model checks still showed unreliable Hindi/English behavior and one timeout; this remains a model limitation.

### Remaining problems

- End-to-end useful Hindi agricultural chat is **not established**: current retrieval returns no corpus evidence, and the configured model did not reliably follow Hindi instructions.
- Source references cannot be safely returned until the retriever/index/corpus issue is approved and fixed.
- The existing RAG normalizer/retriever tests remain failing.
- Frontend browser console/rendering should be verified in-browser; no browser console tooling was used in this pass.

## Final result

**Hindi agricultural chat end-to-end: NOT VERIFIED / FAIL until retrieval evidence and reliable Hindi model behavior are resolved.**
