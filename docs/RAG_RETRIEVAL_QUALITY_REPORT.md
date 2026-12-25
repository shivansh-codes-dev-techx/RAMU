# RAG RETRIEVAL QUALITY REPORT

**Date:** 2026-12-24
**Verdict:** FAIL

## 1. Test Methodology
The retrieval quality was tested using 8 queries covering wheat and rice cultivation, including specific questions about varieties, timing, and regional applicability, in both Hindi and English. Retrieval was performed using the current `Retriever` class based on BM25 scoring over cached chunk text.

## 2. Retrieval Results

| Query | Top-1 Crop | Topic Relevance | Verdict |
| :--- | :--- | :--- | :--- |
| गेहूँ की पहली सिंचाई कब करनी चाहिए? | Rice | None (Rice doc) | FAIL |
| धान की पत्तियाँ पीली क्यों हो रही हैं? | Rice | Topic Mismatch | FAIL |
| गेहूँ की देर से बुवाई के लिए कौन-सी किस्में? | Rice | None (Rice doc) | FAIL |
| Western UP में गेहूँ की किस्में? | Rice | None (Rice doc) | FAIL |
| गेहूँ में पीले रतुआ की पहचान? | Rice | None (Rice doc) | FAIL |
| First irrigation timing for wheat? | Rice | Topic Mismatch | FAIL |
| धान की खेती में सिंचाई? | Rice | Topic Match | PASS |
| गेहूँ में सिंचाई और खाद? | Rice | Topic Mismatch | FAIL |

## 3. Findings

1.  **Extreme Crop Bias**: The retrieval engine heavily biases towards the `CRRI_Technology-Bulletin_No-251.pdf` (paddy/rice) document, even when the query is specifically about wheat.
2.  **Lexical Overpowering**: Generic terms (e.g., "सिंचाई" - irrigation, "बुवाई" - sowing, "खाद" - fertilizer) are present in the paddy documents. Since the wheat documents have not been successfully ingested into the index, the BM25 algorithm ranks paddy documents as the "best" available match.
3.  **Missing Metadata/Filtering**: The `Retriever` does not currently filter by crop or region. The index appears to contain almost exclusively paddy-related data in its top BM25 ranks because the wheat documents, while physically present in `agricultural_data/raw/`, were not part of the active index build.

## 4. Changes Made
None. Based on the instructions, no modifications were made to the RAG index, ingestion pipeline, or metadata.

## 5. Conclusion
The retrieval engine is fundamentally broken for wheat cultivation because the wheat PDFs are not indexed. Even if they were indexed, the lack of crop-specific metadata filtering means generic queries will continue to return irrelevant or mismatched results.

Retrieval is **not ready** for agricultural answer validation.
