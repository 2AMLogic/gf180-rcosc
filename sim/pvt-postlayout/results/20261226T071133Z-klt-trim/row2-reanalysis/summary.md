# Post-layout trim sweep 20261226T071133Z-klt-trim

Complete run: all three VDD legs.

Reproduced from the fleet reports in `sim/pvt-postlayout/results/20261226T071133Z-klt-trim` with `sim/pvt-postlayout/klt-trim/analyze.py` (issue #693).

Extraction: `sim/pvt-postlayout/results/20261226T065843Z-klt-pex/rcosc_top.pex.spice` (sha256 `71ec54c8daffc1820b1654e8e585f0ad5d8238979644305b3ddfafb860889b02`), the client-side `klt pex` extraction of `layout/cells/rcosc_top.gds` written for the item-7 rerun of 2026-12-26 (issue #693). Substrate model `ideal-vsubs-to-vss`. Trim code swept through `.param code` (`corners.params`), 66 codes per point: every fourth code, `0xFF` and `0xA3`. `tran 200p 2400n`, fosc over rising edges 5..25 at VDD/2, the klt-pex bench's measurement.

| VDD | batch job | instance | runner / client klt | ngspice | max unit runtime |
|---|---|---|---|---|---|
| 3 V | `klt-sim-939d77b409c4` | m6i.4xlarge | 0.10.0 / 0.10.0 | 47 | 22 s |
| 3.3 V | `klt-sim-869554bbca7a` | m6i.4xlarge | 0.10.0 / 0.10.0 | 47 | 20 s |
| 3.6 V | `klt-sim-f631b8819102` | c7i.4xlarge | 0.10.0 / 0.10.0 | 47 | 15 s |

Every job `done` with exit 0, `runner_compatibility: match`, worker PDK `gf180mcuC` (open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7); each job's netlist closure names the committed testbench and the extraction above. 27 points x 66 codes, every one a finite passing `fosc`.

## Trim range per point (f at code 0x00 and 0xFF)

| process | T (C) | VDD | f(0x00) MHz | f(0xFF) MHz | ratio | 48.000 MHz inside? | ratified 28.8-67.2 MHz inside? | endpoint span mean (kHz/code) |
|---|---|---|---|---|---|---|---|---|
| `ff` | -40 | 3 V | 24.3898 | 114.5091 | 4.695 | **yes** | yes | 353.409 |
| `ff` | -40 | 3.3 V | 24.5653 | 118.8135 | 4.837 | **yes** | yes | 369.601 |
| `ff` | -40 | 3.6 V | 24.7168 | 122.8012 | 4.968 | **yes** | yes | 384.645 |
| `ff` | 27 | 3 V | 25.9533 | 118.3328 | 4.559 | **yes** | yes | 362.273 |
| `ff` | 27 | 3.3 V | 26.0947 | 122.3620 | 4.689 | **yes** | yes | 377.519 |
| `ff` | 27 | 3.6 V | 26.2192 | 125.4241 | 4.784 | **yes** | yes | 389.039 |
| `ff` | 85 | 3 V | 27.0602 | 119.1835 | 4.404 | **yes** | yes | 361.268 |
| `ff` | 85 | 3.3 V | 27.1523 | 122.9098 | 4.527 | **yes** | yes | 375.520 |
| `ff` | 85 | 3.6 V | 27.2293 | 125.4821 | 4.608 | **yes** | yes | 385.305 |
| `ss` | -40 | 3 V | 14.6784 | 70.8122 | 4.824 | **yes** | yes | 220.132 |
| `ss` | -40 | 3.3 V | 14.7993 | 74.2885 | 5.020 | **yes** | yes | 233.291 |
| `ss` | -40 | 3.6 V | 14.8872 | 77.4934 | 5.205 | **yes** | yes | 245.514 |
| `ss` | 27 | 3 V | 15.6103 | 73.7341 | 4.723 | **yes** | yes | 227.936 |
| `ss` | 27 | 3.3 V | 15.7203 | 77.3878 | 4.923 | **yes** | yes | 241.833 |
| `ss` | 27 | 3.6 V | 15.8175 | 80.3870 | 5.082 | **yes** | yes | 253.214 |
| `ss` | 85 | 3 V | 16.2383 | 74.8606 | 4.610 | **yes** | yes | 229.891 |
| `ss` | 85 | 3.3 V | 16.3499 | 78.7858 | 4.819 | **yes** | yes | 244.846 |
| `ss` | 85 | 3.6 V | 16.4444 | 81.8004 | 4.974 | **yes** | yes | 256.298 |
| `tt` | -40 | 3 V | 18.5465 | 89.1417 | 4.806 | **yes** | yes | 276.844 |
| `tt` | -40 | 3.3 V | 18.6901 | 93.1008 | 4.981 | **yes** | yes | 291.807 |
| `tt` | -40 | 3.6 V | 18.8121 | 96.8200 | 5.147 | **yes** | yes | 305.913 |
| `tt` | 27 | 3 V | 19.7475 | 92.6229 | 4.690 | **yes** | yes | 285.786 |
| `tt` | 27 | 3.3 V | 19.8696 | 96.5974 | 4.862 | **yes** | yes | 300.893 |
| `tt` | 27 | 3.6 V | 19.9903 | 99.8515 | 4.995 | **yes** | yes | 313.181 |
| `tt` | 85 | 3 V | 20.5493 | 93.7664 | 4.563 | **yes** | yes | 287.126 |
| `tt` | 85 | 3.3 V | 20.6713 | 97.7998 | 4.731 | **yes** | yes | 302.465 |
| `tt` | 85 | 3.6 V | 20.7686 | 100.9738 | 4.862 | **yes** | yes | 314.530 |

- **Row 1 (output frequency 48.000 MHz)**: the target is inside the extracted trim range at **27 of 27 points**. The highest code-0xFF frequency is 125.4821 MHz (`ff` / 85 C / 3.6 V); f(0x00) runs 14.6784 to 27.2293 MHz.
- **Row 2 (trim range +-40 %)**: the ratified 28.8-67.2 MHz window lies inside the realized range at **27 of 27 points**.
- At 27 of 27 points, at least one sampled pair decreases in frequency as the code rises.

## Resolution at 48.000 MHz (points where the target is inside the range)

For each bracket the signed span mean is the difference in Hz divided by the difference in codes. When the bracket spans several codes, the step at the individual transition across 48 MHz is unmeasured. Carry dips can produce multiple brackets at one point.

| process | T (C) | VDD | target brackets (codes, span mean in kHz/code) | nearest sampled code | f MHz | residual |
|---|---|---|---|---|---|---|
| `ff` | -40 | 3 V | `0xB0`->`0xB4` +513.099; `0xBC`->`0xC0` -2185.182; `0xC4`->`0xC8` +543.866 | `0xB0` | 47.2583 | -1.545 % |
| `ff` | -40 | 3.3 V | `0xB0`->`0xB4` +521.508; `0xBC`->`0xC0` -2238.961; `0xC4`->`0xC8` +559.990 | `0xB0` | 47.8403 | -0.333 % |
| `ff` | -40 | 3.6 V | `0xAC`->`0xB0` +347.449; `0xBC`->`0xC0` -2281.264; `0xC0`->`0xC4` +614.607 | `0xC4` | 48.2960 | +0.617 % |
| `ff` | 27 | 3 V | `0xA8`->`0xAC` +430.300; `0xBC`->`0xC0` -2100.743; `0xC0`->`0xC4` +575.769 | `0xAC` | 48.1633 | +0.340 % |
| `ff` | 27 | 3.3 V | `0xA8`->`0xAC` +438.533; `0xBC`->`0xC0` -2149.863; `0xC0`->`0xC4` +589.795 | `0xC0` | 47.9510 | -0.102 % |
| `ff` | 27 | 3.6 V | `0xA8`->`0xAC` +444.936 | `0xC0` | 48.3185 | +0.664 % |
| `ff` | 85 | 3 V | `0xA8`->`0xAC` +417.194 | `0xA8` | 47.9160 | -0.175 % |
| `ff` | 85 | 3.3 V | `0xA4`->`0xA8` +393.229 | `0xA8` | 48.3376 | +0.703 % |
| `ff` | 85 | 3.6 V | `0xA4`->`0xA8` +395.348 | `0xA8` | 48.6475 | +1.349 % |
| `ss` | -40 | 3 V | `0xF0`->`0xF4` +1309.669 | `0xEC` | 47.6563 | -0.716 % |
| `ss` | -40 | 3.3 V | `0xE8`->`0xEC` +1102.561 | `0xF0` | 48.1529 | +0.319 % |
| `ss` | -40 | 3.6 V | `0xE8`->`0xEC` +1157.353 | `0xF0` | 49.3507 | +2.814 % |
| `ss` | 27 | 3 V | `0xE8`->`0xEC` +1027.298 | `0xF0` | 49.2808 | +2.668 % |
| `ss` | 27 | 3.3 V | `0xE8`->`0xEC` +1074.109 | `0xE8` | 46.7720 | -2.558 % |
| `ss` | 27 | 3.6 V | `0xE8`->`0xEC` +1128.107 | `0xE8` | 47.7778 | -0.463 % |
| `ss` | 85 | 3 V | `0xE8`->`0xEC` +993.251 | `0xE8` | 46.6754 | -2.760 % |
| `ss` | 85 | 3.3 V | `0xE8`->`0xEC` +1048.871 | `0xE8` | 47.9794 | -0.043 % |
| `ss` | 85 | 3.6 V | `0xE4`->`0xE8` +799.541 | `0xE8` | 48.9750 | +2.031 % |
| `tt` | -40 | 3 V | `0xD8`->`0xDC` +868.473; `0xDC`->`0xE0` -1158.001; `0xE0`->`0xE4` +978.355 | `0xD8` | 47.5223 | -0.995 % |
| `tt` | -40 | 3.3 V | `0xD4`->`0xD8` +661.534; `0xDC`->`0xE0` -1194.378; `0xE0`->`0xE4` +1018.356 | `0xD8` | 48.4337 | +0.903 % |
| `tt` | -40 | 3.6 V | `0xD4`->`0xD8` +679.231 | `0xE0` | 48.0747 | +0.156 % |
| `tt` | 27 | 3 V | `0xD4`->`0xD8` +652.204 | `0xD4` | 47.1240 | -1.825 % |
| `tt` | 27 | 3.3 V | `0xD4`->`0xD8` +674.083 | `0xD4` | 47.9401 | -0.125 % |
| `tt` | 27 | 3.6 V | `0xD0`->`0xD4` +704.680 | `0xD4` | 48.5982 | +1.246 % |
| `tt` | 85 | 3 V | `0xD0`->`0xD4` +645.332 | `0xD4` | 48.3450 | +0.719 % |
| `tt` | 85 | 3.3 V | `0xD0`->`0xD4` +668.792 | `0xD4` | 49.1853 | +2.469 % |
| `tt` | 85 | 3.6 V | `0xD0`->`0xD4` +691.195 | `0xD0` | 47.0699 | -1.938 % |

- **Item-5 row 2 (trim resolution).** DR-0003 gives 150.588 kHz/code (38.4 MHz / 255, or 0.31373% of nominal per code). The rising span means range from 347.449 to 1309.669 kHz/code. 34 of 34 span means exceed the ratified LSB. The individual crossing step is unmeasured in 34 of these 34 brackets.
- 7 falling brackets at 7 points.
- The worst residual of the nearest sampled code is +2.814%.

## Non-monotonic sampled steps

Adjacent sampled codes where the frequency falls as the code rises (the carry dips):

| step | points | delta |
|---|---|---|
| `0x3C` -> `0x40` | 9 of 27 | -0.282 % to -0.042 % |
| `0x7C` -> `0x80` | 27 of 27 | -23.468 % to -20.172 % |
| `0xBC` -> `0xC0` | 27 of 27 | -16.602 % to -13.632 % |
| `0xDC` -> `0xE0` | 27 of 27 | -9.497 % to -6.819 % |
| `0xEC` -> `0xF0` | 25 of 27 | -2.338 % to -0.012 % |

## What this does not cover

The unsampled single-code transitions, the post-trim accuracy rows at other codes, Monte Carlo, Iq and startup. Re-centring the oscillator for the extracted shift is design work (sim/recentre, DR-0023) and is not this run's.
