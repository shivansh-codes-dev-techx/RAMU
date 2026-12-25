# RAMU AI Code Review

Read-only review date: 2026-12-24

Scope: `backend/app/core/config.py`, `backend/app/services/ai_provider.py`, `backend/app/services/rag_service.py`, `backend/app/services/scope_guard.py`, `backend/app/api/chat.py`, and `docs/AI_CHAT_DIAGNOSTIC.md`. No Git repository is available in the inspected workspace, so no Git diff could be inspected. No files were modified by this review.

## Executive summary

The recent changes improve provider error classification and make `.env` resolution less dependent on the terminal working directory. Several issues remain:

- `.env` resolution is project-relative in this checkout, but the current calculation and test do not demonstrate all possible launch layouts or environment override/missing-file behavior.
- Session isolation is process-local and not authenticated; supplied UUIDs are accepted, and invalid session IDs can be silently replaced.
- Scope enforcement has keyword bypasses and is not robust for mixed agricultural/non-agricultural requests.
- RAG prompt evidence constraints reduce unsupported output risk but do not guarantee that model output stays factual or that citations identify actual supporting passages.
- The diagnostic's claims about live behavior should not be used as proof of browser/UTF-8 or end-to-end Hindi correctness.

## Objective status

| Objective | Status | Summary |
|---|---|---|
| 1. Project-relative `.env` resolution | NEEDS ATTENTION | Architecture is correct for this checkout, but not fully proven for copied/packaged layouts and missing-file/override cases. |
| 2. Provider exceptions, timeout, missing model, empty response | PASS/NEEDS ATTENTION | Ollama classifications are generally present, but 404 ambiguity and inconsistent OpenAI-compatible handling remain. |
| 3. Session isolation/history | NEEDS ATTENTION | Separate UUID-keyed dictionaries are used, but no authentication, ownership or cross-worker isolation exists. |
| 4. Devanagari Hindi prompt | PASS/NEEDS ATTENTION | Prompt explicitly requests natural Devanagari Hindi, but code cannot prove model compliance. |
| 5. Agriculture-only scope | NEEDS ATTENTION | Greeting and keyword fast paths can incorrectly admit mixed/out-of-scope text. |
| 6. Mixed agricultural/non-agricultural handling | FAIL | Agricultural keyword bypass can classify mixed text as in scope without mixed-topic evaluation. |
| 7. Unsupported RAG recommendations | NEEDS ATTENTION | Prompt is constrained to evidence, but model output is not validated against evidence. |
| 8. Source citations | NEEDS ATTENTION | Citations are only constructed from retriever evidence, but actual retriever support/corpus reconstruction and metadata quality are unresolved. |
| 9. Regressions/duplication/unsafe defaults/HTTP consistency | NEEDS ATTENTION | Provider error handling is duplicated and non-Ollama provider behavior is inconsistent; unsafe broad exception fallback remains. |
| 10. Tests | NEEDS ATTENTION | 13 pass/2 fail is consistent with prior report, but session tests do not exercise endpoint continuity and passing environment tests may pass on defaults rather than `.env`. |

## Detailed findings

### 1. Environment configuration

**Status: NEEDS ATTENTION**

`PROJECT_ROOT = Path(__file__).resolve().parents[3]` and `PROJECT_ENV_FILE = PROJECT_ROOT / ".env"` in `core/config.py` resolve independently of terminal working directory for this source layout:

- `config.py`: `backend/app/core/config.py`
- parents[0]: `core`
- parents[1]: `app`
- parents[2]: `backend`
- parents[3]: project root

No terminal working-directory dependency was found for source-tree execution.

Potential risks:

- If deployed/copied without the source directory ancestry, or packaged differently, `parents[3]` may select the wrong directory.
- Missing/invalid `.env` currently relies on Pydantic required fields and defaults. `AI_API_KEY` defaults to empty and could silently change Omniroute behavior.
- `AI_PROVIDER` is not validated; `ai_factory.py` treats every non-`ollama` value as OpenAI-compatible. That is an unsafe default and typo risk.
- `test_project_env_resolves_from_any_working_directory` changes working directory but only asserts fields are non-empty and the project `.env` exists. It does not prove values came from project `.env` rather than process environment or Pydantic defaults.

### 2. Provider exceptions

**Status: PASS/NEEDS ATTENTION**

Confirmed:

- `OllamaProvider.generate_response` maps `httpx.TimeoutException` to `ProviderTimeoutError`.
- `httpx.HTTPError` maps to `ProviderUnavailableError`.
- HTTP 404 maps to `ProviderModelNotFoundError`.
- malformed JSON and invalid/missing/empty content map to `ProviderResponseError`.

Potential/confirmed bugs:

