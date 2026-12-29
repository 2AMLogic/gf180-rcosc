# sim/supply-em - the supply taps of rcosc_top against the gf180mcu limits (issue #658)

Which riser, via and rail segment of `rcosc_top` carries how much current, and
whether each is inside the limit the PDK publishes. The LEF abstract's supply
landing ([#656](https://github.com/2AMLogic/gf180-rcosc/issues/656)) says where
a strap may land; this bench says what the metal it lands on carries.

## Method

- **Geometry**: `layout/power/supply_taps.py` reads the committed GDS and the
  extraction of it and resolves each supply net into its taps (`layout/power/rcosc_top.supply-taps.json`):
  the rail, and per riser under the rail (one Metal2 polygon, under one or
  more Via2 cuts: the tap's `via2_cuts`) the riser and the device
  terminals that riser alone feeds. The tracer requires exclusive metal
  paths and checks each body feed through a Contact cut. It locates each
  PMOS in a connected n-well. NMOS and resistor bulks share the substrate,
  so the map lists those terminals once in `shared_substrate` along with
  the risers whose Metal1 reaches P+ COMP outside the wells.
- **Substrate return.** On the contacted layout the EM bench uses
  `ideal-vsubs-to-vss`. The extraction puts 45 parasitic capacitors
  (2.250 pF total) on global `vsubs`, with a 1 TΩ DC reference. Five risers
  contact the P+ substrate on `vss`. The probed copy lumps those ties into
  one ideal short from `vsubs` to the DUT's `vss` pin and integrates the
  current through it with the substrate bulk currents. This assumes an
  equipotential substrate. The extraction gives no spreading resistances
  to determine the split between the five risers. The raw extraction
  retains the original circuit. The final PVT and trim campaign in #693
  uses the same boundary condition (see `sim/pvt-postlayout/README.md`).
- **Currents**: `gen_tap_iq_requests.py` writes a probed copy of the
  extraction. Each tap's exclusive current and the shared return have
  separate 1 nF integrators over the same 20-period window as the running-Iq
  bench (`sim/iq-attribution`, DR-0044). Each star arm gets its own 0 V
  source, so no two arms share a node and the parasitic network is not
  perturbed. One `klt sim` request per trim code and process at 3.6 V, on the
  batch fleet; or, with `--units`, one request for a whole set, so that one
  admitted launch runs it: each cell is one entry of `corners.units` and its
  trim code is the `supply_v` of the bench's `VT0`..`VT7` sources (the bench
  itself holds code `0x00`). The two forms measure the same thing: one unit of
  the set request, run alone, read the `tt` / 85 C / `0xFF` cell the fleet had
  measured per code, 512.4 uA on the ladder tap and 912.2 uA in all.
- **Limits**: the gf180mcu design manual, section 14.2, Table 14.3 (maximum
  line current per drawn width, Metal1 to Top Metal) and Table 14.4 (maximum
  contact/via current, via size 0.26 um), unidirectional column. The block's
  ratified range ends at 85 C, so 85 C is the grade and the 125 C ratio is
  reported beside it.

| Column of the tables | Metal, per um of width | One via |
|---|---|---|
| 85 C (the grade) | 2.09 mA | 0.58 mA |
| 125 C (reported) | 0.67 mA | 0.18 mA |

The tech LEF's `DCCURRENTDENSITY AVERAGE 0.67` on Metal1 to Metal4 is the
125 C column in mA per um of width, not a density per um²: the #658 text read
it as mA/um² times the 0.54 um thickness, 0.15 mA for a 0.42 um wire, which
is 0.54 times the manual's 125 C figure and 0.17 times its 85 C figure.
- **What is rated, and what is not.** `em_report.py` rates, per tap, its
  Via2 (every cut: a via of `n` cuts gets `n` times the per-via limit, its
  cuts taken to share its current equally; no derating of a via array is
  applied), its Metal2 riser at its narrowest width and each Via1 cut
  under the riser; per net, every rail segment between two taps and the pin
  path, the pin's Via2 by the pin tap's cut count. The net sum includes
  the shared current once. A path carrying all of the shared return includes
  that current in its rating. A path carrying only some of it has an
  unresolved current and ratio. For this layout that includes the first
  five `vss` risers, their vias, the pin Via2 and the rail segments between
  those risers. The pin riser above Via2 carries the full net total.
  The JSON lists `unresolved_elements`, reports `shared_substrate_ua` beside
  exclusive `taps_ua` and gives a null combined pin ratio when either net
  is unresolved. `pin_via2_ratio85_by_net` retains each known ratio.
  Not rated, and no claim is made about them: the width of the Metal1 (and
  any further Metal2) between a tap's Via1 cuts and its contacts inside
  `rcosc_bias`, `rcosc_trim_bank`, `rcosc_comparator` and
  `rcosc_comparator_p`, any further via on that path, and the contacts. The
  map counts a tap's contacts but does not say which are COMP contacts, which
  Table 14.4 rates as a via (0.58 mA at 85 C), and which are POLY2 contacts,
  which it rates lower (0.43 mA at 85 C, 0.21 at 110 C, 0.14 at 125 C). The
  contact wording was corrected in #664.

## The taps of the committed layout

The deck is `sim/pvt-postlayout/results/20261226T045955Z-extract/rcosc_top.pex.spice`,
the generator's default. The tap map pins the SHA-256 of both the deck and
the committed GDS. The three December 24 batches below used the December 19
extraction (`20261219T162816Z-klt-pex`), before the #677 grid snap. The current layout
awaits a new EM run. Its 46 NMOS bodies and 13 resistor bulks form the
`vss_substrate` measurement together with the parasitic return. The five P+ feeds are `vss_t00` through
`vss_t04`. A cell boundary cannot determine their current split.
The refused 36-cell request in `results/20261225T175900Z-tap-iq-gate675/`
used the earlier pre-grid-snap gate redraw (`b52a8df8…`).

The table lists exclusive terminals. Contact counts include body-tap cuts.
Every riser is 0.42 um wide at its narrowest and every Via2 on a rail is
one 0.26 um cut. The latch devices'
risers look 2.18 um (`vdd`) or 2.03 um (`vss`) wide in a bounding box, but
only a 0.42 um tall foot at the device is that wide; the column above it is
0.42 um over the whole run.

| Tap | Via2 at x (um) | Feeds | Via1 cuts | Contact cuts |
|---|---|---|---|---|
| `vdd_t00` | 0.210 | the `vdd` pin riser: the bias block (RBA's supply end, two pfet sources, their bodies) | 5 | 15 |
| `vdd_t01` | 421.520 | the trim bank's `p` pad: RFIX's supply end | 2 | 1 |
| `vdd_t02` | 841.115 | trim bank `vdd` pad (eight inverter pfet sources and sixteen pfet bodies) | 10 | 52 |
| `vdd_t03` | 879.795 | comparator-H (three pfet sources and three pfet bodies) | 5 | 16 |
| `vdd_t04` | 928.425 | comparator-L (four pfet sources, two pfet drains and fourteen pfet bodies) | 5 | 46 |
| `vdd_t05` | 1002.145 | latch pfet `X$70`'s source | 1 | 1 |
| `vdd_t06` | 1013.625 | latch pfet `X$72`'s source | 1 | 1 |
| `vdd_t07` | 1027.575 | four latch pfet bodies | 1 | 16 |
| `vss_t00` | 314.850 | bias block on the `vss` pin riser (two nfet sources, two resistor ends) | 5 | 75 |
| `vss_t01` | 441.490 | trim bank `vss` pad (eight inverter nfet sources) | 9 | 48 |
| `vss_t02` | 846.895 | comparator-H (the buffer nfet's source, eight tail-array source/drain terminals) | 3 | 40 |
| `vss_t03` | 911.605 | comparator-L (four nfet sources) | 5 | 18 |
| `vss_t04` | 974.945 | top-level discharge switch's source | 1 | 16 |
| `vss_t05` to `vss_t08` | 980.385 to 996.705 | the four latch nfets' sources | 1 each | 1 each |
| `vss_t09` | 1032.855 | the timing capacitor's other plate | 1 | 0 |

The rail is tapped twice inside the trim bank, on two pads that are separate
nets inside the cell: the ladder current enters at `p` and the switches'
current at `vdd`. The trim bank's return does not leave through its own `vss`
pad: the ladder ends at the timing node, so its current returns through the
discharge switch's source (`vss_t04`). `vss_t09` carries displacement current
only: zero mean over whole periods.

## Reproduce the tap map and generate current-layout requests

From the repository root, verify the committed map, then generate the full
36-cell request in a new directory (nine codes × two processes × two
temperatures). The generator writes the input hashes to `dut.txt` and
requires the same provenance when adding requests to an existing run.

```bash
uv run --no-project --with klayout python3 -I layout/power/supply_taps.py \
  --deck sim/pvt-postlayout/results/20261226T045955Z-extract/rcosc_top.pex.spice \
  --out layout/power/rcosc_top.supply-taps.json --check
run="sim/supply-em/results/$(date -u +%Y%m%dT%H%M%SZ)-tap-iq"
codes=0x00,0x4D,0x80,0xA3,0xBC,0xC0,0xE0,0xF0,0xFF
mkdir "$run" && python3 -I sim/supply-em/gen_tap_iq_requests.py "$run" \
  --units "ff:$codes" --units "tt:$codes"
```

Submit that directory's request to the batch fleet. Once its report is
available, grade the new run and use its table to update the measurements.

```bash
(cd "$run" && klt sim request_units_v36.json --backend batch --format json \
  --wait-for-capacity 600 --portable-paths -o "$PWD/art-units/request_units" \
  > units_report.json 2> units_stderr.txt)
python3 -I sim/supply-em/em_report.py "$run/art-units" "$run/table.md" \
  --json "$run/verdict.json"
```

For one request per code and process, generate in a separate fresh directory
and submit the requests together.

```bash
run="sim/supply-em/results/$(date -u +%Y%m%dT%H%M%SZ)-tap-iq-per-code"
mkdir "$run" && python3 -I sim/supply-em/gen_tap_iq_requests.py "$run"
(cd "$run" && klt sim --batch-set request_*.json --backend batch --format json \
  --wait-for-capacity 600 --capacity-retries 4 --portable-paths -o "$PWD/art")
```

`em_report.py` takes one artifact directory and accepts additional directories
via `--also`. Each directory's parent must contain the run's original
`dut.txt`, with a `tap_map_sha256` that matches the selected map file. The
GDS hash, deck hash, probe groups and substrate model must also agree.
The report rejects missing or mismatched provenance and duplicate cells. A set
request's unit gets its trim code from its `supply_v` on `VT0`..`VT7`.

The historical replay command below selects the archived map for the three December 24 runs.

- `results/20261224T043910Z-tap-iq-w25r20/`: nine trim codes (`0x00`, `0x4D`,
  `0x80`, `0xA3`, `0xBC`, `0xC0`, `0xE0`, `0xF0`, `0xFF`) at `ff` and `tt`,
  3.6 V, 85 C and 27 C were requested: one request per code and process, two
  cells each. Receipts under `art/`; `table.md` is the report and
  `verdict.json` its machine-readable verdict. Six requests ran, 12 cells:
  `0x4D`, `0x80`, `0xC0` and `0xF0` at `ff`, and `0x4D` and `0x80` at `tt`.
  The batch fleet refused every other launch for capacity for 50 minutes.
  `run-pass2.sh` re-submitted the graded-corner requests first and was
  stopped with `0xFF`, `0xBC`, `0xE0` and `0xA3` still waiting, its jobs
  cancelled; `batch_stderr_pass1.txt` and `batch_stderr_pass2.txt` are the
  refusal records, the two `set-manifest_pass*.json` the receipts' index.
  Its own `table.md` and `verdict.json` cover those 12 cells and are not
  rewritten.
- `results/20261224T074700Z-tap-iq-w25r20/`: the 12 requests the fleet had
  refused, generated again and byte-identical to the first run's (`dut.txt`
  pins the probed deck and the map), submitted in a new directory so the
  first run's committed receipts are not overwritten. `run.sh` is the set
  (the graded-corner requests first, `--wait-for-capacity 600
  --capacity-retries 6`); `run-pass2.sh` re-submits the two members the set
  did not finish. `batch_stderr.txt` and `batch_stderr_pass2.txt` are the
  refusal records, `art/` and `art-pass2/` the receipts. Three requests
  ran, 6 cells: `0xBC` and `0xE0` at `ff`, and `0xFF` at `tt`. The fleet
  refused every other launch, in both passes (178 refusals are on record):
  queued jobs' launch reservations held its vCPU budget, and up to 1024 vCPU
  was counted in flight against its 224 vCPU limit. Both passes were stopped
  at 09:25 UTC (`stopped_at.txt`; `exit-code*.txt` is 143) and this run's
  queued jobs cancelled.
  `table.md` and `verdict.json` here report the cells of both runs together.
- `cancel-abandoned.sh`, `cancelled_jobs.txt`: the fleet's provisioner has no
  `cancel-queued` (klayout-tools#10053), so each capacity re-submission
  leaves the member's earlier job queued, and a queued job holds its launch
  reservation against the fleet's vCPU budget. The 33 jobs this run left
  that way were cancelled from this directory; the file is the record (two
  could not be marked cancelled and stay queued: `klt-sim-14ab350b10d5`,
  `klt-sim-ffc83d53c1b9`).
- `results/20261224T150500Z-tap-iq-w25r20/`: the 9 requests left, generated
  again and byte-identical to the second run's, then the same 18 cells as one
  set request. The fleet's vCPU budget was overcommitted for the whole run:
  `klt sim --list-jobs` read 0 vCPU in use and 352 to 480 vCPU reserved of
  224 from 14:55 UTC on. Five of the reservations are durable holds left by
  launches of 2026-12-23 whose jobs finished hours ago
  ([2am#10101](https://github.com/2AMLogic/2am/issues/10101)) and a sixth is
  a `simlong` job pending since 15:02 UTC, 192 vCPU in all: one launch fits
  only at an instant when no other launch is being decided, and 11 to 26
  were at every read. Two submissions from this directory:
  - `run.sh` (15:05 to 15:20 UTC): the per-code requests as a set, three in
    flight, `--wait-for-capacity 1500 --capacity-retries 3`. Refused at all
    16 launch attempts (`batch_stderr.txt`: 288 to 704 vCPU counted in
    flight) and stopped; its three queued jobs are in `cancelled_jobs.txt`.
  - `run-units.sh` (from 15:23 UTC): `request_units_v36.json`, the 18 cells
    as one job, three launchers at once in passes of `--wait-for-capacity
    600`. `units_stderr_<launcher><pass>.txt` are the refusal records,
    `launched_at_units_*` and `exit-code_units_*` the passes' bounds.
    Launchers b and c were stopped at 15:27 UTC (`stopped_at_units_*`) and
    replaced by d and e, staggered by 200 s and 400 s, so that a launcher
    polls through more of each pass's backoff.
    Launcher e was admitted on its seventh pass at 16:40 UTC: job
    `klt-sim-1257aea927de` ran the 18 units in 59 s on an `m6i.4xlarge`
    (`art-units-e/`; `units_report_e7.json` is the envelope). The other
    launchers were stopped at 16:43 UTC. The 22 jobs the refused passes left
    queued, b's and c's among them, were cancelled by `cancel-abandoned.sh`
    (`cancelled_jobs.txt`).

## Results on the previous layout

The three runs used the pre-implant extraction with its original substrate
boundary condition (`as-extracted`). Their `dut.txt` files pin the map
archived from commit `95d04cd89`, SHA-256
`ee99357ce75bfdf2c0381c589a109e80ea9319b9efc3ff8ae1efd59a17900f75`.
To replay all 36 cells from the repository root, run

```sh
python3 -I sim/supply-em/em_report.py sim/supply-em/results/20261224T043910Z-tap-iq-w25r20/art /tmp/tap-table.md \
  --also sim/supply-em/results/20261224T074700Z-tap-iq-w25r20/art \
  --also sim/supply-em/results/20261224T150500Z-tap-iq-w25r20/art-units-e \
  --map sim/supply-em/maps/20261224-tap-iq-w25r20.json --json /tmp/tap-verdict.json
```

`results/20261224T150500Z-tap-iq-w25r20/table.md`, all three runs, 36 cells. At the
graded corner, `ff` / 3.6 V / 85 C (uA; a ratio is against the 85 C limit):

| trim code | block total | pin Via2, block fed through the pin | pin riser | ladder tap `vdd_t01` | comparator-H tap `vdd_t03` |
|---|---|---|---|---|---|
| `0x00` | 460.2 | 382.2 (0.66) | 0.52 | 28.3 (0.05) | 203.6 (0.35) |
| `0x4D` | 486.7 | 408.9 (0.70) | 0.55 | 39.8 (0.07) | 206.8 (0.36) |
| `0x80` | 502.4 | 424.6 (0.73) | 0.57 | 54.7 (0.09) | 206.8 (0.36) |
| `0xA3` | 535.6 | 457.9 (0.79) | 0.61 | 72.7 (0.13) | 210.1 (0.36) |
| `0xBC` | 575.5 | 497.8 (0.86) | 0.66 | 94.6 (0.16) | 213.9 (0.37) |
| `0xC0` | 569.6 | 492.1 (0.85) | 0.65 | 101.6 (0.18) | 210.7 (0.36) |
| `0xE0` | 667.1 | 590.2 (**1.02**) | 0.76 | 177.2 (0.31) | 214.5 (0.37) |
| `0xF0` | 790.6 | 714.6 (**1.23**) | 0.90 | 280.7 (0.48) | 217.5 (0.37) |
| `0xFF` | 1199.5 | 1124.8 (**1.94**) | **1.37** | 632.7 (**1.09**) | 230.1 (0.40) |

- **The ladder tap and its return are over their 85 C via limit at `0xFF`.**
  The ladder current enters the trim bank at `vdd_t01` (RFIX's supply end) and
  leaves through the discharge switch's source, `vss_t04`: 632.7 uA at `ff` /
  3.6 V / 85 C through one Via2 on each, 1.09 of 0.58 mA. `vss_t04` passes the
  same current through one Via1 cut (1.09) and one contact; `vdd_t01` has two
  Via1 cuts in parallel (0.55 each) and one contact. Both risers are inside
  their line-current limit (0.72 of 0.878 mA). This tap is the one that grows
  with code, 0.05 at `0x00` to 0.48 at `0xF0`, then 2.3 times its `0xF0`
  current at `0xFF`. At `tt` it reads 512.4 uA (0.88) at `0xFF`; the ladder
  tap's `ff` current is 1.24 times its `tt` current there, as at `0x4D` and
  `0x80`.
- **Every other tap is inside its 85 C limit at every code, through `0xFF`.**
  The largest is comparator-H's 230.1 uA through one Via2 (0.40) on a 0.42 um
  riser (0.26); comparator-L's `vdd_t04` reads 150.5 uA (0.26) and the latch
  taps at most 67.8 uA.
- **Rail segments, with the whole block fed at one end.** Every segment is
  inside through `0xF0` (the first from each pin carries the pin Via2's
  current, 0.81). At `0xFF` four are over: `vdd` x 0.21 to 418.56 and `vss` x
  313.53 to 437.548 and 437.548 to 836.773 carry 1124.8 uA (1.28 of 0.878
  mA), and `vss` x 836.773 to 899.983 carries 894.6 uA (1.02). A second strap
  on each rail on the far side of the ladder tap, each feed supplying the
  loads on its side, bounds every segment: at most 0.72 on `vdd` with it
  anywhere in the untapped stretch x 418.56 to 830.99, and 0.85 on `vss` with
  it between x 899.983 and 961.623. Which feed carries what then depends on
  the rail's resistance split, which the report does not model.
- **The single Via2 under each supply pin is over its 85 C limit from `0xE0`
  when the whole block is fed through its Metal2 pins**: 0.85 at `0xC0` (0.86
  at `0xBC`), 1.02 at `0xE0`, 1.23 at `0xF0`, 1.94 at `0xFF`, the same on both
  nets; from `0xFF` the pin riser is over too (1.37), inside through `0xF0`
  (0.90). That is an integration condition, not a tap: a strap on the rail
  takes the current off the pin, and fed from the rail the pin's Via2 carries
  the bias tap alone, 74.7 uA (0.13). A floorplan lands a strap on each rail,
  or keeps the pin-fed total under 0.58 mA: at `ff` / 3.6 V / 85 C that holds
  through `0xC0` and fails from `0xE0`.
- **At 125 C**, outside the block's range, at `ff` the pin's Via2 reads 2.12
  to 6.25, comparator-H's tap 1.13 to 1.28 and the ladder's tap up to 3.52
  (`0xFF`).
- **No GDS change is made here.** Two taps are over the via limit at the
  graded corner at `0xFF`, by 9 %; what they need is a layout change that
  re-opens the DRC, LVS, ERC and extraction evidence, which is an operator's
  scheduling decision. The record is
  [DR-0057](../../spec/decision-records/0057-supply-taps-against-the-gf180mcu-limits-the-ladder-tap-and-its-return-over-their-85c-via-limit-at-trim-0xff-every-other-tap-inside-the-pin-via2-over-it-from-trim-0xe0-when-fed-through-the-pin.md). The
  December 19 layout was rated through `0xF0` when fed from the rail.
- The `tt` cells read 289 to 912 uA total; the `vss` sum equals the `vdd` sum
  at every cell, and both equal `iq_run`.

## Open work from the December 24 measurements

- The layout change the `0xFF` verdict calls for: more Via2 cuts at `vdd_t01`
  and `vss_t04`, and at `vss_t04` more Via1 cuts and contacts too; the path
  below `vdd_t01`'s Via1 cuts has to be looked at with it. A GDS change that
  re-opens the DRC, LVS, ERC and extraction evidence, and with the extraction
  the post-layout evidence of DR-0054 and DR-0056: an operator's scheduling
  decision (DR-0057).
- No lifetime model: the comparison is against the manual's limit, which is
  set for a T0.1 above 100 k hours at an 85 C junction. Junction self-heating
  is not modelled either; the block dissipates a few milliwatts.
- The supply entry through a strap is not sized here: any strap's via stack
  carries what the floorplan routes through it.
- No AC (ripple) grade. The timing capacitor's return carries a pulsating
  current of the ladder's magnitude with zero mean.
- Inside the four sub-cells, nothing below a tap's Via1 cuts is rated (see
  "What is rated, and what is not"). Two places it matters, both carrying the
  ladder's 632.7 uA at `ff` / `0xFF`: `vdd_t01` reaches RFIX's supply end
  through one contact onto `ppolyf`, and Table 14.4's POLY2 row is 0.43 mA at
  85 C, where a via's is 0.58 mA; and `vss_t04` reaches the discharge switch's
  source through one contact.

## Tests

`python3 -I -m pytest -p no:cacheprovider sim/supply-em` -- offline unit tests
for the request generator (probed deck, sign per net, one request per code
and process, the set request: one unit per cell, its code on the trim
sources, the same measurements as the per-code request) and the report
(limit arithmetic, the current law, the sum check, cells joined from two
directories and a duplicate refused, the pin Via2 by code, shared substrate
accounting and unresolved paths, a set request's units keyed by the code
their trim sources encode). `layout/power/test_supply_taps.py` covers the tracer on a
synthetic net and on the committed GDS; it needs the `klayout` module.
