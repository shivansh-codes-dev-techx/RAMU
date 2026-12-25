# RAG Crop and Region Filtering Design

## 1. Problem Statement
The current retrieval system relies on BM25 over extracted PDF text. Because generic agricultural terms (e.g., "irrigation", "sowing") appear in all crop documents, the retrieval engine cannot distinguish between crops (wheat vs. paddy) or regions (Kanpur vs. Western UP), leading to irrelevant results.

## 2. Metadata Schema
To support crop and region-aware filtering, we propose extending the existing metadata schema.

### Proposed Fields
*   `crop`: `wheat`, `rice`, `maize`, `sugarcane`, `potato`, `mustard`
*   `region`: `WesternUP`, `EasternUP`, `CentralUP`, `Bundelkhand`, `Unknown`
*   `advisory_period`: `YYYY-MM` (e.g., `2026-12`)
*   `valid_from`: `YYYY-MM-DD`
*   `valid_until`: `YYYY-MM-DD`
*   `source_status`: `VERIFIED_CURRENT`, `VERIFIED_HISTORICAL`, `QUARANTINED`

### Backward Compatibility
The `Retriever` class will continue to load existing `metadata.json` files. If a new field is missing, it will default to `null` or a safe placeholder (e.g., `Unknown` for region/crop).

## 3. Filtering Strategy
The `Retriever.search` method will be updated to accept optional filters:
*   `filter_crop: Optional[str]`
*   `filter_region: Optional[str]`
*   `filter_status: Optional[str]` (default to `VERIFIED_CURRENT`)

### Implementation Logic
1.  **Normalization:** The `Retriever` will map incoming query terms to potential crops/regions if identified (e.g., "गेहूँ" -> `crop="wheat"`).
2.  **Filtering:** Before BM25 scoring, the retriever will iterate over `self.corpus_doc_ids` and check if the associated metadata matches the `filter_crop` and `filter_region` constraints.
3.  **BM25 Scoring:** Scoring will only occur on the filtered subset of documents.
4.  **Fallback:** If filtering results in zero documents, the retriever will not silently broaden the search; it will return an empty list, and the `RAGService` will handle it as an "insufficient evidence" case.

## 4. Safety Considerations
*   Generic terms will no longer be allowed to promote unrelated documents if a specific crop filter is applied.
*   Pesticide/herbicide chunks tagged as `QUARANTINED` will be excluded from all retrieval paths by default.
*   This design ensures no production index modification is required to *test* the logic; we will implement and test this filtering logic in an isolated branch.
