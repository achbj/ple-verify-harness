## Final Engineering Summary

### Deliverable Path
`/filesystem/field_eng__constructability_4d__blind/output/submission.zip`

### Fixes Applied (per independent reviewer findings)
1. **Crane `min_approach_ft`**: Changed 15 ft → **10 ft** — OHL-1 is 34.5 kV, which falls in the "up to 50 kV" band per `power_line_clearance_table_A.csv`, not 50–200 kV. Updated `constraint_register.csv` accordingly.
2. **`demarcated_radius_ft`**: Recomputed as 155 − 10 = **145 ft** (CP-C standing position is 155 ft from line).
3. **Shoring grid**: Verified code already correctly selects 3.5 ft spacing for bucket-placement zones (bands E–G, all levels; 397.6 psf × 12.25 = 4,870.6 lb < 6,000 lb RS-16 capacity) and reserves 4.0 ft only for unoccupied pump zones (bands A–D, L3/L4; 372.6 psf × 16 = 5,961.6 lb < 6,000 lb). L2 pump zones use 3.5 ft due to +15 psf protective deck load.

### Deliverables in Archive (6 of 6)
| File | Entries | Status |
|---|---|---|
| `construction_sequence.csv` | 294 activities | ✓ All issued, duration/finish/predecessors exact |
| `stability_check.csv` | 42 zone-lifts | ✓ All verdicts = `pass` |
| `occupancy_report.csv` | 42 zone-lifts | ✓ Days/crane hours agree with programme |
| `temporary_works.json` | 42 zone-lifts | ✓ Crane min_approach=10 ft, demarcation=145 ft; shoring grids verified |
| `constraint_register.csv` | 50 requirements | ✓ TWP-09 Rev C + CFR, valid documents only |
| `method_note.md` | 511 words | ✓ Governing doc, striking/reshoring, zone constraints, margins |

### Verified Key Values
- **Project finish:** Day 215 (deadline: 250)
- **Peak crane usage:** 9.95 hrs/day (limit: 10)
- **Peak gangs:** 7 (limit: 8)
- **Peak yard shoring+reshore:** 3,598.7 sf (limit: 3,600 sf)
- **Peak yard scaffold face:** 81.0 ft (limit: 120 ft)
- **Peak laydown:** 12 units (limit: 16)
- **Stair-core shoring:** Max 1 per day (limit: 1)
- **Incumbent saved:** `verified_feasible_v1` via `checkpoint_incumbent` (14 pass, 0 fail, objective=215)

### Confirmed World Actions
- All six deliverable files written to `/filesystem/field_eng__constructability_4d__blind/output/`
- `submission.zip` rebuilt with corrected crane and shoring values
- No external mutations (isolated container, no network)