# Wheat Source Verification Report

**Audit Status:** SOURCE REVIEWED — NOT YET APPROVED FOR RAG INGESTION

## 1. Verified Fact Summary (2026 Season)

| Fact | Content | Source |
| :--- | :--- | :--- |
| **Variety (Late, Irrigated)** | Malviya-234, U.P.-2338, K.-7903, K.-1902, K.-9533, ND-2643, H.P.-1744, N.W.-1014, U.P.-2425, D.B.W.-14, P.B.W.-524, N.W.-510, N.W.-1076 | CSAUAT Kanpur (p. 2) |
| **First Irrigation** | 20–25 days after sowing (CRI stage: 28-30 days) | CSAUAT Kanpur (p. 2) |
| **Regional Applicability** | Kanpur-Nagar District & surrounding areas | CSAUAT Kanpur (p. 1) |

*   **Discrepancy Note:** The IIWBR 2026 English advisory provided was blank upon extraction. The Hindi equivalent was also blank. Reliance is placed exclusively on the `CSAUAT_Kanpur_Nagar_Agricultural_Advisory_2026.pdf` for current 2026 recommendations.
*   **Variety Discrepancy:** The IIWBR documents were empty, so the previously noted `HD3118HI1563` merge issue could not be re-verified.

## 2. Geographical Applicability & Regional Limitations

*   **Kanpur-Nagar Advisory:** Highly specific to Kanpur district. Do not apply directly to Western UP (e.g., Meerut, Saharanpur) or Bundelkhand (e.g., Jhansi), as climate and soil conditions differ significantly.
*   **Western UP:** Missing localized 2026 advisories from SVPUAT (Meerut).

## 3. Missing Evidence (Gap Analysis)

To establish a production-quality knowledge base for the *entire* state of Uttar Pradesh:

1.  **Western UP:** Need specific 2026 advisories from SVPUAT Meerut.
2.  **Bundelkhand/Jhansi:** Need specific advisories for the drier Bundelkhand region.
3.  **Disease Management:** The OCR-derived pesticide data is quarantined. Verified, non-OCR pesticide/herbicide dose tables for 2026 are required.
4.  **IIWBR Advisories:** The IIWBR 2026 PDF files are blank/unreadable; need to re-source these files.

## 4. Final Readiness Verdict

**VERDICT: NOT READY**

**Justification:** The primary ICAR-IIWBR advisories (2026) are unreadable. Only the Kanpur-specific advisory is usable. Ingesting Kanpur-centric data for the entire state of UP would violate the requirement to distinguish regional recommendations.

**Next Steps:**
1.  Re-source the IIWBR 2026 PDF files (English and Hindi).
2.  Obtain regional advisories from SVPUAT Meerut (Western UP) and Bundelkhand.
3.  Verify OCR extraction quality for pesticide/herbicide sections before any future consideration for ingestion (quarantine remains in place).
