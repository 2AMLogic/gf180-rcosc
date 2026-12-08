# Lever `w2.5r75t80` vs `w2.5r75` and the L=1 um control at per-die calibrated codes (issue #594)

Lever run `20261208T061752Z-cand-w2.5r75t80`, baseline `w2.5r75` run `20261119T220503Z-cand-w25r75` (DR-0052), control run `20261119T220503Z-ctl-w25r75` + `20261208T061752Z-ctl-w2.5r75t80` (control at the lever's codes for the dice whose code moved). Same population on every DUT: DR-0032 draws (500 per process, seed 20261008), each die calibrated at 27 C / 3.3 V on its own DUT; the control runs the same draw. Iq in uA over the 9-point grid (3.0/3.3/3.6 V x -40/27/85 C). Deltas are matched on die and grid point: vs `w2.5r75` each DUT at its own calibrated code; vs control only where the lever die's code equals the control deck's code. Frequency rows on the DR-0032 grader basis (e vs 48 MHz): row 4 = 27 C points within (-2.9, +2.0) %, span window 4.9 pt; row 5 = all nine points within (-10.8, +8.8) %.

## tt

- dice: 500; matched control dice: 500 (0 from the committed control run, 500 from the lever's control run)
- calibrated-code occupancy: 0xA6x16, 0xA7x91, 0xA8x196, 0xA9x162, 0xAAx35; range 0xA6..0xAA; headroom to a rail 85 codes; dice at 0xFF: 0
- code shift vs `w2.5r75` (lever - baseline, per die): 500 of 500 dice moved; histogram +1: 249, +2: 251
- Iq uA max (over 4 500 cells): lever 396.0, `w2.5r75` 426.1, control at the `w2.5r75` code 422.6, control at the lever's code 423.9
- cells >= 500 uA (of 4500): lever 0, `w2.5r75` 0, control at the `w2.5r75` code 0, control at the lever's code 0; at 85 C: lever 0, `w2.5r75` 0, control 0; at 85 C / 3.6 V: lever 0, `w2.5r75` 0, control 0
- cells >= 500 uA per grid point (lever / `w2.5r75`): 
- worst absolute: lever 396.0 uA (die 370, code 0xA6, 3.6 V, 85 C; `w2.5r75` same point 426.1, control same point (its code) 423.9, committed control same point 422.6); `w2.5r75` worst 426.1 uA (die 370, code 0xA4, 3.6 V, 85 C; lever same point 396.0)
- matched-die delta vs `w2.5r75` (each at its own code): % min -7.71 / p50 -6.76 / max -5.72; uA min -30.5 / p50 -22.6 / max -14.0
- matched-die delta vs control at the SAME code (4500 points): % min -7.17 / p50 -5.83 / max -4.67; uA min -27.9 / p50 -19.3 / max -11.4
- matched-die delta vs the committed control at the `w2.5r75` code (NOT code-matched; 4500 points): % min -6.85 / p50 -5.54 / max -4.26
- row 4 supply span at 27 C (pt; window 4.9): lever min 2.80 / p50 3.11 / max 3.49, `w2.5r75` min 2.61 / p50 2.98 / max 3.34, control min 3.07 / p50 3.63 / max 4.09
- row 4 dice inside (-2.9, +2.0) % at all three 27 C points: lever 500, `w2.5r75` 500, control 0; worst 3.6 V e: +1.91 % (lever) / +1.83 % (`w2.5r75`); worst 3.0 V e: -2.20 % / -2.15 %
- row 5 dice inside (-10.8, +8.8) % at all nine points: lever 500, `w2.5r75` 500, control 500; worst margin +5.43 % (lever) / +5.41 % (`w2.5r75`); 85 C / 3.0 V e: p50 +0.05 %, max +0.46 % (lever) / p50 +0.18 %, max +0.78 % (`w2.5r75`)
- S1 calibration residual |e| max: 0.422 % (lever) / 0.421 % (`w2.5r75`)

## ff

- dice: 500; matched control dice: 500 (0 from the committed control run, 500 from the lever's control run)
- calibrated-code occupancy: 0x4Bx10, 0x4Cx36, 0x4Dx115, 0x4Ex163, 0x4Fx101, 0x50x47, 0x51x25, 0x52x3; range 0x4B..0x52; headroom to a rail 75 codes; dice at 0xFF: 0
- code shift vs `w2.5r75` (lever - baseline, per die): 500 of 500 dice moved; histogram +1: 58, +2: 428, +3: 14
- Iq uA max (over 4 500 cells): lever 492.5, `w2.5r75` 537.5, control at the `w2.5r75` code 539.3, control at the lever's code 540.0
- cells >= 500 uA (of 4500): lever 0, `w2.5r75` 384, control at the `w2.5r75` code 374, control at the lever's code 385; at 85 C: lever 0, `w2.5r75` 384, control 374; at 85 C / 3.6 V: lever 0, `w2.5r75` 384, control 374
- cells >= 500 uA per grid point (lever / `w2.5r75`): 85_36 0/384
- worst absolute: lever 492.5 uA (die 370, code 0x4B, 3.6 V, 85 C; `w2.5r75` same point 537.5, control same point (its code) 540.0, committed control same point 539.3); `w2.5r75` worst 537.5 uA (die 370, code 0x49, 3.6 V, 85 C; lever same point 492.5)
- matched-die delta vs `w2.5r75` (each at its own code): % min -8.92 / p50 -8.10 / max -7.33; uA min -45.0 / p50 -33.7 / max -22.2
- matched-die delta vs control at the SAME code (4500 points): % min -8.88 / p50 -7.87 / max -6.94; uA min -47.6 / p50 -32.6 / max -20.7
- matched-die delta vs the committed control at the `w2.5r75` code (NOT code-matched; 4500 points): % min -8.77 / p50 -7.70 / max -6.77
- row 4 supply span at 27 C (pt; window 4.9): lever min 1.54 / p50 1.88 / max 2.19, `w2.5r75` min 1.44 / p50 1.75 / max 2.07, control min 0.43 / p50 1.56 / max 2.13
- row 4 dice inside (-2.9, +2.0) % at all three 27 C points: lever 500, `w2.5r75` 500, control 500; worst 3.6 V e: +1.15 % (lever) / +1.15 % (`w2.5r75`); worst 3.0 V e: -1.37 % / -1.37 %
- row 5 dice inside (-10.8, +8.8) % at all nine points: lever 500, `w2.5r75` 500, control 455; worst margin +5.38 % (lever) / +5.32 % (`w2.5r75`); 85 C / 3.0 V e: p50 +1.58 %, max +2.00 % (lever) / p50 +2.08 %, max +2.91 % (`w2.5r75`)
- S1 calibration residual |e| max: 0.271 % (lever) / 0.269 % (`w2.5r75`)

## ss

- dice: 500; matched control dice: 500 (22 from the committed control run, 478 from the lever's control run)
- calibrated-code occupancy: 0xD4x19, 0xD5x245, 0xD6x218, 0xD7x18; range 0xD4..0xD7; headroom to a rail 40 codes; dice at 0xFF: 0
- code shift vs `w2.5r75` (lever - baseline, per die): 478 of 500 dice moved; histogram +0: 22, +1: 476, +2: 2
- Iq uA max (over 4 500 cells): lever 349.3, `w2.5r75` 371.2, control at the `w2.5r75` code 358.7, control at the lever's code 360.1
- cells >= 500 uA (of 4500): lever 0, `w2.5r75` 0, control at the `w2.5r75` code 0, control at the lever's code 0; at 85 C: lever 0, `w2.5r75` 0, control 0; at 85 C / 3.6 V: lever 0, `w2.5r75` 0, control 0
- cells >= 500 uA per grid point (lever / `w2.5r75`): 
- worst absolute: lever 349.3 uA (die 370, code 0xD4, 3.6 V, 85 C; `w2.5r75` same point 371.2, control same point (its code) 360.1, committed control same point 358.7); `w2.5r75` worst 371.2 uA (die 370, code 0xD3, 3.6 V, 85 C; lever same point 349.3)
- matched-die delta vs `w2.5r75` (each at its own code): % min -6.60 / p50 -5.16 / max -3.68; uA min -23.2 / p50 -15.2 / max -8.0
- matched-die delta vs control at the SAME code (4500 points): % min -3.83 / p50 -1.64 / max 0.62; uA min -12.1 / p50 -4.6 / max 1.3
- matched-die delta vs the committed control at the `w2.5r75` code (NOT code-matched; 4500 points): % min -3.46 / p50 -1.29 / max 1.15
- row 4 supply span at 27 C (pt; window 4.9): lever min 4.60 / p50 5.02 / max 5.49, `w2.5r75` min 4.47 / p50 4.88 / max 5.31, control min 5.74 / p50 6.21 / max 6.69
- row 4 dice inside (-2.9, +2.0) % at all three 27 C points: lever 2, `w2.5r75` 48, control 0; worst 3.6 V e: +3.02 % (lever) / +2.88 % (`w2.5r75`); worst 3.0 V e: -3.49 % / -3.31 %
- row 5 dice inside (-10.8, +8.8) % at all nine points: lever 500, `w2.5r75` 500, control 500; worst margin +5.45 % (lever) / +5.43 % (`w2.5r75`); 85 C / 3.0 V e: p50 -1.99 %, max -1.28 % (lever) / p50 -1.82 %, max -1.18 % (`w2.5r75`)
- S1 calibration residual |e| max: 0.603 % (lever) / 0.599 % (`w2.5r75`)

