# DRC cross-check of `rcosc_top` after the implant and body-tap fix (issue #674)

**`rcosc_top` is still not DRC clean.** The implant and tap rules are gone;
the findings belonging to the other follow-ups of
[`../2026-12-25/`](../2026-12-25/README.md) remain, so T1 item 3 should still
be read as **not met** (#679).

Input: `layout/cells/rcosc_top.gds`, sha256
`bfde9f32b8c9721e03bc19f842c575161e6cb43ef52d0711d4a41cba64f15ba2`. Same
decks, versions, options and negative control as the earlier directory,
produced by `../2026-12-25/run.sh <this directory>`. Per-rule counts and
locations are in [`markers.md`](markers.md).

| | before | after |
|---|---|---|
| native | 45 rules | 43 rules |
| curated | 26 rules | 24 rules |

No rule fires that did not fire before. `DF.13_LV` and `DF.14_LV` (tap
distance), which became applicable once the implants existed, do not fire.

## Cleared by issue #674

| rule | deck | before | after |
|---|---|---|---|
| `DF.12` | native | 62 | 0 |
| `NP.5dii` | native | 40 | 0 |
| `comp.coverage.1` | curated | 62 | 0 |
| `nplus.enclosing.comp.1` | curated | 40 | 0 |

## Still firing

| rules | issue |
|---|---|
| `PL.4_LV`, `DF.6_LV`, `CO.7`, `PL.5a_LV`, `PL.5b_LV` | #675 |
| `HRES.4/8/9/10/12a`, `SB.4/10/13`, `poly2.enclosing.sab.1`, `sab.separation.contact.1`, `sab.area.1` | #676 |
| every `*_OFFGRID` / `*.ongrid.1` | #677 |
| `MT.1` | #678 |
| `DCF.1b`, `PL.8`, `M1.4`–`M5.4`, `MT.3` (die density) | none (chip-level fill) |

## Off-grid counts that rose

`comp`, `contact`, `metal1`, `nplus` and `pplus` off-grid counts are higher
than before (for example `comp` 244 → 308). The new tap and implant shapes
are on the 5 nm grid in their own cell's frame; they are reported off grid
because the sub-cells are placed in `rcosc_top` at off-grid origins (#677),
which shifts everything inside them.
