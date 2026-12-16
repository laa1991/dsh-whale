All deliverables are complete and verified.

## Delivered

**`output/solution.py`** — self-contained script (ifcopenshell 0.8.4 + numpy only, 4 s, byte-identical on re-runs, no PNG reads; all drawing data baked in as literals). Writes the IFC4 model to `sys.argv[1]` (default `output/model.ifc`), plus `reconciliation.json` beside it.

**`output/model.ifc`** — 362 products, mm project units, placement matrices in metres, 2D profiles only: 128 `IfcFurniture/USERDEFINED/"Rack"`, 18 in-row + 4 perimeter CRAH, 6 PDU (`IfcElectricDistributionBoard`), 6 columns, 4 containment roofs + 8 doors, 79 sprinkler heads (`IfcFireSuppressionTerminal`), slabs/access floor, 16 route segments, 90 supports. Validates with `express_rules=True` — **0 statements**.

**`output/reconciliation.json`** — 20 drawing notes (all seven sheets) and how each was applied, plus achieved clearances, tiers, row extents, route lengths.

## Corrections read off the sheets this session
- **M-101 note 4**: DN100 bare OD 114.3 + 25 mm insulation, jacket to the next ASTM C585 size → **168.3 mm** is the coordinated diameter (CHW now z 2605–2773.3, R 84.15).
- **A-602/A-301**: containment roof **1400 wide** (1200 aisle + 100 overhang each side); plenum **865** with 20 clear under the panel.
- **A-601**: PDUs are **PDU-01…PDU-06**, 225 kVA, 900 front working space, facing S/N/S/N/S/N; footprints snapped so the SW corner stands in the scheduled tile (AJ05, AK10, AJ14, AK19, AJ23, AK28).
- **Row layout re-derived**: west block from x=1800, east block from **x=11400** → row ends 19200/19800/19400/19800/19200/20200. This reproduces all six A-601 FIRST/LAST TILE addresses (D05…AF05, D10…AG10, D14…AF14, D19…AG19, D23…AF23, D28…AG28) and matches the rack outlines measured on A-101.
- **F-101 note 3 / detail 2**: the two grid heads that fell inside the 1500 mm column keep-out squares are relocated to the nearest clear tile ((16500,16500)→(15900,16500), (25500,16500)→(26100,16500)), not omitted; deflector plane 3574.6 (A-301, 25.4 below soffit).

## Verification (independent checker, `ifcopenshell.geom`)
- **0 hard clashes** (>2 mm) across 362 solids; **1 connected component** per service, each reaching the west-wall entry at y = 10000.
- **Row coverage** 96–100 % (2D, ≤2500 mm across the row) by tray, busway and CHW; worst CHW→CRAH 2140.7 mm (< 2500).
- **Code**: highest overhead top 2977 (band 2600–3115), min clearance below any deflector **597.6 mm** (≥460), tray↔busway separation 3503 mm (≥300), 0 violations of the 1800 mm PDU dedicated space, heads beneath both containment roofs.
- **Lengths**: tray 60 938, busway 61 648 (under-floor plenum), CHW 88 734 → **211 320 mm total** (trimmed ~6 % from the previous 225.9 m by ending headers at x = 17 500 and the perimeter branch at 24 800 while keeping ≥96 % row coverage); 90 supports/hangers at ≤1500 mm spacing (A-602 "SUPPORT AT 1500 MAX").