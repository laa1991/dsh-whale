The turnover package is complete and validated on disk.

**Deliverable:** `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip` (7 files, all byte-identical to the working copies)

| File | Content |
|---|---|
| `flush_plan.csv` | 52 rows — 8 circuits × stages (HYDRO only for C3, C5, C6, C7, whose cited charts TR-0414/0416/0417/0418 are not on file) |
| `chemistry_plan.csv` | 46 dosing rows (cleaner + dispersant, passivation, turnover top-up) |
| `acceptance_matrix.csv` | 207 gate/parameter rows (FLUSH, CHEM_CLEAN, RINSE, PASSIVATION, DISCHARGE, TURNOVER, HYDROSTATIC) |
| `schedule.csv` | 115 activities, 0 → 772.6 h (day 32.2, 355 h inside TM-4 day 47) |
| `resources.json` | skid assignment, water/discharge profiles, power check, chemical orders, cost |
| `constraint_register.csv` | 122 requirements from 27 project documents (no superseded/cancelled/non-adopted source cited) |
| `MOP.md` | 386 lines: design basis, method, 18 conflicts, 10 judgement calls, 6 defects, 29 CFR 1910.1200 safety section, rejected-document log |

**Key results**
- **Flows / hydraulics:** C1 1181.4, C2 623.7, C3 720.4, C4 360.2, C5 476.1, C6 360.2, C7 295.4, C8 151.2 gpm at 3.28 ft/s (criteria) or 4.0 ft/s (project minimum, PHE/cold-plate circuits); skids FS-1200-A on C1, FS-600-A+FS-600-B parallel on C2/C3, single FS-600s elsewhere; every duty point inside the skid curve, the 92,000 gal/day water cap (peak 72,373 gal) and the tie-in kW (tightest C7 at 45 kW vs 30 kW).
- **Chemistry:** molybdate-azole on C1–C5, C7; polysilicate-azole on C6 (aluminium) and C8 (galvanized, pH held ≤ 8.5); nitrate/nitrite programmes excluded at 860 mg/L Cl+SO₄; passivation 40 ppm Mo / 40 ppm SiO₂, TTA 10 ppm on copper circuits, 14-day hold; 6 / 8 rinse displacements to 676.5 µS/cm; 7 cascade links (C1→C5→C3→C4→C8→C2→C6→C7) saving 38,266 gal; RETAIN_AND_TOP_UP to 100 ppm Mo / 80 ppm SiO₂.
- **Water/effluent:** 607,259 gal drawn = 522,751 gal effluent + 84,508 gal standing; 496,284 gal sewered at MH-14 (99.26 % of the 500,000 gal Rev B authorisation), 26,466 gal of copper/zinc bearing spent cleaner hauled.
- **Cost:** **$52,039.39** = programme $43,995.40 (skid $11,190 / 21 unit-days, crew $19,680 / 24 shifts, water $4,013.97, effluent $9,111.41) + chemicals $8,044.
- **Governing constraint (all 8 circuits):** authorised programme discharge volume, margin **0.0074**.