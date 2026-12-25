# Wheat 2026-27 Source Inventory

**Scope:** Official-government/university wheat cultivation sources for Uttar Pradesh, with priority on 2026-27 Rabi materials.

**Audit date:** 2026-12-24

## Executive conclusion

Three official 2026 PDFs were verified and downloaded:

- one English ICAR-IIWBR advisory;
- one Hindi ICAR-IIWBR advisory; and
- one CSAUAT Kanpur district agromet advisory.

No verified 2026-27 wheat package of practices specific to CSAUAT, ANDUAT, SVPUAT or the UP Department of Agriculture was identified beyond the CSAUAT district advisory. Search-result text/snippets were not treated as verified evidence.

No RAG index, ingestion, retrieval, normalizer, embeddings or ingestion-code changes were made.

## Current 2026-27 documents

| Filename | Publisher | Source URL | Publication date | Season | Language | Regional coverage | Status |
|---|---|---|---|---|---|---|---|
| `IIWBR_English_Wheat_Advisory_16-31_Dec_2026.pdf` | ICAR-Indian Institute of Wheat and Barley Research (IIWBR), Karnal | https://iiwbr.org.in/wp-content/uploads/2026/12/Final-english-advisory-16-31-Dec-2026.pdf | Visible: Major advisory (Dec 16-31, 2026) | 2026-27 | English | India, with zone tables including NWPZ/NEPZ/CZ and explicit Uttar Pradesh zones | Official PDF verified; relevant pages visually inspected |
| `IIWBR_Hindi_Wheat_Advisory_1-15_Dec_2026.pdf` | ICAR-IIWBR, Karnal | https://iiwbr.org.in/wp-content/uploads/2026/12/Advisory-Hindi-1-15-Dec-2026.pdf | Visible: प्रमुख सलाह (1-15 दिसंबर, 2026) | 2026-27 | Hindi | India/zone advisory with NWPZ/NEPZ/CZ table | Official PDF verified; relevant pages visually inspected |
| `CSAUAT_Kanpur_Nagar_Agricultural_Advisory_2026.pdf` | Chandra Shekhar Azad University of Agriculture & Technology, Kanpur | https://amfu.csauk.ac.in/pdfs/KANPUR-NAGAR.pdf | Visible: 2026-12-22 | 2026-27 Rabi period implied; exact bulletin season label not stated | English | Kanpur Nagar district, Uttar Pradesh | Official PDF verified; district agromet bulletin, not a full wheat package of practices |

## IIWBR English advisory extracted findings

The PDF was visually inspected at rendered page images and page references below are PDF pages.

### Varieties and regional applicability

- **NWPZ:** PBW752, PBW771, DBW173, JKW261, HD3428, HD3059, HI1621. NWPZ is described as Punjab, Haryana, Rajasthan and western Uttar Pradesh. Page 1.
- **NEPZ:** DBW316, PBW833, DBW107, `HD3118HI1563`, HI1621. NEPZ is described as East UP, Bihar, Bengal and Jharkhand. Page 1.
- **CZ:** GW556, CG1029, MP3336. Page 1; OCR layout may require visual confirmation of names.
- Very late varieties: HD3271, HI1621, WR544 for all zones after December 25. Page 1.
- Visual inspection confirms the English source itself prints `HD3118HI1563` with no separator visible in the NEPZ row. Page 1.
- Regional caution: the advisory says to select a variety suited to late planting and avoid varieties from other zones. Page 1.

### Sowing, seed rate and fertilizer

- Sowing time depends on harvesting of the previous crop. Page 2.
- Zone-wise irrigated late-sown wheat seed rate: 125 kg/ha in NWPZ and NEPZ. The table OCR also shows 125 kg/ha for CZ and PZ. Page 2.
- Fertilizer table OCR:
  - NWPZ/NEPZ: 120:60:40 kg NPK/ha.
  - CZ/PZ: 90:60:40 kg NPK/ha.
  - One-third N and full P & K at sowing; remaining N in two equal splits at first and second irrigation. Page 2.
- Nitrogen application should be completed up to 40-45 days after sowing. Page 1; repeated on page 2.

### Irrigation and crop management

- First irrigation after 20-25 days after sowing. Page 2.
- Apply urea just before irrigation. Page 2.
- For late sowing, sowing time depends on previous-crop harvesting. Page 2.
- Advisory cautions: monitor weather before irrigation; avoid irrigation under rain forecast; use residues appropriately rather than burning; conservation-tillage top dressing should be just before irrigation. Page 1.
- Yellowing guidance includes possible excessive irrigation, nutrient immobilization from residue incorporation, N/S/Mg deficiency or fog; exact deficiency remediation and any chemical directions require document-visual verification before use. Page 2.

## IIWBR Hindi advisory and bilingual comparison

The Hindi PDF was visually inspected on pages 1-2. Page 1 is legible. Page 2 is legible for sowing/fertilizer/irrigation text and includes chemical-dose text that remains quarantined.

### Comparison/verification issues

