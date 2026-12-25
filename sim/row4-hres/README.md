# sim/row4-hres - post-layout evidence on the redrawn high-sheet resistors (issue #676)

**Rows 1–4 still need measurements on the committed layout.** The
current `layout/cells/rcosc_top.gds` includes the manufacturing-grid snap
([#677](https://github.com/2AMLogic/gf180-rcosc/issues/677)) and hashes to
`6714db219fee8c80a09be81d93e16bf8cc18f3d364e226308e0069df00e71e25`.

| Current GDS inputs | Use |
|---|---|
| [`results/20261225T234559Z-extract-p3`](results/20261225T234559Z-extract-p3/) | DR-0023 P3 DUT from the pinned 0.4.0 extraction. The extraction report binds the GDS hash and identifies all 13 resistors as `ppolyf_u_1k`. |
| [`results/20261225T214700Z-extract-as-drawn`](results/20261225T214700Z-extract-as-drawn/) | As-drawn extraction used by the supply-tap map and the supply-EM request generator. |

The Doctor pass attempted all nine P3 stage requests at the prior codes,
including the `ss` 3.0 V and 3.6 V endpoints. All nine stopped at S3 upload
because the session lacked the `batch-runner-submit` AWS profile. Zero jobs
were submitted.

## Historical runs before the grid snap

Every simulated result below uses the GDS at sha256 `2971d9196458...`. The
Spot fleet was out of capacity (2026-12-25, about 18:05–20:36 UTC), so most of
these submissions were cancelled while waiting for capacity.

| Run | What it holds |
|---|---|
| `results/20261225T180538Z-extract` | P3 DUT (DR-0023 ladder x0.70) by `sim/cmph-fix/gen_dut.py`, the recipe of the DR-0056 baseline |
| `results/20261225T203600Z-extract-as-drawn` | As-drawn parasitic extraction used by the pre-snap supply-tap map |
| `results/20261225T194100Z-probe-tt-cA3` | one local operating point, `tt` / 0xA3 / 27 C / 3.3 V |
| `results/20261225T200200Z-stage` | row 4 stage set at the previous codes (tt 0xA3, ff 0x4D, ss 0xBC): **1 of 9 requests ran** (`ss`, 3.6 V); the other 8 were cancelled while waiting for capacity |

### Measured (P3 model, before the grid snap)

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

### Gaps in the historical runs

- Row 1: calibration codes for any die (the codes above are carried over).
- Row 2: trim ends and steps.
- Row 3: untrimmed spread.
- Row 4: the supply span at any die, `ff` entirely, `ss` at 3.0 / 3.3 V.
- The `klt pex` 27-corner report (T1 item 7).

### Second attempt (2026-12-25, about 21:04–21:25 UTC)

Neither run produced a result, and no output of either is committed.

- `klt pex` (27 corners): refused with `batch_no_capacity` after the 600 s wait.
- Row 4 stage set: all 9 requests were submitted, but the client was stopped at
  its 20-minute limit before any report was collected. Job ids:
  `klt-sim-04005d5b8080`, `89e71b91ce3e`, `ebe6435de32c`, `674ab10ab7e7`,
  `000297458551`, `869ae9a69073`, `2a16422930bc`, `0edcb10965a6`,
  `477128e69b81` (each with the `klt-sim-` prefix).

## Re-run on the committed GDS

Use a Spot-enabled worker. Start with a fresh calibration scan around the
DR-0056 codes and extend any scan whose closest point to 48 MHz is at its
edge. Use the measured codes for the stage run at all three supplies and
temperatures. The fixed-code item 5 benches supply the trim endpoints and LSB
step (row 2) and the `0x80` untrimmed process spread (row 3). Keep the
envelopes in new result directories and report any spec misses as measured.

```sh
base=sim/row4-hres/results
dut="$base/20261225T234559Z-extract-p3/rcosc_top_p3_cmphfix.spice"
run=$(date -u +%Y%m%dT%H%M%SZ)
python3 -I sim/row4-layout-gap/gen.py "$dut" calib "$base/$run-calib" \
  tt:0xA1,0xA2,0xA3,0xA4,0xA5 ff:0x4B,0x4C,0x4D,0x4E,0x4F ss:0xBA,0xBB,0xBC,0xBD,0xBE
sim/row4-w25r75/run.sh "$base/$run-calib"
python3 -I sim/row4-layout-gap/tables.py calib "$base/$run-calib"
```

With the measured `tt_code`, `ff_code` and `ss_code` set to the selected
hexadecimal codes, generate the remaining requests from the same DUT.

```sh
python3 -I sim/row4-layout-gap/gen.py "$dut" stage "$base/$run-stage" \
  "tt=$tt_code,ff=$ff_code,ss=$ss_code"
python3 -I sim/item5/gen_requests.py --dut "$dut" --cal-code "$tt_code" \
  --out "$base/$run-item5"
```

Submit the stage and item 5 directories through `klt sim --batch-set` with
`--backend batch --wait-for-capacity 600`. Set `options.timeout_s` in the
requests to fit the fleet job ceiling. A 300-second timeout for the three
stage corners and 150 seconds for the 21 item 5 corners keep each request's
serial runtime bound (including 120 seconds of overhead) below one hour.
Use `sim/row4-layout-gap/tables.py stage` on the collected stage reports.

For T1 item 7, run the command in
`sim/pvt-postlayout/results/20261219T162816Z-klt-pex/COMMAND.txt` with a new
results directory, then restore the citation per `signoff/README.md` and
re-grade. The current item 7 grade is `unmet` (`no_evidence`).
