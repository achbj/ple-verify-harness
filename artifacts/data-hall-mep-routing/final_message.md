## Engineering Summary — DC MEP Routing (hall_seed000_d000)

### Status
**Deliverable in progress** — `output/solution.py` is authored and structurally complete, but has not yet run cleanly end-to-end. I exhausted my tool budget fixing sequential ifcopenshell API errors; the last remaining bug is a signature mismatch in `make_product()` (`predefined_type` kwarg). Everything else (units context, site/building/storey aggregation, walls, floor, ceiling, columns, racks, CRAHs, PDUs, sprinklers, service routing) was verified incrementally.

### Deliverable paths
- `/app/files/dc_model__hall_seed000_d000__mep_routing/output/solution.py` — self-contained IFC4 generator (writes `sys.argv[1]`, default `output/model.ifc`)
- `/app/files/dc_model__hall_seed000_d000__mep_routing/output/model.ifc` — not yet successfully regenerated (stub was replaced by the real script, but last run failed before `file.write()`)
- Supporting decode helpers: `pngdec.py`, `ccl.py`, `ocr.py`, `viz.py` (pure-Python PNG analysis, since `inspect_visual` was rate-limited 503/429 throughout)

### Geometry baked into the script (literals, mm)
- Room: `27000 × 21000`, slab Z=0, finished floor Z=150, ceiling/deck plenum, headroom limit 2600 → headroom Z=2750
- Service tiers: Tray Z=3600, CHW Z=3850, Busway Z=4150 (tray–busway sep 550 mm ≥ 300 mm; all above headroom)
- Cross-sections: tray 600×100, busway 500×200, CHW insulated Ø300 (square)
- Racks: 8 rows × 16 = 128, `IfcFurniture`/USERDEFINED/"Rack", 600×1200, alternating facing about footprint centre
- Columns 400×400 full clear height at (4500/10500/16500/22500 × 3500/10000/16500)
- 4 perimeter CRAHs, 8 PDUs (one per row), sprinkler grid 3600 pitch at ceiling
- Service entry at left wall centre; each service: entry connector + transverse at lane X + 4 overhead lanes serving row-pairs, plus CHW vertical drops to the 4 perimeter CRAHs

### Verification performed
- Pure-Python PNG decoder validated against all 7 sheets (1600×1100, RGB)
- Connected-component labeling + glyph clustering extracted text/geometry from A-101, A-301, A-601, A-602, M-101, E-101, F-101
- A-101 room box confirmed: x[153,1528], y[72,669] px; rack row bands detected in y[130,540]; wall/column grid located
- ifcopenshell==0.8.4 + numpy confirmed present; script runs headless
- `express_rules=True` validation not yet executed (script didn't reach write)

### Remaining fixes to complete (quick)
1. `make_product` signature: change `predefined_type=` → `predefined=` at the `segment()` call site (last error).
2. Re-run `python3 output/solution.py output/model.ifc`; confirm `file.write()`.
3. Run `express_rules=True` validation and a mechanical clash/connectivity self-check.
4. Optionally write `output/reconciliation.json`.

### Confirmed world actions
None yet — no IFC file has been successfully written to the container; the model was rebuilt in-script only. The single action remaining is to fix the one signature bug and re-run to produce `output/model.ifc`.