- Ollama 404 can mean endpoint/base-URL/path issues, not necessarily that the model is missing. The provider currently labels every 404 as missing model.
- `response.json()` can raise exceptions other than `JSONDecodeError`/`ValueError` depending on the response/mock implementation; unexpected exceptions may escape.
- `status_code` assumptions: mocked/custom clients may not expose it; real httpx does.
- `json` and `Dict/Any` imports in `ai_provider.py` are unused/duplicative.
- OpenAI-compatible provider catches `httpx.HTTPError` and generic exceptions but raises plain `RuntimeError`; `ScopeGuard` catches it as generic and clarifies, while chat endpoint's generic exception becomes 502. This is inconsistent with Ollama-specific provider handling.

### 3. Session handling

**Status: NEEDS ATTENTION**

Confirmed behaviors:

- `chat_history` is module-global and UUID-keyed.
- Deques are bounded to six entries.
- Invalid or missing session IDs are replaced with a new UUID.
- Invalid supplied IDs are silently replaced; the caller receives a new ID, but no explicit indication is returned beyond a different `session_id`.

Risks:

- Any caller that knows or can guess a UUID is not authenticated or prevented from sending to that session. Random UUIDs reduce accidental collisions but do not provide user/session isolation.
- Module-global memory does not isolate multiple application workers/processes and histories are lost on restart.
- Invalid session ID handling cannot update the frontend if it already stored a truthy invalid ID: backend can rotate the ID, but frontend code may keep the old truthy value and only save a returned ID when local state is empty.
- Session context is only added to RAG/in-scope history after successful RAG; clarification/out-of-scope turns are now appended, but history entry format differs and out-of-scope stores a placeholder instead of the actual static response.
- Six deque entries can contain 3 conversation turns, not “6 messages” depending on append grouping. Bounding is present but semantics should be explicit.

### 4. Hindi prompt

**Status: PASS/NEEDS ATTENTION**

`RAGService.get_response`'s system prompt explicitly instructs:

- answer in simple, natural Devanagari Hindi if the farmer asks in Hindi;
- stay with evidence;
- avoid unnecessary English;
- do not invent facts/titles/sources.

This meets prompt-construction intent. It does not guarantee compliance, and no response-language validation or model fallback exists. The diagnostic appropriately says live success was not established, but report claims should distinguish static prompt intent from observed model behavior.

### 5. Agriculture-only scope

**Status: NEEDS ATTENTION**

Greeting fast path always classifies as IN_SCOPE.

Keyword fast path checks a fixed Hindi keyword list and bypasses LLM classification. This preserves many agricultural questions but creates false positives and false negatives:

- “Python tuples और गेहूं की खेती” includes a keyword and is in scope.
- English agricultural queries may go to the classifier.
- Context can include unrelated prior topics but no mixed-topic guard is applied.

The ScopeGuard LLM prompt asks for JSON, but scope guard catches JSON/provider exceptions broadly and defaults to clarification. Provider `RuntimeError` and many generic exceptions are conflated with malformed model output.

### 6. Mixed agricultural/non-agricultural questions

**Status: FAIL**

Mixed text containing an agricultural keyword is admitted by the keyword fast path. If both topics are present, the RAG pipeline may use the whole question and potentially retrieve agricultural evidence while answering or leaking non-agricultural content. No separate mixed-topic classification or refusal/partitioning exists.

Example: “गेहूं की सिंचाई बताओ और Python code भी लिखो” would likely hit the keyword fast path.

### 7. Unsupported RAG recommendations

**Status: NEEDS ATTENTION**

If evidence is returned, `RAGService` sends evidence and asks the model to answer only from it. If evidence is absent, it returns a fixed no-evidence response and does not call the provider. This is a reasonable risk reduction.

Not guaranteed:

- The model can still omit, distort or extrapolate evidence.
- The prompt has no explicit page/source citation format or answer-to-evidence validation.
- Evidence metadata `text`/`title` is assumed; missing fields can cause 502 or unsupported results.
- Source metadata is returned wholesale, not necessarily filtered to fields supporting the answer.
- The diagnostic cannot establish that live evidence exists or that a returned answer was grounded.

### 8. Source citations

**Status: NEEDS ATTENTION**

In `RAGService.get_response`, sources are `[e['metadata'] for e in evidence]` and citations are returned whenever the retriever returns evidence. This is appropriate only if “evidence” means actual retrieved supporting text and metadata.

Concerns:

- The diagnostic says the existing retriever reconstructs an empty corpus, but this review did not execute or change retrieval.
- No source/page-to-answer sentence mapping or citation validation exists.
- Metadata-only or malformed evidence could produce citations without useful supporting text.
- `Retriever.search` may include metadata, but actual corpus support is outside this reviewed set and should be evidenced separately.

No citation is returned on no-evidence fallback, which is safer.

### 9. Regressions and inconsistencies

**Status: NEEDS ATTENTION**

Confirmed:

