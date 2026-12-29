# 0059: The as-drawn `w2.5r20` bank misses the row 4 `ss` span (5.09 pt against 4.9). Row 2 step and carry misses widen. P3-model population Iq reaches 500 µA in 488 `ff` dice

- **Status**: proposed - carries out the [0055](0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md) "Decision requested" follow-ups on the landed bank: the `ss` span at the as-drawn lengths, the row 2 re-analysis and the population Iq run. Changes no ratified row or window, adds no
  per-corner trim, [0004](0004-no-active-tc-compensation-runtime-discipline.md) untouched; [0023](0023-recentre-timing-ladder-for-extracted-parasitics.md), 0055 and [0056](0056-row4-w2-5r20-landing-and-p3-model-supply-span.md) keep their own ratification gate.
- **Date**: 2026-12-10
- **Decided by**: Loom Builder (issue #614), pending operator disposition

## Context

[0056](0056-row4-w2-5r20-landing-and-p3-model-supply-span.md) landed `w2.5r20` and left three things open. Its 4.43 pt `ss` span is read on the P3 model, whose nine ladder lengths are the extracted ones x 0.70 (`RFIX` 2.408 um simulated against 3.440 um drawn), so a sweep at the drawn lengths was unmeasured. The dense 256-code row 2 analysis ([0049](0049-row2-dense-256-code-trim-analysis-step-and-monotonicity-misses-on-the-p3-extraction.md)) had not been repeated on the bank. The DR-0052 population Iq run had not been run for it. [0055](0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md) names the costs it expects (larger high-code steps, deeper block-boundary dips) and asks for the last two. This record is those three measurements.

Evidence: [`sim/row4-w25r20/`](../../sim/row4-w25r20/README.md), append-only, every unit a `klt sim` batch submission on one engine build (ngspice 47): 2048 dense trim corners, 27 stage corners, 1500 population dice, 3575 of 3575 `pass`.

**Which layout this record measured.** "As drawn" and "committed" below mean the `layout/cells/rcosc_top.gds` of 2026-12-10 (sha256 `2452839b…`), from which these decks were extracted. The GDS has since been redrawn (grid snap [#677](https://github.com/2AMLogic/gf180-rcosc/issues/677), gate redraw #675, high-sheet resistors #676, MiM jumper #678) and nothing here was re-simulated on it. Row 4 on the redrawn layout is measured separately in [`sim/row4-hres`](../../sim/row4-hres/README.md): `ss` at 0xE9 spans 4.93 pt with the 3.6 V end at +2.14 % against 48 MHz, also a miss. [0058](0058-drawn-dr-0023-ladder-fails-phres-end-rules.md) drew the 0023 ladder at 0.70x and holds its adoption (HRES.8 / HRES.9 failures on that candidate). This record was drafted as 0057; that number went to the supply-tap record on `main`.

## 1. Row 4 at the drawn lengths: a miss

The as-drawn model is the committed raw extraction with the PDK timing MiM and none of the DR-0023 ladder scaling; it differs from the P3 model in exactly the nine ladder cards. Each die at its own code nearest 48.000 MHz at 27 C / 3.3 V, held over 3.0 / 3.3 / 3.6 V x -40 / 27 / 85 C ([stage run](../../sim/row4-w25r20/results/20261210T204548Z-asdrawn-stage/table.md)).

The stage run's DUT is stored under the generator's filename `rcosc_top_p3_probed.spice` and is byte-identical to `rcosc_top_asdrawn.spice` from the as-drawn model run.

| | P3 model (0056) | as drawn | limit |
|---|---|---|---|
| calibrated code `tt` / `ff` / `ss` | 0xA3 / 0x4D / 0xBC | 0xBF / 0xA5 / 0xDD | |
| row 4 span at 27 C `tt` / `ff` / `ss` (pt) | 3.19 / 1.83 / **4.43** | 3.15 / 2.07 / **5.09** | 4.9 |
| `ss` at 27 C, 3.0 V / 3.6 V against its calibration frequency (pt) | -2.45 / +1.98 | -2.78 / +2.30 | |
| `ss` at 27 C, 3.0 V / 3.6 V against 48 MHz (%) | -2.79 / +1.63 | -2.89 / **+2.20** | -2.9 / +2.0 |
| row 5: `ff` 85 C / 3.0 V, `ff` -40 C / 3.0 V (pt) | +1.71 / -4.47 | +1.40 / -4.46 | +8.8 / -10.8 |

The 2026-12-10 extraction misses row 4 at the drawn lengths. The `ss` span is 5.09 pt, 0.19 pt over the window, with the 3.6 V end 0.20 pt outside +2.0 %. The `tt` and `ff` spans stay inside (3.15 / 2.07 pt). The nominal-die stage grid (one die per process) is within the row 5 window, with as-drawn extrema of −4.77% and +2.55% against 48 MHz. Row 5 yield is tracked in [#317](https://github.com/2AMLogic/gf180-rcosc/issues/317).

The 5.09 pt as-drawn and 4.43 pt P3 figures measure supply-induced drift at 27 °C on the nominal slow-process die. Population row 4 evidence, including mismatch and offset, remains open under #317.

**Which figure stands.** Both, for two different DUTs. The P3 figure (4.43 pt) is the bank with the [0023](0023-recentre-timing-ladder-for-extracted-parasitics.md) ladder; the as-drawn figure (5.09 pt) is the bank the 2026-12-10 GDS draws. Every row 4 / 5 / 8 record since 0023 and 0049's extracted curves read a P3 model, because 0023 is `proposed` and the schematic keeps the pre-P3 ladder basis until it is ratified ([0054](0054-row4-w25r75-landed-in-schematic-netlist-and-layout-drc-clean-lvs-match-ss-span-5-37-pt-on-the-rebuilt-extraction.md), alternatives). So the 0055 / 0056 pass is conditional: it reaches silicon only if 0023's x0.70 ladder is ratified and drawn. At the drawn lengths the `ss` calibration sits at 0xDD, and the span follows the code position, as [0055](0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md) found: `w2.5r75` reads 5.37 pt there.

## 2. Row 2: the step and carry miss widens

Dense 256-code curves on the P3 model at [0049](0049-row2-dense-256-code-trim-analysis-step-and-monotonicity-misses-on-the-p3-extraction.md)'s corners ([analysis](../../sim/row4-w25r20/results/20261210T204523Z-row2-dense-analysis/summary.md)), against 0049's `ext` curves on the same corners, in square brackets below. That reference is the frozen pre-`w2.5r20` P3 extraction, **not** the layout this record measures, and the comparison is **not bank-isolated**: the reference also has comparator-H mirror-load pfets of L = 1.0 µm (0.7 µm here, [0044](0044-row5-comparator-h-mirror-load-l07-trim-range-and-running-iq-unchanged-on-the-extraction-of-the-rebuilt-layout.md)) and its `ext` curves ran on ngspice 46 (47 here; 0049's paired A/B on a sample of codes found at most 0.133 %). Its 0.7 µm rebuild has no dense curves.

| P3 model, `w2.5r20` [DR-0049 `ext` reference] | `tt` 27 C 3.3 V | `ss` -40 C 3.0 V | `ff` 85 C 3.6 V |
|---|---|---|---|
| f[0x00] / f[0xFF], MHz | 27.734 / 116.959 | 20.823 / 92.208 | 37.479 / 143.918 |
| arithmetic-mean step, %/code (x nominal 0.3137) | 0.5865 (1.87) [0.3889 (1.24)] | 0.6104 (1.95) [0.4029 (1.28)] | 0.5472 (1.74) [0.3799 (1.21)] |
| worst positive step | +5.34% at `0xFE → 0xFF` [+1.06% at `0xF9 → 0xFA`] | +5.58% at `0xFE → 0xFF` [+1.09% at `0xF5 → 0xF6`] | +4.91% at `0xFE → 0xFF` [+1.27% at `0x9F → 0xA0`] |
| non-positive transitions | 9 [5] | 12 [8] | 8 [5] |
| steps outside nominal +/- half-LSB | 172 [119] | 192 [133] | 153 [95] |
| carries 0x7F / 0xBF / 0xDF / 0xEF -> next, % | -19.74 / -14.30 / -9.82 / -6.26 [-9.40 / -5.60 / -3.64 / -2.64] | -20.23 / -15.68 / -11.87 / -8.45 | -19.58 / -13.44 / -8.58 / -4.97 |

1. **Step size.** The arithmetic-mean step rises from 1.2 to 1.7-1.95 x nominal and 153 to 192 of 255 steps lie outside half-LSB (95 to 133 on the DR-0049 `ext` reference). The ratified step is missed by more.
2. **Monotonicity.** The four carries roughly double in depth on every corner and each curve has 3 to 4 more non-positive transitions than the DR-0049 `ext` reference.
3. At `tt`, 27 °C and 3.3 V, the `0xFE → 0xFF` step rises by 5.34% on the `w2.5r20` P3 curve and 0.76% on the DR-0049 `ext` reference. At `ss`, −40 °C and 3.0 V, the same `0xBF → 0xC0` carry drops 15.68% on the `w2.5r20` P3 curve and 7.13% on the DR-0049 `ext` reference. On the P3 curve at that corner, the two-code drop from `0xBE` to `0xC0` is 14.60%. The [DR-0055 calibration scan](0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md) gives a 13.13% drop over those two codes at `ss`, 27 °C and 3.3 V. The cold-corner steps around calibration code `0xBC` measure +0.66% into the code and +1.29% out.
4. **Range ends per curve:** `tt` covers 28.8-67.2 MHz at both ends, `ss` now reaches 67.2 MHz, `ff` still does not reach 28.8 MHz at 0x00, as [0055](0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md) reported from its scans.

The as-drawn model reads worse on the same corners (arithmetic mean 0.629-0.692 %/code, carries -21.29 / -15.74 / -11.11 / -7.23 % at `tt`); its calibration-corner curves are in the same analysis.

The dense runs used `tran 200p`. [DR-0051](0051-item-6-seeded-defect-negative-controls-and-the-fine-timing-sensitivity-pilot.md) found that reducing the step to 50 ps changed adjacent-code sensitivity. This bank has no timestep-convergence check, so the fine-step readings around `0xBC`, the `0x7E → 0x7F` step (the code pair where DR-0051 found its seeded-sensitivity check resolution-limited: ratio 5.59 at 200 ps against 9.88 at 50 ps), the `tt` frequencies and calibrated codes at `0x7E`–`0x7F`, half-LSB counts and small non-positive transitions are provisional. The axis parity comparison uses 200 ps for both scans.

## 3. Population running Iq (P3 model)

**Scope: these are P3-model results.** The population run simulates `rcosc_top_p3_cmphfix.spice` (fixed resistor 2.408 µm); the as-drawn bank has 3.440 µm. The 488/500 `ff` exceedance and the `tt` / `ss` current conclusions below are established for P3 and are not measured on the as-drawn bank.

The [0052](0052-row4-calibrated-code-running-iq-w25r75-adopted-zero-dice-at-0xff-ff-hot-high-v-finding-open.md) method on the landed bank's own layout, P3 model: 500 DR-0032 draws per process, each die calibrated at 27 C / 3.3 V and held across the 9-point grid ([analysis](../../sim/row4-w25r20/results/20261210T214500Z-population-iq-analysis/table_vs_w25r75.md)). Every die's seeds equal the `w2.5r75` campaign's, so each delta is matched on die and grid point.

**What the calibration assumes.** Each die's code comes from an 8-step bisection (first probe `0x7F`; `f < 48 MHz` goes up, otherwise down; the closer of the two final codes is kept, the lower one on a tie). It returns the nearest code only if f rises with code, and it does not: on the nominal `tt` curve `f(0x7F)` is 47.731 MHz (-0.56 %) and `f(0x80)` is 38.310 MHz, so 48 MHz is approached on both sides of that carry. A die whose first probe reads at or above 48 MHz can never be given a code above `0x7F`. The `tt` split (65 dice at `0x7E`–`0x7F`, 435 at `0xA2`–`0xA5`) is therefore a product of this search order, not a property of the population, and "calibrated code" here means the bisection's code. The `tt` Iq statistics and matched deltas hold for those codes; the 65 dice were not re-picked from full 256-code scans or re-simulated.

| | `tt` | `ff` | `ss` |
|---|---|---|---|
| calibrated codes (dice) | 0x7E (26), 0x7F (39), 0xA2-0xA5 (435) | 0x4A-0x51 | 0xBB (43), 0xBC (269), 0xBD (175), 0xBE (13) |
| dice at 0x00 / 0xFF | 0 / 0 | 0 / 0 | 0 / 0 |
| Iq over the grid, min / p50 / max (uA) | 253.3 / 341.4 / 440.4 | 303.7 / 425.1 / **550.4** | 218.0 / 288.4 / 368.7 |
| delta vs the matched `w2.5r75` die, min / p50 / max (%) | -1.08 / +4.32 / +5.61 | +2.25 / +2.97 / +3.78 | -1.44 / -0.06 / +1.81 |
| cells >= 500 uA (`w2.5r75`) | 0 of 4500 (0) | **488 of 4500**, in 488 dice (384) | 0 of 4500 (0) |

On the P3 model, zero of 4,500 sampled die/grid measurements reached the 500 µA row 8 limit in each of `tt` and `ss`. The run lacked a seeded negative control, so a population pass at those processes remains provisional under [DR-0051](0051-item-6-seeded-defect-negative-controls-and-the-fine-timing-sensitivity-pilot.md). At `ff` 488 of 500 dice reached the limit at 3.6 V and 85 °C, with a maximum of 550.375 µA. The `w2.5r75` baseline reached the limit in 384 dice and peaked at 537.5 µA. [#594](https://github.com/2AMLogic/gf180-rcosc/issues/594) tracks the hot, high-supply condition.

## Alternatives considered

- **Record why the scaled figure stands, without measuring the drawn lengths** - the committed GDS draws the longer ladder and it had never been swept; the operator is better served by the number.
- **The dense campaign as 256 single-corner requests per curve** ([`sim/trim-dense`](../../sim/trim-dense/README.md)'s shape) - the same testbench and measurement on the `klt sim` parameter axis is one sharded request per curve; it reproduces all 21 committed per-code points of the [0055](0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md) scans exactly.
- **Grade rows 4 and 5 yield from the population run** - the Monte Carlo rows and their controls belong to [#317](https://github.com/2AMLogic/gf180-rcosc/issues/317).
- **Relax the 4.9 pt window or grade at another code** - never by an agent.

## Consequences

- **Row 4 was missed on the 2026-12-10 GDS as drawn** (`ss` 5.09 pt), and stays open on the redrawn GDS ([`sim/row4-hres`](../../sim/row4-hres/README.md): 4.93 pt). The 4.43 pt of 0055 / 0056 is the P3 model's and depends on [0023](0023-recentre-timing-ladder-for-extracted-parasitics.md) being ratified and drawn.
- Row 2's step and monotonicity misses are larger than on the DR-0049 `ext` reference. The difference includes the comparator-H and simulator-build confounds of §2, so it is not the isolated size of the cost [0055](0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md) named. It is an input to the operator's decision on the bank.
- The bank remains unqualified for the row 6 USB full-speed timing target of ±0.25%. On the earlier trim curves, fractional-code dithering met the target on a windowed average only. Its performance on the landed bank remains unmeasured. [DR-0021](0021-runtime-discipline-trim-resolution-sof-loop-model.md)
- On the P3 model, row 8's `ff` population exceedance grows with the bank (488 against 384 dice); as-drawn Iq is unmeasured.
- **Not done:** the #317 Monte Carlo rows on this bank, the five-temperature axis, the #202 signoff re-grade, and the landing of the x0.70 ladder in the schematic. Ratifying or superseding 0023, 0055 and 0056 is the operator's gate, not this record's.

## Verification

- `python3 -I -m pytest -p no:cacheprovider sim/row4-w25r20/`: the as-drawn model replays the committed P3 recipe and keeps the extracted lengths; the dense request differs from `sim/trim-dense/prepare.py`'s only in the code axis; every report gap stops a curve or a die from being read; the driver never falls back to a local solver.
- `dense_tables.py --require-parity` requires all 21 DR-0055 per-code points to match the nominal P3 curve within 0.001% (observed maximum delta 0%). Partial runs without the nominal P3 curve report parity as unverified. Curve validation requires passing `fosc` measurements and the recorded bench and DUT hashes in `environment.netlist_closure`.
- `population_tables.py` requires 500 distinct dice, fleet provenance, an identified engine, passing measurements, and the expected process and bench hash for each input. Matched-die deltas require all three per-die seeds to be valid and equal on the candidate and baseline.
