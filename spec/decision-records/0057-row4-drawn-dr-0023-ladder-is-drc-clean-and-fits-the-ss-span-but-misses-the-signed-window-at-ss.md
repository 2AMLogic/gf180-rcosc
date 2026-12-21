# 0057: Row 4: the DR-0023 ladder drawn at 0.70x is DRC clean and fits the `ss` span (4.48 pt), but misses the signed window at `ss` by 0.15 pt; ratify the geometry, row 4 stays open

- **Status**: proposed - a measurement and a recommended disposition for [0023](0023-recentre-timing-ladder-for-extracted-parasitics.md);
  adopts nothing, changes no ratified row or window, adds no per-corner trim, [0004](0004-no-active-tc-compensation-runtime-discipline.md) untouched.
- **Date**: 2026-12-21
- **Decided by**: Loom Builder (issue #633), pending operator disposition

## Context

Operator ruling 2026-12-19 on PR #619: keep it parked, because row 4 is unmet on the drawn GDS (`ss` span 5.09 pt against the
4.9 pt window), pending DR-0023's 0.70x ladder resize. Every row-4 figure since [0055](0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md)
is the P3 model's - the 0.70 factor applied to the extracted lengths in software ([0056](0056-row4-w2-5r20-landing-and-p3-model-supply-span.md):
`ss` 4.43 pt, 0.11 / 0.37 pt of endpoint margin); the extraction of a *physically shortened* bank was missing, and DR-0023 itself
named the 0.52 um `R0` against the poly-resistor length rule as an open follow-up. Evidence: [`sim/row4-p3-drawn/`](../../sim/row4-p3-drawn/README.md).

## Measurements

1. **The candidate and its control.** `sim/row4-p3-drawn/build_p3.py` draws the landed `w2.5r20` bank with `RFIX` and `R0`..`R7`
   at 0.70x in the netlist (switch sizing, resistor widths and the timing MiM unchanged), under the pinned geometry toolchain.
   The control (scale 1.0 through the same builder) reproduces `layout/cells/rcosc_top.gds` and the committed raw extraction byte
   for byte. Candidate: `rcosc_top.gds` sha256 `797d7b38...f87ab94`, simulated netlist `c92ca9c9...e579e3` (ladder as extracted).

   | resistor (um) | RFIX | R0 | R1 | R2 | R3 | R4 | R5 | R6 | R7 |
   |---|---|---|---|---|---|---|---|---|---|
   | schematic = drawn | 2.4077 | 0.5237 | 1.0476 | 2.0951 | 4.1901 | 8.3803 | 16.7607 | 33.5213 | 67.0426 |
   | extracted | 2.408 | 0.524 | 1.048 | 2.095 | 4.19 | 8.38 | 16.761 | 33.521 | 67.043 |
   | landed bank, extracted | 3.44 | 0.748 | 1.497 | 2.993 | 5.986 | 11.972 | 23.944 | 47.888 | 95.775 |

2. **Geometry.** DRC clean on all five cells; LVS match on all five (9 tolerated resistor deltas on the trim bank against 7: the
   1 nm grid snap is a larger fraction of a shorter body, all within 0.1 %); supply ERC one island per supply, zero missing ties,
   62 disclosed floating-gate findings (unchanged). **No design rule prevents the resize.** The two explicit overrides
   `layout/build_cells.py` carries (`_R1_LENGTH_NUDGE_UM`, `_RFIX_LENGTH_NUDGE_UM`) exist for the klayout-tools#1551 half-nanometre
   grid tie; neither new length sits on one (10476 nm, 24077 nm), so the candidate needs no nudge and is DRC clean without it.
3. **`R0` against the layout rules.** The gf180mcu DRM (10.3 HRES) has no minimum-length rule for the high-sheet-rho poly resistor
   (HRES.11 is a current-density limit; the body length is the Pplus-to-Pplus space), and no klt deck encodes one. The pinned deck
   has no rule on the resistor layers at all, so the newer deck was run on both banks as a difference
   (`*-drc080-compare`): the candidate adds no rule, every non-`ongrid` finding is identical per instance, and the two resistor-end
   rules the newer deck reports (`sab.separation.contact.1`, `poly2.enclosing.sab.1`) carry 2 findings on every ladder resistor in
   both builds - the pinned-toolchain generator's end construction, present on the committed bank, not introduced by the resize.
   `R0` at 0.524 um is bounded by the contact / SAB / Poly2 rules every other ladder resistor is bounded by.
