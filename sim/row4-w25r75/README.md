# sim/row4-w25r75 - the adopted `w2.5r75` trim bank on the rebuilt layout (issue #337, row 4)

For issue #675 on the later `w2.5r20` bank, use the [gate-redraw calibration instructions](#gate-redraw-calibration-for-issue-675).

Operator ruling 2026-12-06 ([0052](../../spec/decision-records/0052-row4-calibrated-code-running-iq-w25r75-adopted-zero-dice-at-0xff-ff-hot-high-v-finding-open.md))
adopts `w2.5r75`. This directory holds the evidence taken once that bank is real: the sixteen pass devices at 2.5x W and `RFIX` at 75 % length in
`design/rcosc_trim_bank.sch`, the regenerated netlist, and the rebuilt `layout/cells/rcosc_trim_bank.gds` / `rcosc_top.gds`
([0054](../../spec/decision-records/0054-row4-w25r75-landed-in-schematic-netlist-and-layout-drc-clean-lvs-match-ss-span-5-37-pt-on-the-rebuilt-extraction.md)).
Every earlier `w2.5r75` number ([0047](../../spec/decision-records/0047-row4-no-bank-variant-in-the-w-r-family-clears-ss-span-without-the-0xff-iq-rise.md),
[0052](../../spec/decision-records/0052-row4-calibrated-code-running-iq-w25r75-adopted-zero-dice-at-0xff-ff-hot-high-v-finding-open.md)) was netlist text on
the extraction of the OLD layout, old wiring parasitics included. All SPICE is `klt sim --batch-set ... --backend batch --wait-for-capacity 600`
(`run.sh`); nothing here runs a local solver loop. Append-only.

```
export PATH=<venv with the pinned layout toolchain>/bin:$PATH        # layout/run_checks.sh pins; never the host klt
python3 -I sim/cmph-fix/gen_dut.py --out sim/row4-w25r75/results/<ts>-extract-w25r75 --title "<run's first header line>"
python3 -I sim/row4-w25r75/compare_dut.py sim/row4-w25r75/results/<ts>-extract-w25r75     # writes compare_vs_variant.md
python3 -I sim/row4-w25r75/gen.py calib OUTDIR tt:0x00,0xA0,... ff:... ss:...              # 27 C / 3.3 V, one request per code
python3 -I sim/row4-w25r75/gen.py stage OUTDIR tt=0xB3,ff=0x5B,ss=0xDD                     # 9 requests, frequency only
python3 -I sim/row4-w25r75/gen.py iq OUTDIR 0xB3 0x5B 0xDD 0xFF                            # running Iq, 27 cells per code
sim/row4-w25r75/run.sh OUTDIR                                                             # batch fleet; resubmits only a version-skew refusal
python3 -I sim/row4-w25r75/tables.py calib|stage OUTDIR                                   # writes OUTDIR/table.md
python3 -I sim/row4-w25r75/tables.py iq IQDIR --calib CALIBDIR
```

