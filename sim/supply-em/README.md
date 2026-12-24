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
  terminals that riser alone feeds. It fails unless every tap's metal is its
  own, the taps and the rail are the whole net, and every supply terminal of
  the deck is fed by exactly one tap. So a tap's current is the sum of its
  terminals' currents by Kirchhoff's current law; no metal resistance enters.
- **Currents**: `gen_tap_iq_requests.py` writes a probed copy of that
  extraction in which every tap's current is integrated on its own 1 nF
  capacitor over the same 20-period window as the running-Iq bench
  (`sim/iq-attribution`, DR-0044): each star arm under a tap gets its own 0 V
  source, so no two arms share a node and the parasitic network is not
  perturbed. One `klt sim` request per trim code and process at 3.6 V, on the
  batch fleet.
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
  path, the pin's Via2 by the pin tap's cut count. The tracer follows each
  tap's metal down to the contacts that feed its
  terminals, inside the sub-cells, so it knows which tap carries each
  terminal's current; it does not rate what that metal is below the riser.
  Not rated, and no claim is made about them: the width of the Metal1 (and
  any further Metal2) between a tap's Via1 cuts and its contacts inside
  `rcosc_bias`, `rcosc_trim_bank`, `rcosc_comparator` and
  `rcosc_comparator_p`, any further via on that path, and the contacts. The
  map counts a tap's contacts but does not say which are COMP contacts, which
  Table 14.4 rates as a via (0.58 mA at 85 C), and which are POLY2 contacts,
  which it rates lower (0.43 mA at 85 C, 0.21 at 110 C, 0.14 at 125 C). The
  contact wording was corrected in #664.

## The taps of the committed layout

The deck is `sim/pvt-postlayout/results/20261219T162816Z-klt-pex/rcosc_top.pex.spice`,
whose report pins the committed GDS by sha256. Every riser is 0.42 um wide at
its narrowest and every Via2 on a rail is one 0.26 um cut. The latch devices'
risers look 2.18 um (`vdd`) or 2.03 um (`vss`) wide in a bounding box, but
only a 0.42 um tall foot at the device is that wide; the column above it is
0.42 um over the whole run.