4. **Row 4 on the drawn ladder** (`*-calib-p3drawn`, 39 codes; `*-stage-p3drawn`, 9 requests; every unit a batch submission, one
   engine build). Each die on the code nearest 48 MHz at 27 C / 3.3 V, held across supply.

   | 27 C | `tt` 0xA3 | `ff` 0x4D | `ss` 0xBC | limit | P3 model (0056) |
   |---|---|---|---|---|---|
   | calibration (MHz) | 48.154 (+0.32 %) | 48.039 (+0.08 %) | 48.056 (+0.12 %) | | 47.881 / 47.950 / 47.833 |
   | row 4 span, 3.6 V - 3.0 V (pt) | 3.15 | 1.81 | **4.48** | 4.9 | 3.19 / 1.83 / 4.43 |
   | 3.0 V, error from 48 MHz | 47.3273 MHz, -1.40 % | 47.5531, -0.93 % | 46.8774, -2.34 % | -2.9 % | -2.79 % at `ss` |
   | 3.6 V, error from 48 MHz | 48.8444, +1.76 % | 48.4213, +0.88 % | 49.0318, **+2.15 %** | +2.0 % | +1.63 % at `ss` |
   | row 5 `ff` 85 C / 3.0 V, `ff` -40 C / 3.0 V (pt) | | +1.70 / -4.46 | | +8.8 / -10.8 | +1.71 / -4.47 |

   The codes are the P3 model's; the drawn ladder is 0.2-0.5 % faster (less ladder-node capacitance on the shorter bodies), which
   moves the `ss` calibration point from -0.35 % to +0.12 %. The `ss` span fits (0.42 pt inside 4.9) but the signed window - the
   ratified row, -2.9 % / +2.0 % from 48 MHz at the calibration point - misses at `ss` / 3.6 V by 0.15 pt. With a 4.48 pt span the
   window leaves 0.42 pt, less than the `ss` step (0.80-1.05 %/code), so it fits only when the calibration code lands in that slot:
   the model's did, the drawn ladder's does not (0xBB at -0.68 % would miss the low side at about -3.1 %).

## Decision requested

Not made here. **Recommended disposition of DR-0023: ratify it as the ladder sizing - the geometry is clean, no rule blocks it, and it
is what takes the `ss` span from 5.09 pt (as drawn, PR #619) to 4.48 pt, confirming the model's 4.43 pt within 0.05 pt on real
geometry - and record row 4 at `ss` as open on the signed window, not on the span.** The resize is necessary, not sufficient: the
remaining 0.15 pt at `ss` / 3.6 V is a code-position residual of a 4.48 pt span against a 4.9 pt window and a ~1 %/code step, not a
geometry or wiring effect. The operator chooses among: (a) ratify and land the ladder (the 0056 pass on these lengths), accepting
that row 4 at `ss` closes only when a later lever - a finer step (the [0048](0048-row2-no-re-sizing-of-the-binary-trim-bank-meets-the-step-and-monotonicity-the-screen-is-negative-next-option-a-segmented-thermometer-upper-bank.md)
segmented upper bank) or a smaller `ss` span (about 3.9 pt would fit every code position) - lands; (b) hold DR-0023 `proposed` and ask
for one more span lever before landing. Either way PR #619's parked premise is answered on the span reading and not on the signed
one; its release is the operator's.

## Alternatives considered

- **Adopt the ladder and release PR #619 on the span alone** - the ratified row is the signed window; at `ss` it misses.
- **Calibrate `ss` at 0xBB to clear the high side** - not the code nearest 48 MHz, and it misses the low side.
- **Relax the window or grade at another code** - never by an agent.

## Consequences

- DR-0023's `R0` follow-up is closed as a geometry question: there is no poly-resistor minimum-length rule to meet, and the drawn
  ladder passes the committed checks. Still open from DR-0023: the head-resistance share of the 0.52 um `R0` on the binary weights
  (simulated here through the PDK model as extracted, not characterised).
- Row 4 at `tt` and `ff` is met on the drawn ladder with 0.24 pt or more at every endpoint; at `ss` the margin is 0.56 pt low and
  -0.15 pt high. A row-4 reading that reports only the span will pass this bank; the signed endpoints must be reported with it.
- Nothing in `layout/`, `design/`, `signoff/` or the spec is changed; landing the ladder re-pins the signoff hashes as in 0056.
- The newer-deck DRC difference is not a verdict on either layout (#204 owns the deck move); it is kept because it is the only
  committed evidence on the resistor layers.
