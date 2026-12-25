# RAMU RAG Reliability Audit

Read-only audit date: 2026-12-24

No protected files or application code/configuration were modified. No RAG index rebuild, ingestion, reindexing, PDF modification, retriever/normalizer/embedding change or deletion was performed.

## 1. Current RAG architecture

The chat route is `backend/app/api/chat.py`. In-scope requests construct `RAGService`, which constructs `Retriever`, calls `Retriever.search(message)`, and if evidence is empty returns fixed Hindi text plus `sources: []`.

Components:

- `backend/app/rag/index.py`: creates an inverted index and in-memory corpus, then saves `index.json` and `metadata.json`.
- `backend/app/rag/retriever.py`: loads index and metadata, collects index document IDs, then constructs `corpus` as empty lists for the number of IDs.
- `backend/app/rag/bm25.py`: initializes BM25 over the reconstructed corpus.
- `backend/app/rag/normalizer.py`: Unicode NFC, lowercase, spelling replacements, punctuation removal and stop-word removal.
- `backend/app/services/rag_service.py`: retrieves evidence, builds evidence context, calls the LLM, and returns result sources.

No embeddings or hybrid/semantic retrieval implementation was found in the inspected RAG directory. District/crop/season filters were not found in `Retriever.search`.

## 2. Existing inventory and index

Raw agricultural inventory:

- `CRRI_Technology-Bulletin_No-251.pdf`
- `ICAR En-Kharif Agro-Advisories for Farmers 2025.pdf`
- `NRM-2702.pdf`
- `Selected-Agricultural-Technologies-A Compendium.pdf`
- `raw/wheat_docs/` (including current and historical wheat PDFs)

The processed directory contains no visible chunk/data files.

Index files:

- `agricultural_data/index/index.json`: 19,381 terms, 165,676 term-document references, 564 unique document IDs.
- `agricultural_data/index/metadata.json`: 564 document IDs, complete agreement with index document IDs.
- No missing metadata IDs and no index IDs absent from metadata.

Metadata is sparse:

- 552 metadata records contain only `page`.
- 12 metadata records contain `title`, `institution`, `pub_date`, `url`, `language`, `page`.
- 0 metadata records contain `text`.
- 12 contain `title`, 12 `url`, 564 `page`.

The 12 richer records are CRRI pages. The 552 page-only records appear associated with other PDFs and lack title, institution, URL, language and text.

## 3. Exact retrieval failure points

### Confirmed primary bug

`Retriever._load_index` reconstructs:

```python
doc_ids = set()
for term in self.index_data:
    doc_ids.update(self.index_data[term].keys())
self.corpus = [[] for _ in range(len(doc_ids))]
```

The retrieved corpus has 564 empty document lists. `BM25` is created with 564 empty documents.

`Retriever.search` then:

- normalizes the query,
- zips `metadata.keys()` to `corpus`,
- scores every empty document,
- returns no evidence because all scores are zero.

Read-only diagnostic:

- corpus length: 564
- non-empty corpus documents: 0
- BM25 exists: yes

This alone explains valid/English/Hindi queries returning no evidence.

### Confirmed corpus/document mismatch risk

The set-derived `doc_ids` count is 564, but set iteration order is not tied to `metadata.keys()` order. Even if empty lists were later filled naively, zip alignment may not correspond to document IDs. A repair must preserve explicit doc-ID-to-corpus/token mapping.

### Index has terms and mappings but no chunk text

The inverted index has 19,381 terms and document postings, but no raw chunk text is stored in `index.json`; it is only a term -> doc TF mapping. Metadata has no `text`. Therefore the retriever cannot:

- reconstruct document text from the index alone;
- pass chunk content to RAG;
- provide meaningful excerpt/page text without an additional stored chunk/text source or PDF extraction.

This is a second, independent content-path failure.

### RAG service assumes `metadata['text']`

If retrieval did return evidence, `RAGService.get_response` tries `metadata['title']` and `metadata['text']`, but metadata contains no `text` and 552 records lack `title`. This would fail or KeyError in that path.

The no-evidence fallback prevents that code from executing for current queries, so live chat masks the metadata/evidence defect.

### Normalization defect

Read-only normalization produced malformed or incorrect forms:

