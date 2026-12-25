# sim/row4-hres - post-layout evidence on the redrawn high-sheet resistors (issue #676)

**Status: incomplete. Rows 1-4 are NOT re-established on this layout.** The
Spot batch fleet was out of capacity (2026-12-25, about 18:05-20:36 UTC), so
most submissions never launched and were cancelled. Nothing was run as a local
grid. Layout: `layout/cells/rcosc_top.gds`, sha256 `2971d9196458...`.

| Run | What it holds |
|---|---|
| `results/20261225T180538Z-extract` | P3 DUT (DR-0023 ladder x0.70) by `sim/cmph-fix/gen_dut.py`, the recipe of the DR-0056 baseline |
| `results/20261225T203600Z-extract-as-drawn` | as-drawn parasitic extraction; the deck of `layout/power/rcosc_top.supply-taps.json`. Not simulated |
| `results/20261225T194100Z-probe-tt-cA3` | one local operating point, `tt` / 0xA3 / 27 C / 3.3 V |
| `results/20261225T200200Z-stage` | row 4 stage set at the previous codes (tt 0xA3, ff 0x4D, ss 0xBC): **1 of 9 requests ran** (`ss`, 3.6 V); the other 8 were cancelled while waiting for capacity |

**The layout has moved since these runs.** Merging the manufacturing-grid
snap ([#677](https://github.com/2AMLogic/gf180-rcosc/issues/677)) changed the
committed GDS to sha256 `6714db219fee...`. Every simulated result here is of
`2971d9196458...`. `results/20261225T214700Z-extract-as-drawn` is the
as-drawn extraction of the merged GDS (the current deck of
`layout/power/rcosc_top.supply-taps.json`, not simulated). The P3 DUT in
`results/20261225T180538Z-extract` predates the snap too, so re-extract it
before finishing.

## Measured (P3 model)

Previous values are the DR-0056 baseline (`sim/row4-layout-gap/results/20261210T025143Z-stage-w2.5r20`).

| Point | Previous (MHz) | Now (MHz) | Error from 48 MHz now |
|---|---|---|---|
| `tt` 0xA3, 3.3 V, 27 C | 47.881 | 47.961 (local) | -0.08 % |
| `ss` 0xBC, 3.6 V, -40 C | | 48.378 | +0.79 % |
| `ss` 0xBC, 3.6 V, 27 C | 48.781 | 48.864 | +1.80 % |
| `ss` 0xBC, 3.6 V, 85 C | | 49.092 | +2.28 % |

At `ss` / 3.6 V / 27 C the margin inside the row 4 limit of +2.0 % goes from
0.37 pt to 0.20 pt. The 3.0 V endpoint, which had the smaller margin (0.11 pt),
has not been measured; if it moved up by a similar amount its margin would grow,
but that is an inference, not a result.

## Not measured

- Row 1: calibration codes for any die (the codes above are carried over).
- Row 2: trim ends and steps.
- Row 3: untrimmed spread.
- Row 4: the supply span at any die, `ff` entirely, `ss` at 3.0 / 3.3 V.
- The `klt pex` 27-corner report (T1 item 7).

## Second attempt (2026-12-25, about 21:04-21:25 UTC)

Neither run produced a result, and no output of either is committed.

- `klt pex` (27 corners): refused with `batch_no_capacity` after the 600 s wait.
- Row 4 stage set: all 9 requests were submitted, but the client was stopped at
  its 20-minute limit before any report was collected. Job ids:
  `klt-sim-04005d5b8080`, `89e71b91ce3e`, `ebe6435de32c`, `674ab10ab7e7`,
  `000297458551`, `869ae9a69073`, `2a16422930bc`, `0edcb10965a6`,
  `477128e69b81` (each with the `klt-sim-` prefix).

## To finish

```
python3 -I sim/row4-layout-gap/gen.py sim/row4-hres/results/20261225T180538Z-extract/rcosc_top_p3_cmphfix.spice calib OUTDIR tt:... ff:... ss:...
python3 -I sim/row4-layout-gap/gen.py <same DUT> stage OUTDIR tt=CODE,ff=CODE,ss=CODE
sim/row4-w25r75/run.sh OUTDIR
```

For item 7, run the command in
`sim/pvt-postlayout/results/20261219T162816Z-klt-pex/COMMAND.txt` with a new
results directory, then move the item 7 pin in `signoff/block-manifest.json`,
`signoff/verify-report.py` and its test, and re-grade.
