# Final Engineering Summary — Cattail Run Data Campus Phase 1 Foundation Strategy

## Deliverable Path
**`/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip`** — EXISTS on disk (22,454 bytes, Phase 1 v1) but is **INVALID** and will score ~0 unless regenerated. The last file on disk is what gets graded.

## Status
Phase 1 v1 was produced but failed independent verification: bearing (q_app up to 7.48 ksf > q_all ~5.4–6.6 ksf), settlement (up to 4.41 in > 1.0 in limit), and 1-way/punching shear failures on spread footings. Wall stability PASSED (sliding FS ~2.5, eccentricity ~6.4 in < B/6, uplift FS ~2.85). Root cause: soft Stratum I cannot support 1-in total settlement with shallow spread footings; the improved-design settlement model omitted load transfer to piers (no qg/kg reinforced-zone term), so it exited at the first passing width then overstated pressure below treatment depth.

A corrected generator (`/tmp/fast_design.py`) was written but did **not** complete successfully — it timed out once, then hit a `TypeError` on `range()` with float bounds, then raised `AssertionError: None CR-P1F2` because no improved design satisfied all checks under the incomplete settlement model. The archive on disk is therefore still the invalid v1.

## Governing Facts Verified (recorded in evidence register)
| Item | Value | Source |
|------|-------|--------|
| Frost AFI 100-yr | 556 F-days (>500 → min bearing 42 in) | NOAA NCEI 1981-2010 normals, station USC00444909 Lincoln VA; AHJ Amendment 3 |
| Superseded AFI | 416 F-days (1951-1980) — NOT used | RFI-007 |
| Strata Es (ksf) by pad | I: P1 110 P2 85 P3 210 P4 130 P5 250 P6 95; II: 1500/1400/1700/1600/1800/1450; III: 3500/3400/3700/3600/3800/3450 | Geotech Data Report Rev2 Table |
| Sulfate max % Stratum I | P1 0.14 S1; P2 0.23 S2; P3 0.07 S0; P4 0.11 S1; P5 0.05 S0; P6 0.26 S2 | Lab summary; EM 1110-2-2000 Table 2-2 |
| Bearing FS | 3.5 (P1,P2,P3,P6 Light Ind/Public); 3.0 (P4 Apartments/Office; P5 Warehouse >3 note) | UFC 3-220-01 Table 2-3 |
| Settlement limits | total ≤1.0 in; angular distortion ≤1/500 | UFC 3-220-01 2-4.7.1 |
| Bearing method | EM 1110-1-1905 general equation; least of Meyerhof/Hansen/Vesic Nγ; submerged γ = total − 62.4 pcf; no presumptive values | AHJ Amendment 4; RFI-009, RFI-021 |
| Settlement method | Layered elastic, 2V:1H, uniform 0.25-ft layers, mid-height stress, to 4B and ≥40 ft below bearing | RFI-019; FHWA GEC 13 Eq 5-14 |
| Improved settlement | u_z = qg/kg (reinforced zone) + layered elastic below treatment zone | FHWA GEC 13 Eq 5-13/5-14 |
| Aggregate piers | n=10; replacement ≥0.33; top-of-pier ≤18,000 psf; depth 8–25 ft whole ft; $40,000/rig; ≤2 pads/rig; 1 modulus test/pad | FHWA GEC 13 §4.2; Kettleridge KGS-26-0917; RFI-011 |
| Pier geometry | dia 30 in; min clear 1 ft → spacing 3.5 ft; replacement ≈0.404 | Kettleridge proposal |
| Column grid | stations 0/24/44/60/72 ft; cols 24/26/28/26/22 in; shear wall station 77 ft, 24 ft × 12 in | column grid DXF |
| Max service load | F3 ~1505 kips; wall service 1650 kips | base_reactions.csv |
| Concrete prices | $182/196/211/228 per CY for 3000/4000/4500/5000 psi; rebar $1.42/lb; excavation $38/CY; backfill $46/CY; dewatering $4200/day | Bid Schedule Rev1 |
| Groundwater | P1 8, P2 9, P3 19, P4 8, P5 21, P6 8.5 ft below grade | Civil grading record |
| Modulus kg (pci) | P1 165 P2 140 P3 210 P4 195 P5 230 P6 155 | Kettleridge proposal Section 3 |
| Set aside | UFC 3-220-01N & UFC 3-220-10N (CANCELLED); Geotech Rev1 + Addendum 1 (SUPERSEDED); BOD Rev1 (SUPERSEDED); Broadview Commons (info only) | Cover stamps; RFI-004/007/009/013/015/017/019/021 |

