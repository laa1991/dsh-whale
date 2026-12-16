The deliverables are complete and validated. Final summary:

## Delivered: `output/submission.zip` (8 files, flat at zip root)

| File | Content |
|---|---|
| `CT_SCHEDULE_{CUP,ANNEX,LAB}.dxf` | Layers `M-CTWR-SCHD` (`<TAG> <KEY> <VALUE>` TEXT: 11 cell keys per cell + 14 `PLANT` keys), `M-CTWR-PLAN` (one closed LWPOLYLINE per cell, M-401 Rev C plan feet), `G-TBLK` (title block, **REVISION C**) |
| `CT_CALC_{CUP,ANNEX,LAB}.xlsx` | `DesignPoint`, `OffDesign` (180 bins, hours = 8760, all 17 required columns numeric + 7 extra), `WaterBalance`, `Energy`, `LifeCycleCost` |
| `constraint_register.csv` | 144 rows, `id,document,clause,requirement,value,items_bound`; only adopted documents cited (DC-02 Rev 3, EC-01, UFM 3-230-13, PBS-P100, UFC 3-410-01, WT-01, UT-01, PW-LTR-014/019, RFI-031/034, Section 23 65 00, VD-01…VD-05, Rev C drawings, EnergyPlus, 10 CFR 431/436, NIST HB 135), superseded/cancelled items named only as set-aside |
| `design_basis.md` | governing documents, 3 `CONFLICT` lines, 3 `GOVERNING CONSTRAINT` lines, weather/evaporation basis, method per calculation, margins and judgement calls |

## Selected plants

| | CUP | ANNEX | LAB |
|---|---|---|---|
| cell / count | CTX-0600-S × 4 | CTX-0600-S × 4 | CTX-0900-H × 3 |
| design flow (gpm) | 1800 | 1800 | 2025 |
| design WB / CWSDESIGN (°F) | 80.0 / 90.25 | 80.0 / 90.50 | 80.0 / 88.25 |
| achieved CWS / approach / range (°F) | 85.36 / 5.36 / 12.66 | 85.69 / 5.69 / 13.68 | 85.99 / 5.99 / 14.60 |
| CWSMIN / reset offset (°F) | 60 / 10.25 | 75 / 10.50 | 55 / 8.25 |
| COC / allowable | 4.13 / 4.142 | 3.99 / 4.001 | 3.86 / 3.879 |
| annual makeup (kgal) | 6 835 | 10 302 | 12 170 |
| peak coincident kW / MCC spare kW | 510.6 / 528.0 | 567.8 / 590.0 | 632.4 / 641.1 |
| LCC / basic-design LCC (USD) | 5 447 890 / 5 764 725 | 7 424 388 / 7 748 290 | 7 440 015 / 7 904 993 |
| **net savings (USD)** | **316 835** | **323 903** | **464 978** |

`GOVERNING CONSTRAINT`: CUP = structural capacity (0.0250), ANNEX = electrical capacity (0.0377), LAB = electrical capacity (0.0137). Conflicts: UFC 3-410-01 ¶2-4.2.4 over PBS-P100 ¶5.3.1; UFM 3-230-13 (2026) over UFC 3-230-13 (2023); M-401 Rev C over Rev B. Evaporation declared **SATURATED-EXIT** in both DXF and workbook; design WB basis 1.0 % + 5 °F = 80.0 °F (failure case 0.4 % + 5 °F = 81.0 °F), 99.6 % DB 114.0 °F → no basin heater.