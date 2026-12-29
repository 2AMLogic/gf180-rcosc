# Row 4 on the drawn DR-0023 ladder (27 C, codes held across supply)

Signed difference = 100 x (f(3.6 V) - f(3.0 V)) / f(3.3 V, 27 C) on each die's calibration frequency. Width = the same ratio over the largest minus the smallest of the three supplies; the 4.9 pt limit applies to the width. Signed error = 100 x (f / 48 MHz - 1) on a fixed 48 MHz; every supply must lie within -2.9 % / +2.0 %.

| die | code | 3.0 V: MHz, err-48, margin | 3.3 V: MHz, err-48, margin | 3.6 V: MHz, err-48, margin | signed 3.6-3.0 (pt) | width pt (limit 4.9) | span | window at 3.0 / 3.3 / 3.6 V |
|---|---|---|---|---|---|---|---|---|
| tt | 0xA3 | 47.3273, -1.40 %, +1.50 pt | 48.1536, +0.32 %, +1.68 pt | 48.8444, +1.76 %, +0.24 pt | +3.15 | 3.15 | fits | 3.0 V ok, 3.3 V ok, 3.6 V ok |
| ff | 0x4D | 47.5531, -0.93 %, +1.97 pt | 48.0393, +0.08 %, +1.92 pt | 48.4213, +0.88 %, +1.12 pt | +1.81 | 1.81 | fits | 3.0 V ok, 3.3 V ok, 3.6 V ok |
| ss | 0xBC | 46.8774, -2.34 %, +0.56 pt | 48.0564, +0.12 %, +1.88 pt | 49.0318, +2.15 %, -0.15 pt | +4.48 | 4.48 | fits | 3.0 V ok, 3.3 V ok, 3.6 V MISS |

Positive margin is inside the limit. Each die holds its code across supply and temperature. Code selection at 27 C / 3.3 V: DR-0032 bisection.

## Full grid, MHz and error from each die's calibration frequency

DR-0032 tt probe order: 0x7F, 0xBF, 0x9F, 0xAF, 0xA7, 0xA3, 0xA1, 0xA2.
**tt, 0xA3** (scan at 27 C / 3.3 V: 0x7F 47.811, 0x9E 46.977, 0x9F 47.361, 0xA0 46.980, 0xA1 47.419, 0xA2 47.751, 0xA3 48.154, 0xA4 48.482, 0xA5 48.877, 0xA6 49.295, 0xA7 49.722, 0xA8 49.968, 0xA9 50.413, 0xAA 50.819, 0xAF 53.058, 0xBF 61.020)

| T C | 3.0 V | 3.3 V | 3.6 V | span (3.6-3.0) |
|---|---|---|---|---|
| -40 | 46.1889 (-4.08 %) | 47.0303 (-2.33 %) | 47.7256 (-0.89 %) | 3.19 |
| 27 | 47.3273 (-1.72 %) | 48.1536 (+0.00 %) | 48.8444 (+1.43 %) | 3.15 |
| 85 | 48.1008 (-0.11 %) | 48.8886 (+1.53 %) | 49.5083 (+2.81 %) | 2.92 |

DR-0032 ff probe order: 0x7F, 0x3F, 0x5F, 0x4F, 0x47, 0x4B, 0x4D, 0x4C.
**ff, 0x4D** (scan at 27 C / 3.3 V: 0x3F 45.861, 0x47 46.805, 0x48 46.931, 0x49 47.196, 0x4A 47.375, 0x4B 47.628, 0x4C 47.794, 0x4D 48.039, 0x4E 48.239, 0x4F 48.502, 0x50 48.627, 0x51 48.882, 0x52 49.116, 0x53 49.376, 0x54 49.534, 0x5F 52.245, 0x7F 61.505)

| T C | 3.0 V | 3.3 V | 3.6 V | span (3.6-3.0) |
|---|---|---|---|---|
| -40 | 45.8949 (-4.46 %) | 46.4195 (-3.37 %) | 46.8813 (-2.41 %) | 2.05 |
| 27 | 47.5531 (-1.01 %) | 48.0393 (+0.00 %) | 48.4213 (+0.80 %) | 1.81 |
| 85 | 48.8577 (+1.70 %) | 49.1994 (+2.41 %) | 49.4778 (+2.99 %) | 1.29 |

