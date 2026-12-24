# 0057: Supply taps of rcosc_top against the gf180mcu limits: the ladder tap and its return are over their 85 C via limit at trim 0xFF, every other tap is inside through 0xFF, and the single Via2 under each supply pin is over it from trim 0xE0 when the block is fed through the pin

- **Status**: proposed - measurement only. Changes no schematic, netlist or layout file and no
  ratified row; records what the supply metal of the committed `rcosc_top` carries, against the
  PDK's published limits, so that the LEF abstract's supply landing ([#656](https://github.com/2AMLogic/gf180-rcosc/issues/656))
  is not read as a current rating. The layout change the measurement calls for (decision 2) is
  not made here: it is an operator's scheduling decision.
- **Date**: 2026-12-24
- **Decided by**: Loom Builder (issue [#658](https://github.com/2AMLogic/gf180-rcosc/issues/658)), pending operator disposition
- **Amended**: 2026-12-24, in the remainder of #658 after PR #661. The first record measured four
  codes at `ff`; the 12 cells the batch fleet had refused were re-submitted and 6 ran. The file
  keeps its number and was renamed after each amendment, its slug stating the verdict. Its
  first slug was
  `0057-supply-taps-against-the-gf180mcu-limits-no-tap-over-its-85c-limit-the-pin-via2-over-it-from-trim-0xf0-when-fed-through-the-pin`,
  which the pin Via2's crossing at `0xE0` made untrue.
- **Amended again**: 2026-12-24, third run (`sim/supply-em/results/20261224T150500Z-tap-iq-w25r20/`).
  The 18 cells that had not run ran as one batch job: all 36 requested cells are measured, the
  graded-corner cell at `0xFF` among them. The verdict is no longer open: the ladder tap and its
  return are over the 85 C via limit at `0xFF`. The file was renamed a second time, from the
  slug that kept the verdict open
  (`...-no-tap-measured-over-its-85c-limit-the-0xff-verdict-open-...`), to this one.

## Context

The LEF abstract offers each supply's Metal3 rail as a strap `PORT` and says nothing about
current. #658 found that every tap from a rail down to the cells is one 0.26 um Via2, read the
gf180mcu tech LEF's `DCCURRENTDENSITY AVERAGE 0.67` as mA/um² (0.15 mA for a 0.42 um wire, 0.18 mA
per via) and set that against stage currents of 59 to 253 uA from the November attribution, which
predates the committed `w2.5r20` layout. The curation corrected the basis: the design manual's
85 C column is the grade, because the ratified range ends at 85 C, and the 125 C ratio is
reported beside it. #658's step 2 asks for a layout change wherever a riser or via is over its
limit, so the measurement had to reach the maximum-current code before any verdict was final.

## Basis

- **Limits**: the gf180mcu design manual, section 14.2 ("Electro-migration"), Table 14.3
  (maximum line current per drawn width, Metal 1 to Top Metal - 1) and Table 14.4 (maximum
  contact/via current, Via1 to Via5 at 0.26 um), unidirectional column: **2.09 mA per um of
  width and 0.58 mA per via at 85 C**; 1.0 and 0.28 at 110 C; 0.67 and 0.18 at 125 C. The
  bi-directional column is 1.5 times the unidirectional one. Table 14.4 gives a COMP contact the
  via's figures and a POLY2 contact less: 0.43 mA at 85 C, 0.21 at 110 C, 0.14 at 125 C. The
  tech LEF's `0.67` is the 125 C figure in mA per um, not a density. The rules are set for a
  T0.1 above 100 k hours at an 85 C junction; nothing here models lifetime.
- **Geometry**: `layout/power/supply_taps.py` resolves the committed GDS (`2452839b...`) into
  8 `vdd` taps and 10 `vss` taps (`layout/power/rcosc_top.supply-taps.json`). It fails unless
  every tap's metal is exclusive to it and every supply terminal of the deck is fed by exactly
  one tap, so a tap's current is the sum of its terminals' currents.
- **Currents**: `sim/supply-em/results/20261224T043910Z-tap-iq-w25r20/` (12 cells),
  `sim/supply-em/results/20261224T074700Z-tap-iq-w25r20/` (6 cells, the same requests
  re-submitted) and `sim/supply-em/results/20261224T150500Z-tap-iq-w25r20/` (the other 18, as
  one request whose units set the trim code on the bench's `VT0`..`VT7` sources), on the
  extraction of the committed GDS
  (`sim/pvt-postlayout/results/20261219T162816Z-klt-pex/`, whose report pins the GDS by
  sha256), probed per tap on the DR-0009 / DR-0044 window (20 whole periods, clk rising edges 5
  to 25), all on the batch fleet; the third run's `table.md` reports all three. The taps of each
  net reproduce the measured total at every cell; the largest residue is 0.003 %.

## Findings

At the worst corner the specification grades, `ff` / 3.6 V / 85 C (uA):

| trim code | block total | pin Via2, block fed through the pin | pin riser | ladder tap `vdd_t01` | comparator-H tap `vdd_t03` |
|---|---|---|---|---|---|
| `0x00` | 460.2 | 382.2 (0.66 of 0.58 mA) | 0.52 | 28.3 (0.05) | 203.6 |
| `0x4D` | 486.7 | 408.9 (0.70) | 0.55 | 39.8 (0.07) | 206.8 |
| `0x80` | 502.4 | 424.6 (0.73) | 0.57 | 54.7 (0.09) | 206.8 |
| `0xA3` | 535.6 | 457.9 (0.79) | 0.61 | 72.7 (0.13) | 210.1 |
| `0xBC` | 575.5 | 497.8 (0.86) | 0.66 | 94.6 (0.16) | 213.9 |
| `0xC0` | 569.6 | 492.1 (0.85) | 0.65 | 101.6 (0.18) | 210.7 |
| `0xE0` | 667.1 | 590.2 (**1.02**) | 0.76 | 177.2 (0.31) | 214.5 |
| `0xF0` | 790.6 | 714.6 (**1.23**) | 0.90 | 280.7 (0.48) | 217.5 |
| `0xFF` | 1199.5 | 1124.8 (**1.94**) | **1.37** | 632.7 (**1.09**) | 230.1 (0.40) |

- **Every riser is 0.42 um wide at its narrowest.** The latch devices' risers are 2.18 um
  (`vdd`) and 2.03 um (`vss`) wide in a bounding box, but only a 0.42 um tall foot at the
  device is; the column up to the rail is 0.42 um. #658's "about 2 um" read the box.
- **The ladder tap and its return are over the 85 C via limit at `0xFF`.** The trim bank's
  ladder current enters at `vdd_t01` (RFIX's supply end) and leaves through the discharge
  switch's source, `vss_t04`: 632.7 uA at `ff` / 3.6 V / 85 C through one Via2 on each, 1.09 of
  0.58 mA. `vss_t04` passes the same current through one Via1 cut (1.09) and one contact;
  `vdd_t01` has two Via1 cuts in parallel (0.55 each) and one contact. Both risers are inside
  their line-current limit (0.72 of 0.878 mA). The ladder tap is the one that grows with code:
  0.05 at `0x00`, 0.18 at `0xC0`, 0.48 at `0xF0`, then 1.09 at `0xFF`, 2.3 times its `0xF0`
  current. At `tt` the same tap reads 512.4 uA (0.88) at `0xFF`; the `ff` / `tt` ratio is 1.24,
  as it was at `0x4D` and `0x80`.
- **Every other tap is inside its 85 C limit at every code, through `0xFF`.** The largest is
  comparator-H's 230.1 uA through one Via2 (0.40) on a 0.42 um riser (0.26); comparator-L's
  `vdd_t04` reads 150.5 uA (0.26) and the latch taps at most 67.8 uA.
- **The single Via2 under each supply pin is over its 85 C limit from `0xE0` once the block is
  fed through its Metal2 pins alone**: 0.85 at `0xC0` (0.86 at `0xBC`), 1.02 at `0xE0`, 1.23
  at `0xF0`, 1.94 at `0xFF`, the same on both nets. From `0xFF` the pin riser is over too
  (1199.5 uA, 1.37), where it stayed inside through `0xF0` (0.90). This is an integration
  condition, not a tap: a strap on the rail takes the current off the pin, and fed from the
  rail the pin's Via2 carries the bias tap alone, 74.7 uA (0.13).
- **Rail segments, with the whole block fed at one end.** The report rates every segment
  between two taps for a single feed at the pin's end, the worst case whatever a floorplan's
  straps do elsewhere. Through `0xF0` every segment is inside (the first segment from each pin
  carries the pin Via2's current, 0.81 at `0xF0`). At `0xFF` four are over: `vdd` x 0.21 to
  418.56 and `vss` x 313.53 to 437.548 and 437.548 to 836.773 carry 1124.8 uA (1.28 of 0.878
  mA), and `vss` x 836.773 to 899.983 carries 894.6 uA (1.02). A second strap on each rail on
  the far side of the ladder tap, each feed supplying the loads on its side, bounds every
  segment: at most 632.7 uA (0.72) on `vdd` with it anywhere in the rail's untapped stretch x
  418.56 to 830.99, and 744.2 uA (0.85) on `vss` with it between 899.983 and 961.623. Which
  feed carries what then depends on the rail's resistance split, which the report does not
  model; the bound holds when each feed takes its own side.
- **At 125 C**, outside the ratified range, at `ff` the pin's Via2 reads 2.12 to 6.25,
  comparator-H's tap 1.13 to 1.28 and the ladder's tap up to 3.52 (`0xFF`).
- **Two corrections to the tap picture in #658.** The trim bank is tapped twice on `vdd`, on
  pads that are separate nets inside the cell: `p` feeds RFIX's supply end alone, `vdd` the
  switches and inverters. The trim bank's return does not leave through its own `vss` pad: the
  ladder ends at the timing node, so its current returns through the discharge switch's source
  (`vss_t04`).

## Decision

1. The limits in force for this block are the design manual's 85 C unidirectional column.
2. **The ladder tap and its return are over the via limit at trim `0xFF`, and the layout is
   left unchanged here.** The remedy is more Via2 cuts at `vdd_t01` and `vss_t04`, and at
   `vss_t04` more Via1 cuts and contacts as well; the path below `vdd_t01`'s Via1 cuts has to
   be looked at with it, since RFIX's supply end is reached through one contact. That is a GDS
   change: it re-opens the DRC, LVS, ERC and extraction evidence, and with the extraction every
   post-layout result of DR-0054 and DR-0056 and this record's own measurement. It is an
   operator's scheduling decision, to be taken on this measurement. Until it is taken, the
   committed layout is rated through `0xF0`: every tap inside its 85 C limit at the graded
   corner, and over at `0xFF` by 9 % on two taps.
3. The LEF supply landing states what it is: where a strap lands. A floorplan either lands at
   least one strap on each rail, or feeds the block through its pins with the total under
   0.58 mA: at `ff` / 3.6 V / 85 C that holds through `0xC0` and fails from `0xE0`. From
   `0xFF` one strap at the pin's end is not enough for the rail either: a second one on the far
   side of the ladder tap keeps every segment inside (finding above).

## Alternatives considered

- **Widen the pin riser and stack its Via2 now.** It would lift the pin-fed ceiling above the
  codes measured, at the cost of a GDS change that invalidates the DRC, LVS, ERC and extraction
  evidence, for a condition a strap removes. Left to the operator: it becomes a prerequisite
  only if a floorplan cannot strap both rails.
- **Stack the ladder tap's Via2 in this record.** Not done in this record: the measurement is
  complete and names the two taps, and the GDS change re-opens the post-layout evidence of
  DR-0054 and DR-0056, so when it is made is for the operator to schedule. It is no longer a
  change made on an inference.
- **Restrict the usable trim range to the codes inside the limit.** Rejected here: that would
  relax the ratified spec to fit the evidence, and which code a die is calibrated to is the
  calibration's business (DR-0052's `0xFF` finding is open too). Whether `0xFF` is a code a
  die may hold is the operator's, with DR-0052.
- **Grade at the tech LEF's 0.67 as a density.** Rejected: that reading rates a 0.42 um wire at
  0.15 mA, 0.17 of the manual's 85 C figure, and is not what the LEF expresses.

## Not done here

- All 36 requested cells ran: nine codes at `ff` and `tt`, 3.6 V, 85 C and 27 C. The batch
  fleet refused most launches for three runs; the third ran the last 18 cells as one job.
- Series elements inside the four sub-cells. The tracer follows each tap's metal down to the
  contacts that feed its terminals, so it knows which tap carries each terminal's current, and
  the report rates the Via2, the Metal2 riser and each Via1 cut under it. It does not rate the
  width of the Metal1 between those cuts and the contacts inside `rcosc_bias`,
  `rcosc_trim_bank`, `rcosc_comparator` and `rcosc_comparator_p`, any further via on that
  path, or the contacts; no claim is made about them. Two are known to be narrow in current,
  not in width: at `vdd_t01` RFIX's supply end is reached through one contact onto `ppolyf`,
  which Table 14.4's POLY2 row rates at 0.43 mA at 85 C, and at `vss_t04` the discharge
  switch's source is reached through one contact. Each carries the ladder's 632.7 uA at
  `ff` / `0xFF`. Which contacts are POLY2 contacts the tap map does not say (#662).
- The as-drawn bank's calibrated codes are unmeasured (#614 open); `0x4D` is the P3 model's
  `ff` calibration code (DR-0056).
- No lifetime model, no junction self-heating, no ripple grade on the timing capacitor's return.
