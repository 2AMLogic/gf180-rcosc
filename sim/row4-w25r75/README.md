# sim/row4-w25r75 - the adopted `w2.5r75` trim bank on the rebuilt layout (issue #337, row 4)

Operator ruling 2026-12-06 ([0052](../../spec/decision-records/0052-row4-calibrated-code-running-iq-w25r75-adopted-zero-dice-at-0xff-ff-hot-high-v-finding-open.md))
adopts `w2.5r75`. This directory holds the evidence taken once that bank is real: the sixteen pass devices at 2.5x W and `RFIX` at 75 % length in
`design/rcosc_trim_bank.sch`, the regenerated netlist, and the rebuilt `layout/cells/rcosc_trim_bank.gds` / `rcosc_top.gds` ([0053](../../spec/decision-records/0053-row4-w25r75-landed-in-schematic-netlist-and-layout-drc-clean-lvs-match-extraction-reverification-open.md)).
Every earlier `w2.5r75` number ([0047](../../spec/decision-records/0047-row4-no-bank-variant-in-the-w-r-family-clears-ss-span-without-the-0xff-iq-rise.md), [0052](../../spec/decision-records/0052-*.md)) was netlist text on the
extraction of the OLD layout, old wiring parasitics included. Append-only.

```
export PATH=<venv with the pinned layout toolchain>/bin:$PATH        # layout/run_checks.sh pins; never the host klt
python3 -I sim/cmph-fix/gen_dut.py --out sim/row4-w25r75/results/<ts>-extract-w25r75 --title "<run's first header line>"
python3 -I sim/row4-w25r75/compare_dut.py sim/row4-w25r75/results/<ts>-extract-w25r75     # writes compare_vs_variant.md
```

- `results/20261207T112213Z-extract-w25r75`: the settled DUT on the rebuilt layout, by `sim/cmph-fix/gen_dut.py`'s recipe
  (`klt extract --parasitics` of the rebuilt `layout/cells/rcosc_top.gds`, then the DR-0023 P3 ladder x0.70 transform):
  `pex/rcosc_top.pex.{spice,extract.json}` and `rcosc_top_p3_cmphfix.spice` (the file name is the recipe's; the header line names the bank).
- `compare_dut.py` -> `compare_vs_variant.md`: against `sim/row4-nonron/variant.py` `w2.5r75` on the old extraction, all 98 device cards carry the same
  model and parameters (one within-tolerance delta: `X$91` 9.02895 um as simulated, 9.0293 um on the extractor's 1 nm grid) and the connectivity is
  identical. The parasitic cards are the rebuilt cell's own: 475 capacitors summing to 2205 fF against 1702 fF for the text variant, 322 resistors 9298
  against 8046 ohm. So the simulated variant's frequencies are not the rebuilt layout's; rows 2, 4, 5 and 8 are to be re-measured on this DUT.
- The P3 transform needed a fix first: `sim/recentre/pexlib.py` `sizing` recognised the ladder by the committed extraction's literal lengths and
  silently left a rebuilt `RFIX` (extracted as 12.899U) unscaled. It now scales every `ppolyf_u_1k` card that is not a bias-divider length and
  requires exactly nine scaled ladder resistors (`sim/recentre/test_pexlib.py`); both committed extractions reproduce byte-identically under it.
- Net names are renumbered against the old extraction (`$26` was `vc`, now `$25`), so `sim/recentre/pexlib.py` `HUB_NAME` and
  `sim/row45-attribution/gen_stage_requests.py` `PROBES` do not apply to this DUT: use frequency-only benches (`probes=()`), as
  `sim/row45-rerun/gen_row5_extracted.py` does.

Not in this directory yet: the calibration scan, the 9-request stage run (rows 4 / 5), the trim ends and the running-Iq grid (rows 2 / 8), and the
per-die calibrated-code Iq population on this DUT.
