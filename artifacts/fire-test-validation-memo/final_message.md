The deliverable is complete and verified. Here is my summary.

## Deliverable

**`/app/files/output/E119_validation_memo_20251010.docx`** — Word memo (valid .docx, 6 tables, all figures cross-checked against the file server), dated 10/10/2025, from Gordon Selby PE to the reviewing engineer, cc'ing Buckhalter and Rennert.

## Key verified results

| Quantity | Value | Basis |
|---|---|---|
| Assembly in run vs certified | **Same assembly — OAS-WUI-01_revC** | Matches Ironwood IWFPE-CERT-25-0374 §1.2 / Red Butte RBFMT-25-0918 §2 item-for-item (50/205/50 mm, siliceous, 3.8 mm ties at 600 mm o.c., 25 mm embedment, open air); meshed 10/09/2025 07:14 MST, before Buckhalter's revD transmittal (16:12 MST). revD is **outside** the certification (deviation clause) |
| Governing criterion | Single-point unexposed-face rise ≤ 181 °C above 21.0 °C ambient (= 202.0 °C absolute); earlier of two criteria governs | E119 as applied by Red Butte §§1–2 |
| Time reached — test | **118 min** (TC-6, over steel tie course; nine-TC mean ≈ 96 °C rise at that time) | RBFMT-25-0918 §5.2–5.3 |
| Time reached — run | **131 min** crossing time (202.1 °C ≥ 202.0 °C; 200.5 °C at 130 min) | E119 companion sim CSV |
| Experimental value adopted | **D = 118 min** | Certified test of record |
| Bianca's 129 min figure | **Not admissible as D** (VP rev2 §6: no lab reissued report, no calibration certificate, no supersession statement); using it would wrongly give E = +2 min | Rennert e-mail 10/09/2025 + burn_data CSV |
| Model error | **E = S − D = +13 min** (non-conservative direction) | 131 − 118 min |
| Acceptance criterion | **|E| ≤ 11.8 min** (10 % of D) → **not met** (fails by 1.2 min) | VP rev2 §5 |
| Validation uncertainty | **u_val = ±9 min** (RSS of 4, 6, 5 = ±8.77 min) → **exceeded** (13 > 9, by 4 min) → model error, actionable finding | VP rev2 §4–§5 |
| Largest prediction clearing criterion | **129.8 min** (largest whole-minute: 129 min); clearing both screens: **127 min** | 1.1 × 118 min; D + u_val |
| Section 7 stub | **S = 131 min stands; implied "validated" verdict withdrawn** | — |
| Criterion separation | Test 45 min (163 − 118) vs run 46 min (177 − 131) → within 1 min; Bianca's revised test separation would be 34 min (12 min off) | — |
| Governing point above nine-point mean at governance | Test **85 °C** (181 − 96) vs run **91 °C** (202.1 − 110.9) → run ~6 °C (~7 %) higher | — |
| Model diagnosis | Tie-bridge mechanism captured; uniform +13 min thermal-inertia bias; rework belongs in conjugate E119 thermal-model inputs (k(T), boundary history, emissivity, tie contact resistance, tie refinement per Modeling Std §6) — **not started** (no E119 rerun logged) | — |
| Wildfire claim | Establishes E119 fidelity only; **not** wildfire survivability or the "more fire-resistant than wood-frame" headline; gap closes only via 10/27/2025 Red Butte confirmatory test, reported as S, D, E = S − D, u_val with units — never yes/no | VP rev2 §7; Ironwood §5.2 |
| Bianca's figure effect on rating | If ever substantiated (reissued Red Butte report + new Ironwood cert): 129 min clears the 120-min 2-hour rung by 9 min → could support 2-hour rating. Only Ironwood (Marla Kettering PE AZ #45106) may act; CFDME stamp stays: "CFD thermal analysis only. Fire-resistance rating certified separately by others." | Ironwood §3–§4 |
| Checklist disposition | **Close items 6 & 7**; items 2, 3, 4, 5, 9 stay open; item 10 (sign-off) held; item 8 remains closed (Ironwood memo now cited) | CFDME-2025-041 peer-review checklist |

A short, client-ready paragraph for Bianca today is included in the memo (Section 14): the simulation cannot be described as "validated against the certified test"; the 1-hour Ironwood rating stands; her 129 min figure cannot be used unless Red Butte reissues and Ironwood re-certifies; the 10/27/2025 confirmatory window is the wildfire step.

No new runs or tests were performed; no other files on the server were changed.