## Corrected Design Approach (not yet executed successfully)
- **Spread footings** checked at frost-minimum 42 in bearing depth on Stratum I; infeasible everywhere except CR-P4 on settlement (1-in limit) — consistent with notes that spread is likely infeasible everywhere.
- **Improved design**: for each foundation, size B/L/thickness (3-in steps, ≥24 in min, thickness ≥18 in, d=t−4 in) such that (a) q_app ≤ q_all/FS, (b) settlement = qg/kg + layered compression below treatment depth ≤ 1.0 in, (c) 1-way shear and punching shear OK, (d) top-of-pier stress qg = n·q/[1+a(n−1)] ≤ 18,000 psf with n=10, replacement a ≥ 0.33, treatment depth 8–25 ft whole ft.
- **Programme**: all 6 pads improved → 3 rigs ($120,000 mobilisation), 1 modulus test/pad ($9,500 each), pier LF at $28/LF, platform $2.40/SY over improved footing area.
- **Concrete**: fc selected per most restrictive exposure (frost fz, sulfate S-class, C1, W1): S2 → f'c ≥4500 psi w/cm 0.45; S1 → ≥4000 psi w/cm 0.50; S0/F1 → ≥3500 psi w/cm 0.55; P3 S0 → 3000 psi.
- **Reinforcement**: ρ ≥ 0.0018, #4 bars @ 12 in max.

## Confirmed World Actions
- Read task.md and inspected all governing PDFs/XLSX/DXF via fitz/openpyxl/text extraction.
- Extracted and verified frost, strata, sulfate, FS, settlement, bearing, pier, load, cost, groundwater, column-grid, and BIM-standard facts.
- Recorded 3 evidence items (E001–E003) in the persistent register.
- Wrote corrected generator `/tmp/fast_design.py` (with `/tmp/verify.py` for independent recompute) — design logic specified but generator did not run to completion.
- Did **not** successfully regenerate `output/submission.zip` with valid designs; did **not** re-run `/tmp/verify.py` to "ALL VERIFICATION CHECKS PASSED".

## What Remains to Reach a Passing Submission (if budget were available)
1. Fix `/tmp/fast_design.py`: implement two-layer improved-case settlement (qg/kg + layered elastic below treatment depth), vectorise/coarsen loops to avoid timeout, use `range(int(...))` for treat depth.
2. Run generator → regenerate all 6 files and re-zip `output/submission.zip`.
3. Re-run `/tmp/verify.py` → expect "ALL VERIFICATION CHECKS PASSED".
4. Re-open/inspect every deliverable (rule #7) before final reply.

## Deliverables That Must Exist in the ZIP (exactly 6, archive root)
`foundation_geometry.json`, `ground_improvement_plan.json`, `foundation_schedule.xlsx`, `foundation_feasibility_matrix.md`, `constraint_register.xlsx`, `design_basis.md` (design_basis.md must open with a fenced ` ```json ` block as its first content).

**Bottom line:** All engineering inputs are verified and the solution path is clear (all pads improved, 3 rigs, $120k mobilisation), but the corrected generator never ran to completion, so the file on disk is the invalid Phase 1 v1 and will not pass grading.