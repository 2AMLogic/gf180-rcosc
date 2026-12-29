# sim/row4-w25r20 - the landed `w2.5r20` trim bank: extraction, as-drawn model, row 2, row 4 and population Iq (issue #614, row 4)

[`results/20261210T080251Z-extract-w25r20`](results/20261210T080251Z-extract-w25r20/) contains two decks from `sim/cmph-fix/gen_dut.py`.

- `pex/rcosc_top.pex.spice` is the raw parasitic extraction of the committed GDS. It is byte-identical to the [DR-0055 candidate extraction](../row4-layout-gap/results/20261210T030348Z-build-w2.5r20/pex/rcosc_top.pex.spice) and has a 3.440 µm `RFIX`.
- `rcosc_top_p3_cmphfix.spice` is the P3 simulation model. It scales all nine extracted ladder lengths by 0.70, giving a 2.408 µm `RFIX`. Its circuit matches the DR-0055 calibration and supply-sweep decks. The reported 4.43 pt `ss` span comes from that P3 sweep. The signed endpoint margins are 0.11 pt at 3.0 V and 0.37 pt at 3.6 V. [DR-0056](../../spec/decision-records/0056-row4-w2-5r20-landing-and-p3-model-supply-span.md)

The runs below close what [DR-0056](../../spec/decision-records/0056-row4-w2-5r20-landing-and-p3-model-supply-span.md) left open: the `ss` span at the as-drawn lengths, the row 2 re-analysis and the population Iq run. Reading: [DR-0059](../../spec/decision-records/0059-row4-landed-w2-5r20-bank-as-drawn-misses-the-ss-span-row-2-miss-widens-population-iq.md). Append-only. Every SPICE unit is a `klt sim` batch submission with `--wait-for-capacity 600`; nothing here runs a local solver loop.

The as-drawn runs below are of the 2026-12-10 GDS (sha256 `2452839b…`); "committed GDS" in them means that layout. It has since been redrawn (see the last section and [`sim/row4-hres`](../row4-hres/README.md)). The generated `214500Z` table cites this record by its draft number, DR-0057; it is DR-0059.

## Two models of one bank

| model | file | nine ladder lengths | `RFIX` |
|---|---|---|---|
| P3 (the campaign model, [DR-0023](../../spec/decision-records/0023-recentre-timing-ladder-for-extracted-parasitics.md), still `proposed`) | `20261210T080251Z-extract-w25r20/rcosc_top_p3_cmphfix.spice` | extracted x 0.70 | 2.408 µm |
| as-drawn (what the committed GDS draws) | `20261210T202420Z-asdrawn-w25r20/rcosc_top_asdrawn.spice` | as extracted | 3.44 µm |

