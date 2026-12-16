Final deliverable is written and verified.

## What I delivered

`/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip` — 5 files:

| File | Content |
|---|---|
| `takeoff.csv` | 17 type marks (15 with instances + R8, F6 at 0) |
| `locations.csv` | 116 rows, one per sheet × bay × type × condition; sums exactly to the takeoff |
| `bom.csv` | 90 rows = 73 attribution rows (28 type/condition pairs) + 17 `(PURCHASE)/(STOCK)` rows |
| `register.csv` | 23 clause rows (E-01 … E-22) with document, clause, value, method |
| `basis.md` | full basis of estimate (conventions, sheets, governing issue, unresolved symbols, condition split, assemblies + clauses, spare/carton method, totals) |

## Key results

- **233 devices** = 199 drawn symbols + 34 devices required by keyed notes (the plans carry no labels/quotes, so every count is a symbol census on the E-001 legend).
- **Takeoff:** D1 27, F1 12, F2 4, F3 3, F4 6, F5 30, J1 39, P1 7, R1 51, R2 8, R3 8, R4 6, R5 20, R6 4, R7 8; **R8 0, F6 0** (legend entries with no instance).
- **Keynotes (C5):** `<1>` 8 × F1 (4 structural-column bays × N/S walls), `<4>` **4 × F1** (re-read of the A-102 door schedule: D-01, D-02, D-04, D-05 are EGRESS = YES, D-03 = NO — this corrected an earlier miscount of 3), `<2>` 16 × R5 (16 CRAH units, A-601), `<3>` 6 × R7 (6 PDUs, A-601).
- **Governing issue:** ADD-02 (2026-08-07) over E-201 (plotted 2026-07-27) — 4 R1 deleted, 2 R2 added in the clouded south-west bay A1.
- **Conditions** split per E-002-first precedence, then DAMP (A-102 hatch), then nearest A-102 wall centreline (P2 = DRY-MASONRY, P1 = DRY-STUD, P3 = RATED-2HR); keynote devices take the wall the note names.
- **Basket total (attribution rows) $18,224.53;** purchase value of the carton/5 %-spare buy rows $20,352.72; firestop pads 35 (one per RATED-2HR device).
- **Unresolved (C3, zero quantity, listed with sheet + grid bay):** structural columns, CRAH outlines, PDU outlines, server cabinets, section bubbles, north arrows/keynote markers/revision clouds. No while-in-use hood exists in the catalogue → stated in the basis, no line carried.