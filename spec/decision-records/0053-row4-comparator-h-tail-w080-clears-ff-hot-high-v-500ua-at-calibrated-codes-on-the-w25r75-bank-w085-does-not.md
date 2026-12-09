# 0053: Row 8 / DR-0003 row 4 running Iq: comparator-H tail W x0.80 on the adopted `w2.5r75` bank brings ff hot/high-V under 500 uA at calibrated codes (0 of 4 500 cells, worst 492.5 uA); x0.85 leaves 3 cells; the lever's ss row-4 span cost is measured and is not adopted here (#594)

- **Status**: proposed - simulation-only measurement. Changes no ratified row figure or window and no schematic, netlist or layout file;
  the 500 uA running row is not relaxed and the ff finding of [0052](0052-row4-calibrated-code-running-iq-w25r75-adopted-zero-dice-at-0xff-ff-hot-high-v-finding-open.md) is not waived.
  Adoption needs a ratifying operator decision and a separate issue. Per-die basis ([0032](0032-rows-4-5-per-die-calibrated-basis-and-monte-carlo-on-dr0028.md)) unchanged; no per-corner trim.
- **Date**: 2026-12-08
- **Decided by**: Loom Builder (issue #594); disposition of the result belongs to the operator

## Context

[0052](0052-row4-calibrated-code-running-iq-w25r75-adopted-zero-dice-at-0xff-ff-hot-high-v-finding-open.md) left one open finding: in the
matched L=1 um control 374 of 4 500 ff cells (500 dice x 9 grid points) read >= 500 uA at their calibrated codes, and `w2.5r75`
(adopted by the operator ruling on #337) has 384, worst 537.5 uA (die 370, `0x49`, 3.6 V, 85 C), all at 85 C / 3.6 V.
[0050](0050-row8-comparator-h-tail-w085-clears-500ua-at-calibrated-codes-not-at-0xff.md) had screened the comparator-H tail W x0.85 lever on the
27-cell corner grid only. Issue #594 asks for a lever measured on the 4 500-cell population.

## Evidence

Same method, population and fleet invocation as 0052 (DR-0032 draws, 500/process, seed 20261008, per-die in-session calibration at
27 C / 3.3 V, grid 3.0/3.3/3.6 V x -40/27/85 C, `klt sim --backend batch --wait-for-capacity 600`). The lever is netlist text on top of the
`w2.5r75` bank on the same extraction: the eight comparator-H tail fingers X$39..X$46 at W x0.85 (`w2.5r75t85`) and x0.80 (`w2.5r75t80`).
Baseline = the committed `w2.5r75` campaign and L=1 um control; the control is re-run only for dice whose calibrated code moved. Dice at `0xFF`: 0 of 1 500 for both levers.
Run dirs and commands: `sim/row4-calibrated-iq/` (README, "Lever campaign"); tables `results/20261208T061752Z-analysis-w2.5r75t85/table_vs_w25r75.md` and `results/20261208T061752Z-analysis-w2.5r75t80/table_vs_w25r75.md`.

| process | quantity | `w2.5r75` | tail x0.85 | tail x0.80 |
|---|---|---|---|---|
| ff | cells >= 500 uA (of 4 500) | 384 | **3** | **0** |
| ff | worst absolute (die 370, 3.6 V, 85 C) | 537.5 uA | 503.6 uA (`0x4A`) | **492.5 uA** (`0x4B`) |
| ff | delta vs `w2.5r75` (matched die, own code), p50 | - | -6.08 % | -8.10 % |
| tt | max Iq / cells >= 500 | 426.1 / 0 | 403.2 / 0 | 396.0 / 0 |
| ss | max Iq / cells >= 500 | 371.2 / 0 | 355.2 / 0 | 349.3 / 0 |
| ff | row 4 supply span at 27 C (pt) min/p50/max | 1.44 / 1.75 / 2.07 | 1.49 / 1.83 / 2.13 | 1.54 / 1.88 / 2.19 |
| tt | row 4 supply span (pt) min/p50/max | 2.61 / 2.98 / 3.34 | 2.73 / 3.07 / 3.46 | 2.80 / 3.11 / 3.49 |
| ss | row 4 supply span (pt) min/p50/max | 4.47 / 4.88 / 5.31 | 4.61 / 4.96 / 5.47 | 4.60 / 5.02 / 5.49 |
| ss | row 4 dice inside (-2.9, +2.0) % at all 27 C points | 48 | 11 | 2 |
| tt/ff | row 4 dice inside the window | 500 / 500 | 500 / 500 | 500 / 500 |
| all | row 5 dice inside (-10.8, +8.8) % (of 500) | 500 | 500 | 500 |
| all | dice at `0xFF` | 0 | 0 | 0 |
| ff | calibrated-code range (occupancy) | `0x49`-`0x50` | `0x4A`-`0x51` | `0x4B`-`0x52` |

Calibration residual |e| max stays <= 0.61 % in every process (lever vs baseline within 0.012 pt). The lever moves most dice's calibrated
code up by 1-3 steps (1314 of 1500 die-process pairs at x0.85, 1478 of 1500 at x0.80; ff: x0.80 +1 on 58, +2 on 428, +3 on 14 dice) and the headroom to the code rail stays >= 40 codes.

Reading:

1. **x0.80 meets the ratified 500 uA row at calibrated codes in all three processes** (ff 0 of 4 500, worst 492.5 uA; margin 7.5 uA = 1.5 %).
   **x0.85, the DR-0050 lever, does not on the 4 500-cell population**: 3 ff cells remain >= 500 uA, worst 503.6 uA. The 27-cell screen's 474.5 uA worst did not carry over to the mismatch tail.
2. **Cost on row 4's supply span.** The span basis here is the DR-0032 grader basis (e vs 48 MHz per die), not DR-0047's nominal-die 4.84 pt. On that basis the
   adopted `w2.5r75` already exceeds 4.9 pt at ss (p50 4.88, max 5.31; only 48 of 500 ss dice inside the window). The x0.80 lever adds +0.14 pt at p50 and +0.18 pt at max
   (ss p50 5.02, max 5.49) and cuts the dice inside the window from 48 to 2. tt and ff stay fully inside. So "ss span <= 4.9" holds for the lever exactly as far as it held for
   `w2.5r75` (no better than on its own basis) and is measurably worse: it is **not** "the other rows still passing" without qualification.
3. Row 5 (all nine points), the code rails and calibration residual are unaffected.

## Decision

Proposed finding, not an adoption: **a lever inside the block's area exists for the ff hot/high-V failure on the 4 500-cell population** - comparator-H tail W x0.80 on the
`w2.5r75` bank - but it trades the ff running-Iq row for a small additional ss row-4 span penalty on a row that is already outside its window at ss on this basis. Whether to
accept that trade, or to look for a lever without the span cost, is returned to the operator. The 500 uA row is not relaxed, the ss span window is not relaxed, and nothing is waived.
No schematic/netlist/layout change is made here.

## Alternatives considered

- **x0.85 (DR-0050)** - measured; leaves 3 ff cells >= 500 uA (worst 503.6 uA), so it does not close the finding.
- **x0.70** - generated and submitted, but the run was cut off before its `tt` leg returned; no table is drawn from it. A stronger lever would deepen the ss span cost seen at x0.80 and is not needed to answer the question.
- **Bias-current scaling with corner / supply-dependent trim** - not measured (needs a circuit change outside a tail-W netlist edit and conflicts with the no-per-corner-trim stance of 0032/0004).
- **Waive the ff finding** - refused by the operator ruling on #337.

## Consequences

- Closes the measurement half of #594. Follow-ups needing operator decision: (a) adopt tail x0.80 (separate issue; schematic, netlist, layout, re-extraction, row 4/5/8 re-grade) accepting the ss span cost; or (b) keep the finding open.
- The 7.5 uA margin at the worst die is thin; a layout-extracted re-measure after any adoption must confirm it.
- The x0.70 directory is incomplete evidence kept for traceability only.
