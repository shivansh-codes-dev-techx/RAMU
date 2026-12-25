# Wheat Ingestion Readiness Report

**Status:** PENDING — SOURCE PREPARATION

This report evaluates the readiness of collected wheat-cultivation documents for future inclusion in RAMU's knowledge base.

## 1. Source Inventory

| Filename | Type | Authority | Applicability |
| :--- | :--- | :--- | :--- |
| `CSAUAT_Kanpur_Nagar_Agricultural_Advisory_2026.pdf` | Advisory | CSAUAT | Central/East UP |
| `ICAR_Crop_Cultivars.pdf` | Reference | ICAR | NWPZ/NEPZ/CZ |
| `ICAR_IIWBR_Advisory_Dec_2024.pdf` | Advisory | ICAR-IIWBR | Zonal (Historical) |
| `ICAR_Rabi_Advisory.pdf` | Advisory | ICAR | Zonal (Historical) |
| `IIWBR_English_Wheat_Advisory_16-31_Dec_2026.pdf` | Advisory | ICAR-IIWBR | Zonal (Current) |
| `IIWBR_Hindi_Wheat_Advisory_1-15_Dec_2026.pdf` | Advisory | ICAR-IIWBR | Zonal (Current) |
| `UP_Department_Agriculture_Rabi_Aabhiyan_2022-23.pdf` | Policy | UP Govt | UP State |

## 2. Document Extraction & Suitability

| Source | Extraction Quality | Classification | Notes |
| :--- | :--- | :--- | :--- |
| `IIWBR_Hindi_Wheat_Advisory_1-15_Dec_2026.pdf` | High (OCR) | CURRENT AND SUITABLE | Primary source for current practices. |
| `CSAUAT_Kanpur_Nagar_Agricultural_Advisory_2026.pdf` | Med-High | CURRENT AND SUITABLE | Key local source for Central/East UP. |
| `ICAR_Crop_Cultivars.pdf` | High | HISTORICAL CONTEXT ONLY | Valid for variety history; not for current sowing dates. |
| `ICAR_IIWBR_Advisory_Dec_2024.pdf` | High | HISTORICAL CONTEXT ONLY | Superseded by 2026 advisories. |
| `UP_Department_Agriculture_Rabi_Aabhiyan_2022-23.pdf` | Med | HISTORICAL CONTEXT ONLY | Useful for policy context; dated practices. |
| Pesticide Dosing Tables (All) | Low (OCR) | QUARANTINED | Must NEVER be ingested. |

## 3. Coverage Analysis

| Topic | Coverage | Status |
| :--- | :--- | :--- |
| Sowing & Varieties | Good | High confidence using 2026 advisories. |
| Irrigation | Good | High confidence using 2026 advisories. |
| Fertilizer | Good | High confidence using 2026 advisories. |
| Diseases/Pests | Partial | Need verified non-OCR dosing tables. |
| Regional (Western UP) | Moderate | Need more SVPUAT specific docs. |
| Regional (Eastern UP) | Good | CSAUAT/ANDUAT docs are strong. |

## 4. Ingestion Readiness Verdict

**VERDICT: NOT READY**

While current, verified 2026–27 sources are available, the knowledge base requires:
1.  **Manual Verification:** Extraction of the 2026 advisories requires human validation of the OCR'd text to ensure absolutely no corruption of dosage values.
2.  **Quarantining:** Strict filtering logic to ensure pesticides/herbicide OCR content is never processed.
3.  **Regional Gap Filling:** Additional authoritative sources for Western UP specific to SVPUAT (Meerut) to balance the currently Eastern-UP-centric advisory set.

**Action Plan:** Do not initiate ingestion. Prioritize verified extraction of 2026 documents and gap-filling for Western UP.