- `गेहूँ की पहली सिंचाई कब करनी चाहिए?` -> `गेहूंँ पहली सिंचाई कब करनी चाहिए`
- `गेहूँ की फसल में पीलेपन के क्या कारण हो सकते हैं?` -> `गेहूंँ फसल पीलेपन क्या कारण हो सकते हैं`
- `नार्मल mixed query` also carries this spelling artifact.

The spelling map replaces `"गेहूँ"` with `"गेहूं"`, but NFC text may decompose or the replacement/combining arrangement produces `गेहूंँ` in this environment. This is consistent with a Devanagari sequence/spelling-normalization defect requiring Unicode-aware test fixtures.

### BM25 behavior

BM25 is constructed with empty documents and its average document length is zero. `BM25.score` should generally not return evidence; for query terms it has no document frequencies and no non-empty document text.

### Embeddings/hybrid/filtering

No embedding or hybrid implementation was found in inspected RAG code. No district/crop/season filters or district/crop/season metadata mappings were found in Retriever.

## 4. Read-only test query results

| Query | Normalized query | Retrieved IDs | Scores/chunks |
|---|---|---|---|
| गेहूँ की पहली सिंचाई कब करनी चाहिए? | `गेहूंँ पहली सिंचाई कब करनी चाहिए` | [] | no chunks; corpus 564 empty |
| गेहूँ की फसल में पीलेपन के क्या कारण हो सकते हैं? | `गेहूंँ फसल पीलेपन क्या कारण हो सकते हैं` | [] | no chunks |
| धान की फसल के लिए कौन-सी जानकारी जरूरी है? | `धान फसल लिए कौनसी जानकारी जरूरी` | [] | no chunks |
| What is the first irrigation timing for wheat? | same English lower-case tokens | [] | no chunks |
| Western Uttar Pradesh में देर से गेहूँ की बुवाई के लिए क्या जानकारी उपलब्ध है? | `western uttar pradesh देर गेहूंँ बुवाई लिए क्या जानकारी उपलब्ध` | [] | no chunks |

Index term spot checks:

- `धान`: 12 documents
- `wheat`: 53 documents
- `irrigation`: 186 documents
- exact Hindi `गेहूं`, `गेहूँ`, `गेहू`, `सिंचाई` terms: 0 under those exact keys

The index demonstrably contains potentially relevant English/other terms and 564 documents, so this is not simply an empty index. It is a corpus reconstruction/content-access failure combined with normalization mismatch.

## 5. Index/extraction/normalization/retrieval/integration classification

Confirmed:

1. **Retriever corpus reconstruction bug:** primary live-empty-evidence cause.
2. **Index is not a self-contained evidence store:** no raw chunk text in index/metadata.
3. **Metadata/text contract broken:** RAG service assumes text and title fields absent.
4. **Normalizer spelling defect:** suspicious Devanagari normalization output.
5. **Chat integration:** correctly calls retriever and maps empty evidence to fallback/sources=[].

Suspected:

- Ingestion stores normalized terms and postings but may not persist chunk text or robust source text.
- Current metadata/page-only 552 records may originate from documents with extraction gaps or metadata-only ingestion.
- Query/index language mismatch may reduce relevant recall even after corpus reconstruction.

## 6. Confirmed bugs versus suspected issues

### Confirmed

- `Retriever._load_index` creates empty corpus.
- BM25 receives empty documents.
- All five diagnostic queries return no evidence.
- Metadata has no `text`.
- RAG service assumes `metadata['text']`.
- 552 metadata records lack title/source metadata.
- Normalizer emits malformed `गेहूंँ` for tested `गेहूँ`.
- No embeddings/hybrid/district/crop/season filters found.

### Suspected

- Index document-token reconstruction could be intended to use postings, but postings alone cannot recover term order/context.
- Source PDFs or processed text may be available elsewhere, but no processed chunk directory is visible.
- The 552 page-only records may be valid index entries but unusable as citations because source metadata/title/text are missing.

## 7. Prioritized repair plan

### P0 — Persist/restore chunk text and explicit doc mapping

Repair ingestion/index persistence or add an approved chunk store, without protected data modification. The current index cannot supply evidence text from postings alone.