| Tap | Via2 at x (um) | Feeds | Via1 cuts | Contact cuts |
|---|---|---|---|---|
| `vdd_t00` | 0.210 | the `vdd` pin riser: the bias block (RBA's supply end, two pfet sources, their bodies) | 5 | 7 |
| `vdd_t01` | 418.560 | the trim bank's `p` pad: RFIX's supply end | 2 | 1 |
| `vdd_t02` | 830.993 | the trim bank's `vdd` pad: eight inverter pfet sources and sixteen pfet bodies | 10 | 12 |
| `vdd_t03` | 868.573 | comparator-H: three pfet sources and bodies | 5 | 7 |
| `vdd_t04` | 916.503 | comparator-L: four pfet sources, and the bodies of its four pfets and eight nfets | 5 | 9 |
| `vdd_t05` | 988.323 | latch pfet `X$70`'s source | 1 | 1 |
| `vdd_t06` | 999.603 | latch pfet `X$72`'s source | 1 | 1 |
| `vdd_t07` | 1013.353 | the latch's well tap: four pfet bodies | 1 | 4 |
| `vss_t00` | 313.530 | the `vss` pin riser: the bias block (two nfet sources, two resistor ends) | 5 | 4 |
| `vss_t01` | 437.548 | the trim bank's `vss` pad: eight inverter nfet sources | 9 | 8 |
| `vss_t02` | 836.773 | comparator-H: the buffer nfet's source and the eight-finger tail array | 3 | 6 |
| `vss_t03` | 899.983 | comparator-L: four nfet sources | 5 | 4 |
| `vss_t04` | 961.623 | the discharge switch's source: the timing capacitor's discharge | 1 | 1 |
| `vss_t05` to `vss_t08` | 966.963 to 982.983 | the four latch nfets' sources | 1 each | 1 each |
| `vss_t09` | 1018.633 | the timing capacitor's other plate | 1 | 0 |

The rail is tapped twice inside the trim bank, on two pads that are separate
nets inside the cell: the ladder current enters at `p` and the switches'
current at `vdd`. The trim bank's return does not leave through its own `vss`
pad: the ladder ends at the timing node, so its current returns through the
discharge switch's source (`vss_t04`). `vss_t09` carries displacement current
only: zero mean over whole periods.

## Runs

```
uv run --no-project --with klayout python3 -I layout/power/supply_taps.py \
  --deck sim/pvt-postlayout/results/20261219T162816Z-klt-pex/rcosc_top.pex.spice \
  --out layout/power/rcosc_top.supply-taps.json [--check]
python3 -I sim/supply-em/gen_tap_iq_requests.py sim/supply-em/results/<runid>
cd sim/supply-em/results/<runid> && klt sim --batch-set request_*.json --backend batch \
  --format json --wait-for-capacity 600 --capacity-retries 4 --portable-paths -o "$PWD/art"
python3 -I sim/supply-em/em_report.py sim/supply-em/results/<run A>/art \
  sim/supply-em/results/<run B>/table.md --also sim/supply-em/results/<run B>/art \
  --json sim/supply-em/results/<run B>/verdict.json
```

`em_report.py` takes one results directory, and `--also` one or more whose
cells join the same report (a cell reported under two directories is
refused).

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

## Result

`results/20261224T074700Z-tap-iq-w25r20/table.md`, both runs. At the graded
corner, `ff` / 3.6 V / 85 C (uA; a ratio is against the 85 C limit):

| trim code | block total | pin Via2, block fed through the pin | pin riser | ladder tap `vdd_t01` | comparator-H tap `vdd_t03` |
|---|---|---|---|---|---|
| `0x4D` | 486.7 | 408.9 (0.70) | 0.55 | 39.8 (0.07) | 206.8 (0.36) |
| `0x80` | 502.4 | 424.6 (0.73) | 0.57 | 54.7 (0.09) | 206.8 (0.36) |
| `0xBC` | 575.5 | 497.8 (0.86) | 0.66 | 94.6 (0.16) | 213.9 (0.37) |
| `0xC0` | 569.6 | 492.1 (0.85) | 0.65 | 101.6 (0.18) | 210.7 (0.36) |
| `0xE0` | 667.1 | 590.2 (**1.02**) | 0.76 | 177.2 (0.31) | 214.5 (0.37) |
| `0xF0` | 790.6 | 714.6 (**1.23**) | 0.90 | 280.7 (0.48) | 217.5 (0.37) |

- **No tap is over its 85 C limit at any code measured at `ff`.** The largest
  tap current at `ff` is comparator-H's 217.5 uA through one Via2 (0.37) on a
  0.42 um riser (0.25). The trim bank's ladder tap is the one that grows with
  code, from 0.07 at `0x4D` to 0.48 at `0xF0`; its return, the discharge
  switch's source `vss_t04`, carries the same current through one Via2, one
  Via1 cut and one contact. `0x00`, `0xA3` and `0xFF` at `ff` did not run,
  so that statement stops at `0xF0`.
- **`0xFF` is the code that matters, and at `ff` it is not measured.** At
  `tt` / 3.6 V / 85 C the ladder tap carries 512.4 uA there, 0.88 of one
  via's limit and 0.58 of its riser's, and the block 912.2 uA, more than `ff`
  carries at `0xF0`. At `0x4D` and `0x80`, the two codes measured at both
  processes, the ladder tap's `ff` current is 1.25 times its `tt` current; if
  that holds at `0xFF`, the graded corner reads about 1.1 there. That is an
  inference from two codes, not a measurement, and no layout is changed on
  it.
- **The single Via2 under each supply pin is over its 85 C limit from `0xE0`
  when the whole block is fed through its Metal2 pins**: 0.85 at `0xC0` (0.86
  at `0xBC`), 1.02 at `0xE0`, 1.23 at `0xF0`, the same on both nets; 1.48 at
  `tt` / `0xFF`. The pin riser stays inside through `0xF0` (0.90) and reads
  1.04 at `tt` / `0xFF`. That is an integration condition, not a tap: a strap
  on the rail takes the current off the pin, and fed from the rail the pin's
  Via2 carries the bias tap alone, 77.9 uA (0.13). A floorplan lands a strap
  on each rail, or keeps the pin-fed total under 0.58 mA: at `ff` / 3.6 V /
  85 C that holds through `0xC0` among the codes measured and fails from
  `0xE0`.
- **At 125 C**, outside the block's range, at `ff` the pin's Via2 reads 2.27
  to 3.97, comparator-H's tap 1.15 to 1.21 and the ladder's tap up to 1.56
  (`0xF0`); at `tt` / `0xFF` the ladder's tap reads 2.84.
- **No GDS change is made.** Nothing measured at the graded corner is over
  its limit except the pin Via2, which a strap removes; the record is
  [DR-0057](../../spec/decision-records/0057-supply-taps-against-the-gf180mcu-limits-no-tap-measured-over-its-85c-limit-the-0xff-verdict-open-the-pin-via2-over-it-from-trim-0xe0-when-fed-through-the-pin.md).
- The `tt` cells read 309 to 912 uA total; the `vss` sum equals the `vdd` sum
  at every cell, and both equal `iq_run`.

## Not done

- `0x00`, `0xA3` and `0xFF` at `ff`, and `0x00`, `0xA3`, `0xBC`, `0xC0`,
  `0xE0` and `0xF0` at `tt` are not measured: the fleet refused their
  launches again. The graded-corner verdict at `0xFF`, the maximum-current
  code, is therefore open; the requests are committed in the second run
  directory, and `run.sh` and `run-pass2.sh` there submit them.
- What a tap over its limit would need: more Via2 cuts at `vdd_t01` and
  `vss_t04`, and at `vss_t04` more Via1 cuts and contacts too, a GDS change
  that re-opens the DRC, LVS, ERC and extraction evidence. Not started: no
  tap is measured over its limit at the graded corner.
- No lifetime model: the comparison is against the manual's limit, which is
  set for a T0.1 above 100 k hours at an 85 C junction. Junction self-heating
  is not modelled either; the block dissipates a few milliwatts.
- The supply entry through a strap is not sized here: any strap's via stack
  carries what the floorplan routes through it.
- No AC (ripple) grade. The timing capacitor's return carries a pulsating
  current of the ladder's magnitude with zero mean.
- Inside the four sub-cells, nothing below a tap's Via1 cuts is rated (see
  "What is rated, and what is not"). The one place it matters is
  `vdd_t01`: RFIX's supply end is reached through one contact onto
  `ppolyf`, and Table 14.4's POLY2 row is 0.43 mA at 85 C, where a via's is
  0.58 mA.

## Tests

`python3 -I -m pytest -p no:cacheprovider sim/supply-em` -- offline unit tests
for the request generator (probed deck, sign per net, one request per code
and process) and the report (limit arithmetic, the current law, the sum
check, cells joined from two directories and a duplicate refused, the pin
Via2 by code). `layout/power/test_supply_taps.py` covers the tracer on a
synthetic net and on the committed GDS; it needs the `klayout` module.
