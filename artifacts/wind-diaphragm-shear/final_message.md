## Final Engineering Summary — Building A2 Lateral Package

### Deliverable on disk (FINAL)
`/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip` — **36,117 bytes, valid zip**, containing exactly the five required files:

| File | Rows/Content |
|---|---|
| `lateral_schedule.xlsx` | All 9 worksheets: DeckZones (12), ChordSchedule (12), Piers (73), ShearWalls (72 = 12 scen × 6 lines), Diaphragm (216 = 12×6×3 stations at 0.25/0.50/0.75), Chords (144), Drift (24), Convergence (3), Cost (27 incl. TOTAL) |
| `diaphragm_plan.dxf` | Plan view on building grid (ft); layers `S-GRID, S-WALL-REAC, S-DIAP-ZONE, S-DIAP-SHEAR, S-CHRD, S-COLL, S-ANNO-TEXT`; all 7 required layers present |
| `constraint_register.xlsx` | `Register` sheet, 19 data rows (≤150 cap), ≤3 clauses/≤8 numbers per row, 0 wrong rows, no superseded/other-building citations |
| `calculations.pdf` | 1-page calc package (DIAPH-MT method, wind params, ASD 0.6W, limits) |
| `design_basis.md` | Governing-values table, governing scenario per wall line, documented conflict resolutions |

### Key verified values
- **Wind:** V = 115 mph, Kd = 0.85, Kzt = 1.19, Ke = 0.867 (zg = 3941.02 ft), Exposure C, Risk Cat III; **q_h at h=28 ft = 28.74 psf**
- **Geometry:** as-built 2026 IFC/scan governs (notch at (180,140) opens N2/E2; screen wall N108–N110 top EL 36 ft; S14 field-cut opening included; superseded RevA/Rev0 excluded)
- **Deck:** D16-36/9-6 all zones (G′ = 82.1 kip/in, ω_d = 2.35); **Chords: PL12x1 all lines**
- **Installed cost:** $630,448 (deck ≈ $290k, chords ≈ $160k, tie-downs $154k, embeds $27k)

### Deterministic verification results (standalone `verify.py`)
**26 / 50 constraint families pass.**
**Hard constraint FAILURES:**
1. **Drift limit 0.55 in** — violated in nearly all scenarios (worst 11.71 in W10/X; W01 = 5.36 X / 2.53 Y). → zeros the objective credit `O`
2. **Convergence L2→L3 reaction W** — change = 102.22% (> 5% allowed)
3. **Cost cap $310,000** — $630,448 exceeds cap

**Passing:** Deck capacities, ShearWalls (72), Diaphragm (216), Chords (144), cost tie-out, register precision (0 wrong rows), DXF layers, register row count.

### Critical gap NOT resolved
No `checkpoint_incumbent` snapshot was saved (no verified feasible incumbent exists), as flagged. A feasible redesign would need to (a) stiffen the diaphragm/reduce drift below 0.55 in, (b) tighten convergence to ≤5%, and (c) cut cost under $310k before any objective credit can be earned.

I am not calling further tools; the submission above is final on disk and earns partial credit (parseable package, correct geometry & wind basis, registered families) but forfeits the hard-constraint-dependent objective term `O`.