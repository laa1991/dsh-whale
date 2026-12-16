The submission package is complete, consistent and rebuildable.

## Delivered

**`/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip`** (zip root = `conveyance_study.xlsx` + `conveyance_study_report.md`; loose copies also in `output/`), built by `work/content.py` from the document data layer (`work/data.py`, `engine.py`, `designs.py`, `stage1.py`, `assemble.py`, `report.py`), with self-checks `work/verify.py` (geometry, 0 violations) and `work/qa.py` (formula/roll-up/take-off cross-checks, 0 mismatches).

**Workbook** — all 11 template sheets, template headers in row 1: Items (7), Segments (36), Structures (25), Pulls (26), Alternatives (34 = 7 items × 5 site types, C05 × 4), Takeoff (599 lines), LaborRates (9), EquipmentRates (10), Markups (9 params + WD), Register (44), Findings (11). `Alternatives!K:U` and `LaborRates!G` are live formulas on the row inputs and the Markups cells.

## Key results (recommended designs, RFP 01 11 00 Amd 0002 estimating basis)

| Item | Type | Cable / sets | Amp/set | Design A | Length ft | Total project cost | $/LF |
|---|---|---|---|---|---|---|---|
| C01 | CEDB | 500 kcmil ×2 | 331.6 | 640 | 910 | $345,613 | 379.79 |
| C02 | CEDB | 500 kcmil ×2 | 331.6 | 560 | 1,230 | $454,387 | 369.42 |
| C03 | CEDB | 350 kcmil ×1 | 410.1 | 400 | 540 | $109,875 | 203.47 |
| C04 | CEDB | 250 kcmil ×1 | 330.5 | 60 | 1,350 | $340,183 | 251.99 |
| C05 | RMC (2 × 5 in RGS) | 250 kcmil ×2 | 160.0 | 200 | 400 | $210,481 | 526.20 |
| C06 | OH (1/0 ACSR + 250 kcmil risers) | 250 kcmil ×1 | 196.0 | 40 | 1,970 | $191,074 | 96.99 |
| C07 | CEDB | 250 kcmil ×1 | 330.5 | 120 | 780 | $215,766 | 276.62 |

Total of the seven recommended designs **$1,867,380**; markups JOOH 9.5 %, HOOH 4.5 % of direct + JOOH, profit 7.949 %, bond 1.219 % effective (Sierra Surety graduated schedule, 15-month surcharge, on the recommended designs), escalation 1.019387, contingency 5 %, SIOH 5.7 %, area cost factor 1.0 (Government template 1.16 not applied, F-003), WD CA20260022 Mod 5.

Admissibility: only CEDB is permitted for the six site items except C06 (IEDS 4.2; IEDS 4.1 excludes OH inside the industrial area except for C06, whose 1,585 ft OH span is the predominant method and 20 % underground risers); C05 is RMC only (trays excluded by the 14 in / 16 in ceilings in COR-1D / MR-2, EMT excluded by UFGS 26 20 00 3.1.6.7 for >600 V). Recommended = cheapest permitted type in every case (C06 OH $191 k vs CEDB $427 k).

Design highlights: EB-20 PVC encased ductbanks with 1 spare duct (3 ducts for 2 sets), 18 in cover (24 in under the CUP-1 yard, reinforced), HDD bores under Mission Dr (84 in, below W-12) and channel DC-1 (120 in), manholes 6×8×7 ft with trench shields, C06 on seven poles (two 50 ft at the road crossing, two dead-end riser poles with guys, 2 manholes for UFC 3-550-01 3-11.6 clearances), C05 RMC with a pull box at 180° of bends, and a pulling calculation for all 26 pulls (max tension 1,453 lb vs 3,000–6,000 lb allowable, max sidewall 118 lb/ft vs 600 lb/ft, jam ratios 3.21–3.79, fill ≤ 29 %). Register and findings capture the criteria applied (including the E-001 560 A vs PDA 640 A conflict, stale WD Mod 2, W-12 depth 56 in vs 72 in, template ACF 1.16, tree T-208 not on C-101, CUP-1 manhole-clearance geometry).