- English page 1 visibly prints `HD3118HI1563` with no separator.
- Hindi page 1 visibly lists `HD 3118`, `HD 1563`, `HI 1621` as separate entries (rendered in Devanagari). This is a documented bilingual discrepancy; it is not a basis for silently correcting the English PDF.
- Hindi page 2 visually matches the English table's 125 kg/ha seed rate and 120:60:40 / 90:60:40 NPK patterns for the displayed zone groups.
- Hindi page 2 visibly includes 20-25 days for first irrigation.
- Page 3 was not visually rendered in the visual-inspection pass and remains UNVERIFIED for its full text.

## CSAUAT Kanpur advisory extracted findings

The PDF is a district agromet bulletin, not a package of practices.

- Bulletin date: 2026-12-22. Page 1.
- For Kanpur Nagar, page 1 advises completing wheat/chickpea/lentil/vegetable sowing with seed treatment and pre-sowing irrigation if moisture is low.
- Wheat crop stage: tillering. Page 2.
- Wheat first irrigation text is visually: 20-25 days after sowing and 28-30 days after sowing in the grassland (Crown root Initiation stage) context. This appears to refer to two contexts in the same sentence rather than a confirmed contradiction. Page 2.
- Page 2 recommends late-sown irrigated wheat varieties: Malviya-234, U.P.-2338, K.-7903, K.-1902, K.-9533, ND-2643, H.P.-1744, N.W.-1014, U.P.-2425, D.B.W.-14, P.B.W.-524, N.W.-510 and N.W.-1076. It says sowing of any one variety at proper moisture.
- Page 2 gives weed-management chemical instructions. These are quarantined below and are not approved or converted into farmer-facing RAMU advice.
- No seed-rate or fertilizer recommendation for wheat was identified in the extracted text. Page 2.
- Regional coverage is Kanpur Nagar district only. NWPZ/NEPZ/CZ zone mapping is not established by this bulletin.

## Quarantined chemical-dose content

OCR-derived or bulletin-extracted pesticide/herbicide/fungicide/seed-treatment doses must remain quarantine data only.

### IIWBR English PDF

- Weed-management and rust/pest-control doses appear on pages 2-3. Examples include herbicide, fungicide and insecticide products/doses, but these extracts are OCR-derived and have not been visually re-verified. They are not approved for farmer-facing RAMU advice.
- Page 3 also contains seed-treatment and foliar-spray doses. Exact product names, concentrations and units require document/label verification.

### CSAUAT Kanpur PDF

- Page 2 contains weed-management chemical instructions, including sulfosulfuron and metribuzin amounts, and other pesticide instructions for mustard/pea/chickpea/potato/vegetables.
- These are not approved for farmer-facing RAMU advice; crop, stage, units and product details require official-document/label verification.

## Historical documents (separated)

| Filename | Publisher | Date | Status |
|---|---|---|---|
| `UP_Department_Agriculture_Rabi_Aabhiyan_2022-23.pdf` | Uttar Pradesh Department of Agriculture | 2022-23 | Historical; not current guidance |
| `ICAR_IIWBR_Advisory_Dec_2024.pdf` | ICAR-IIWBR | December 2024; crop season 2024-25 | Historical; not current guidance |
| `ICAR_Crop_Cultivars.pdf` | ICAR | 2022 in existing project audit | Historical/existing source; source URL and exact publication metadata unresolved |
| `ICAR_Rabi_Advisory.pdf` | ICAR | 2021 in existing project audit | Historical/existing source; source URL and exact publication metadata unresolved |

Existing PDFs were preserved without modification.

## Official-source search continuation

Official hosts checked:

- CSAUAT: https://csauk.ac.in
- CSAUAT AMFU: https://amfu.csauk.ac.in
- ANDUAT: https://nduat.org
- SVPUAT: https://www.svpuat.edu.in
- UP Department of Agriculture: https://agriculture.up.gov.in

No verified 2026-27 wheat package of practices PDF was identified for CSAUAT, ANDUAT, SVPUAT or UP Department of Agriculture. The CSAUAT Kanpur district agromet bulletin is current 2026 guidance but is not a package of practices.

## Unresolved verification issues

1. IIWBR English/Hindi discrepancy: English page 1 prints `HD3118HI1563` as merged; Hindi page 1 visually separates HD 3118, HD 1563 and HI 1621. Source correction requires IIWBR clarification; no corrected list is inferred.
2. IIWBR English page 1 `GW556CG1029` spacing/layout should be visually confirmed against source; it is recorded as printed in source but exact boundary remains unresolved.
3. IIWBR Hindi page 3 was not included in the visual-inspection pass and remains UNVERIFIED.
4. CSAUAT bulletin p.2 presents 20-25 days for wheat and 28-30 days in the grassland/crown-root-initiation context; exact intended crop/context split needs source clarification.
5. CSAUAT bulletin provides district-level varieties but no wheat seed-rate/fertilizer recommendation in extracted text.
6. No 2026-27 CSAUAT, ANDUAT, SVPUAT or UP Department wheat package-of-practices PDF was verified.
7. Historical UP 2022-23 PDF exact publication date and OCR status remain unresolved.

Pesticide, herbicide, fungicide and seed-treatment doses are intentionally excluded from farmer-facing recommendation content; OCR-derived doses remain quarantined pending official-document and label verification.
