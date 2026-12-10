# 0056: The landed `w2.5r20` bank and its P3 model’s 4.43-point `ss` supply span

- **Status**: proposed - carries out the landing pass for the [0055](0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md) candidate selected as the campaign DUT on #317 (2026-12-10 disposition, auto-selected under `--yolo`, not an operator ruling). Ratification of 0055 / this record keeps its normal two-key + operator gate; this record does not ratify or supersede 0055.
- **Date**: 2026-12-10
- **Decided by**: Loom Builder (issue #614), pending operator disposition

## Context

[0055](0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md) simulated the P3 model derived from the scratch-built `w2.5r20` layout (pass devices 2.5 x W, schematic `RFIX` 3.4396 um = 20 % of its issue-#16 length). Issue #614 repeats the [0054](0054-row4-w25r75-landed-in-schematic-netlist-and-layout-drc-clean-lvs-match-ss-span-5-37-pt-on-the-rebuilt-extraction.md) landing pass for the new `RFIX` length. Windows are unchanged, there is no per-corner trim, and [0004](0004-no-active-tc-compensation-runtime-discipline.md) is untouched.

## What landed

- **Schematic / netlist.** `design/rcosc_trim_bank.sch`: `RFIX` `L=12.8985u` -> `3.4396u` (17.198 x 0.20); the sixteen pass devices already carry the 2.5 x widths. `design/regen-netlist.sh` regenerated `rcosc_top`, `pvt_tb`, `smoke_test`; `design/regen-netlist.sh --check` and `design/check-netlist-consistency.py` pass (the five tracked bench copies, two provenance pins and three mc-groundwork benches follow the canonical netlist).
- **Layout** (`layout/run_checks.sh`, klayout-tools 0.4.0 / klayout 0.30.12 in a throwaway venv; `build_cells.py --check` reproduces all five cells). Only `rcosc_trim_bank.gds` and `rcosc_top.gds` change. DRC clean on all five cells; LVS match on all five (`rcosc_trim_bank` 7 tolerated resistor deltas, `rcosc_top` 7 + flattened, as for 0054); supply ERC: `vdd` / `vss` one island each, zero missing ties, 62 disclosed floating-gate findings (unchanged). `RFIX` is drawn at 3.4397 um (`_RFIX_LENGTH_NUDGE_UM`, the same 0.1 nm klayout-tools#1551 workaround 0054 used; `build_candidate.py` carries the same offset).
- **GDS identity.** `layout/cells/rcosc_top.gds` is byte-identical to `sim/row4-layout-gap/results/20261210T030348Z-build-w2.5r20/rcosc_top.gds`.
- **Raw extraction.** In `sim/row4-w25r20/results/20261210T080251Z-extract-w25r20`, `pex/rcosc_top.pex.spice` is byte-identical to the candidate build’s raw extraction. Its `RFIX` is 3.440 µm long and 2 µm wide.
- **Simulated resistor lengths.** To produce `rcosc_top_p3_cmphfix.spice`, `sim/cmph-fix/gen_dut.py` applies the [DR-0023](0023-recentre-timing-ladder-for-extracted-parasitics.md) P3 sizing. It multiplies all nine extracted trim-ladder lengths by 0.70 at fixed width, giving a 2.408 µm `RFIX`. Shortening the resistors changes the RC timing and can shift the code nearest 48 MHz. Calibration and supply span at the as-drawn resistor lengths remain unmeasured here.
- **Signoff pins.** The `rcosc_top.gds` hash changed, so `signoff/layout-envelope.json` and the item 2 / 3 / 11 manifest pins are re-pinned and `signoff-report.json` regenerated with the pinned grader (klayout-tools 0.8.0): 8 of 11 met, no row changed, `verify-report.py` passes. This is the mechanical re-pin the layout change forces, not the #202 re-grade.
- Tests that pin the `RFIX` length (`sim/trim-interface/test_harness.py`, `sim/mc-groundwork/test_mismatch_inject.py`: DR-0022's area-scaled sigma, 0.17 % / sqrt(0.20) = 0.38 %) moved with it.

## Row 4 on the P3 model

The P3 circuit matches the decks used in the DR-0055 [calibration](../../sim/row4-layout-gap/results/20261210T024746Z-calib-w2.5r20-fine/) and [supply sweep](../../sim/row4-layout-gap/results/20261210T025143Z-stage-w2.5r20/) apart from comments. Those runs supply the values below. Each die keeps its calibration code throughout the sweep.

| P3 die | Code | Calibration at 3.3 V, 27 °C (MHz) | Row 4 span, 3.0–3.6 V at 27 °C (pt) |
|---|---|---:|---:|
| `tt` | 0xA3 | 47.881 | 3.19 |
| `ff` | 0x4D | 47.950 | 1.83 |
| `ss` | 0xBC | 47.833 | **4.43** |

The sweep reports span as 100 × (high-supply frequency − low-supply frequency) / calibration frequency. At `ss`, the 4.43-point span leaves 0.47 point against the 4.9-point width screen (0xBD gives 4.52 points). The signed accuracy limits use a fixed 48 MHz reference.

| P3 `ss`, 0xBC, 27 °C | Frequency (MHz) | Error from 48 MHz | Applicable limit | Margin inside limit |
|---|---:|---:|---:|---:|
| 3.0 V | 46.6617 | −2.79% | −2.9% | **0.11 pt** |
| 3.6 V | 48.7814 | +1.63% | +2.0% | **0.37 pt** |

## Row 5 free-running accuracy on the P3 model

At `ff`/0x4D and 3.0 V, drift from the die’s 47.950 MHz calibration frequency is +1.71% at 85 °C and −4.47% at −40 °C. The same two cells measure +1.60% and −4.57% relative to 48 MHz. Across the sampled grid (three dies, 3.0/3.3/3.6 V, −40/27/85 °C), the extrema relative to 48 MHz are −4.57% (`ff`, 3.0 V, −40 °C) and +2.89% (`ff`, 3.6 V, 85 °C), within the row 5 limits of −10.8% and +8.8%.

## Not done here (left open on #614)

- **Row 2 re-analysis.** [0055](0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md) flags larger high-code steps and larger block-boundary dips (`ss` 0xBE -> 0xC0 -13.1 %), and the dense 256-code analysis ([0049](0049-row2-dense-256-code-trim-analysis-step-and-monotonicity-misses-on-the-p3-extraction.md)) has not been repeated on this bank. It is a batch campaign (`sim/trim-dense`).
- **Population Iq.** The DR-0052 method calls for 500 draws per process (`sim/row4-calibrated-iq`). The DR-0055 P3 sweep gives peak currents of 420.0 / 520.1 / 350.4 µA across nine voltage/temperature cells at each die’s calibrated code (`tt` / `ff` / `ss`). At `ff`/0x4D, 3.6 V and 85 °C, the peak exceeds the strict 500 µA limit by 20.1 µA (#594).
- Monte Carlo of the shorter `RFIX` (DR-0022 sigma now 0.38 %), the five-temperature axis, and the #202 signoff re-grade stay out of scope.

## Alternatives considered

- **Reuse the 0055 scratch build without landing**: leaves `design/`, `layout/` and `signoff/` describing `w2.5r75`, so the campaign DUT would not be the committed block.
- **Take another candidate (`r30`, `w4r40`)**: out of scope; `w2.5r20` is the selected DUT.

## Consequences

- `design/`, `layout/` and `signoff/` describe the landed `w2.5r20` bank. Its P3 model meets the row 4 span screen at `ss` (4.43 pt against 4.9 pt). The closer signed endpoint is at 3.0 V, 0.11 pt inside the lower limit. Extending this result to the as-drawn bank requires calibration and a supply sweep using its extracted resistor lengths. The operator decides whether the bank’s row 2, Iq and mismatch costs are acceptable.