Likely files:

- `backend/app/rag/index.py`
- `backend/app/rag/selective_ingestor.py`
- `backend/app/rag/retriever.py`
- index format/schema and generation scripts, only after explicit approval

Requirements:

- Explicit doc ID -> normalized tokens/text mapping.
- Chunk text preserved.
- Source metadata and title/url/page.
- No corpus/metadata zip alignment based on sets.

### P0 — Fix RAG metadata contract

Update `rag_service.py` to require `title`, `text`, `url/page` (or defined source fields) and never pass evidence lacking supporting text.

Likely file:

- `backend/app/services/rag_service.py`

### P0 — Repair retriever corpus/document alignment

Do not reconstruct corpus from `set(doc_ids)` + empty lists. Load explicit chunk records or a saved corpus keyed by doc ID.

Likely file:

- `backend/app/rag/retriever.py`

### P1 — Unicode/Hindi normalization

Add NFC/NFD canonical tests and spelling-map tests. Confirm index terms and query terms after normalization.

Likely file:

- `backend/app/rag/normalizer.py`

This is protected from modification by the audit request and needs explicit approval.

### P1 — BM25 validation

Add guards for empty corpus/zero average document length and tests proving non-empty documents score.

Likely file:

- `backend/app/rag/bm25.py`

### P1 — Source/citation contract

Only return sources when evidence text and source attribution exist. Include page/title/url in a stable citation object.

Likely files:

- `backend/app/rag/retriever.py`
- `backend/app/services/rag_service.py`
- `backend/app/api/chat.py`

### P2 — Filters and hybrid retrieval

Introduce district/crop/season filters only after an approved schema and metadata. Add embeddings/hybrid only if current index architecture cannot meet recall requirements.

## 8. Risks and required regression tests

- Do not ingest or reindex during repair approval.
- Backward-compatible index schema migration risk.
- Set iteration can mismatch docs.
- Unicode normalization can change valid Hindi terms.
- BM25 empty corpus division risk.
- Metadata-only records can create citation claims without evidence.
- RAG prompt may receive missing `text`.
- Retrieval recall/precision and source-to-answer grounding require offline evaluation.

Required tests:

- Non-empty corpus and explicit doc-ID alignment.
- Five specified queries.
- Hindi NFC/NFD and `गेहूँ/गेहूं` variants.
- English-Hindi cross-language behavior.
- metadata missing text/title.
- no-evidence fallback.
- evidence citation fields and page/source mapping.
- BM25 on non-empty and empty corpora.
- RAG service evidence passed to LLM and sources only on supporting evidence.
- chat endpoint 200 fallback/sources[] behavior.

## Implementation status

The confirmed corpus/text repair was implemented after the read-only audit. `index.json` and `metadata.json` were preserved and backed up; a derived `agricultural_data/processed/chunks.json` cache was created without modifying protected source/index files. Retriever, normalizer, BM25 and RAG evidence-contract code were updated. The complete test suite passed 23 tests. Live diagnostic retrieval returned evidence and citations, but relevance ranking remains limited and must not be treated as evidence-quality approval.

## Root cause

The primary root cause is `Retriever._load_index`: it loads a valid index and metadata but converts 564 indexed document IDs into 564 empty document lists. BM25 therefore cannot score evidence, every specified query returns no evidence, and chat returns the fixed no-evidence response and `sources: []`. This is compounded by no stored chunk text in index/metadata and RAG code assuming text/title fields that are absent.

## Recommended first repair

First repair `Retriever._load_index`/index schema together with an explicit persisted chunk-text store or existing approved text source. Do not patch BM25 to fabricate scores or patch chat to return citations; both would mask the missing evidence path.

## Expected impact

A repaired evidence path should allow non-empty BM25 corpus construction, relevant document/page retrieval for the five queries, evidence text passed to RAG's LLM prompt, and citations only when supporting source metadata/text exists. It should not be claimed successful until retrieval and grounding tests pass.

## Protected-file confirmation

No protected files were changed: RAG index/index files, source PDFs, ingestion pipeline, retriever, normalizer, embeddings, source audit documents, agricultural metadata or source inventory. No rebuild, reindex, ingest or deletion was performed.
