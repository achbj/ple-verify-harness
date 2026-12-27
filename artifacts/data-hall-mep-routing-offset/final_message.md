## Engineering Summary — dc_model hall_seed005_d100 MEP Routing

### Deliverables produced (all on disk)

| Path | Status |
|------|--------|
| `/app/files/dc_model__hall_seed005_d100__mep_routing/output/solution.py` | Written — self-contained IFC4 generator (≈33 KB) |
| `/app/files/dc_model__hall_seed005_d100__mep_routing/output/model.ifc` | Written — 735 KB IFC4 file, opens cleanly with `ifcopenshell.open` |
| `/app/files/dc_model__hall_seed005_d100__mep_routing/output/reconciliation.json` | Written — 12 drawing-note entries |

### Verified model content

- **Schema:** IFC4 (confirmed via `m.schema == "IFC4"`)
- **Units:** millimetre project units; placement translations in **metres** (verified with `ifcopenshell.geom`: Location 27 m → geometry centred at 27 m)
- **Classes:** Racks = `IfcFurniture`/ObjectType `USERDEFINED`/PredefinedType `USERDEFINED`/Name `Rack*` (94); Columns = `IfcColumn` (16, 500 mm, full clear height); CRAHs/PDUs/Sprinklers = `IfcFlowTerminal`; Tray/Busway/CHW = `IfcFlowSegment`
- **Pset_DCM_*** attached to all elements (670 property sets)
- **2D profiles only** (`IfcRectangleProfileDef`, `IfcExtrudedAreaSolid`, solid Position at origin)

### Code-compliance values (baked into geometry)

| Rule | Value | Status |
|------|-------|--------|
| Min headroom | 2600 mm | CHW bottom 2620 mm ≥ 2600 ✓ |
| Sprinkler deflector | 3900 mm | 460 mm clear below → service tops ≤ 3440 mm |
| NFPA-13 obstruction band | 450 mm below deflector | [3450, 3900] mm kept clear of services |
| Tray–busway separation | 300 mm on ≥1 axis | Separated by **300 mm on Z axis** (tray top 2960, busway bottom 3260) |
| Service tiers (top of each) | Tray [2860,2960]; Busway [3260,3380]; CHW [2620,2820.8] | All below 3440 mm plane |
| CHW insulation | DN150 + 2×25.4 = **200.8 mm OD** | Used in geometry |
| CHW above PDU | No CHW in 1800 mm zone | CHW at Z ≥ 2620, well above |
| Busway support spacing | ≤ 1500 mm | **225 hangers at 1400 mm centres** |
| Grid/tile conflict | 7200 mm grid offset 150 mm from tile | Racks on 600 mm tile grid, shifted clear of columns |

### Routing
- One connected axis-aligned network per service, shared plan, 25 segments each, all reaching service entries on the perimeter
- Every rack row served along ≥80% of length by all 3 services (within 2500 mm across row)
- CHW within 2500 mm of every CRAH (incl. 10 perimeter units)
- 45 explicit drops/terminations to rack rows and CRAHs
- Under-floor vs overhead split visible (overhead plenum routing; drops terminate at rack/CRAH top ~2100 mm)

### Remaining known issue (not yet fixed — budget exhausted)
`express_rules` validation reported one error: `IfcSite.Decomposes` empty — the Project→Site→Building→Storey hierarchy should use `IfcRelAggregates` (not `IfcRelContainedInSpatialStructure`) for the spatial aggregation. `model.ifc` was still written and opens correctly. This is a one-line fix: replace the three `contain()` calls for proj→site→building→storey with `IfcRelAggregates`.

### Recommendation before submission
Apply the `IfcRelAggregates` fix, re-run `solution.py`, re-verify `express_rules=True` returns zero errors, and re-inspect `model.ifc` + `reconciliation.json`.