The two decks differ in exactly the nine ladder cards (`gen_asdrawn.py`'s tests pin it). Every row 4 / 5 / 8 record since DR-0023 and DR-0049's extracted curves read a P3 model; this bank's as-drawn model had not been swept before this issue.

## Tools

| tool | role |
|---|---|
| `gen_asdrawn.py` | the as-drawn model from the committed raw extraction: the `gen_dut.py` recipe with `r_scale` 1.0. No `klt extract`, so no pinned geometry toolchain. |
| `gen_dense.py` | DR-0049's dense 256-code trim bench ([`sim/trim-dense`](../trim-dense/README.md): same solver settings, `tran 200p 2000n`, RISE=5 / RISE=25 / 20-period `fosc`, same corners) with the trim code on the `klt sim` `corners.params` axis. A curve is one sharded batch request instead of 256 single-corner jobs. |
| `dense_tables.py` | the curves' step, carry and resolution statistics, computed by `sim/trim-dense/analyze.py`'s own functions from one multi-corner report; the `p3` curves against DR-0049's `ext` curves; `parity`; the as-drawn calibration table. |
| `gen_population.py` | the DR-0052 calibrate-then-hold bench ([`sim/row4-calibrated-iq`](../row4-calibrated-iq/README.md), its `gen.py` functions loaded by path) on the landed extraction with the DR-0022 mismatch injected. |
| `population_tables.py` | that campaign against DR-0052's `w2.5r75` campaign, matched draw for draw. |
| `run_sharded.py` | batch-fleet driver for the sharded requests above. |
| reused unchanged | `sim/row4-layout-gap/gen.py` and `tables.py` (calibration, stage, Iq requests and tables), `sim/row4-w25r75/run.sh` (batch-set driver for the stage run). |

The full dense campaign matches all 21 DR-0055 static-source points on the same P3 model at `tt`, 27 °C and 3.3 V, with a maximum delta of 0%. Use `dense_tables.py --require-parity` to require all 21 points within 0.001%. Partial runs without the nominal P3 curve report parity as unverified and still produce valid individual curves.

## Results

### Row 4 and row 5 at the as-drawn lengths (`20261210T204548Z-asdrawn-stage`, `table.md`)

Each die at its own code nearest 48.000 MHz at 27 °C / 3.3 V, read from its as-drawn 256-code curve, held over 3.0 / 3.3 / 3.6 V x -40 / 27 / 85 °C. Error against the die's own 3.3 V / 27 °C frequency, as in DR-0043 and DR-0056.

The stage run stores the DUT under the generator's filename `rcosc_top_p3_probed.spice`. Its contents are byte-identical to `rcosc_top_asdrawn.spice` from the as-drawn model run.

| | P3 model ([DR-0056](../../spec/decision-records/0056-row4-w2-5r20-landing-and-p3-model-supply-span.md)) | as-drawn model | limit |
|---|---|---|---|
| calibrated code `tt` / `ff` / `ss` | 0xA3 / 0x4D / 0xBC | 0xBF / 0xA5 / 0xDD | |
| f at that code, MHz | 47.881 / 47.950 / 47.833 | 47.799 / 47.846 / 47.949 | |
| row 4 span at 27 °C `tt` / `ff` / `ss` (pt) | 3.19 / 1.83 / **4.43** | 3.15 / 2.07 / **5.09** | 4.9 |
| `ss` at 27 °C, 3.0 V / 3.6 V (pt) | -2.45 / +1.98 | -2.78 / +2.30 | |
| `ss` against 48 MHz at 27 °C, 3.0 V / 3.6 V (%) | -2.79 / +1.63 | -2.89 / **+2.20** | -2.9 / +2.0 |
| row 5: `ff` 85 °C / 3.0 V, `ff` -40 °C / 3.0 V (pt) | +1.71 / -4.47 | +1.40 / -4.46 | +8.8 / -10.8 |
| grid extrema against 48 MHz (%) | -4.57 / +2.89 | -4.77 / +2.55 | -10.8 / +8.8 |
| trim ends 0x00 / 0xFF, MHz `tt` | 27.734 / 116.959 | 20.502 / 104.686 | 28.8-67.2 |
| trim ends 0x00 / 0xFF, MHz `ff` | 36.160 / 144.032 | 26.878 / 129.618 | |
| trim ends 0x00 / 0xFF, MHz `ss` | 22.037 / 94.894 | 16.225 / 84.886 | |

**Row 4 misses on the bank the committed GDS draws.** The `ss` span is 5.09 pt against the 4.9 pt window, and the 3.6 V end is 0.20 pt outside +2.0% against 48 MHz. The 4.43 pt pass is a P3-model result. Shortening the ladder to 0.70 moves the `ss` calibration from 0xDD to 0xBC. At 0xDD, the `w2.5r75` bank spans 5.37 pt and the as-drawn `w2.5r20` bank spans 5.09 pt. Both models are within the row 5 window on the stage grid with one nominal die per process. Row 5 yield is tracked in [#317](https://github.com/2AMLogic/gf180-rcosc/issues/317).

### Row 2, dense 256-code analysis (`20261210T202949Z-row2-dense`, analysis `20261210T204523Z-row2-dense-analysis`)

Eight curves, 2048 of 2048 corners `pass` on one engine build. DR-0049's corners: nominal `tt` 27 °C / 3.3 V, bounding `ss` -40 °C / 3.0 V and `ff` 85 °C / 3.6 V.

| P3 model | `tt` 27 °C 3.3 V | `ss` -40 °C 3.0 V | `ff` 85 °C 3.6 V |
|---|---|---|---|
| f[0x00] / f[0xFF], MHz | 27.734 / 116.959 | 20.823 / 92.208 | 37.479 / 143.918 |
| 0x00 <= 28.8, 0xFF >= 67.2 MHz | yes, yes | yes, yes | **no**, yes |
| endpoint-span step (x nominal 0.3137 %/code) | 4.02 | 4.29 | 3.55 |
| arithmetic-mean step, %/code | 0.5865 | 0.6104 | 0.5472 |
| worst positive step | +5.34 % at 0xFE | +5.58 % at 0xFE | +4.91 % at 0xFE |
| non-positive transitions | 9 | 12 | 8 |
| steps outside nominal +/- half-LSB | 172 | 192 | 153 |
| carries 0x7F/0xBF/0xDF/0xEF -> next | -19.74 / -14.30 / -9.82 / -6.26 % | -20.23 / -15.68 / -11.87 / -8.45 % | -19.58 / -13.44 / -8.58 / -4.97 % |

Against DR-0049's `ext` curves on the same corners (the frozen pre-`w2.5r20` P3 extraction; **not bank-isolated**, because its comparator-H mirror-load pfets are L = 1.0 µm against 0.7 µm here and it ran on ngspice 46 against 47 here; the generated `summary.md` calls it the committed layout): endpoint-span step 2.08 / 2.19 / 2.01 x nominal, arithmetic mean 0.3889 / 0.4029 / 0.3799 %/code, 5 / 8 / 5 non-positive transitions, 119 / 133 / 95 steps outside half-LSB, carries -9.40 / -5.60 / -3.64 / -2.64 % at `tt`. The reference maxima are +1.06% at `0xF9 → 0xFA` (`tt`), +1.09% at `0xF5 → 0xF6` (`ss`), and +1.27% at `0x9F → 0xA0` (`ff`).

- **The row 2 step miss widens.** The arithmetic-mean step is 1.87 / 1.95 / 1.74 x nominal (DR-0049 `ext` reference 1.24 / 1.28 / 1.21 x) and 153 to 192 of 255 steps lie outside half-LSB (95 to 133).
- **The four carries roughly double in depth** on every corner, and each curve has 3 to 4 more non-positive transitions than the DR-0049 `ext` reference's: `tt` and `ff` also 0x3F, 0x9F, 0xCF (`tt` 0xFB too); `ss` also 0x5F, 0xAF, 0xE7, 0xFB.
- At `tt`, 27 °C and 3.3 V, the `0xFE → 0xFF` step rises by 5.34% on the `w2.5r20` P3 curve and 0.76% on the DR-0049 `ext` reference. At `ss`, −40 °C and 3.0 V, the same `0xBF → 0xC0` carry drops 15.68% on the `w2.5r20` P3 curve and 7.13% on the DR-0049 `ext` reference. On the P3 curve the two-code drop from `0xBE` to `0xC0` is 14.60% at that corner and 13.13% in the DR-0055 calibration scan at `ss`, 27 °C and 3.3 V. The cold-corner steps around calibration code `0xBC` measure +0.66% into the code and +1.29% out.
- **Range ends, per curve** (DR-0049's reading): `tt` covers 28.8-67.2 MHz at both ends, `ss` now reaches 67.2 MHz (the DR-0049 `ext` reference did not), `ff` still does not reach 28.8 MHz at 0x00.

The as-drawn model on the same three corners reads worse still: endpoint-span step 5.13 / 5.49 / 4.57 x nominal, arithmetic mean 0.6668 / 0.6922 / 0.6287 %/code, worst positive step +6.47 / +6.78 / +6.23 %, 9 / 11 / 7 non-positive transitions, 185 / 192 / 175 steps outside half-LSB, carries -21.29 / -15.74 / -11.11 / -7.23 % at `tt`. Its three calibration-corner curves (27 °C / 3.3 V) give the codes in the row 4 table and these ends: `tt` 20.502 / 104.686 MHz, `ff` 26.878 / 129.618, `ss` 16.225 / 84.886 (so at these lengths `ff` reaches 28.8 MHz at 0x00). On the as-drawn model `tt` calibrates on the high side of the 0xBF -> 0xC0 carry (-15.74 %) and `ss` two codes below the 0xDF -> 0xE0 carry (-11.02 %).

The dense runs used `tran 200p`. [DR-0051](../../spec/decision-records/0051-item-6-seeded-defect-negative-controls-and-the-fine-timing-sensitivity-pilot.md) found that reducing the step to 50 ps changed adjacent-code sensitivity. This bank has no timestep-convergence check, so the fine-step readings around `0xBC`, the `0x7E → 0x7F` step (the code pair where DR-0051 found its seeded-sensitivity check resolution-limited: ratio 5.59 at 200 ps against 9.88 at 50 ps), the `tt` frequencies and calibrated codes at `0x7E`–`0x7F`, half-LSB counts and small non-positive transitions are provisional. The axis parity comparison uses 200 ps for both scans.

### Population running Iq, P3 model (`20261210T204503Z-population-iq-w25r20`, analysis `20261210T214500Z-population-iq-analysis`)

**These are P3-model results** (`rcosc_top_p3_cmphfix.spice`, `RFIX` 2.408 µm; the as-drawn bank is 3.440 µm, DR-0059). `20261210T210844Z-population-iq-analysis` has the same statistics under an unqualified heading; it is superseded by the `214500Z` directory (append-only, kept).

The DR-0052 method on the P3 model of the landed bank: 500 DR-0032 draws per process (seed 20261008), each die calibrated inside one ngspice session at 27 °C / 3.3 V, then held across 3.0 / 3.3 / 3.6 V x -40 / 27 / 85 °C. 1500 of 1500 dice `pass`; every die's derived seeds equal DR-0052's `w2.5r75` campaign's (500 / 500 per process), so the deltas are matched on (die, grid point) with each DUT at its own calibrated code. The reader reproduces DR-0052's baseline figures: 384 of 4500 `ff` cells at or above 500 uA, worst 537.5 uA.

**What the calibration assumes.** Each die's code comes from an 8-step bisection (first probe `0x7F`; `f < 48 MHz` goes up, otherwise down; the closer of the two final codes is kept, the lower one on a tie). It returns the nearest code only if f rises with code, and it does not: on the nominal `tt` curve `f(0x7F)` is 47.731 MHz (-0.56 %) and `f(0x80)` is 38.310 MHz, so 48 MHz is approached on both sides of that carry. A die whose first probe reads at or above 48 MHz can never be given a code above `0x7F`. The `tt` split (65 dice at `0x7E`–`0x7F`, 435 at `0xA2`–`0xA5`) is therefore a product of this search order, not a property of the population, and "calibrated code" here means the bisection's code. The `tt` Iq statistics and matched deltas hold for those codes; the 65 dice were not re-picked from full 256-code scans or re-simulated.

| | `tt` | `ff` | `ss` |
|---|---|---|---|
| calibrated codes (dice) | 0x7E (26), 0x7F (39), 0xA2 (5), 0xA3 (213), 0xA4 (182), 0xA5 (35) | 0x4A..0x51, mode 0x4E (157) | 0xBB (43), 0xBC (269), 0xBD (175), 0xBE (13) |
| dice clamped to 0x00 / 0xFF | 0 / 0 | 0 / 0 | 0 / 0 |
| calibration residual, max / p95 |e| (%) | 0.431 / 0.366 | 0.271 / 0.237 | 0.539 / 0.496 |
| Iq over the 9-point grid, min / p50 / p95 / max (uA) | 253.3 / 341.4 / 419.2 / 440.4 | 303.7 / 425.1 / 521.0 / **550.4** | 218.0 / 288.4 / 351.5 / 368.7 |
| `w2.5r75` on the same dice (uA) | 241.2 / 330.4 / 404.7 / 426.1 | 292.6 / 413.6 / 507.8 / 537.5 | 215.3 / 289.5 / 354.2 / 371.2 |
| delta vs the matched `w2.5r75` die, min / p50 / p95 / max (%) | -1.08 / +4.32 / +4.89 / +5.61 | +2.25 / +2.97 / +3.44 / +3.78 | -1.44 / -0.06 / +1.23 / +1.81 |
| cells >= 500 uA | 0 of 4500 | **488 of 4500**, in 488 dice | 0 of 4500 |
| `w2.5r75` cells >= 500 uA | 0 | 384 of 4500 | 0 |

On the P3 model, zero of 4,500 sampled die/grid measurements reached the 500 µA row 8 limit in each of `tt` and `ss`. The run lacked a seeded negative control, so a population pass at those processes remains provisional under DR-0051. At `ff` 488 of 500 dice reached the limit at 3.6 V and 85 °C, with a maximum of 550.375 µA (die 370, code `0x4A`). The `w2.5r75` baseline reached the limit in 384 dice and peaked at 537.5 µA. [#594](https://github.com/2AMLogic/gf180-rcosc/issues/594) tracks the hot, high-supply condition.

Rows 4 and 5 yields are not graded here: the Monte Carlo rows belong to [#317](https://github.com/2AMLogic/gf180-rcosc/issues/317).

## Reproduce

```
python3 -I sim/row4-w25r20/gen_asdrawn.py --out sim/row4-w25r20/results/<ts>-asdrawn-w25r20
python3 -I sim/row4-w25r20/gen_dense.py sim/row4-w25r20/results/<ts>-row2-dense [--asd-dut <as-drawn deck>]
python3 -I sim/row4-w25r20/run_sharded.py <dense run>/*/request_*.json --workers 3          # batch fleet
python3 -I sim/row4-w25r20/dense_tables.py <dense run> sim/row4-w25r20/results/<ts>-row2-dense-analysis --require-parity
python3 -I sim/row4-layout-gap/gen.py <as-drawn deck> stage OUTDIR tt=0xBF,ff=0xA5,ss=0xDD   # codes from the analysis
sim/row4-w25r75/run.sh OUTDIR && python3 -I sim/row4-layout-gap/tables.py stage OUTDIR
python3 -I sim/row4-w25r20/gen_population.py sim/row4-w25r20/results/<ts>-population-iq-w25r20
python3 -I sim/row4-w25r20/run_sharded.py <population run>/*/request_*.json --workers 3     # batch fleet
python3 -I sim/row4-w25r20/population_tables.py <population run> sim/row4-w25r20/results/<ts>-population-iq-analysis
python3 -I -m pytest -p no:cacheprovider sim/row4-w25r20/                                     # offline tests
```

The dense campaign is eight requests of 256 corners, sharded 52 to a fleet job (40 jobs in all); the population campaign is three requests of 500 dice, 40 to a job (39 jobs). Per-corner decks and logs are not kept (`keep_artifacts` false): a deck is fixed by the committed testbench, the DUT and the corner, and each report carries the netlist closure hashes and every shard's job id.

## Fleet notes (not evidence)

- The stage run's first pass ended exit 4: four of its nine single-unit requests were accepted but not launched within the 600 s capacity wait, while the population campaign held 15 shard jobs. `run.sh` submitted them again in pass 2 and every request of record passed; the four stale pending jobs were then cancelled (`klt sim --cancel`). `exit-code.txt` is 1 for that reason.
- The dense request keeps `sim/trim-dense`'s testbench and measurement contract and changes only how the trim code varies. The eight-curve campaign ran in fourteen minutes with three requests in flight; at one fleet job per code it would have been 2048 jobs.

Not in this directory: the #317 Monte Carlo rows on this bank (rows 4 and 5 yield, zero and inflated controls), the five-temperature axis, the `signoff/` re-grade (#202), and the landing of the DR-0023 ladder in the schematic.
## Re-extraction on the manufacturing-grid rebuild (issue #677)

[`results/20261225T184403Z-extract-w25r20`](results/20261225T184403Z-extract-w25r20/) is the same two decks from the same `gen_dut.py`, on `layout/cells/rcosc_top.gds` after every vertex was snapped to the 0.005 µm grid (sha256 `189dc35c…`; the run above is of `2452839b…`). The schematic is unchanged.

- `pex/rcosc_top.pex.spice`: 99 devices and the same card list; 311 of 1900 lines differ. Seven are the ladder's device cards, with exactly the layout's snapped lengths against the previous 1 nm rounding ([`layout/README.md`](../../layout/README.md), manufacturing grid); 77 are the device-position comments beside them (no device moved by more than 2 nm); 227 are parasitic resistor and capacitor cards. The sum of every parasitic capacitor is unchanged to four digits (2.172e-13 F).

  | | `RFIX` | `R0` | `R1` | `R2` | `R3` | `R4` | `R5` | `R6` | `R7` |
  |---|---|---|---|---|---|---|---|---|---|
  | previous `r_length`, µm | 3.440 | 0.748 | 1.497 | 2.993 | 5.986 | 11.972 | 23.944 | 47.888 | 95.775 |
  | this `r_length`, µm | 3.440 | 0.750 | 1.495 | 2.995 | 5.985 | 11.970 | 23.945 | 47.890 | 95.775 |

  The ladder with `RFIX` sums to 97122.5 Ω against 97121.5 Ω before, +1.0 Ω (+0.001 %).
- `rcosc_top_p3_cmphfix.spice`: the P3 model of that extraction, ladder ×0.70, `RFIX` 2.408 µm as before. 312 of 1819 lines differ from the run above's model: the same seven ladder cards and the same 227 parasitics.

The calibration and stage benches of DR-0055, regenerated on this model with their original code lists, are under [`sim/row4-layout-gap`](../row4-layout-gap/README.md) as
`20261225T184403Z-calib-w2.5r20-coarse`, `20261225T184403Z-calib-w2.5r20-fine` and `20261225T184403Z-stage-w2.5r20`. They carry no measurement: the Spot fleet would not launch the block's post-layout campaign in that window, so DR-0055's figures still stand on the previous extraction.
