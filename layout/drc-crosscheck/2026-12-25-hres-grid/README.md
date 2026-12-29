# DRC cross-check of `rcosc_top` with the resistor redraw and the grid snap (issues #676, #677)

**Result: zero `HRES.*`, `SB.*` and `*_OFFGRID` markers. `rcosc_top` is still
not DRC clean under the PDK deck.** The remaining violations are the ones #674,
#675 and #678 track, plus the die-level density rules.

Input: `layout/cells/rcosc_top.gds`, sha256
`6714db219fee8c80a09be81d93e16bf8cc18f3d364e226308e0069df00e71e25`.

Produced by [`../2026-12-25/run.sh`](../2026-12-25/run.sh) with this directory
as its output, so the decks, klt build, PDK revision, deck options
(`variant=C` among them), expected rule-category set and planted negative
control are those described in [`../2026-12-25/README.md`](../2026-12-25/README.md).
Per-rule counts and locations: [`markers.md`](markers.md).

| deck | markers | rules |
|---|---|---|
| native PDK | 663 | 16 |
| curated `gf180mcu` | 102 | 2 |

Remaining native rules: `DF.12`, `NP.5dii` (#674), `PL.4_LV`, `DF.6_LV`,
`CO.7`, `PL.5a_LV`, `PL.5b_LV` (#675), `MT.1` (#678) and the eight density
rules.
