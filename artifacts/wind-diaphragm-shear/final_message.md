**Deliverable:** `/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip` (exactly the five required files, all re-opened and verified after building).

**What is in it**

| file | content |
|---|---|
| `lateral_schedule.xlsx` | `DeckZones` 12, `ChordSchedule` 12, `Piers` 74, `ShearWalls` 72, `Diaphragm` 216, `Chords` 144, `Drift` 24, `Convergence` 3, `Cost` 18 — headings exactly as the template |
| `diaphragm_plan.dxf` | two stacked plan views (transverse W05, longitudinal W07) on the building grid in feet, layers S-DIAP-SHEAR, S-DIAP-ZONE, S-WALL-REAC, S-CHRD, S-COLL, S-ANNO-TEXT, S-GRID, ASD stated on each view, zone type / G′ / capacity / demand noted in every zone |
| `constraint_register.xlsx` | 107 rows on `Register` (document, clause, requirement, value, units, items) — every cited document is in the corpus and every cited clause string was machine-checked to occur in that document, no superseded revision or Hall B study, ≤3 clauses and ≤8 numbers per row |
| `calculations.pdf` | 9-page letter-portrait package: design basis, wind pressures, parapet/screen-wall transfer, roof-level line loads, DIAPH-MT method + mesh convergence, reactions, diaphragm shears, chord forces, shear wall loads/embeds/base/tie-downs, acceptance checks + cost, Appendix A VE-1 |
| `design_basis.md` | governing documents, both specification tables (design-basis items and governing scenario by wall line), geometry/load path, design summary, and 14 conflicts between issued documents with their resolution |

**Key results (all ASD, 0.6W)**

- Wind: V = 115 mph, RC III, Exp C, Kd = 0.85, Kzt = 1.19, Ke = 0.8670 (zg = 3,941.02 ft), q_h = 28.74 psf; wall p = q_h·Cp, parapet p = q_p·GCpn; 12 scenarios (8 azimuths + 4 torsional, e = ±0.15B).
- As-built: 240×180 ft plate less the generator-yard notch and the 40×30 ft well opening = 39,600 sf; 63 panels → 74 pier legs (one leg < 2 ft neglected); screen wall top 36.00 ft; field-cut opening S14-O1 on panel S14.
- Design: 4 deck types (D18-36/7-4, D20-36/7-4, D22-36/4-2, D22-36/4-4; Z22 G′ ×1.15), 12 chords/collectors PL3×3/8, 134 E1 embeds, 0 tie-downs (worst panel stability ratio 0.91).
- Checks: max unit shear 758.6 plf vs zone capacities (worst zone ratio 0.80), max chord force 13.10 kip vs 20.3 kip allowable, diaphragm deflection 0.5092 in vs 0.55 in, pier drift 0.0553 in vs 0.84 in, mesh convergence L2→L3 0.17 % vs 5 %, VE-1 reproduced (240 elements, 20.0 kip resultant, 10.02/9.98 reactions, 185.5 plf, 2.573 kip, 0.1668 in).
- **Installed cost $176,132** against the $310,000 cap (deck $137,152, chords $14,190, embeds $24,790).