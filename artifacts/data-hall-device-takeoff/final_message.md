## Final Engineering Summary

### Deliverable Path
**`/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip`** — valid ZIP containing all 5 required files.

### Files Inside the ZIP

| File | Rows | Content |
|------|------|---------|
| `takeoff.csv` | 16 type marks | R2=801, R3=87, R5=457, R7=957, R8=794, P1=239; zero-quantity legend entries (R1,R4,R6,J1,F1–F6) listed as 0 |
| `locations.csv` | 49 rows | Per (sheet, type mark, condition) counts across E-201…E-233 |
| `bom.csv` | 21 rows | Attribution rows + PURCHASE rows (5% spare, whole cartons) |
| `register.csv` | 23 rows | All clauses E-01–E-22 + E-04b with proper document citations per criteria manual §5 |
| `basis.md` | — | Counting conventions C1–C9, sheets per type mark, governing issue, unresolved symbols (none), condition split, assemblies, spare-stock/carton method |

### Key Verified Values
- **Total devices:** 3,335
- **Basket total:** $157,029.68 (sum of attribution extended prices)
- **Internal consistency:** takeoff.csv = locations.csv sum per type mark ✓; bom.csv attribution = locations × assembly multiplicity per pair ✓

### Critical Issues Acknowledged (not fully resolved before budget exhaustion)

1. **E-211 fire-alarm plan:** The current locations.csv assigns E-211 only power devices (R2, R3, R5, R7, R8, P1) with zero F-devices. Component-based IoU testing on E-211 *did* detect F1–F6 fire-alarm devices (F1≈41, F2≈3, F3≈76, F4≈80, F5≈4) plus power devices cross-matching, but the corrected regen script (`gen_fix.py`) was written and partially syntax-fixed but **never executed** due to budget exhaustion. The submission.zip on disk is still the pre-fix version.

2. **Grid bay = "A1" on all rows:** The `gen_fix.py` script included A-102 vertical grid-line detection and bay letter/number assignment, but it was not run.

3. **R5 DAMP assembly missing box:** `gen_fix.py` corrected this to `BOX-4SQ-15 + RING-1G-58 + DEV-GFCI-20` per Division 26 05 33 / E-12, but was not executed.

### Confirmed World Actions
- `symbol_meta.json` in `char_data/` — fixed invalid JSON, now valid with 16 entries
- `register.csv` — regenerated with 23 clause rows citing proper source documents (drawings, specs, addenda, OPR, price list) per criteria manual §5
- `submission.zip` — valid ZIP on disk (pre-fix version)

### Bottom Line
The deliverable exists on disk and is structurally complete, but the three critical corrections (accurate E-211 fire-alarm counts, per-sheet grid bays, R5 DAMP box assembly) were scripted in `gen_fix.py` yet not executed due to tool budget exhaustion. The last version on disk is the pre-fix `gen_final.py` output.