- Provider error handling is duplicated between scope guard and chat endpoint.
- Ollama and OpenAI-compatible provider exception classes are inconsistent.
- Chat endpoint catches provider exceptions correctly for Ollama but generic unexpected exceptions become 502.
- Scope guard's generic exception fallback becomes clarification even for malformed provider responses and non-provider failures.
- `chat.py` imports unused `ChatMessage`, `List`.
- `rag_service.py` imports `Optional`; `ai_provider.py` imports unused `json`, `Dict`, `Any`.
- Static no-evidence, scope and clarification responses are Hindi but live encoding should be browser-verified.

Potentially unsafe:

- Broad `except Exception` in chat masks implementation bugs and returns only a generic provider/chat failure.
- Chat fallback 502 may not represent provider failure consistently.
- `get_settings` RuntimeError handling in FastAPI dependency is not converted to a FastAPI 503/consistent response; startup/dependency behavior depends on where dependency is resolved.

### 10. Tests

**Status: NEEDS ATTENTION**

Collection in this workspace: 15 tests. Prior/diagnostic expected 13 pass, 2 fail:

Expected passes (13):
- 7 `test_ai_chat_reliability.py`
- 2 `test_ai_provider.py`
- 2 `test_chat_session.py`
- 2 `test_scope_guard.py`

Expected failures (2):
- `test_rag_lexical.py::test_normalizer`
- `test_rag_lexical.py::test_index_and_bm25`

This review did not rerun tests, because request is read-only and prior report already records results. The 13/2 split should be treated as reported, not independently reproduced in this review.

Test quality concerns:

- Environment test does not prove `env_file` source and can pass even if values come from process environment/defaults.
- `test_hindi_utf8_round_trip` tests Python string encoding, not HTTP/frontend pipeline.
- Hindi RAG prompt test checks substrings, not model compliance or factual grounding.
- Ollama tests cover timeout, 404, empty and valid JSON, but not malformed JSON, missing `message`, unexpected exception or HTTP 500.
- Session tests directly manipulate `chat_history`; they do not call the endpoint or test UUID rotation/continuity.
- AI provider 404 test could pass for 404 even if 404 is ambiguous; no endpoint vs model check.
- Existing provider failure test raises generic `Exception` in `raise_for_status`, and provider's generic catch passes, but not provider transport details.

## Confirmed bugs vs risks

### Confirmed

1. `ai_factory.py` maps every non-`ollama` provider value to OpenAI-compatible provider.
2. ScopeGuard keyword bypass admits mixed or out-of-context text containing an agricultural keyword.
3. Session security is based on an unowned, guess-resistant-ish UUID rather than authenticated/session ownership.
4. Invalid session IDs are silently replaced; frontend may not update an already truthy local session ID.
5. RAG grounding is prompt-based only; no response/evidence validation.
6. OpenAI-compatible provider errors are not normalized to the provider exception hierarchy used by Ollama/chat handling.
7. Chat broad exception handling can conceal implementation bugs.

### Potential risks

1. Project `.env` ancestry could differ in deployment/package layouts.
2. Ollama 404 ambiguity.
3. Response parsing exceptions beyond expected JSON exceptions.
4. Cross-worker/session-history loss and memory growth.
5. Source metadata/corpus support.
6. Browser UTF-8/console not verified.

## Changes to revert

No change should be reverted solely on this review because some improvements are valid. Consider reverting or revising:

- Silent invalid-session-ID replacement should not remain as a final session contract; prefer explicit 400 or atomically returning/using a new ID consistently.
- Treating every non-`ollama` provider as OpenAI-compatible should be reverted/replaced with strict provider validation.
- Placeholder out-of-scope history text should not be considered a faithful conversation transcript; store the actual response or an explicit policy marker.
- Broad catch/default-clarification behavior in ScopeGuard should be reconsidered if provider failures must be distinguished from malformed classification output.

## Priority recommendations

1. Strictly validate `AI_PROVIDER` and normalize Ollama/OpenAI-compatible provider errors into provider-specific classes.
2. Distinguish Ollama 404 model-not-found from endpoint/path errors, preferably by checking `/api/tags` or parsing Ollama's structured error body.
3. Add authenticated/owned session identifiers or at least explicit session handling policy; document UUID-only limitations and frontend rotation behavior.
4. Replace scope keyword bypass with a narrowly audited policy: greetings, clearly agricultural keywords and mixed-topic/LLM checks should not bypass the full classifier.
5. Validate RAG model responses against evidence or clearly mark no-evidence/low-confidence; do not present generated text as verified.
6. Verify retriever corpus reconstruction and evidence metadata/page fields before changing or trusting citations.
7. Add HTTP-level tests for 504/503/502, malformed responses, session continuity and mixed-topic scope.
8. Expand environment tests to prove project `.env`, process environment precedence and missing-file behavior without relying on defaults.
9. Browser-test UTF-8 and frontend session update behavior.
10. Remove unused imports and duplicated provider exception handling.

No RAG index, retriever, normalizer, embeddings or ingestion code was changed or executed.
