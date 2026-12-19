# P3-model population running Iq at per-die calibrated codes: `w2.5r20` (P3 ladder, 2.408 um fixed resistor) vs `w2.5r75` (issue #614)

**Scope: P3-model result.** The candidate run simulates `rcosc_top_p3_cmphfix.spice` (fixed resistor 2.408 um), not the as-drawn bank (3.440 um, DR-0057); its figures establish P3 only.

Candidate run `20261210T204503Z-population-iq-w25r20` (the `w2.5r20` P3 model on its rebuilt layout, DR-0022 mismatch injected), baseline `20261119T220503Z-cand-w25r75` (DR-0052 `w2.5r75`). Same population on both: DR-0032 draws, 500 per process, seed 20261008; each die calibrated at 27 C / 3.3 V on its own DUT and held across 3.0/3.3/3.6 V x -40/27/85 C. Iq in uA. Delta = (w2.5r20 - w2.5r75) / w2.5r75 * 100 on (die, grid point). Ratified row (DR-0003 Row 4): < 500 uA running, graded on the absolute figure (DR-0052). Rows 4 and 5 yields are not graded here (#317).

## tt

- dice: 500 (seed parity with the baseline 500/500); calibrated-code occupancy: 0x7E x26, 0x7F x39, 0xA2 x5, 0xA3 x213, 0xA4 x182, 0xA5 x35; dice at 0xFF: 0, at 0x00: 0
- calibration residual at 27 C / 3.3 V: max |e| 0.431 %, p95 0.366 %
- Iq over the 9-point grid, uA: min 253.3 / p50 341.4 / p95 419.2 / max 440.4 (baseline 241.2 / 330.4 / 404.7 / 426.1); at 27 C / 3.3 V: min 318.9 / p50 337.9 / max 357.3
- delta vs the matched `w2.5r75` die, %: min -1.08 / p50 +4.32 / p95 +4.89 / max +5.61
- cells >= 500 uA: 0 of 4500, in 0 dice; baseline 0 in 0 dice
- worst cell: 440.4 uA (die 117, code 0xA3, 3.6 V, 85 C; `w2.5r75` die 423.8 uA at its own code 0xA6, +3.92 %)

## ff

- dice: 500 (seed parity with the baseline 500/500); calibrated-code occupancy: 0x4A x5, 0x4B x29, 0x4C x88, 0x4D x147, 0x4E x157, 0x4F x51, 0x50 x21, 0x51 x2; dice at 0xFF: 0, at 0x00: 0
- calibration residual at 27 C / 3.3 V: max |e| 0.271 %, p95 0.237 %
- Iq over the 9-point grid, uA: min 303.7 / p50 425.1 / p95 521.0 / max 550.4 (baseline 292.6 / 413.6 / 507.8 / 537.5); at 27 C / 3.3 V: min 389.0 / p50 414.3 / max 440.6
- delta vs the matched `w2.5r75` die, %: min +2.25 / p50 +2.97 / p95 +3.44 / max +3.78
- cells >= 500 uA: 488 of 4500, in 488 dice (3.6 V 85 C); baseline 384 in 384 dice
- worst cell: 550.4 uA (die 370, code 0x4A, 3.6 V, 85 C; `w2.5r75` die 537.5 uA at its own code 0x49, +2.40 %)

## ss

- dice: 500 (seed parity with the baseline 500/500); calibrated-code occupancy: 0xBB x43, 0xBC x269, 0xBD x175, 0xBE x13; dice at 0xFF: 0, at 0x00: 0
- calibration residual at 27 C / 3.3 V: max |e| 0.539 %, p95 0.496 %
- Iq over the 9-point grid, uA: min 218.0 / p50 288.4 / p95 351.5 / max 368.7 (baseline 215.3 / 289.5 / 354.2 / 371.2); at 27 C / 3.3 V: min 272.3 / p50 287.0 / max 302.9
- delta vs the matched `w2.5r75` die, %: min -1.44 / p50 -0.06 / p95 +1.23 / max +1.81
- cells >= 500 uA: 0 of 4500, in 0 dice; baseline 0 in 0 dice
- worst cell: 368.7 uA (die 370, code 0xBB, 3.6 V, 85 C; `w2.5r75` die 371.2 uA at its own code 0xD3, -0.67 %)

