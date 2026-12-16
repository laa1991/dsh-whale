**Delivered:** `/filesystem/field_eng__constructability_4d__blind/output/submission.zip` (six files, loose copies alongside).

| File | Content |
|---|---|
| `construction_sequence.csv` | all 294 issued activities, 42 zone-lifts × 7, issued ids/durations, `finish = start + duration`, days 0–208, plus geometry workspace volumes |
| `stability_check.csv` | 42 rows, `temporary_bracing`, demand recomputed from the governing clause, verdict `pass` |
| `occupancy_report.csv` | 42 rows, days derived from my own programme, `crane_hours_total` = issued sum, laydown units from the zone schedule |
| `temporary_works.json` | designer, drawing reference, 42 zone-lifts with shoring / reshore / scaffold / bracing / crane |
| `constraint_register.csv` | 135 requirements — every one of the 31 TWP-09 rev C parameters (name, clause, value, unit) plus the adopted CFR clauses and the catalogue values they pull in |
| `method_note.md` | ~1,290 words: governing-document hierarchy, striking/reshoring method, zone-by-zone governing constraint, margins, CC BY 4.0 attribution |

**Key engineering results**

- **Governing set:** TWP-09 rev C (rev B, rev A baseline and MS-14 are not in force — none of their values used); issued activity-list durations govern where rev A disagrees.
- **Shoring:** SP-16 posts throughout (required extension 13.83 ft rules SP-13 out) at 3.5 ft where the design load is 387.6 psf (L2 bands A–C, protective deck) or 397.6 psf (bands E–G), and 4.0 ft at 372.6 psf — the widest grid each post will legally carry.
- **Striking/reshoring:** early-strike age with reshoring everywhere (7 d M40-PUMP, 4 d M50-HE); RS-16 at 8 ft centres installed at strike start and removed at pour + 28 days. Carrying forms to 28 days would not fit the 3600 sf yard stock.
- **Scaffold:** SF-3 for light/medium duty, SF-5 for heavy duty (4 × 1750 lb per bay defeats SF-3 planking); 42 in guardrails, 12 in front-edge gap, ties at 13.0/32.5/52.0 ft (SF-3) and 19.5/45.5 ft (SF-5), two tie columns per face, rest platforms above 35 ft.
- **Crane:** Option (3) of 1926.1408(a)(2), Table A 10 ft approach for the 34.5 kV line, demarcated radius 145 ft, radii 43–82 ft, rated capacity ≥ 14,898 lb vs a heaviest pick of 13,674 lb.
- **Programme (re-simulated against the site model):** peak soffit 3500/3600 sf, scaffold face 104/120 ft, crane 8.29/10 h, laydown 15/16, 7/8 gangs, one stair-core zone shored at a time, one zone-lift at a time per zone, completion day 208 ≤ 250. My own re-simulation verifier (independent recomputation from the corpus) reports **0 errors**.