# 0057: The drawn DR-0023 ladder fails the PHRES end rules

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

2. **Pinned toolchain.** The klt 0.4.0 DRC deck reports all five cells clean; LVS match on all five (9 tolerated resistor deltas on the trim bank against 7: the
   1 nm grid snap is a larger fraction of a shorter body, all within 0.1 %); supply ERC one island per supply, zero missing ties,
   62 disclosed floating-gate findings (unchanged). The two explicit overrides
   `layout/build_cells.py` carries (`_R1_LENGTH_NUDGE_UM`, `_RFIX_LENGTH_NUDGE_UM`) exist for the klayout-tools#1551 half-nanometre
   grid tie. The new lengths are 1047.6 nm and 2407.7 nm, so the overrides equal the requested lengths.
3. **Foundry geometry.** At both ends of `r0_4` in the candidate and control, contact-to-SAB clearance is 0.100 µm
   (HRES.8 requires 0.220 µm). Widthwise SAB overlap beyond Poly2 is zero on both sides (HRES.9 requires 0.280 µm).
   The candidate has one central Pplus rectangle from x = 0.420 to 0.944 µm. Its 0.524 µm marker and extracted length
   do not establish the Pplus-to-Pplus space that defines a PHRES body. The newer deck flags the same two end
   conditions on all nine resistors in both banks. Sharing these violations with the control leaves the candidate
   unsuitable for adoption. [Measured layers, input hashes and replay](../../sim/row4-p3-drawn/results/20261221T205200Z-r0-hres/measurement.md)
4. **Held-code measurements.** The 39 calibration requests measured 13 codes per process at 27 C and 3.3 V.
   The nine stage requests held the closest **sampled** code for each process across all three supplies.
   These values describe those codes. The DR-0032 bisection trace is pending.

   | 27 C | `tt` 0xA3 | `ff` 0x4D | `ss` 0xBC | limit | P3 model (0056) |
   |---|---|---|---|---|---|
   | calibration (MHz) | 48.154 (+0.32 %) | 48.039 (+0.08 %) | 48.056 (+0.12 %) | | 47.881 / 47.950 / 47.833 |
   | row 4 span, 3.6 V - 3.0 V (pt) | 3.15 | 1.81 | **4.48** | 4.9 | 3.19 / 1.83 / 4.43 |
   | 3.0 V, error from 48 MHz | 47.3273 MHz, -1.40 % | 47.5531, -0.93 % | 46.8774, -2.34 % | -2.9 % | -2.79 % at `ss` |
   | 3.6 V, error from 48 MHz | 48.8444, +1.76 % | 48.4213, +0.88 % | 49.0318, **+2.15 %** | +2.0 % | +1.63 % at `ss` |
   | row 5 `ff` 85 C / 3.0 V, `ff` -40 C / 3.0 V (pt) | | +1.70 / -4.46 | | +8.8 / -10.8 | +1.71 / -4.47 |

   At `ss` / 0xBC, the measured span fits by 0.42 pt and the 3.6 V endpoint exceeds +2.0% by 0.15 pt.
   The scan drops from 49.559 MHz at 0xBF to 42.734 MHz at 0xC0. It ends at 0xC3 below target.
   The earlier P3 model crosses 48 MHz again near 0xCB/0xCC. Its frequencies cannot establish the candidate's
   calibration. The bisection must start with the candidate's 0x7F probe and select between its final brackets
   under [DR-0032](0032-rows-4-5-per-die-calibrated-basis-and-monte-carlo-on-dr0028.md).

## Decision requested

**Keep DR-0023 proposed and PR #619 parked.** The drawn candidate fails HRES.8 and HRES.9, and its implant geometry
does not establish the intended resistor length. Correct the resistor ends and verify the implant spacing against
§10.3 before adopting this geometry. Re-extract and repeat calibration and the held-code supply measurements
on the corrected drawing. Adoption and release of #619 remain operator decisions.

## Consequences

- The pinned DRC, LVS and supply ERC results remain valid for their respective checks. They do not qualify the PHRES layout.
- The present extraction at 0xBC gives a useful supply-span measurement. Row 4 remains open. If DR-0032 selects a
  different code on this extraction, append the held-code supply measurements before grading it.
- The head-resistance contribution to the shortest segment and its effect on the binary weights remain unmeasured.
