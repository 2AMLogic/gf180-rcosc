# DRC cross-check of `rcosc_top` with both the grid and implant fixes (2026-12-25, issues #677 and #674)

**`rcosc_top` is still not DRC clean.** The grid findings (#677) and the
implant and tap findings (#674) are both gone; what remains belongs to other
issues, so T1 item 3 stays **not met** (#679).

Input: `layout/cells/rcosc_top.gds`, sha256
`5db7b48de6dc79682a4d8de3f7a9f4324ba1474d13aa306b7cfd147783d4bc79`. Same
decks, versions, options and negative control as the earlier directories,
produced by `../2026-12-25/run.sh <this directory>`. Per-rule counts and
locations are in [`markers.md`](markers.md).

| | [grid fix only](../2026-12-25-grid/README.md) | this run |
|---|---|---|
| native | 807 markers, 24 rules | 721 markers, 22 rules |
| curated | 155 markers, 5 rules | 53 markers, 3 rules |

The differences are exactly the issue-#674 rules: `DF.12` (62) and `NP.5dii`
(24) on the native deck, `comp.coverage.1` (62) and `nplus.enclosing.comp.1`
(40) on the curated one. No off-grid rule fires.

## Still firing

| rules | issue |
|---|---|
| `PL.4_LV`, `DF.6_LV`, `CO.7`, `PL.5a_LV`, `PL.5b_LV` | #675 |
| `HRES.4/8/9/10/12a`, `SB.4/10/13`, `poly2.enclosing.sab.1`, `sab.separation.contact.1`, `sab.area.1` | #676 |
| `MT.1` | #678 |
| `DCF.1b`, `PL.8`, `M1.4`–`M5.4`, `MT.3` (die density) | none (chip-level fill) |
