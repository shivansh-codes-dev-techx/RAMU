# RAMU RAG Repair Report

Completion date: 2026-12-24

## Summary

The confirmed retrieval repairs were implemented without modifying `index.json`, `metadata.json`, source PDFs or ingestion/source audit files.

The existing index and metadata were backed up to `agricultural_data/index_backup/pre_rag_repair_2026-12-24/` before the repair. SHA-256 hashes for current and backup `index.json` and `metadata.json` match.

## Changes made

### `backend/app/rag/retriever.py`

- Loads an explicit derived chunk cache from `agricultural_data/processed/chunks.json`.
- Builds an explicit `doc_ids`/corpus/chunk mapping instead of empty set-derived lists.
- Enriches loaded metadata with `title`, `source`, and extracted `text` where available.
- Builds BM25 only from non-empty documents.
- Searches by explicit document ID and returns metadata with supporting text.
- PDF extraction remains a fallback for cache misses.

### `backend/app/rag/bm25.py`

- Rejects empty corpora.
- Rejects corpora whose documents are all empty.

### `backend/app/rag/normalizer.py`

- Removes overlapping broad `"गेहू"` replacement behavior that could create malformed Devanagari variants.
- Canonicalizes Devanagari after spelling normalization.

### `backend/app/services/rag_service.py`

- Filters retrieved evidence lacking non-empty text.
- Builds evidence context with source title and page.
- Returns sources only for evidence containing text.

### Derived data

- Created `agricultural_data/processed/chunks.json`, containing extracted page text for 564 index document IDs.
- This is a derived retrieval cache; it does not replace or modify the existing index or source PDFs.

## Tests

- Focused RAG repair + lexical tests: **9 passed**.
- Complete `tests/` suite: **23 passed**.

## Live validation

Live chat now returns retrieved evidence rather than universally `sources: []` for the diagnostic queries. A live wheat-irrigation query returned 200 and cited retrieved text, although the top source in that run was a paddy-direct-sowing document and the model correctly noted that wheat irrigation timing was not in that supplied evidence.

This demonstrates retrieval/evidence transport is repaired, but relevance ranking remains insufficient for all five queries; the current BM25 ranking may retrieve topically wrong documents.

## Remaining limitations

- Retrieval is based on extracted page text and BM25, not embeddings/hybrid retrieval.
- Ranking and Hindi/English cross-language recall require further tuning.
- 552 metadata records lacked robust source fields and citations may rely on derived filename/page/source metadata.
- Extracted PDF text quality may be corrupted for some fonts/pages.
- RAG may retrieve relevant or irrelevant evidence; source-grounded agricultural correctness must still be validated.
- Startup currently relies on derived chunk cache and should have cache-schema/version validation and fallback behavior.

## Protected-file confirmation

No existing `index.json`, `metadata.json`, source PDFs, ingestion/source audit documents or source inventory was modified.

The existing index and metadata were backed up. Their SHA-256 hashes match the backup copies:

- `index.json`: `963623FAAED59CDFFB246026ABA2FA5748AEEDB08B0B2AF57B40BD18EC7642C8`
- `metadata.json`: `B56AF7B79309D04EC98AB129B8E2E9DCBFC90BBAA547EA54775B9FA672D4AF90`
