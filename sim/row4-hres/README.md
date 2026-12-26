# sim/row4-hres - post-layout evidence on the redrawn high-sheet resistors (issue #676)

**Rows 1–4 still need measurements on the committed layout.** The
current `layout/cells/rcosc_top.gds` includes the #674 body taps, the MOS gate redraw (#675),
the manufacturing-grid snap
([#677](https://github.com/2AMLogic/gf180-rcosc/issues/677)) and widened MiM top-metal jumper (#678). Its SHA-256 is
`fee9a23ca30a63305dbaed250cd2734407efa347718dd7dc330fcafc03e68920`.

The as-drawn extraction identifies 13 `ppolyf_u_1k` resistors, including the
3.440 µm RFIX. The row 1–4 benches use this deck in schematic pin order with the `ideal-vsubs-to-vss`
boundary condition applied at testbench scope. The supply-tap map uses the raw deck.
[Combined extraction](../pvt-postlayout/results/20261226T045955Z-extract/)

All 15 December 26 calibration uploads stopped because the worker lacked
the `batch-runner-submit` profile. That attempt used the resistor and jumper
layout before the gate redraw (`6edb63c0…`). Zero jobs launched.
Both `ss` supply endpoints at 27 °C remain unmeasured on the combined GDS.
[As-drawn extraction](results/20261226T021200Z-extract-as-drawn/) ·
[Batch report](results/20261226T021457Z-as-drawn-calib/batch-report.json)

The [first calibration attempt](results/20261226T020239Z-as-drawn-calib/) used
the grid-snapped layout before the jumper widening (`6714db21…`) and likewise
launched zero jobs. The earlier [P3 sensitivity model](results/20261225T234559Z-extract-p3/)
applies the proposed DR-0023 scale factor of 0.70 to nine ladder resistors
(RFIX 2.408 µm). Its nine prior-code stage requests also stopped before
launch on December 25.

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

Run from the repository root on a host runtime with the `batch-runner-submit`
profile and a fleet-compatible `klt` client. The worker service exports
`KLT_BATCH_PROVISION_SCRIPT` with the path to `batch-fleet-provision.sh`.
Set it to that script in the 2am checkout when running from an interactive
shell. The preparation step checks the GDS and raw SPICE hashes against the
extraction report. It writes a fresh
deck that connects the parasitic substrate to DUT VSS and uses the positional pin order used by the calibration, stage and item 5
benches. The expected deck SHA-256 is
`454c5002332353cbd3123c1af14fc726512ce3cb43b0145a5f5735e6614a1498`.

Start the 27 °C, 3.3 V calibration around the codes from the earlier as-drawn
bank. These are scan centers only. Require an exact 48 MHz hit or two
adjacent measured codes bracketing 48 MHz for each die. Extend the scan
in a fresh directory if the nearest point is at an edge, if a bracket
has missing codes or if a carry leaves another candidate branch unresolved.
[Earlier as-drawn scan](https://github.com/2AMLogic/gf180-rcosc/blob/67bc77f00544c3988a54145b64c32d17b4c624c4/sim/row4-w25r20/README.md)

```sh
base=sim/row4-hres/results
run="$base/$(date -u +%Y%m%dT%H%M%SZ)-as-drawn"
mkdir "$run" || exit 1
dut="$run/rcosc_top_as_drawn.spice"
python3 -I sim/row4-hres/prepare_dut.py "$dut"
python3 -I sim/row4-layout-gap/gen.py "$dut" calib "$run/calib" \
  tt:0xBD,0xBE,0xBF,0xC0,0xC1 ff:0xA3,0xA4,0xA5,0xA6,0xA7 ss:0xDB,0xDC,0xDD,0xDE,0xDF

submit_set() (
  cd "$1" || exit 1
  klt sim --batch-set request_*.json --backend batch --wait-for-capacity 600 \
    --max-in-flight 3 --portable-paths --format json -o art > batch-report.json
)
submit_set "$run/calib" && python3 -I sim/row4-layout-gap/tables.py calib "$run/calib"
```

After collecting the calibration frequencies, set `tt_code`, `ff_code` and
`ss_code` to each die's measured hexadecimal code nearest 48 MHz. Hold each
code at all three supplies for row 4. The fixed-code item 5 set measures
the row 2 trim endpoints and adjacent-code step and the row 3 midscale spread.

```sh
python3 -I sim/row4-layout-gap/gen.py "$dut" stage "$run/stage" \
  "tt=${tt_code:?},ff=${ff_code:?},ss=${ss_code:?}"
python3 -I sim/item5/gen_requests.py --dut "$dut" --cal-code "$tt_code" --out "$run/item5"

# Set the per-corner timeout on the fresh requests before submitting them.
# Three stage corners at 300 s or 21 item 5 corners at 150 s fit the 1 h job ceiling.
for set in stage item5; do
  seconds=300
  if [ "$set" = item5 ]; then seconds=150; fi
  for req in "$run/$set"/request_*.json; do
    jq --argjson s "$seconds" '.options.timeout_s = $s' "$req" > "$req.tmp" &&
      mv "$req.tmp" "$req" || exit 1
  done
done
submit_set "$run/stage"
submit_set "$run/item5"
python3 -I sim/row4-layout-gap/tables.py stage "$run/stage"
```

Keep the receipts and corner reports with the new run. Report the calibrated
frequencies against 48 MHz, both `ss` supply endpoints at 27 °C, and the
signed margins to the −2.9% and +2.0% limits using 48 MHz as the reference.
The stage table uses the same die’s 3.3 V calibration frequency for its
4.9-point span screen. At 3.3 V and 27 °C, report the
`tt` trim endpoints against 28.8 and 67.2 MHz, the signed step to the
adjacent code against 0.314%/code, and the `0x80` spread across all seven
process corners relative to `tt` against ±35%. Record missing frequencies
and measured misses explicitly.

For T1 item 7, run the command in
`sim/pvt-postlayout/results/20261226T020520Z-klt-pex/COMMAND.txt` with a new
results directory, then restore the citation per `signoff/README.md` and
re-grade. The current item 7 grade is `unmet` (`no_evidence`).