DR-0032 ss probe order: 0x7F, 0xBF, 0x9F, 0xAF, 0xB7, 0xBB, 0xBD, 0xBC.
**ss, 0xBC** (scan at 27 C / 3.3 V: 0x7F 38.199, 0x9F 38.260, 0xAF 42.974, 0xB7 45.983, 0xB8 46.258, 0xB9 46.726, 0xBA 47.171, 0xBB 47.676, 0xBC 48.056, 0xBD 48.559, 0xBE 49.040, 0xBF 49.559, 0xC0 42.734, 0xC1 43.225, 0xC2 43.667, 0xC3 44.175)

| T C | 3.0 V | 3.3 V | 3.6 V | span (3.6-3.0) |
|---|---|---|---|---|
| -40 | 46.4447 (-3.35 %) | 47.6027 (-0.94 %) | 48.5503 (+1.03 %) | 4.38 |
| 27 | 46.8774 (-2.45 %) | 48.0564 (+0.00 %) | 49.0318 (+2.03 %) | 4.48 |
| 85 | 47.1290 (-1.93 %) | 48.3067 (+0.52 %) | 49.2571 (+2.50 %) | 4.43 |

Row 5 (against the calibration frequency): `ff` 85 C / 3.0 V +1.70 pt (limit +8.8), `ff` -40 C / 3.0 V -4.46 pt (limit -10.8).

## Provenance

- Engine: ngspice 47 on every report (one build); every unit a `klt sim` batch submission (`--backend batch --wait-for-capacity 600`).
- Simulated netlist `rcosc_top_p3drawn.spice`: sha256 `c92ca9c92c34359f4e031e72c9ebd9dc9e30dbe4bb3eefd1ca305c7687e579e3`, in every stage report's netlist closure: True.
- `rcosc_top.gds` sha256 `797d7b38b6c861a54c29203d30a408dd0cf21fe32e4cb59e568612352f87ab94`; `rcosc_trim_bank.gds` `3bab028969955d3b7a8f5c934fe2a9427dddda4dffdbf6146c04ac9933156c9c`; raw extraction `ecf393246eb30dc68b982526ae98b7c7233d86341189fb1a530ccb02e052faa6`.
- Ladder lengths (um), schematic / extracted: RFIX 2.4077 / 2.408; R0 0.5237 / 0.524; R1 1.0476 / 1.048; R2 2.0951 / 2.095; R3 4.1901 / 4.19; R4 8.3803 / 8.38; R5 16.7607 / 16.761; R6 33.5213 / 33.521; R7 67.0426 / 67.043.
- Pinned deck: DRC rcosc_bias clean, rcosc_trim_bank clean, rcosc_comparator clean, rcosc_comparator_p clean, rcosc_top clean; LVS rcosc_bias match, rcosc_trim_bank match, rcosc_comparator match, rcosc_comparator_p match, rcosc_top match; supply ERC findings 0 (floating-gate 62, the disclosed artifact).

| stage unit | batch job | state | units | launched | completed |
|---|---|---|---|---|---|
| ff_3V | klt-sim-377c67044767 | done | 3 | 2026-12-21T20:20:36.478272+00:00 | 2026-12-21T20:21:11.752640+00:00 |
| ff_3.3V | klt-sim-7d239c25384e | done | 3 | 2026-12-21T20:26:02.344335+00:00 | 2026-12-21T20:26:36.542026+00:00 |
| ff_3.6V | klt-sim-63892a9e2d12 | done | 3 | 2026-12-21T20:20:47.913072+00:00 | 2026-12-21T20:21:21.721562+00:00 |
| ss_3V | klt-sim-f7e38a5f1091 | done | 3 | 2026-12-21T20:24:43.012559+00:00 | 2026-12-21T20:25:17.170815+00:00 |
| ss_3.3V | klt-sim-2c6b16f3326a | done | 3 | 2026-12-21T20:23:28.555296+00:00 | 2026-12-21T20:24:03.193242+00:00 |
| ss_3.6V | klt-sim-88605c38c4f5 | done | 3 | 2026-12-21T20:20:38.245165+00:00 | 2026-12-21T20:21:12.668998+00:00 |
| tt_3V | klt-sim-1466e87fbb38 | done | 3 | 2026-12-21T20:23:21.548512+00:00 | 2026-12-21T20:23:56.922465+00:00 |
| tt_3.3V | klt-sim-724ff295a512 | done | 3 | 2026-12-21T20:20:20.664475+00:00 | 2026-12-21T20:20:55.511303+00:00 |
| tt_3.6V | klt-sim-1b562a43259e | done | 3 | 2026-12-21T20:20:36.904318+00:00 | 2026-12-21T20:21:11.752784+00:00 |
