# 0055: Row 4: the 0.53 pt text-to-layout gap of `w2.5r75` is the `ss` calibration code, not the wiring; `w2.5r20` clears the `ss` span (4.43 pt) on its own rebuilt layout, at a cost the operator must rule on

- **Status**: proposed - a measurement and a candidate, returned to the operator; adopts nothing, changes no ratified row or window, adds no
  per-corner trim, [0004](0004-no-active-tc-compensation-runtime-discipline.md) untouched.
- **Date**: 2026-12-10
- **Decided by**: Loom Builder (issue #612), pending operator disposition

## Context

[0054](0054-row4-w25r75-landed-in-schematic-netlist-and-layout-drc-clean-lvs-match-ss-span-5-37-pt-on-the-rebuilt-extraction.md) landed `w2.5r75`; its own
extraction reads `ss` span 5.37 pt against the 4.9 pt window, where the text variant read 4.84 pt. Operator ruling 2026-12-09 (`r33-q62`): keep the bank,
search again, count a candidate only on its own rebuilt layout. Evidence: `sim/row4-layout-gap/` (tools, 11 candidate builds and the control, 36 request sets).

## Measurements

1. **Attribution of the 0.53 pt.** `ss` span, text variant on the old extraction vs the rebuilt layout's extraction, at the same code:
   0xD4 4.84 vs 4.87 pt, 0xDD 5.36 vs 5.37 pt. The rebuilt cell's wiring and parasitics move the span by 0.01-0.03 pt; the gap is the code. The text
   variant calibrates `ss` at 0xD4 (47.7 MHz), the rebuilt cell is 8-9 % slower and calibrates it at 0xDD (48.1 MHz), and the span grows 0.50 pt over those nine
   codes. The same cell at 0xDD on the old extraction reads 52.4 MHz and 5.36 pt, so it is the code position, not the frequency, that carries it.
2. **Switch-sizing re-centring at the old code position does not clear.** Candidates `w3r65`, `w4r40`, `w3r45`, `w3r40`, `w2.5r45`, `w2.5r40`, each built, extracted
   and calibrated on its own layout, calibrate `ss` at 0xD2-0xDE and read 5.05-5.25 pt (best 5.05 at `w4r40`/0xDD, 5.12 at `w2.5r40`/0xD2). `w3r65`, the ruling's
   named candidate, reads 5.18-5.24 pt at 0xDD-0xDF: its 0.22 pt text-only margin was smaller than the gap, as the issue inferred, and it fails. Shortening `RFIX`
   moves the calibrated code by only about one code per 4 % of its length until `r45`; `r40` is where it starts to bite.
3. **`w2.5r20`** (pass devices 2.5 x W, `RFIX` 3.4396 um = 20 % of the pre-#337 length) moves the `ss` calibration to 0xBC (47.833 MHz) and reads **4.43 pt**
   (0xBD 4.52; 0xCB 4.79 and 0xCC 4.81 at the second-block codes). Its layout and extraction are its own (`*-build-w2.5r20`; trim bank DRC clean).

| on the candidate's own layout | `w2.5r75` (0054) | `w2.5r20` | limit |
|---|---|---|---|
| calibrated code `tt` / `ff` / `ss` | 0xB3 / 0x5B / 0xDD | 0xA3 / 0x4D / 0xBC | |
| row 4 span at 27 C `tt` / `ff` / `ss` (pt) | 3.22 / 1.83 / 5.37 | 3.19 / 1.83 / **4.43** | 4.9 |
| row 5 `ff` 85 C / 3.0 V, `ff` -40 C / 3.0 V (pt) | +1.56 / -4.23 | +1.71 / -4.47 | +8.8 / -10.8 |
| row 8 at the calibrated code `tt` / `ff` / `ss` (uA, max of 9 cells) | 420.1 / 519.5 / 372.2 | 420.0 / 520.1 / 350.4 | < 500 |
| trim ends 0x00 / 0xFF `tt` (MHz) | 26.494 / 68.623 | 27.734 / 116.959 | 28.8-67.2 |
| trim ends 0x00 / 0xFF `ff` (MHz) | 34.546 / 86.187 | 36.160 / 144.032 | |
| trim ends 0x00 / 0xFF `ss` (MHz) | 21.027 / 55.702 | 22.037 / 94.894 | |

Row 5 holds and row 8 is the same as the landed bank (the one `ff` cell at 520.1 uA, 3.6 V 85 C, is the #594 hot/high-V finding, which this record does not change).

## Cost and risks (not graded here; for the operator)

- **Row 2 range and carries.** The upper trim span roughly doubles (0xFF 68.6 -> 117.0 MHz `tt`): `tt` now covers the 28.8-67.2 MHz window at both ends (0x00 27.7 MHz) and 0xFF is 117 MHz; `ff` still
  misses 28.8 MHz at 0x00 and `ss` now reaches 67.2. Step per code at the calibrated codes is similar to the landed bank (`tt` 0.78 %/code over 0xA1-0xA5, 0.76 for `w2.5r75`),
  but the high-code steps are larger, and the block-boundary dips (DR-0014) are larger: `ss` 0xBE 48.809 -> 0xC0 42.399 MHz (-13.1 %, against -10.5 % before) and sit one
  code above the `ss` calibration point 0xBC. The dense 256-code analysis ([0049](0049-row2-dense-256-code-trim-analysis-step-and-monotonicity-misses-on-the-p3-extraction.md))
  was not repeated on this candidate.
- **0xFF running Iq** (a code no die uses, recorded fact): `ff` 1280.6 uA, `tt` 984.1, `ss` 796.3 (`w2.5r75`: 865.7 / 646.9 / 504.5).
- A base resistor at 20 % of its old length is outside the range any earlier record sized; RFIX mismatch (DR-0022's area-scaled sigma) grows with the shorter length and the
  Monte Carlo rows (#317, #202) were not run.
- Not done: LVS and supply ERC of the `w2.5r20` cells, signoff re-grade, the 1500-die per-die Iq population (issue: only for the candidate finally adopted), the five-temperature axis.

## Decision requested

Not made here. If the operator adopts `w2.5r20` (or a neighbour: row 4 passes at `r20`, fails at `r40`; `r30` is unmeasured), the follow-up is the landing pass of 0054 for the new
`RFIX` length, then the population Iq run and the row 2 re-analysis. If the cost above is unacceptable, the measured floor of the switch-sizing family at the old code position
is 5.05 pt (`w4r40`, 0xDD) / 5.12 pt (`w2.5r40`, 0xD2) and the row stays open. Windows are unchanged either way.

## Alternatives considered

- **Take `w3r65`** - measured on its own layout: 5.18-5.24 pt, fails.
- **Relax the window or grade at another code** - never by an agent.
- **A different bank family** - out of scope unless the operator rules it.

## Consequences

- The text-variant search (0047) should be read as code-position-blind: a variant's span must be taken at the code its own layout calibrates to.
- `sim/row4-layout-gap/build_candidate.py` builds any `w<K>r<P>` candidate's layout and extraction without touching `layout/` or `design/`; the control reproduces the
  committed GDS byte for byte.
- Nothing in `layout/`, `design/`, `signoff/` or the spec is changed by this record.
