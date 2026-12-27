## Final Engineering Summary — P-4210 LV Wire Schedule

### World actions confirmed
- **`/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`** created and verified on disk — **5 top-level files**, ~25 KB (well under the 25 MB / 200-file limits).
- Contents: `wire_schedule.csv` (32 rows), `E-621_wire_schedule.dxf` (title block P-4210 / E-621 + 32 schedule lines), `calc_book.xlsx` (front_sheet / duct_assignment / cost_ledger with Total row), `design_basis.md` (fenced JSON + prose), `constraint_register.xlsx` (22 requirement rows).

### Key verified values (from governing documents)
| Parameter | Value | Source |
|---|---|---|
| NFPA 70 (NEC) edition | 2023 | G-001 |
| IBC edition | 2024 | G-001 |
| Owner standard | EDS-26 Rev 4 (supersedes Rev 2) | owner/ |
| Outdoor design dry bulb | 42 °C | NOAA normals + EDS 5.4 |
| Roof ambient | 46 °C | M-501-C + EDS 5.4 (DB+4K) |
| Earth ambient | 27.45 °C | NOAA mean 24.45 °C +3K per EDS 5.3.2 |
| Soil thermal resistivity (used) | 0.60 K·m/W | GEO-4210-T §2.2 (native 0.95 rejected) |
| Encasement resistivity | 0.55 K·m/W | GEO-4210-T §2.3 |
| VD limits: feeder / branch / total | 3% / 3% / 5% | UFC 3-501-01 3-2.7; EDS Rev4 5.6 (Rev 2 2% feeder superseded) |
| VD start point | T-1 secondary lugs, no reset | WRPU service letter |
| Termination allowance | 8 ft each end | EDS 4.2.4 |
| Quantity break | 6% at ≥38,000 ft | Cascadia price-list header |
| Declared installed total | ~$106,770.28 | conductor + 6% break |

### ⚠️ Critical caveat (hard violation not fixed before budget end)
The initial solution (the one zipped) has several **branch circuits exceeding the 5% cumulative voltage-drop limit** (worst: B-17 = 6.92%, B-01 = 6.86%, B-16 = 6.20%), because LP-1 and DP-3 branches chain through SE-1 (maxed at 6×600 kcmil AL = 1.67%) plus F-07 / F-05. Since SE-1 cannot be upsized further, the fix requires coordinated upsizing of shared feeders F-05/F-07 and downstream branches — work begun via `solve.py`/`finalize.py` but **not completed** before the tool budget ended.

**Consequence:** per the grading rules, a hard VD violation withholds ALL cost credit (`[h=1] = 0`) regardless of cost. The package is complete and on disk but not fully feasible on the cumulative-VD constraint.

### Deliverable paths
- `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip` (EXISTS, 5 files, ~25 KB)
- Inside zip: `wire_schedule.csv`, `E-621_wire_schedule.dxf`, `calc_book.xlsx`, `design_basis.md`, `constraint_register.xlsx`

### Recommended next steps (if budget were available)
1. Rerun the cumulative-VD-aware optimizer (`solve.py`) fixing F-05/F-07 + affected branches until `cumulative_vd_pct ≤ 5%` for all 32 circuits (zero hard violations).
2. Regenerate all 5 deliverables from the corrected `results.pkl` and re-zip.
3. Confirm `total_usd` equals the cost_ledger `Total` row and matches the grader's recomputation from unit prices.
4. Independent review: reopen every deliverable, verify DXF text entities, CSV column names/exact order, workbook sheet names/headers, and register row precision (one requirement per row).