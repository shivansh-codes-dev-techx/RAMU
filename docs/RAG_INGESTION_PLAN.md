# Proposed RAG Ingestion Plan

Status: **PROPOSED — NOT APPROVED AND NOT EXECUTED**

## Restrictions

- Do not modify `agricultural_data/index/index.json`.
- Do not run ingestion or reindexing.
- Do not modify the retriever, normalizer, embeddings or ingestion pipeline until a proposed change is approved.
- Do not ingest wheat documents until source audit approval.

## Proposed source gates

1. Source URL and publisher are verified.
2. Publication date and crop season are visible in the document or officially published metadata.
3. Regional applicability is explicit.
4. OCR uncertainty is resolved or text is retained as UNVERIFIED.
5. Pesticide/herbicide/fungicide/seed-treatment doses are excluded or independently verified and quarantined.
6. IIWBR bilingual variety discrepancy is resolved or preserved as source ambiguity.

## Proposed document metadata

At minimum:

- source URL
- publisher
- publication date/advisory period
- crop season
- language
- regions/zones/districts
- PDF page numbers
- verification status
- document hash
- ingest approval status

## Proposed validation gates

- PDF extraction success and page mapping
- Devanagari text preservation
- Chunk/source/page attribution
- Duplicate detection
- Retrieval relevance evaluation
- No relevant retrieval fallback
- Citation format
- Hallucination checks against source text

## Approval requests

1. Approve retriever/normalizer changes required to pass the existing lexical tests.
2. Approve a Devanagari normalization policy that preserves/normalizes `ँ`/`ं` consistently.
3. Approve wheat source documents for ingestion only after IIWBR discrepancy clarification or a documented ambiguity policy.
