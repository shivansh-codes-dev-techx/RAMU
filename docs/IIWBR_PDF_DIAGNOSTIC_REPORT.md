# IIWBR PDF Diagnostic Report

## 1. File Inspection

| Filename | File Size | Page Count | Extraction Result |
| :--- | :--- | :--- | :--- |
| `IIWBR_English_Wheat_Advisory_16-31_Dec_2026.pdf` | ~1.4 MB | 3 | Image-only or corrupted/empty text layer. |
| `IIWBR_Hindi_Wheat_Advisory_1-15_Dec_2026.pdf` | ~1.1 MB | 3 | Image-only or corrupted/empty text layer. |

## 2. Integrity Findings
Both IIWBR PDFs appear to be either scanned image documents without an underlying text layer, or the text layer is corrupted and unrecognizable by `pypdf`. They currently provide no usable content for RAG ingestion.

## 3. Recovery Strategy
*   **Recommendation:** Do not use the existing files for ingestion. 
*   **Action Required:** Re-source these documents from the official website and perform verified OCR (with Hindi-capable engine for the Hindi advisory) before any further consideration.
*   **Status:** QUARANTINED (Cannot be ingested as is).
