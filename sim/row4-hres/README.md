# sim/row4-hres - post-layout evidence on the redrawn high-sheet resistors (issue #676)

**Rows 1–4 are measured on the committed layout** ([results/20261227T171655Z-as-drawn/](results/20261227T171655Z-as-drawn/summary.md),
`summarize.py`). The current `layout/cells/rcosc_top.gds` includes the #674 body taps, the MOS gate redraw (#675),
the manufacturing-grid snap
([#677](https://github.com/2AMLogic/gf180-rcosc/issues/677)) and widened MiM top-metal jumper (#678). Its SHA-256 is
`fee9a23ca30a63305dbaed250cd2734407efa347718dd7dc330fcafc03e68920`; the raw extraction
(`sim/pvt-postlayout/results/20261226T045955Z-extract/`) hashes to
`71ec54c8daffc1820b1654e8e585f0ad5d8238979644305b3ddfafb860889b02`; both are verified against the extraction
report by `prepare_dut.py`, which also writes the as-drawn deck in schematic pin order
(`454c5002332353cbd3123c1af14fc726512ce3cb43b0145a5f5735e6614a1498`). Its default extraction already matches this
GDS, so nothing was refreshed.

The as-drawn extraction identifies 13 `ppolyf_u_1k` resistors, including the
3.440 µm RFIX. The row 1–4 benches use this deck with the `ideal-vsubs-to-vss`
boundary condition. The supply-tap map uses the raw deck.
[Combined extraction](../pvt-postlayout/results/20261226T045955Z-extract/)

## Results on the committed GDS (2026-12-27)

All numbers are from [results/20261227T171655Z-as-drawn/](results/20261227T171655Z-as-drawn/summary.md) on the
Spot fleet (30 `klt sim` jobs with a report, runner klt 0.10.0, m6i.4xlarge; requests, receipts and envelopes kept
per set; the summary's ledger says which supplied each graded value).
The 15 calibration-sweep points that overlap the [#693 sweep](../pvt-postlayout/results/20261226T071133Z-klt-trim/)
of the same raw SPICE read the same frequency to four decimals (e.g. `tt` / 0xD4 / 27 C / 3.3 V = 47.9401 MHz in
both). The other benches differ slightly: `tt` / 0xD4 / 3.0 V reads 47.1272 MHz in the stage set and 47.1240 MHz in
#693; `tt` / 0xFF / 3.3 V reads 96.5590 MHz in item 5 and 96.5974 MHz in #693.

**Row 1 (48.000 MHz at 27 C / 3.3 V): calibrated on every die, each bracketed by adjacent measured codes.**

| die | nearest code | f (MHz) | err | bracket (adjacent codes) |
|---|---|---|---|---|
| `tt` | **0xD4** | 47.940 | −0.12 % | 0xD4 47.940 → 0xD5 48.764 (+1.59 %) |
| `ff` | **0xC0** | 47.951 | −0.10 % | 0xC0 47.951 → 0xC1 48.589 (+1.23 %); a second branch below the 0xBF → 0xC0 carry: 0xAA 47.811 (−0.39 %) → 0xAB 48.298 (+0.62 %) |
| `ss` | **0xE9** | 47.938 | −0.13 % | 0xE9 47.938 → 0xEA 49.017 (+2.12 %) |

20 codes per die in one job (`calib-sweep/`, 60 of 60 units): 0xA9–0xAD, 0xBF–0xC2, 0xD2–0xD6, 0xE7–0xEC. No
edge or ambiguous scan remains: the nearest point of every die has a measured neighbour on each side, and both
`ff` crossings are resolved to one code step.

**Rows 2 / 3 (27 C / 3.3 V, one code held across processes; `item5/`, `item5-c00-2400n/`, `item5-c80/`).**

| row | point | measured | ratified | verdict |
|---|---|---|---|---|
| 2 | `tt` f(0x00) | 19.869 MHz | ≤ 28.8 MHz | pass |
| 2 | `tt` f(0xFF) | 96.559 MHz | ≥ 67.2 MHz | pass |
| 2 | `tt` step 0xD4 → 0xD5 | 47.938 → 48.766 MHz, **+827.4 kHz/code** (+1.724 % of 48 MHz) | ≤ 150.588 kHz/code (38.4 MHz / 255, DR-0003) | **FAIL** |
| 3 | `0x80` spread vs `tt` (27.387 MHz) | `ff` +29.09, `rc_f` +26.47, `fs` +1.39, `sf` −1.69, `rc_s` −18.07, `ss` −19.76 % | ±35 % | pass (worst `ff` +29.09 %) |

Row 2's step is the per-code step at the calibration code; the #693 four-code means near 48 MHz (1.2–2.2 %/code)
and DR-0049's dense schematic record say the same thing. Row 3 is inside ±35 % with 5.9 pt of margin.

**Row 4 (each die's measured code held at 27 C over 3.0 / 3.3 / 3.6 V, 48 MHz reference; `stage/`, `stage-2/`).**

| die | code | 3.0 V: f, err, margin to −2.9 | 3.3 V: f, err | 3.6 V: f, err, margin to +2.0 | span 3.6−3.0 of f(3.3 V) vs 4.9 pt | verdict |
|---|---|---|---|---|---|---|
| `tt` | 0xD4 | 47.127, −1.82 %, +1.08 | 47.940, −0.12 % | 48.598, +1.25 %, +0.75 | 3.07 (+1.83) | pass |
| `ff` | 0xC0 | 47.469, −1.11 %, +1.79 | 47.951, −0.10 % | 48.319, +0.66 %, +1.34 | 1.77 (+3.13) | pass |
| `ss` | 0xE9 | 46.663, **−2.78 %**, +0.12 | 47.938, −0.13 % | 49.026, **+2.14 %**, **−0.14** | **4.93 (−0.03)** | **FAIL** |

Margins are signed, positive inside. Both `ss` endpoints are measured: the 3.0 V endpoint is inside −2.9 % by
0.12 pt, the 3.6 V endpoint is **outside +2.0 % by 0.14 pt**, and the span is **outside 4.9 pt by 0.03 pt**. The
neighbouring code does not rescue it: at `ss` 0xE8 ([stage-ss-E8/](results/20261227T171655Z-as-drawn/stage-ss-E8/))
3.0 V reads 45.547 MHz (−5.11 %, 2.21 pt outside) with a 4.77 pt span, and 0xEA is already +2.12 % at 3.3 V. At
0xE9 the span (−2.66 / +2.27 % of f(3.3 V)) is wider than the 4.9 pt window, so no calibration frequency satisfies
both limits; at 0xE8 the span fits but leaves a 0.13 %-wide band for f(3.3 V), and the codes step 2.5 % between
0xE8 and 0xE9. **Neither measured `ss` code, 0xE8 or 0xE9, holds row 4 on this deck**; the 0xE9 miss is the
smaller one. This does not rule out every code: the trim is nonmonotonic, and 0xE7 reads 46.861 MHz at 3.3 V (inside
the window) with neither supply endpoint measured in these campaigns. Row 5 figures
from the same set: `ff` 85 C / 3.0 V +2.37 pt (limit +8.8), `ff` −40 C / 3.0 V −6.49 pt (limit −10.8). Full grid:
[stage/table.md](results/20261227T171655Z-as-drawn/stage/table.md).

### How the fleet ran

The fleet was at its 640 vCPU budget for most of 17:17–18:35 UTC. Jobs accepted in that window sat `pending`
past the client's 600 s launch grace (`not_launched`); they were cancelled ([cancel-log.txt](results/20261227T171655Z-as-drawn/cancel-log.txt))
and resubmitted in a fresh directory, which launched within minutes each time. The kept first-attempt
directories (`calib/`, `stage/`, `item5/`) hold their `batch-report.json` with those `not_launched` entries.

- Calibration: the static per-code bench (one job per code, `calib/`) launched 1 of 20. `gen_calib_sweep.py`
  measures the same point as a `.param code` corner sweep in one job (`calib-sweep/`); the two agree at
  `ff` / 0xAC (48.6766 MHz in both).
- Item 5 at code 0x00: the 1200 ns transient ends before the 25th clk edge at the ~20 MHz corners
  (`fosc` = none, `item5/art/request_c00_v33/`). `item5-c00-2400n/` re-runs the three 0x00 requests with
  `tran 200p 2400n`, the window #693 used; 63 of 63 corners return a frequency, `fs` / −40 C included.
- `stage-2/` is the re-run of the four stage members that never launched; `item5-c80/` of the three 0x80 members.

### December 26 attempts (no jobs launched)

All 15 December 26 calibration uploads stopped because the worker lacked
the `batch-runner-submit` profile. That attempt used the resistor and jumper
layout before the gate redraw (`6edb63c0…`). Zero jobs launched.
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
profile and a fleet-compatible `klt` client (major.minor equal to the fleet runner's). The worker service exports
`KLT_BATCH_PROVISION_SCRIPT` with the path to `batch-fleet-provision.sh`.
Set it to that script in the 2am checkout when running from an interactive
shell. The preparation step checks the GDS and raw SPICE hashes against the
extraction report. It writes a fresh
deck that connects the parasitic substrate to DUT VSS and uses the positional pin order used by the calibration, stage and item 5
benches. The expected deck SHA-256 is
`454c5002332353cbd3123c1af14fc726512ce3cb43b0145a5f5735e6614a1498`.

Start the 27 °C, 3.3 V calibration from the codes the [#693 sweep](../pvt-postlayout/results/20261226T071133Z-klt-trim/summary.md)
reads on the same raw SPICE (it and the calibration sweep agree to four decimals at their 15 shared points). These are scan centers only. Require
an exact 48 MHz hit or two adjacent measured codes bracketing 48 MHz for each die. Extend the scan
in a fresh directory if the nearest point is at an edge, if a bracket
has missing codes or if a carry leaves another candidate branch unresolved.
[Earlier as-drawn scan](https://github.com/2AMLogic/gf180-rcosc/blob/67bc77f00544c3988a54145b64c32d17b4c624c4/sim/row4-w25r20/README.md)

One job measures the whole scan (`gen_calib_sweep.py`, the `.param code` corner sweep of #693 on the as-drawn
deck). The static per-code bench (`gen.py calib`, one job per code) measures the same point and is the
cross-check; on a congested fleet most of its jobs will not launch inside the client's grace.

```sh
base=sim/row4-hres/results
run="$base/$(date -u +%Y%m%dT%H%M%SZ)-as-drawn"
mkdir "$run" || exit 1
dut="$run/rcosc_top_as_drawn.spice"
python3 -I sim/row4-hres/prepare_dut.py "$dut"
python3 -I sim/row4-hres/gen_calib_sweep.py --dut "$dut" --out "$run/calib-sweep" \
  --codes 0xA9,0xAA,0xAB,0xAC,0xAD,0xBF,0xC0,0xC1,0xC2,0xD2,0xD3,0xD4,0xD5,0xD6,0xE7,0xE8,0xE9,0xEA,0xEB,0xEC

submit_set() (
  cd "$1" || exit 1
  klt sim --batch-set request_*.json --backend batch --wait-for-capacity 600 \
    --max-in-flight 3 --portable-paths --format json -o art > batch-report.json 2> batch-stderr.txt
)
submit_set "$run/calib-sweep" && python3 -I sim/row4-layout-gap/tables.py calib "$run/calib-sweep"
```

After collecting the calibration frequencies, set `tt_code`, `ff_code` and
`ss_code` to each die's measured hexadecimal code nearest 48 MHz. Hold each
code at all three supplies for row 4. The fixed-code item 5 set measures
the row 2 trim endpoints and adjacent-code step and the row 3 midscale spread.
The 0x00 requests need the 2400 ns transient: the generator's 1200 ns ends before the 25th edge at ~20 MHz.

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
for req in "$run/item5"/request_c00_v*.json; do
  jq '.analysis.args = "200p 2400n"' "$req" > "$req.tmp" && mv "$req.tmp" "$req" || exit 1
done
submit_set "$run/stage"
submit_set "$run/item5"
python3 -I sim/row4-layout-gap/tables.py stage "$run/stage"
python3 -I sim/row4-hres/summarize.py "$run"
```

A member the fleet leaves `pending` past `--wait-for-capacity` ends as `not_launched` and holds its launch
reservation: cancel it (`klt sim <request> --backend batch --cancel <job id>`), copy the request into a fresh
`<set>-<n>/` directory and submit that; never resubmit into a directory that was already submitted. `summarize.py`
reads every `calib*`, `stage` / `stage-<n>` and `item5` / `item5-c*` directory of a run and merges them point by
point. It binds each report to the bench and deck hashes its worker recorded, and grades a row `incomplete` when
evidence is missing or inconsistent (for example a re-run at a code other than the calibrated one). It writes
`summary.md`
with the GDS, SPICE and deck hashes, the rows 1–4 tables with their signed margins, the misses, and every job id.

Keep the receipts and corner reports with the new run. Report the calibrated
frequencies against 48 MHz, both `ss` supply endpoints at 27 °C, and the
signed margins to the −2.9 % and +2.0 % limits using 48 MHz as the reference.
The stage table uses the same die's 3.3 V calibration frequency for its
4.9-point span screen. At 3.3 V and 27 °C, report the
`tt` trim endpoints against 28.8 and 67.2 MHz, the signed step to the
adjacent code against 38.4 MHz / 255 per code (150.588 kHz), and the `0x80` spread across all seven
process corners relative to `tt` against ±35 %. Record missing frequencies
and measured misses explicitly.

For T1 item 7, run the command in
`sim/pvt-postlayout/results/20261226T020520Z-klt-pex/COMMAND.txt` with a new
results directory, then restore the citation per `signoff/README.md` and
re-grade. The current item 7 grade is `unmet` (`no_evidence`).
