# 0057: Supply taps of rcosc_top against the gf180mcu limits: no tap is measured over its 85 C limit, the verdict at 0xFF is open, and the single Via2 under each supply pin is over it from trim 0xE0 when the block is fed through the pin

- **Status**: proposed - measurement only. Changes no schematic, netlist or layout file and no
  ratified row; records what the supply metal of the committed `rcosc_top` carries, against the
  PDK's published limits, so that the LEF abstract's supply landing ([#656](https://github.com/2AMLogic/gf180-rcosc/issues/656))
  is not read as a current rating.
- **Date**: 2026-12-24
- **Decided by**: Loom Builder (issue [#658](https://github.com/2AMLogic/gf180-rcosc/issues/658)), pending operator disposition
- **Amended**: 2026-12-24, in the remainder of #658 after PR #661. The first record measured four
  codes at `ff`; the 12 cells the batch fleet had refused were re-submitted and 6 ran. The
  findings and the decision below are through the codes measured. The file keeps its number and
  was renamed: its slug was
  `0057-supply-taps-against-the-gf180mcu-limits-no-tap-over-its-85c-limit-the-pin-via2-over-it-from-trim-0xf0-when-fed-through-the-pin`,
  the first record's verdict, which the pin Via2's crossing at `0xE0` made untrue.

## Context

The LEF abstract offers each supply's Metal3 rail as a strap `PORT` and says nothing about
current. #658 found that every tap from a rail down to the cells is one 0.26 um Via2, read the
gf180mcu tech LEF's `DCCURRENTDENSITY AVERAGE 0.67` as mA/um² (0.15 mA for a 0.42 um wire, 0.18 mA
per via) and set that against stage currents of 59 to 253 uA from the November attribution, which
predates the committed `w2.5r20` layout. The curation corrected the basis: the design manual's
85 C column is the grade, because the ratified range ends at 85 C, and the 125 C ratio is
reported beside it. #658's step 2 asks for a layout change wherever a riser or via is over its
limit, so the measurement has to reach the maximum-current code before any verdict is final.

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
- **Currents**: `sim/supply-em/results/20261224T043910Z-tap-iq-w25r20/` (12 cells) and
  `sim/supply-em/results/20261224T074700Z-tap-iq-w25r20/` (6 cells, the same requests
  re-submitted), on the extraction of the committed GDS
  (`sim/pvt-postlayout/results/20261219T162816Z-klt-pex/`, whose report pins the GDS by
  sha256), probed per tap on the DR-0009 / DR-0044 window (20 whole periods, clk rising edges 5
  to 25), all on the batch fleet; the second run's `table.md` reports both. The taps of each net
  reproduce the measured total at every cell; the largest residue is 0.003 %.

## Findings

At the worst corner the specification grades, `ff` / 3.6 V / 85 C (uA):

| trim code | block total | pin Via2, block fed through the pin | ladder tap `vdd_t01` | comparator-H tap `vdd_t03` |
|---|---|---|---|---|
| `0x4D` | 486.7 | 408.9 (0.70 of 0.58 mA) | 39.8 (0.07) | 206.8 |
| `0x80` | 502.4 | 424.6 (0.73) | 54.7 (0.09) | 206.8 |
| `0xBC` | 575.5 | 497.8 (0.86) | 94.6 (0.16) | 213.9 |
| `0xC0` | 569.6 | 492.1 (0.85) | 101.6 (0.18) | 210.7 |
| `0xE0` | 667.1 | 590.2 (**1.02**) | 177.2 (0.31) | 214.5 |
| `0xF0` | 790.6 | 714.6 (**1.23**) | 280.7 (0.48) | 217.5 |

- **Every riser is 0.42 um wide at its narrowest.** The latch devices' risers are 2.18 um
  (`vdd`) and 2.03 um (`vss`) wide in a bounding box, but only a 0.42 um tall foot at the
  device is; the column up to the rail is 0.42 um. #658's "about 2 um" read the box.
- **No tap is over its 85 C limit at any code measured at `ff`.** The largest is
  comparator-H's 217.5 uA through one Via2 (0.37) on a 0.42 um riser (0.25). The trim bank's
  ladder tap, `vdd_t01`, is the one that grows with code: 0.07 at `0x4D`, 0.18 at `0xC0`, 0.31
  at `0xE0`, 0.48 at `0xF0`. Its return is the discharge switch's source, `vss_t04`, which
  passes the same current through one Via2, one Via1 cut and one contact.
- **The verdict at `0xFF` is open.** Its graded-corner cell did not run. At `tt` / 3.6 V / 85 C
  the ladder tap carries 512.4 uA there, 0.88 of one via's limit and 0.58 of its riser's, and
  the block 912.2 uA, more than `ff` carries at `0xF0`. At `0x4D` and `0x80`, the two codes
  measured at both processes, the ladder tap's `ff` current is 1.25 times its `tt` current; if
  that holds at `0xFF`, the graded corner reads about 1.1 there. That is an inference from two
  codes, not a measurement.
- **The element that goes over at the graded corner is the single Via2 under each supply pin,
  once the block is fed through its Metal2 pins alone**: 0.85 at `0xC0`, 1.02 at `0xE0`, 1.23
  at `0xF0`, on both nets; 1.48 at `tt` / `0xFF`. The pin riser stays inside through `0xF0`
  (0.90) and reads 1.04 at `tt` / `0xFF`. This is an integration condition, not a tap: a strap
  on the rail takes the current off the pin, and fed from the rail the pin's Via2 carries the
  bias tap alone, 77.9 uA (0.13). The first rail segment from each pin, `vdd` x 0.21 to 418.56
  and `vss` x 313.53 to 836.77, carries the same current as the pin's Via2 and reads the same.
- **At 125 C**, outside the ratified range, at `ff` the pin's Via2 reads 2.27 to 3.97,
  comparator-H's tap 1.15 to 1.21 and the ladder's tap up to 1.56 (`0xF0`); at `tt` / `0xFF`
  the ladder's tap reads 2.84.
- **Two corrections to the tap picture in #658.** The trim bank is tapped twice on `vdd`, on
  pads that are separate nets inside the cell: `p` feeds RFIX's supply end alone, `vdd` the
  switches and inverters. The trim bank's return does not leave through its own `vss` pad: the
  ladder ends at the timing node, so its current returns through the discharge switch's source
  (`vss_t04`).

## Decision

1. The limits in force for this block are the design manual's 85 C unidirectional column.
2. No layout change follows from the cells measured: every tap is inside its 85 C limit at the
   worst graded corner at every code measured at `ff`, through `0xF0`. The verdict at `0xFF` is
   left open until its graded-corner cell runs; the requests are committed in
   `sim/supply-em/results/20261224T074700Z-tap-iq-w25r20/`. If that cell measures the ladder
   tap over 1, the remedy is more Via2 cuts at `vdd_t01` and `vss_t04`, and at `vss_t04` more
   Via1 cuts and contacts as well. That is a GDS change: it re-opens the DRC, LVS, ERC and
   extraction evidence, and with the extraction every post-layout result of DR-0054 and
   DR-0056 and this record's own measurement. It is an operator's scheduling decision, to be
   taken on the measurement and not on the `tt` reading.
3. The LEF supply landing states what it is: where a strap lands. A floorplan either lands at
   least one strap on each rail, or feeds the block through its pins with the total under
   0.58 mA; at `ff` / 3.6 V / 85 C that holds through `0xC0` among the codes measured and
   fails from `0xE0`.

## Alternatives considered

- **Widen the pin riser and stack its Via2 now.** It would lift the pin-fed ceiling above the
  codes measured, at the cost of a GDS change that invalidates the DRC, LVS, ERC and extraction
  evidence, for a condition a strap removes. Left to the operator: it becomes a prerequisite
  only if a floorplan cannot strap both rails.
- **Stack the ladder tap's Via2 on the `tt` / `0xFF` reading.** Not done: 0.88 at `tt` is
  inside the limit, and the `ff` cell that grades it did not run. A layout change made on an
  inference would re-open the post-layout evidence for a verdict the fleet can deliver on its
  own.
- **Grade at the tech LEF's 0.67 as a density.** Rejected: that reading rates a 0.42 um wire at
  0.15 mA, 0.17 of the manual's 85 C figure, and is not what the LEF expresses.
- **Restrict the usable trim range to the codes measured.** Rejected: that would relax the
  ratified spec to fit the evidence, and which code a die is calibrated to is the
  calibration's business (DR-0052's `0xFF` finding is open too).

## Not done here

- 18 of 36 requested cells ran: `0x4D`, `0x80`, `0xBC`, `0xC0`, `0xE0` and `0xF0` at `ff`, and
  `0x4D`, `0x80` and `0xFF` at `tt`. `0x00`, `0xA3` and `0xFF` at `ff` and seven codes at `tt`
  are not measured: the batch fleet refused their launches in both runs, the second because
  queued jobs' launch reservations held its vCPU budget for the whole run. The ladder tap's
  largest current at the graded corner is therefore not known.
- Series elements inside the four sub-cells. The tracer follows each tap's metal down to the
  contacts that feed its terminals, so it knows which tap carries each terminal's current, and
  the report rates the Via2, the Metal2 riser and each Via1 cut under it. It does not rate the
  width of the Metal1 between those cuts and the contacts inside `rcosc_bias`,
  `rcosc_trim_bank`, `rcosc_comparator` and `rcosc_comparator_p`, any further via on that
  path, or the contacts; no claim is made about them. One is known to be narrow in current,
  not in width: RFIX's supply end at `vdd_t01` is reached through one contact onto `ppolyf`,
  and Table 14.4's POLY2 row is 0.43 mA at 85 C where a via's is 0.58 mA. Which contacts are
  POLY2 contacts the tap map does not say (#662).
- The as-drawn bank's calibrated codes are unmeasured (#614 open); `0x4D` is the P3 model's
  `ff` calibration code (DR-0056).
- No lifetime model, no junction self-heating, no ripple grade on the timing capacitor's return.
