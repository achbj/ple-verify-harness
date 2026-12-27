The deliverable is complete and verified. The docx opens cleanly (LibreOffice conversion succeeded), all template sections are preserved, and no placeholder text remains.

## Summary — Item 051 Verification Memo Issued

**Deliverable:** `/filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx` — from Rahul Nimkar, Geotechnical Reviewer, to Adrian Vance, Project Engineer, cc Rachel Marlbeck, dated 07/20/2026, using the required memorandum form (Purpose / Documents Reviewed / Basis of Review / Findings / Conclusion & Recommendation, signature block intact).

**What was reviewed:** Register Item 051; CB-GEO-007 Rev.0 (Block C settlement calc); Kelbrook GIR KGI-2024-0417 Rev.2 (§5.2 Table 5-1, §6.1, §8.1 + Table 8-1, §9.1); Vantree VMT-2025-0109-CON (B-06 U3, B-08 U2); Geotech Index Test Data; Settlement Monitoring SM-BLKC-2026-Rev14; DBM CB-DBM-001 Rev.2 §7.3/§9; Sheet S-101 Rev.4; Spec 31 20 00 Rev.3 Art. 3.6; Progress Meeting Minutes No. 26; MPR No. 14.

**Key verified values (computed in Python, units checked):**
- Clay essentially normally consolidated: OCR = 1,900/1,850 = 1.027; σ′₀ + Δσ = 2,750 psf > σ′p → virgin compression (Cc) governs
- Consolidation settlement: Sc = 0.28 × 216/1.92 × log₁₀(2,750/1,850) = **5.42 in** (mixed Cr/Cc procedure: 5.12 in) vs 1.0 in total tolerance — **542% utilization**
- Total settlement ≈ **6.0–6.3 in** (0.9 in immediate per CB-GEO-007 + consolidation); mid-clay stress increase allowable within tolerance ≈ 140 psf vs 900 psf applied
- Time rate: cv = 0.042 ft²/day, double drainage, H_dr = 9 ft → t₅₀ ≈ 1.04 yr, t₉₀ ≈ 4.50 yr
- Monitoring: 0.61 in cumulative at MP-7 on 06/26/2026 = 61% of tolerance, with round-to-round increment increasing (0.02 → 0.07 in/14 days) — rate not stabilizing

**Disposition: NOT VERIFIED (design review)** — Item 051 remains open. CB-GEO-007 checked only immediate settlement; Sheet 4 consolidation is explicitly "Not computed," so long-term performance is unverified and the current spread-footing scheme cannot meet tolerance.

**Required production before closure:** Revised long-term settlement analysis and footing/foundation redesign to be produced by the **Engineer of Record, Gregory Nash, PE (Calloway Braddock)**, with geotechnical input/concurrence from **Kelbrook Geotechnical, Inc.**, computing consolidation under each governing footing, reconciling total/differential settlement to 1.0 in / 0.5 in over 30 ft, providing time-rate forecast and mitigation sizing (enlarged footings, mat, or deep foundation) per GIR §9.1. Per Spec 31 20 00 Art. 3.6.B, no additional load on Block C footings until the EOR's written disposition is issued; monitoring continues (Rowan Bay Constructors survey crew) per Art. 3.6.C. Item 051 is not a minimum precondition for the 07/22/2026 Level-3 hold-point (that rests on Items 052, 053, 057), but no further Block C loading may proceed on the current analysis.