- `results/20261207T112213Z-extract-w25r75`: the settled DUT on the rebuilt layout, by `sim/cmph-fix/gen_dut.py`'s recipe
  (`klt extract --parasitics` of the rebuilt `layout/cells/rcosc_top.gds`, then the DR-0023 P3 ladder x0.70 transform):
  `pex/rcosc_top.pex.{spice,extract.json}` and `rcosc_top_p3_cmphfix.spice` (the file name is the recipe's; the header line names the bank).
- `compare_dut.py` -> `compare_vs_variant.md`: against `sim/row4-nonron/variant.py` `w2.5r75` on the old extraction, all 98 device cards carry the same
  model and parameters (one within-tolerance delta: `X$91` 9.02895 um as simulated, 9.0293 um on the extractor's 1 nm grid) and the connectivity is
  identical. The parasitic cards are the rebuilt cell's own: 475 capacitors summing to 2205 fF against 1702 fF for the text variant, 322 resistors 9298
  against 8046 ohm.
- `results/20261207T113907Z-calib` (96 requests: `tt` 0x00 / 0xA0-0xB9 / 0xFF, `ff` 0x00 / 0x46-0x5F / 0xFF, `ss` 0x00 / 0xD0-0xF5 / 0xFF; `table.md`):
  codes nearest 48.000 MHz at 27 C / 3.3 V **tt 0xB3 48.169 MHz, ff 0x5B 47.947 MHz, ss 0xDD 48.118 MHz**, against 0xA4 / 0x4F / 0xD4 on the
  committed layout. Trim ends 0x00 / 0xFF in MHz: tt 26.494 / 68.623, ff 34.546 / 86.187, ss 21.027 / 55.702 (committed layout 28.611 / 76.381,
  37.571 / 96.921, 22.617 / 61.368). The `ss` scan keeps its DR-0014 block-boundary dips (0xDF -> 0xE0, 0xE7 -> 0xE8, 0xEF -> 0xF0).
- `results/20261207T115421Z-stage` (`table.md`): error against the same die's 3.3 V / 27 C frequency, as in DR-0043. **Row 4 span at 27 C:
  tt 3.22, ff 1.83, ss 5.37 pt** (text variant `ss` 4.84; committed layout 3.51 / 2.00 / 6.09) - `ss` exceeds the 4.9 pt window. Row 5: ff 85 C / 3.0 V
  +1.56 pt, ff -40 C / 3.0 V -4.23 pt (limits +8.8 / -10.8). The temperature axis is the repo's PVT grid (-40 / 27 / 85 C), three points.
- `results/20261207T115421Z-iq` (`table.md`): running Iq, same integrator bench as `sim/row45-rerun/gen_row5_iq_schematic.py`. Each die at its own
  calibrated code, max of 9 cells: **tt 420.1 uA (0 cells >= 500 uA), ff 519.5 (1 cell, 3.6 V 85 C), ss 372.2 (0)**; at 0xFF tt 646.9 / ff 865.7 /
  ss 504.5 uA.

Reading and disposition: [0054](../../spec/decision-records/0054-row4-w25r75-landed-in-schematic-netlist-and-layout-drc-clean-lvs-match-ss-span-5-37-pt-on-the-rebuilt-extraction.md).
The rebuilt layout reads 5.1-9.4 % below the committed layout at the committed layout's codes (`ss` / 0xD4: 8.2 % below the text variant; its
parasitics are the wider cell's own), the calibrated codes move up by 9-15, and the `ss` span lands at 5.37 pt: row 4 is not met on the bank's own
extraction.

- The P3 transform needed a fix first: `sim/recentre/pexlib.py` `sizing` recognised the ladder by the committed extraction's literal lengths and
  silently left a rebuilt `RFIX` (extracted as 12.899U) unscaled. It now scales every `ppolyf_u_1k` card that is not a bias-divider length and
  requires exactly nine scaled ladder resistors (`sim/recentre/test_pexlib.py`); both committed extractions reproduce byte-identically under it.
- Net names are renumbered against the old extraction (`$26` was `vc`, now `$25`), so `sim/recentre/pexlib.py` `HUB_NAME` and
  `sim/row45-attribution/gen_stage_requests.py` `PROBES` do not apply to this DUT: the benches here are frequency-only (`probes=()`), as
  `sim/row45-rerun/gen_row5_extracted.py` does.
- Fleet note, not evidence: a first calibration submission (`96 requests`, 11:29 UTC) was refused whole with exit 87,
  `batch_runner_version_mismatch` (fleet runner klt 0.9.0 against the host client 0.10.1 during the fleet's image roll); it was discarded before
  commit and resubmitted after the roll. `run.sh`'s first version then launched two empty follow-up passes after a fully passed first pass (driver
  bug, fixed); only the pass-1 envelope of each run is kept.

Not in this directory: the 1500-die per-die calibrated-code Iq population and the Monte Carlo rows on this DUT, the attribution of the gap between
the text variant's 4.84 pt and the rebuilt layout's 5.37 pt, and a five-temperature axis.

## Gate-redraw calibration for issue #675

**Correction to the December 25 records.** The header in
`results/20261225T174822Z-extract-gate675/rcosc_top_p3_cmphfix.spice` mislabels
the bank as `w2.5r75`. The raw extraction has a 3.440 µm `RFIX`, and the P3
model scales all nine ladder lengths by 0.70, giving a 2.408 µm `RFIX`.
Those dimensions identify the landed `w2.5r20` bank. The extraction and the
refused 80-unit request in `results/20261225T175800Z-calib` used GDS
`b52a8df8…`, before the #677 grid snap. That request omitted all three
DR-0056 calibration codes from its interior scans. The fleet refusal yielded
no trim codes.

Calibration, stage and running Iq on the **scaled-ladder P3 model** of the
gate, resistor and top-metal layout (`8c4f7a17…`) remain unmeasured. To reproduce
that setup, use the procedure below at commit `aabf34fde`. On the layout
with body taps, #693 tracks the final-layout PVT and trim campaign. Its
as-drawn trim bench now connects global `vsubs` to DUT `vss` with the same
boundary condition as the PVT bench. See [the as-drawn procedure](../row4-hres/README.md). The as-drawn resistor lengths require
a separate run from the scaled P3 model.

1. From the repo root, extract the committed GDS with the pinned layout toolchain.
   Substitute fresh paths for `EXTRACT`, `SRCDIR`, `RUNDIR` and `SCRATCH` below.

   ```sh
   python3 -I sim/cmph-fix/gen_dut.py --out EXTRACT \
     --title "w2.5r20 P3 scaled ladder, grid-snapped gate and resistor redraws (#675 and #676)"
   export ROW4_DUT="$(realpath EXTRACT/rcosc_top_p3_cmphfix.spice)"
   ```

   Verify that `EXTRACT/pex/rcosc_top.pex.extract.json` records the SHA-256
   of `layout/cells/rcosc_top.gds` in `provenance.input.content_hash`.
2. Start the 27 °C, 3.3 V scan around the previous `w2.5r20` P3 codes.
   They measured 47.881 MHz at `tt/0xA3`, 47.950 MHz at `ff/0x4D` and
   47.833 MHz at `ss/0xBC`. Include the trim endpoints for the range table. [DR-0056](../../spec/decision-records/0056-row4-w2-5r20-landing-and-p3-model-supply-span.md)

   ```sh
   python3 -I sim/row4-w25r75/gen.py calib SRCDIR \
     tt:0x00,0xA1,0xA2,0xA3,0xA4,0xA5,0xFF \
     ff:0x00,0x4B,0x4C,0x4D,0x4E,0x4F,0xFF \
     ss:0x00,0xBA,0xBB,0xBC,0xBD,0xBE,0xFF
   ```

3. Merge and submit the requests with the batch client. After a successful
   report, split it into a new or empty directory and check the table.

   ```sh
   python3 -I sim/row4-w25r75/set_request.py merge SRCDIR RUNDIR &&
   sim/row4-w25r75/run.sh RUNDIR &&
   python3 -I sim/row4-w25r75/set_request.py split RUNDIR SCRATCH &&
   python3 -I sim/row4-w25r75/tables.py calib SCRATCH
   ```

4. Check each die's interior measurements for an exact 48 MHz hit or two
   adjacent codes on opposite sides of 48 MHz. If the scan is one-sided,
   extend it. If a crossing has missing codes, measure the intervening steps.
   Include the bounding codes in the fresh run so its own report establishes
   the bracket. Check for dips at trim carries when reading the table.
   Once all three dies have calibrated codes, pass those measured codes and
   the same exported P3 DUT to `gen.py stage` and `gen.py iq`.
