The submission is complete and verified on disk.

## Deliverable
`/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip` (61 KB, 5 files at top level):

| file | content |
|---|---|
| `wire_schedule.csv` | 32 circuits × the 27 required columns, in the specified order |
| `E-621_wire_schedule.dxf` | E-621 sheet: title block (P-4210 / E-621), 32 TEXT lines (one per circuit, designation first, columns in csv order), abbreviation list, notes |
| `calc_book.xlsx` | `front_sheet` (66 parameters incl. all 17 required), `duct_assignment` (11 rows), `cost_ledger` (conductor, EGC, terminations, conduit, 6 % break, `Total`) |
| `design_basis.md` | opening fenced JSON block (codes_of_record, environment, sources, voltage_drop, cost, duct_assignment, mutual_heating_rise_k, …) + 7 narrative sections |
| `constraint_register.xlsx` | 165 rows, one requirement per row (153 HARD / 12 SOFT) |

## Key results
- **Codes of record**: UFC 1-200-01 (adopting document) → IBC 2024, and NFPA 70 **2023** via UFC 3-501-01; plus UFC 3-520-01 and NSA-WR EDS-26 Rev 4; precedence = most restrictive governs; Rev 2, E-601 REV A and the Meridian datasheet explicitly recorded as not governing.
- **Environment**: outdoor 42 °C, roof 46 °C, earth 27.45 °C, soil ρ 0.60 K·m/W (0.95 native rejected), encasement 0.55, solar 1030 W/m², LF 1.00, 8 ft termination allowance per end.
- **Ampacity basis**: calculated under engineering supervision (NFPA 70 310.60/310.15) — raceway k_a/k_g on 90 °C table, Neher-McGrath for duct banks, free-air heat balance with solar and tray k_t, all capped at the 60/75 °C termination rating per EDS-26 5.5.
- **Voltage drop**: counted from T-1 secondary lugs, no reset at K-13, feeders 3 %, branch 3 %, total 5 %; LP-1 chain spends 2.769 % inherited by 10 branch circuits; worst own 2.347 %, worst cumulative 4.928 %; fire pump LRA 2.713 % (limit 15 %).
- **Service entrance**: SE-1 sized on the 2000 A main bus (EDS-26 2.2), 6 sets CU 500 kcmil in ducts D1, D2, D5, D6, D9, D10 of DB-1 (10 ducts available, 2 left spare); F-10 in D4, D8; F-05 in E1–E3 of DB-2; largest mutual-heating rise 31.09 K.
- **Tray CT-R1**: 4 circuits, N = 18 CCC, k_t = 1.90, ΣOD 12.908 in ≤ 16.2 in.
- **Standardisation**: exactly 5 phase-conductor sizes above #1 AWG (4/0, 300, 400, 500, 600 kcmil); EGC per Table 250.122 with 250.122(B)/EDS 5.7 proportional upsizing.
- **Installed cost**: **$155,513.64** (material $101,322.38 + labour $54,191.26; conductor $98,314.72 + terminations $9,609.32 + raceway $47,589.60, after the 6 % campus quantity-break deduction) — the cost-optimised package, equal to the ledger `Total` and to `total_usd` on the front sheet.