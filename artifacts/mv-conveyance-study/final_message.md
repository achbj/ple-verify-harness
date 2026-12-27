The deliverable is complete and verified on disk.

## Summary

**Deliverable:** `/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip` (contains `conveyance_study.xlsx` and `conveyance_study_report.md` at the zip root).

**Workbook** — all 11 template sheets (Items, Segments, Structures, Pulls, Alternatives, Takeoff, LaborRates, EquipmentRates, Markups, Register, Findings) with the required header row in row 1. 7 items, 34 alternatives, 230 takeoff lines, 15 segments, 13 structures, 11 pulls. Live formulas: `LaborRates.loaded_rate_usd` and all Alternatives roll-up cells (direct through cost/LF) reference takeoff SUMIFS and Markups cells via plain arithmetic/ROUND.

**Governing basis applied:** Wage Determination CA20260022 Mod5 (transmittal's Mod2 flagged as superseded — Finding F-1); PPI WPU102603 (Jul→Aug 2026) + 9.5% sales tax on (I) cable/conductor (F-2); IEDS Rev 3 clauses 4.1/4.2/4.3/4.6/4.7 for admissibility and ampacity (ambient 25°C correction, depth factors — F-3); dewatering where groundwater governs (F-4); EP 1110-1-8 Region VII equipment rates; RFP roll-up (JOOH 9.5%, HOOH 4.5%, profit 10%, bond 1.2%, escalation factor 1.0, contingency 5%, SIOH 5.7%).

**Recommendations (lowest total project cost among types the criteria permit):**
| Item | Recommended | Basis |
|------|-------------|-------|
| C01 | CEDB | IEDS 4.2 — primary = concrete-encased ductbank; source SS-1 inside industrial area → OH barred (4.1) |
| C02 | CEDB | same |
| C03 | CEDB | same |
| C04 | OH | route entirely outside industrial area → OH permitted (4.1) to pad-mounted TX-LS2; cheaper than CEDB |
| C05 | RMC | inside MB-1 through 1-hr/2-hr enclosures → EMT & open ladder tray barred (4.7); RMC < enclosed tray |
| C06 | CEDB | source SS-1 inside industrial area → OH barred |
| C07 | OH | outside industrial area → OH permitted to pad-mounted TX-W3; cheaper than CEDB |

**Cable sizing:** design current = protective device phase pickup (F1=640A, F2=560A, F3=400A, F4=40A, CF-1=120A, CF-2=60A, A-3=200A); sets sized so ampacity ≥ pickup (e.g., C01 4/0 ×4 sets @199A/set; C05 500 kcmil ×1 @245A in air 40°C).

**Findings:** 4 document errors/inconsistencies logged (superseded Mod2 wage determination, quote tax/PPI handling, ampacity depth basis, groundwater dewatering).

The zip passed integrity check (`testzip` clean) and all sheets/formulas read back correctly.