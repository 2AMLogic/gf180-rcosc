# sim/row4-p3-drawn - row 4 on the DR-0023 ladder drawn at 0.70x (issue #633)

[DR-0023](../../spec/decision-records/0023-recentre-timing-ladder-for-extracted-parasitics.md) (still `proposed`) shortens the nine
trim-ladder resistors to 0.70x; every row-4 figure since [DR-0055](../../spec/decision-records/0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md)
applies that factor to the *extracted* lengths in software. This directory draws it: the landed `w2.5r20` bank ([DR-0056](../../spec/decision-records/0056-row4-w2-5r20-landing-and-p3-model-supply-span.md))
with `RFIX` and `R0`..`R7` at 0.70x in the netlist, so `layout/build_cells.py` draws them at that length, then the committed
check recipe and the committed calibration / supply benches on the extraction of that geometry with the ladder left as extracted.
Outcome: [DR-0057](../../spec/decision-records/0057-drawn-dr-0023-ladder-fails-phres-end-rules.md).
Nothing under `layout/`, `design/` or `signoff/` is written; adoption of the ladder is not started here. Append-only. All SPICE is
`klt sim --batch-set ... --backend batch --wait-for-capacity 600` via `sim/row4-w25r75/run.sh`; no local solver loop.

## Tools

