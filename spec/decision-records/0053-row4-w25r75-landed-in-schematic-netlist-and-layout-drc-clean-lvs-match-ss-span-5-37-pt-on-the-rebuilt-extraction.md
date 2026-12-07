# 0053: Row 4: the adopted `w2.5r75` bank is landed in the schematic, netlist and layout (DRC clean, LVS match); on the extraction of the rebuilt layout the `ss` span is 5.37 pt against the 4.9 pt window, so row 4 stays open

- **Status**: proposed - carries out [0052](0052-row4-calibrated-code-running-iq-w25r75-adopted-zero-dice-at-0xff-ff-hot-high-v-finding-open.md)'s
  adoption (operator ruling 2026-12-06); the row 4 result below is returned to the operator. Changes no ratified row or window, adds no
  per-corner trim, [0004](0004-no-active-tc-compensation-runtime-discipline.md) untouched.
- **Date**: 2026-12-07
- **Decided by**: Loom Builder (issue #337), pending operator disposition of the row 4 result

## Context

[0052](0052-row4-calibrated-code-running-iq-w25r75-adopted-zero-dice-at-0xff-ff-hot-high-v-finding-open.md) adopted `w2.5r75` on
measurements that were netlist text on the extraction of the OLD layout: the sixteen bank pass devices at 2.5 x W with AS/AD/PS/PD
re-derived by the extractor's rule and the base resistor `X$91` at 75 % length, the wiring parasitics left as they were
(`ss` span 4.84 pt, [0047](0047-row4-no-bank-variant-in-the-w-r-family-clears-ss-span-without-the-0xff-iq-rise.md); calibrated-code Iq
+2.75..+5.42 %, 0052). The ruling sends the bank through schematic, regenerated netlist, layout, DRC/LVS and re-extraction, with the
rows re-checked on the rebuilt layout. This record is that pass.

## What landed

- **Schematic and netlist.** `design/rcosc_trim_bank.sch`: `SW0..SW7` = `PW0..PW7` at W 24/16/12/8/6/5/4/3 -> 60/40/30/20/15/12.5/10/7.5 um,
  `L=0.28u` unchanged; `RFIX` L 17.198 -> 12.8985 um (75 %). `R0..R7`, the per-bit inverters and the cell pins are unchanged;
  `design/rcosc_top.sch` changes in its header only. `design/regen-netlist.sh` regenerated the three netlists and its `--check`
  passes; `design/check-netlist-consistency.py` is OK once the five tracked bench copies, the two provenance pins and the three
  generated `sim/mc-groundwork` benches follow the canonical netlist. The lengths stay in the committed ladder basis: the
  [0023](0023-recentre-timing-ladder-for-extracted-parasitics.md) x0.70 ladder transform remains a simulation step applied to the
  extracted lengths (12.8985 x 0.70 = 9.02895 um, the simulated variant's base resistor).
- **Layout.** Rebuilt with the pinned geometry toolchain after a baseline `layout/build_cells.py --check` reproduced all five
  committed cells byte for byte. Only `rcosc_trim_bank.gds` and `rcosc_top.gds` (their LVS references and reports) change; the bias
  and the two comparator cells are byte-identical. `RFIX` at 12.8985 um reproduces [klayout-tools#1551](https://github.com/2AMLogic/klayout-tools/issues/1551)
  (one 219 nm end contact, `contact.width.1`) and gets the same 0.1 nm layout-only nudge `R1` carries (drawn 12.8986 um, < 0.001 %).
  DRC clean on all five cells; LVS match on all five (`rcosc_trim_bank` 7 tolerated resistor deltas of at most 0.034 %, was 6;
  `rcosc_top` 7 plus the flattened topology, was 6); supply ERC one island per supply with 62 `erc.floating_gate` findings (the
  disclosed Contact-omission artifact, count unchanged); `build_cells.py --check` passes. `rcosc_top.gds` changed, so
  `signoff/layout-envelope.json` and the item 2 / 3 / 11 manifest pins are re-pinned and `signoff-report.json` re-graded: 8 of 11,
  no row changed status or reason.
- **Extraction of the rebuilt layout**: `sim/row4-w25r75/results/20261207T112213Z-extract-w25r75` (`sim/cmph-fix/gen_dut.py`'s recipe).
  `sim/row4-w25r75/compare_dut.py` checks it against the sim-only variant: the same 98 device cards with the same models and
  parameters (one within-tolerance delta, `X$91` 9.02895 -> 9.0293 um on the extractor's 1 nm grid) and the same connectivity.
  Its parasitics are the rebuilt cell's own and are NOT the variant's: 475 capacitors summing to 2205 fF against 1702 fF, 322
  resistors 9298 against 8046 ohm.
- **The P3 transform needed a fix first.** `sim/recentre/pexlib.py` `sizing` recognised the nine ladder resistors by the committed
  extraction's literal lengths and silently left the rebuilt `RFIX` (extracted as 12.899U) unscaled, which is not the adopted bank.
  It now scales every `ppolyf_u_1k` card that is not a bias-divider length and requires exactly nine scaled ladder resistors
  (`sim/recentre/test_pexlib.py`); both committed extractions reproduce byte-identically under it.

## Re-measured on the rebuilt extraction

Nominal dies (`tt` / `ff` / `ss`), each at its own code nearest 48.000 MHz at 27 C / 3.3 V, held over 3.0 / 3.3 / 3.6 V x -40 / 27 /
85 C. `klt sim` batch submissions; every request `pass` (`20261207T113907Z-calib` 96 requests, `20261207T115421Z-stage` 9 requests /
27 cells, `20261207T115421Z-iq` 12 requests / 108 cells; tables by `sim/row4-w25r75/tables.py`).

| | rebuilt `w2.5r75` | `w2.5r75` as text ([0047](0047-row4-no-bank-variant-in-the-w-r-family-clears-ss-span-without-the-0xff-iq-rise.md)) | committed layout ([0043](0043-row5-comparator-h-mirror-load-l07-reconfirmed-on-the-extraction-of-the-rebuilt-layout-ff-hot-low-v-clears.md)) | limit |
|---|---|---|---|---|
| calibrated code `tt` / `ff` / `ss` | 0xB3 / 0x5B / 0xDD | - / - / 0xD4 | 0xA4 / 0x4F / 0xD4 | |
| f at that code, MHz | 48.169 / 47.947 / 48.118 | - / - / 47.724 | 47.911 / 47.967 / 48.038 | |
| trim ends 0x00 / 0xFF, MHz `tt` | 26.494 / 68.623 | | 28.611 / 76.381 | 28.8-67.2 |
| trim ends 0x00 / 0xFF, MHz `ff` | 34.546 / 86.187 | | 37.571 / 96.921 | |
| trim ends 0x00 / 0xFF, MHz `ss` | 21.027 / 55.702 | | 22.617 / 61.368 | |
| row 4 span at 27 C, pt: `tt` / `ff` / `ss` | 3.22 / 1.83 / **5.37** | - / - / 4.84 | 3.51 / 2.00 / 6.09 | 4.9 |
| row 5: `ff` 85 C / 3.0 V, `ff` -40 C / 3.0 V (pt) | +1.56 / -4.23 | | +1.66 / -4.40 | +8.8 / -10.8 |
| row 8 at the calibrated code, uA (max of 9 cells) `tt` / `ff` / `ss` | 420.1 / 519.5 / 372.2 | 426.1 / 537.5 / 371.2 (population maxima, 0052) | | < 500 |
| row 8 cells >= 500 uA at the calibrated code `tt` / `ff` / `ss` | 0 / 1 / 0 | 0 / 384 of 4500 / 0 | | |
| row 8 at 0xFF, uA (max of 9 cells) `tt` / `ff` / `ss` | 646.9 / 865.7 / 504.5 | 868.3 (0047) | | recorded fact |

Reading:

1. **Row 4 is not met on the rebuilt layout.** The `ss` span at 27 C is 5.37 pt (-2.95 / +2.42) against the 4.9 pt window. The bank
   improves it by 0.72 pt over the committed layout (6.09), about half of what the text variant showed (4.84, 1.25 pt). `tt` and
   `ff` spans move by less (3.51 -> 3.22, 2.00 -> 1.83).
2. **The rebuilt layout is slower than its text model.** At the committed layout's codes it reads 43.386 / 45.534 / 43.797 MHz
   (`tt` 0xA4, `ff` 0x4F, `ss` 0xD4), 9.4 / 5.1 / 8.8 % below the committed layout; the calibrated codes move to 0xB3 / 0x5B /
   0xDD and every trim end falls by 7.0-11.1 %. The text variant borrowed the old cell's wiring and could not see this. The
   attribution of the 0.53 pt between 4.84 and 5.37 (added capacitance against the nine-code shift of the `ss` calibration point)
   is not done here.
3. **Row 5 holds** (+1.56 pt at `ff` 85 C / 3.0 V, -4.23 pt at `ff` -40 C), as expected for a change that touches neither
   comparator.
4. **Row 2**: each die's range still brackets 48.000 MHz. Per die the ratified 28.8-67.2 MHz window is covered by `tt` only
   (26.494-68.623 MHz); `ff` does not reach 28.8 at 0x00 and `ss` does not reach 67.2 at 0xFF, as on the committed layout.
   The `ss` headroom above 48 MHz shrinks from 27.9 % (61.368 MHz) to 16.0 % (55.702 MHz) at 0xFF.
5. **Row 8** (per [0052](0052-row4-calibrated-code-running-iq-w25r75-adopted-zero-dice-at-0xff-ff-hot-high-v-finding-open.md): each
   die at its calibrated code, absolute figure): `tt` and `ss` are met with margin; the one `ff` cell at or above 500 uA
   (519.5 uA, 3.6 V, 85 C) is the fast-corner hot/high-V finding that stays open in
   [#594](https://github.com/2AMLogic/gf180-rcosc/issues/594). 0xFF remains a code no die uses; its current is a recorded fact.
6. The `ss` code scan keeps the [0014](0014-trim-bank-pass-switch-restructure.md) block-boundary dips (0xDF -> 0xE0 49.352 ->
   44.166 MHz, also 0xE7 -> 0xE8 and 0xEF -> 0xF0).

## Alternatives considered

- **Stop before the design edit until a rebuilt layout can be measured** - the ruling orders the landing, and the rebuilt layout's
  parasitics cannot be had without landing it; the re-measurement is the landing's own step.
- **Take `w3r65` instead** (4.68 pt as text, [0045](0045-row4-w3r65-bank-candidate-measured-on-the-rebuilt-layout-extraction-ss-span-clears-but-code-0xff-running-iq-rises-20-28-percent.md))
  or a width between the two - not this record's call: ruling q136 says not to adopt `w3r65` on the Builder's own, and a further
  bank search is out of the issue's scope. It is an option for the operator (decision block on #337).
- **Relax the 4.9 pt window or grade at another code** - never by an agent; the window and the per-die calibrated-code basis
  ([0032](0032-rows-4-5-per-die-calibrated-basis-and-monte-carlo-on-dr0028.md)) stand.
- **Land the DR-0023 x0.70 ladder in the schematic together with the bank** - DR-0023 is `proposed`; landing it is a separate
  ratification, so the bank keeps the committed ladder basis.

## Consequences

- The design sources, the netlists and the layout now carry the bank the ruling adopted, verified DRC-clean and LVS-matched; **row
  4's `ss` span remains open at 5.37 pt** and the issue returns to the operator with these numbers.
- Tooling: the settled-netlist recipe (P3 transform) is safe for any future ladder length and fails loudly on a partial transform.
  The extraction renumbers its nets, so `sim/recentre/pexlib.py` `HUB_NAME` and `sim/row45-attribution/gen_stage_requests.py`
  `PROBES` do not apply to this DUT; use frequency-only benches.
- [0022](0022-mc-matching-model-trim-ladder-resistors-and-mim-capacitor.md)'s unit-scale sigma for `RFIX` follows its area:
  0.17 % at 17.198 um becomes 0.196 % at 12.8985 um (the injector derives it from the netlist; nothing to re-derive by hand).
- Every row figure of [0047](0047-row4-no-bank-variant-in-the-w-r-family-clears-ss-span-without-the-0xff-iq-rise.md) and
  [0052](0052-row4-calibrated-code-running-iq-w25r75-adopted-zero-dice-at-0xff-ff-hot-high-v-finding-open.md) is a text-variant figure on the old
  layout's parasitics. For the rows 4 and 5 spans the rebuilt layout is the evidence of record from here.
- **Not done**: the 1500-die per-die calibrated-code Iq population and the Monte Carlo rows on this DUT (the nominal dies above
  are three dice); attribution of the text-to-layout gap; the five-temperature axis (three points, the repo's PVT grid).
- Fleet note, not evidence: the first calibration submission was refused whole (exit 87, `batch_runner_version_mismatch`: fleet
  runner klt 0.9.0 against the host client 0.10.1 during the fleet's image roll that morning); it was resubmitted after the roll
  and every request of record passed.
