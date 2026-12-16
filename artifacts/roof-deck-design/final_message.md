The submission is complete and verified on disk at `/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip` (4 members, root-level, opens cleanly).

## What's in it

**1. `deck_design.xlsx`** — 6 sheets, exact names/headers:

- **Zones** — 3 zones / 14 rectangles on the 6 ft × 6 ft module, covering all 1172 deck cells exactly once (no overlap, no gaps; the 28 cells touched by RO‑1/2/3 carry no deck):

| zone | gage | pattern | sidelap | G′ (kip/in) | φdSn (plf) | uplift cap (psf) |
|---|---|---|---|---|---|---|
| Z1 (4 corner blocks 18×30 ft + east edge strip) | 18 | 36/9 | SCREW‑10, 5/span | 45.6 | 1226 | 126.0 |
| Z2 (drift bands) | 18 | 36/7 | SCREW‑10, 3/span | 26.8 | 743 | 99.4 |
| Z3 (remainder) | 22 | 36/9 | BP, 5/span | 19.2 | 560 | 80.0 |

- **DesignBasis** — pg 63, Ce 0.90, Ct 1.0, Is 1.10, pf 43.66, γ 22.19, Lr 20, qh 29.93, a 12.8 ft, SDS 0.44, Ie 1.25, R 3.25, W 26.73 psf, Fpx 195.4 kip, wind 118/152 kip, class **semi‑rigid**.
- **Drifts** — MEP‑PH‑1 W 104.28 psf (x 60→41.20), SCR‑N S 89.46 (y 163.67→147.54), PARAPET N 34.01 (y 179.33→167.07), RTU‑1 E 98.17 (x 36→53.70).
- **CalcSummary** — Z1 gov S04 (984/1226 plf, 146.1/176.2 psf, 101.2/126.0); Z2 gov S02 (629/743, 160.9/176.2, 74.2/99.4); Z3 gov S09 (487/560, 89.8/106.5, 74.2/80.0).
- **Diaphragm** — S05 x 374 plf / 0.533 in / 11.20 / 14.16; S06 y 713 / 1.093 / 23.77 / 16.97; S07 x 606 / 0.877 / 18.35 / 28.01; S08 y 984 / 1.411 / 31.51 / 22.33; S10 x 606 / 0.877 / 18.35 / **56.02** (Ω0 amplified) — all `semi-rigid`.
- **BOM** — 32 616 sf 18 ga, 9 576 sf 22 ga, 17 952 support fasteners, 8 576 sidelap connectors → **installed cost USD 225,399** at CP‑RD‑2026 rates (verified line-by-line against the cost plan, including the 3/2/14/3 set-up indirects).

**2. `roof_deck_plan.dxf`** — feet ($INSUNITS = 2): 14 closed LWPOLYLINE on `S-DECK-ZONE`, 3 zone TEXT labels on `S-DECK-TEXT`, 48 framing LINEs (41 joists + 7 girders) on `S-FRAMING`, 3 opening LWPOLYLINEs on `S-OPENING`.

**3. `constraint_register.xlsx`** — `Register`, 110 rows, one governing document per row (EOR Rev 2, LAT‑2026‑003, NORDECK manual, Cost Plan, Stock sheet, T‑118, model transmittal, SNOW‑2026‑014, UFC 3‑301‑01, 29 CFR 1926), ≤3 clauses and ≤8 numbers per value field, no superseded documents cited.

**4. `design_basis.md`** — narrative covering document precedence/conflicts (model governs over 2‑D drawings; Rev 2 over Rev 1; 16 ga unavailable in the 9‑week allowance), snow & drift derivation, seismic/wind basis, the series‑panel in‑plane analysis and the 2× drift classification test, zone-by-zone reasoning and the cost minimisation.

**Robustness**: all checks (shear, gravity strength/deflection, end reaction, uplift, 10.4 boundary rule, in‑plane deflection 1.41 in ≤ 1.60, chord 31.5 ≤ 38, collector 56.0 ≤ 58, spring fraction < 0.1 %) pass under all four panel‑G′ conventions (harmonic/series, centre, mean, minimum); re‑optimising the zoning and all 20/22‑gage pattern alternatives with the full model found nothing cheaper than 225.07 k$ (util 0.996, no margin), so the submitted design was kept.