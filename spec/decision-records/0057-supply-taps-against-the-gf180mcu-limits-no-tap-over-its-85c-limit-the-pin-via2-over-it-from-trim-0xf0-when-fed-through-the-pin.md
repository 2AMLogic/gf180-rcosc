# 0057: Supply taps of rcosc_top against the gf180mcu limits: no tap is over its 85 C limit, and the single Via2 under each supply pin is over it from trim 0xF0 when the block is fed through the pin

- **Status**: proposed - measurement only. Changes no schematic, netlist or layout file and no
  ratified row; records what the supply metal of the committed `rcosc_top` carries, against the
  PDK's published limits, so that the LEF abstract's supply landing ([#656](https://github.com/2AMLogic/gf180-rcosc/issues/656))
  is not read as a current rating.
- **Date**: 2026-12-24
- **Decided by**: Loom Builder (issue [#658](https://github.com/2AMLogic/gf180-rcosc/issues/658)), pending operator disposition

## Context

The LEF abstract offers each supply's Metal3 rail as a strap `PORT` and says nothing about
current. #658 found that every tap from a rail down to the cells is one 0.26 um Via2, read the
gf180mcu tech LEF's `DCCURRENTDENSITY AVERAGE 0.67` as mA/um² (0.15 mA for a 0.42 um wire, 0.18 mA
per via) and set that against stage currents of 59 to 253 uA from the November attribution, which
predates the committed `w2.5r20` layout. The curation corrected the basis: the design manual's
85 C column is the grade, because the ratified range ends at 85 C, and the 125 C ratio is
reported beside it.

## Basis

- **Limits**: the gf180mcu design manual, section 14.2 ("Electro-migration"), Table 14.3
  (maximum line current per drawn width, Metal 1 to Top Metal - 1) and Table 14.4 (maximum
  contact/via current, Via1 to Via5 at 0.26 um), unidirectional column: **2.09 mA per um of
  width and 0.58 mA per via at 85 C**; 1.0 and 0.28 at 110 C; 0.67 and 0.18 at 125 C. The
  bi-directional column is 1.5 times the unidirectional one. The tech LEF's `0.67` is the 125 C
  figure in mA per um, not a density. The rules are set for a T0.1 above 100 k hours at an 85 C
  junction; nothing here models lifetime.
- **Geometry**: `layout/power/supply_taps.py` resolves the committed GDS (`2452839b...`) into
  8 `vdd` taps and 10 `vss` taps (`layout/power/rcosc_top.supply-taps.json`). It fails unless
  every tap's metal is exclusive to it and every supply terminal of the deck is fed by exactly
  one tap, so a tap's current is the sum of its terminals' currents.
- **Currents**: `sim/supply-em/results/20261224T043910Z-tap-iq-w25r20/`, on the extraction of
  the committed GDS (`sim/pvt-postlayout/results/20261219T162816Z-klt-pex/`, whose report pins
  the GDS by sha256), probed per tap on the DR-0009 / DR-0044 window (20 whole periods, clk
  rising edges 5 to 25), all on the batch fleet. The taps of each net reproduce the measured
  total at every cell; the largest residue is 0.003 %.

## Findings

At the worst corner the specification grades, `ff` / 3.6 V / 85 C (uA):

| trim code | block total | pin Via2, block fed through the pin | ladder tap `vdd_t01` | comparator-H tap `vdd_t03` |
|---|---|---|---|---|
| `0x4D` | 486.8 | 408.9 (0.70 of 0.58 mA) | 39.8 | 206.8 |
| `0x80` | 502.4 | 424.6 (0.73) | 54.7 | 206.8 |
| `0xC0` | 569.6 | 492.1 (0.85) | 101.6 | 210.7 |
| `0xF0` | 790.6 | 714.6 (**1.23**) | 280.7 | 217.5 |

- **Every riser is 0.42 um wide at its narrowest.** The latch devices' risers are 2.18 um
  (`vdd`) and 2.03 um (`vss`) wide in a bounding box, but only a 0.42 um tall foot at the
  device is; the column up to the rail is 0.42 um. #658's "about 2 um" read the box.
- **No tap of the block is over its 85 C limit at any code measured.** The largest is
  comparator-H's 217.5 uA through one Via2 (0.37) on a 0.42 um riser (0.25). The trim bank's
  ladder tap, `vdd_t01`, is the one that grows with code: 0.07 at `0x4D`, 0.48 at `0xF0`. A
  0.42 um riser is rated 0.88 mA, a via 0.58 mA.
- **The element that goes over is the single Via2 under each supply pin, once the block is fed
  through its Metal2 pins alone**: 0.85 at `0xC0`, 1.23 at `0xF0`, on both nets. The pin riser
  stays inside (0.90 at `0xF0`). This is an integration condition, not a tap: a strap on the
  rail takes the current off the pin, and fed from the rail the pin's Via2 carries the bias
  tap alone, 77.9 uA (0.13).
- **At 125 C**, outside the ratified range, the pin's Via2 reads 2.27 to 3.97, comparator-H's
  tap 1.15 to 1.21 and the ladder's tap up to 1.56 (`0xF0`).
- **Two corrections to the tap picture in #658.** The trim bank is tapped twice on `vdd`, on
  pads that are separate nets inside the cell: `p` feeds RFIX's supply end alone, `vdd` the
  switches and inverters. The trim bank's return does not leave through its own `vss` pad: the
  ladder ends at the timing node, so its current returns through the discharge switch's source
  (`vss_t04`).

## Decision

1. No layout change follows from this record. Every tap is inside its 85 C limit at the worst
   graded corner at every code measured, so there is no riser or via to widen or stack.
2. The LEF supply landing states what it is: where a strap lands. A floorplan either lands at
   least one strap on each rail, or feeds the block through its pins with the total under
   0.58 mA; at `ff` / 3.6 V / 85 C that holds up to `0xC0` and fails from `0xF0`.
3. The limits in force for this block are the design manual's 85 C unidirectional column.

## Alternatives considered

- **Widen the pin riser and stack its Via2 now.** It would lift the pin-fed ceiling above the
  codes measured, at the cost of a GDS change that invalidates the DRC, LVS, ERC and extraction
  evidence, for a condition a strap removes. Left to the operator: it becomes a prerequisite
  only if a floorplan cannot strap both rails.
- **Grade at the tech LEF's 0.67 as a density.** Rejected: that reading rates a 0.42 um wire at
  0.15 mA, 0.17 of the manual's 85 C figure, and is not what the LEF expresses.

## Not done here

- 12 of 36 requested cells ran (`0x4D`, `0x80`, `0xC0`, `0xF0` at `ff`, `0x4D` and `0x80` at
  `tt`); the batch fleet refused the other launches for capacity, so `0x00`, `0xA3`, `0xBC`,
  `0xE0` and `0xFF` at `ff` and seven codes at `tt` are not measured. The maximum-current code,
  `0xFF`, is among them: the ladder tap's largest current on the committed layout is not known
  (0.18 of one via's limit at `0xC0`, 0.48 at `0xF0`), and the pin Via2 crosses its limit
  somewhere between `0xC0` and `0xF0`.
- The as-drawn bank's calibrated codes are unmeasured (#614 open); `0x4D` is the P3 model's
  `ff` calibration code (DR-0056).
- No lifetime model, no junction self-heating, no ripple grade on the timing capacitor's return.
