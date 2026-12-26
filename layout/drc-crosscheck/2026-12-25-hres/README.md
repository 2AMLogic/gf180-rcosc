# DRC cross-check of `rcosc_top` after the resistor redraw (issue #676)

**Result: zero `HRES.*` and zero `SB.*` markers. `rcosc_top` is still not DRC
clean under the PDK deck.** The remaining violations are the ones #674, #675,
#677 and #678 track, plus the die-level density rules.

Input: `layout/cells/rcosc_top.gds`, sha256
`2971d9196458d8007a2303754c559b9b47ded1286698674da570d90c13bafaf3`.

Produced by [`../2026-12-25/run.sh`](../2026-12-25/run.sh) with this directory
as its output, so the decks, klt build, PDK revision, deck options
(`variant=C` among them), expected rule-category set and planted negative
control are those described in [`../2026-12-25/README.md`](../2026-12-25/README.md).
Per-rule counts and locations: [`markers.md`](markers.md).

| deck | markers before (#672) | markers now | `HRES.*` / `SB.*` before | now |
|---|---|---|---|---|
| native PDK | 5627 | 5473 | 157 | **0** |
| curated `gf180mcu` | 4975 | 4944 | 53 (`sab.*`, `poly2.enclosing.sab.1`) | **0** |

Remaining native rules: the `*_OFFGRID` family (4810 markers, #677), `DF.12`,
`NP.5dii` (#674), `PL.4_LV`, `DF.6_LV`, `CO.7`, `PL.5a_LV`, `PL.5b_LV` (#675),
`MT.1` (#678) and the eight density rules.

Off-grid counts per layer moved in both directions: the redrawn resistors add
implant and SAB edges at the schematic's off-grid lengths, and the longer poly
heads shift everything to their right. #677 owns them.