- `build_p3.py OUT [--control]` - the candidate's OWN layout, checks and extraction in a scratch tree. The generator, the LVS
  reference machinery, the ERC spec and `design/netlist/rcosc_top.spice` are copied to a scratch dir; the nine ladder `r_length`s are
  scaled in the copy (4-decimal grid, half-up; the eight `R0`..`R7` land on DR-0023's own table), the two explicit ladder length
  overrides `layout/build_cells.py` carries (`_R1_LENGTH_NUDGE_UM`, `_RFIX_LENGTH_NUDGE_UM`, the klayout-tools#1551 0.1 nm nudges)
  are re-pointed at the new schematic lengths with the nudge kept only where a length sits on the half-nanometre grid tie, and the
  cells are drawn by the copy under the pinned geometry toolchain (`layout/run_checks.sh`'s pair, on PATH). Then the
  `layout/run_checks.sh` recipe: DRC, extract and LVS on all five cells and the supply ERC on `rcosc_top` (`OUT/reports/`); then
  `sim/cmph-fix/gen_dut.py`'s `klt extract --parasitics` and the gen_dut recipe at `r_scale` 1.0 - the actual drawn resistor lengths
  (`OUT/rcosc_top_p3drawn.spice`). `OUT/build.json` and `OUT/lengths.md` carry the schematic / drawn / extracted lengths, the check
  verdicts and the hashes. DRC and LVS failures are recorded, not asserted away. `--control` (scale 1.0, no override edit) must
  reproduce the committed `layout/cells/rcosc_top.gds` and the committed raw extraction byte for byte.
- `drc080_compare.py CONTROL.gds CANDIDATE.gds OUT` - the newer klt gf180mcu deck (through `uvx`) on the committed and the
  candidate trim bank, every rule counted, as a DIFFERENCE. The pinned deck has no rule on the poly-resistor layers, so by itself it
  cannot say whether the 0.524 um `R0` breaks a resistor rule; the newer deck does carry them, but also the `*.ongrid.1` class the
  pinned-toolchain drawing trips everywhere (#204), so it is read as a difference, never as a verdict.
- `tables_p3.py BUILD CALIB STAGE OUT` - row 4 with the SIGNED errors: measured frequencies at 27 C over 3.0 / 3.3 / 3.6 V, the span on
  the held-code frequency at 3.3 V (limit 4.9 pt), each endpoint's error from a fixed 48 MHz against -2.9 % / +2.0 % (the ratified row,
  README spec table) with its margin, the row 5 figures, the hashes and the batch receipts. `sim/row4-layout-gap/tables.py`
  reports the same cells against the calibration frequency only. The default selects the closest sampled code. With
  `--bisect-probes EXTRA_CALIB_DIR`, it follows DR-0032 from virtual bounds -1 and 256, requires each visited code's
  measured frequency and selects the nearer final bracket (lower on a tie). It checks the executed bench hash, DUT
  closure, supply and eight trim sources before labelling each measurement.
- Requests: `sim/row4-layout-gap/gen.py DUT calib|stage ...` (the committed benches), submitted with `sim/row4-w25r75/run.sh`.

## Results (append-only; `lengths.md`, `table.md`, `summary.md`, `row4.md` in each run directory)

- `*-build-control`: the committed bank through this builder. `rcosc_top.gds` byte-identical to `layout/cells/rcosc_top.gds` and to
  the `w2.5r20` candidate build's; the raw extraction byte-identical to `sim/row4-w25r20/results/20261210T080251Z-extract-w25r20`;
  DRC clean x5, LVS match x5 (7 / 7 tolerated resistor deltas), supply ERC 0 findings (62 disclosed floating-gate).
- `*-build-p3drawn`: the candidate. Pinned DRC clean on all five cells; LVS match on all five (`rcosc_trim_bank` 9 tolerated resistor
  deltas - the shorter the body, the larger the 1 nm grid snap as a fraction, all within 0.1 % - and 9 + flattened on `rcosc_top`);
  supply ERC `vdd` / `vss` one island each, zero missing ties, 62 disclosed floating-gate findings (unchanged), the report pinned to
  the new GDS hash. The pinned DRC deck omits the resistor-end rules measured below.

  | resistor | schematic | drawn (generator) | explicit override | extracted | landed bank (extracted) |
  |---|---|---|---|---|---|
  | RFIX | 2.4077 | 2.4077 | 2.4077 | 2.408 | 3.44 |
  | R0 | 0.5237 | 0.5237 | - | 0.524 | 0.748 |
  | R1 | 1.0476 | 1.0476 | 1.0476 | 1.048 | 1.497 |
  | R2 | 2.0951 | 2.0951 | - | 2.095 | 2.993 |
  | R3 | 4.1901 | 4.1901 | - | 4.19 | 5.986 |
  | R4 | 8.3803 | 8.3803 | - | 8.38 | 11.972 |
  | R5 | 16.7607 | 16.7607 | - | 16.761 | 23.944 |
  | R6 | 33.5213 | 33.5213 | - | 33.521 | 47.888 |
  | R7 | 67.0426 | 67.0426 | - | 67.043 | 95.775 |

  Neither new override length sits on the half-nanometre grid tie (1047.6 nm and 2407.7 nm), so the overrides equal the
  schematic values: the committed nudges (1.4966 on 1.4965, 3.4397 carried on 3.4396) are not needed at the new lengths, and the
  trim bank passes the pinned deck without one. Switch sizing, resistor widths (2 um) and the timing MiM are the landed bank's.
- `*-drc080-compare`: under the newer deck the candidate adds no rule (`rules_added_by_candidate` empty) and every non-`ongrid`
  finding is identical per instance; the two resistor-layer rules that deck reports, `sab.separation.contact.1` and
  `poly2.enclosing.sab.1`, carry 2 findings on every one of the nine ladder resistors in BOTH builds - the pinned-toolchain
  generator's resistor-end construction is common to the two banks.
- [R0 layer measurements](results/20261221T205200Z-r0-hres/measurement.md): each end on both GDS files has 0.100 µm
  of contact-to-SAB space against HRES.8's 0.220 µm minimum and zero widthwise SAB overlap against HRES.9's 0.280 µm
  minimum. Pplus is a single central rectangle. The extracted 0.524 µm marker length does not establish PHRES body
  length between contacted Pplus heads. Hold adoption pending corrected end geometry and a fresh extraction.
- `*-calib-p3drawn` (39 single-corner requests, 13 codes per die around the P3 model's codes, 27 C / 3.3 V): `tt` 0xA3 48.154 MHz
  (+0.32 %), `ff` 0x4D 48.039 (+0.08 %), `ss` 0xBC 48.056 (+0.12 %) - the closest codes within these samples, 0.2-0.5 % faster than the P3 model. `ss` 0xBF 49.559 ->
  0xC0 42.734 MHz is the DR-0014 carry dip (-13.8 %), above the sampled `ss` crossing. Step at the sampled codes:
  `tt` 0.68-0.84, `ff` 0.42-0.51, `ss` 0.80-1.05 %/code.
- `*-stage-p3drawn` (9 requests: 3 dies x 3 supplies x -40 / 27 / 85 C, each die on its closest sampled code) and `*-row4-p3drawn`:

  | 27 C, each die on its code | `tt` 0xA3 | `ff` 0x4D | `ss` 0xBC | limit |
  |---|---|---|---|---|
  | row 4 span, 3.6 V - 3.0 V (pt) | 3.15 | 1.81 | **4.48** | 4.9 |
  | 3.0 V: MHz, error from 48 MHz | 47.3273, -1.40 % | 47.5531, -0.93 % | 46.8774, -2.34 % | -2.9 % |
  | 3.6 V: MHz, error from 48 MHz | 48.8444, +1.76 % | 48.4213, +0.88 % | 49.0318, **+2.15 %** | +2.0 % |
  | row 5 `ff` 85 C / 3.0 V, `ff` -40 C / 3.0 V (pt) | | +1.70 / -4.46 | | +8.8 / -10.8 |

  At 0xBC the `ss` span fits by 0.42 pt and the signed high endpoint misses by 0.15 pt.
  The candidate scan ends at 0xC3. The earlier P3 model has another crossing near 0xCB/0xCC.
  Selection by DR-0032 and the per-die row verdict are pending.

The [supplementary bisection probes](results/20261221T205000Z-bisect-probes/README.md) list the missing measurements
and the command to replay their results. The original 39-code scan and the stage reports are retained as measured.

Every unit passed (calibration 39 of 39, stage 9 of 9), one engine build (ngspice 47) across both runs; `exit-code.txt` of the
calibration run reads 1 because five of its pass-1 jobs were accepted but not launched within the 600 s capacity wait: three were
resubmitted by `run.sh`'s second pass and passed, two finished after the wait, and the two still-queued duplicates
(`klt-sim-64183405c31d`, `klt-sim-e5391d6d8049`) were cancelled once pass 2 had passed both requests.

Hashes (`*-build-p3drawn/build.json`): `rcosc_top.gds` `797d7b38b6c861a54c29203d30a408dd0cf21fe32e4cb59e568612352f87ab94`,
`rcosc_trim_bank.gds` `3bab028969955d3b7a8f5c934fe2a9427dddda4dffdbf6146c04ac9933156c9c`, raw extraction
`ecf393246eb30dc68b982526ae98b7c7233d86341189fb1a530ccb02e052faa6`, simulated `rcosc_top_p3drawn.spice`
`c92ca9c92c34359f4e031e72c9ebd9dc9e30dbe4bb3eefd1ca305c7687e579e3` (in every stage report's netlist closure).

Not in this directory: landing the ladder in `design/` and `layout/` (the DR-0056 pass), Monte Carlo and the head-resistance share
of the 0.52 um `R0` on the binary weights, the 1500-die population Iq, the dense row 2 re-analysis, a five-temperature axis.
