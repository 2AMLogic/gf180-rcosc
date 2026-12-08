# Lever `w2.5r75t85` vs `w2.5r75` and the L=1 um control at per-die calibrated codes (issue #594)

Lever run `20261208T061752Z-cand-w2.5r75t85`, baseline `w2.5r75` run `20261119T220503Z-cand-w25r75` (DR-0052), control run `20261119T220503Z-ctl-w25r75` + `20261208T061752Z-ctl-w2.5r75t85` (control at the lever's codes for the dice whose code moved). Same population on every DUT: DR-0032 draws (500 per process, seed 20261008), each die calibrated at 27 C / 3.3 V on its own DUT; the control runs the same draw. Iq in uA over the 9-point grid (3.0/3.3/3.6 V x -40/27/85 C). Deltas are matched on die and grid point: vs `w2.5r75` each DUT at its own calibrated code; vs control only where the lever die's code equals the control deck's code. Frequency rows on the DR-0032 grader basis (e vs 48 MHz): row 4 = 27 C points within (-2.9, +2.0) %, span window 4.9 pt; row 5 = all nine points within (-10.8, +8.8) %.

## tt

- dice: 500; matched control dice: 500 (15 from the committed control run, 485 from the lever's control run)
- calibrated-code occupancy: 0xA5x2, 0xA6x41, 0xA7x143, 0xA8x209, 0xA9x90, 0xAAx15; range 0xA5..0xAA; headroom to a rail 85 codes; dice at 0xFF: 0
- code shift vs `w2.5r75` (lever - baseline, per die): 485 of 500 dice moved; histogram +0: 15, +1: 439, +2: 46
- Iq uA max (over 4 500 cells): lever 403.2, `w2.5r75` 426.1, control at the `w2.5r75` code 422.6, control at the lever's code 423.2
- cells >= 500 uA (of 4500): lever 0, `w2.5r75` 0, control at the `w2.5r75` code 0, control at the lever's code 0; at 85 C: lever 0, `w2.5r75` 0, control 0; at 85 C / 3.6 V: lever 0, `w2.5r75` 0, control 0
- cells >= 500 uA per grid point (lever / `w2.5r75`): 
- worst absolute: lever 403.2 uA (die 370, code 0xA5, 3.6 V, 85 C; `w2.5r75` same point 426.1, control same point (its code) 423.2, committed control same point 422.6); `w2.5r75` worst 426.1 uA (die 370, code 0xA4, 3.6 V, 85 C; lever same point 403.2)
- matched-die delta vs `w2.5r75` (each at its own code): % min -5.81 / p50 -5.09 / max -4.30; uA min -23.1 / p50 -17.0 / max -10.7
- matched-die delta vs control at the SAME code (4500 points): % min -5.24 / p50 -4.06 / max -3.01; uA min -20.1 / p50 -13.5 / max -7.5
- matched-die delta vs the committed control at the `w2.5r75` code (NOT code-matched; 4500 points): % min -5.00 / p50 -3.85 / max -2.64
- row 4 supply span at 27 C (pt; window 4.9): lever min 2.73 / p50 3.07 / max 3.46, `w2.5r75` min 2.61 / p50 2.98 / max 3.34, control min 3.04 / p50 3.61 / max 4.09
- row 4 dice inside (-2.9, +2.0) % at all three 27 C points: lever 500, `w2.5r75` 500, control 0; worst 3.6 V e: +1.90 % (lever) / +1.83 % (`w2.5r75`); worst 3.0 V e: -2.13 % / -2.15 %
- row 5 dice inside (-10.8, +8.8) % at all nine points: lever 500, `w2.5r75` 500, control 500; worst margin +5.44 % (lever) / +5.41 % (`w2.5r75`); 85 C / 3.0 V e: p50 +0.04 %, max +0.58 % (lever) / p50 +0.18 %, max +0.78 % (`w2.5r75`)
- S1 calibration residual |e| max: 0.419 % (lever) / 0.421 % (`w2.5r75`)

## ff

- dice: 500; matched control dice: 500 (0 from the committed control run, 500 from the lever's control run)
- calibrated-code occupancy: 0x4Ax4, 0x4Bx23, 0x4Cx71, 0x4Dx130, 0x4Ex176, 0x4Fx53, 0x50x27, 0x51x16; range 0x4A..0x51; headroom to a rail 74 codes; dice at 0xFF: 0
- code shift vs `w2.5r75` (lever - baseline, per die): 500 of 500 dice moved; histogram +1: 311, +2: 189
- Iq uA max (over 4 500 cells): lever 503.6, `w2.5r75` 537.5, control at the `w2.5r75` code 539.3, control at the lever's code 539.7
- cells >= 500 uA (of 4500): lever 3, `w2.5r75` 384, control at the `w2.5r75` code 374, control at the lever's code 381; at 85 C: lever 3, `w2.5r75` 384, control 374; at 85 C / 3.6 V: lever 3, `w2.5r75` 384, control 374
- cells >= 500 uA per grid point (lever / `w2.5r75`): 85_36 3/384
- worst absolute: lever 503.6 uA (die 370, code 0x4A, 3.6 V, 85 C; `w2.5r75` same point 537.5, control same point (its code) 539.7, committed control same point 539.3); `w2.5r75` worst 537.5 uA (die 370, code 0x49, 3.6 V, 85 C; lever same point 503.6)
- matched-die delta vs `w2.5r75` (each at its own code): % min -6.76 / p50 -6.08 / max -5.46; uA min -33.8 / p50 -25.3 / max -16.6
- matched-die delta vs control at the SAME code (4500 points): % min -6.77 / p50 -5.78 / max -5.07; uA min -36.0 / p50 -24.0 / max -15.1
- matched-die delta vs the committed control at the `w2.5r75` code (NOT code-matched; 4500 points): % min -6.71 / p50 -5.65 / max -4.90
- row 4 supply span at 27 C (pt; window 4.9): lever min 1.49 / p50 1.83 / max 2.13, `w2.5r75` min 1.44 / p50 1.75 / max 2.07, control min 0.42 / p50 1.54 / max 2.16
- row 4 dice inside (-2.9, +2.0) % at all three 27 C points: lever 500, `w2.5r75` 500, control 500; worst 3.6 V e: +1.15 % (lever) / +1.15 % (`w2.5r75`); worst 3.0 V e: -1.34 % / -1.37 %
- row 5 dice inside (-10.8, +8.8) % at all nine points: lever 500, `w2.5r75` 500, control 461; worst margin +5.31 % (lever) / +5.32 % (`w2.5r75`); 85 C / 3.0 V e: p50 +1.66 %, max +2.11 % (lever) / p50 +2.08 %, max +2.91 % (`w2.5r75`)
- S1 calibration residual |e| max: 0.268 % (lever) / 0.269 % (`w2.5r75`)

## ss

- dice: 500; matched control dice: 500 (171 from the committed control run, 329 from the lever's control run)
- calibrated-code occupancy: 0xD4x46, 0xD5x326, 0xD6x126, 0xD7x2; range 0xD4..0xD7; headroom to a rail 40 codes; dice at 0xFF: 0
- code shift vs `w2.5r75` (lever - baseline, per die): 329 of 500 dice moved; histogram +0: 171, +1: 329
- Iq uA max (over 4 500 cells): lever 355.2, `w2.5r75` 371.2, control at the `w2.5r75` code 358.7, control at the lever's code 360.1
- cells >= 500 uA (of 4500): lever 0, `w2.5r75` 0, control at the `w2.5r75` code 0, control at the lever's code 0; at 85 C: lever 0, `w2.5r75` 0, control 0; at 85 C / 3.6 V: lever 0, `w2.5r75` 0, control 0
- cells >= 500 uA per grid point (lever / `w2.5r75`): 
- worst absolute: lever 355.2 uA (die 370, code 0xD4, 3.6 V, 85 C; `w2.5r75` same point 371.2, control same point (its code) 360.1, committed control same point 358.7); `w2.5r75` worst 371.2 uA (die 370, code 0xD3, 3.6 V, 85 C; lever same point 355.2)
- matched-die delta vs `w2.5r75` (each at its own code): % min -4.97 / p50 -3.93 / max -2.66; uA min -17.7 / p50 -11.5 / max -5.7
- matched-die delta vs control at the SAME code (4500 points): % min -2.20 / p50 -0.22 / max 1.59; uA min -6.9 / p50 -0.6 / max 3.6
- matched-die delta vs the committed control at the `w2.5r75` code (NOT code-matched; 4500 points): % min -2.09 / p50 0.02 / max 2.20
- row 4 supply span at 27 C (pt; window 4.9): lever min 4.61 / p50 4.96 / max 5.47, `w2.5r75` min 4.47 / p50 4.88 / max 5.31, control min 5.74 / p50 6.17 / max 6.64
- row 4 dice inside (-2.9, +2.0) % at all three 27 C points: lever 11, `w2.5r75` 48, control 0; worst 3.6 V e: +3.06 % (lever) / +2.88 % (`w2.5r75`); worst 3.0 V e: -3.51 % / -3.31 %
- row 5 dice inside (-10.8, +8.8) % at all nine points: lever 500, `w2.5r75` 500, control 500; worst margin +5.45 % (lever) / +5.43 % (`w2.5r75`); 85 C / 3.0 V e: p50 -1.98 %, max -1.26 % (lever) / p50 -1.82 %, max -1.18 % (`w2.5r75`)
- S1 calibration residual |e| max: 0.610 % (lever) / 0.599 % (`w2.5r75`)

