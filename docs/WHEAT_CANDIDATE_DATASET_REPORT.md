# Wheat Candidate Dataset Report

## 1. Verified Ingestion-Ready Sections (Candidate Dataset)

| Source Filename | Page | Crop | Topic | Status |
| :--- | :--- | :--- | :--- | :--- |
| `CSAUAT_Kanpur_Nagar_Agricultural_Advisory_2026.pdf` | 2 | Wheat | Irrigation | VERIFIED_CURRENT |
| `CSAUAT_Kanpur_Nagar_Agricultural_Advisory_2026.pdf` | 2 | Wheat | Varieties (Late/Irrigated)| VERIFIED_CURRENT |

## 2. Quarantined Content (DO NOT INGEST)

*   All chemical pesticide/herbicide names, concentrations, and dosing tables in all PDFs (due to OCR corruption/safety risk).

## 3. Metadata Schema Recommendation

To ensure the retriever can distinguish regions and crop stages, ingestion should follow this schema:

```json
{
  "doc_id": "string",
  "crop": "string (Wheat|Paddy)",
  "region": "string (WesternUP|EasternUP|CentralUP|Bundelkhand)",
  "advisory_period": "string (YYYY-MM-DD)",
  "content_type": "string (Advisory|Policy|Reference)",
  "text": "string",
  "source_authority": "string"
}
```
*Note: The existing metadata schema must be updated to accommodate the `crop`, `region`, and `advisory_period` fields before ingestion.*
