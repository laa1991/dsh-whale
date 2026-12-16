The submission is complete and current on disk.

## Delivered

`/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip` (55.9 kB, exactly six files at archive root):

1. **`foundation_geometry.json`** — 6 pads × 6 foundations (36 units) with B/L/t on the 3-in grid, one bearing elevation per pad, bearing stratum I everywhere, fc/w-cm from the exposure classes, pier fields (zeros on the two spread pads), q_net / q_allow_net / settlement, governing constraint, and sliding_fs / eccentricity_in / uplift_fs on each shear wall.
2. **`ground_improvement_plan.json`** — n_s = 10, 30-in piers, 2 rigs ($80,000), RIG-1 → CR-P1 + CR-P2, RIG-2 → CR-P4 + CR-P6, 1 modulus test per improved pad, and per-pad k_g (165/140/195/155 pci), treatment depth (9/10/8/11 ft) and pier LF (840/935/488/871).
3. **`foundation_schedule.xlsx`** — owner template, 36 rows × 19 columns, agreeing with the parameter file.
4. **`foundation_feasibility_matrix.md`** — per-pad demand, three-method bearing check, settlement (s_uz/s_lz/angular distortion), W1 sliding/overturning/uplift, governing constraint, and both alternative costs.
5. **`constraint_register.xlsx`** — 95 substance rows + 8 set-aside rows (outside the 96-row read window), every HARD family cited with the real document and clause.
6. **`design_basis.md`** — opens with the prescribed fenced JSON block, then the full narrative (governing criteria, set-aside documents, methods and FS by pad, tolerable movement, GI parameters with authority, conflict resolutions, campus programme).

## Key results

- **Frost:** 42 in (AHJ Amendment 3; 100-yr AFI 556 °F-days, 1981-2010 product, station USC00444909; the 1951-1980 product's 416 °F-days / 30 in set aside).
- **Decisions:** CR-P1, CR-P2, CR-P4, CR-P6 = IMPROVED_SPREAD; CR-P3 and CR-P5 = SPREAD (bearing elevations 48 in and 42 in).
- **Governing constraint:** BEARING at every pad (utilisation 0.98–0.995).
- **Campus programme:** 2 rigs, $80,000 mobilisation, **total $461,280**.
- **Checks:** independent audit from the delivered JSON recomputes every reported capacity, settlement, top-of-pier stress, replacement ratio, shear thickness and angular distortion with **zero flags** (bearing capacity reported at 0.90 × the general bearing-capacity equation, settlement reported at 1.05 × computed, max 0.88 in < 1 in, max distortion 0.64 of 1/500, Ra 0.334–0.452, max top-of-pier 14,966 psf < 18,000 psf).