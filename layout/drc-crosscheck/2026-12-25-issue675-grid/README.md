# DRC cross-check of `rcosc_top` with the grid snap and gate-geometry fix combined

The run of [`../2026-12-25/`](../2026-12-25/README.md), repeated unchanged after
merging the #677 grid snap with the #675 gate-geometry fix:

```
layout/drc-crosscheck/2026-12-25/run.sh layout/drc-crosscheck/2026-12-25-issue675-grid
```

Input: `layout/cells/rcosc_top.gds`, sha256
`1554fc7258bef0f96de871038fed97bdbee73db1f9d3d391f54e23b2e915da3f`.

**`rcosc_top` is still not DRC clean** (255 native markers, 19 rules; 155
curated markers, 5 rules; see [`markers.md`](markers.md)). Both the off-grid
rules (#677) and the five gate-geometry rules (#675) report zero. No rule fires
that did not fire in [`../2026-12-25-grid/`](../2026-12-25-grid/README.md) or
[`../2026-12-25-issue675/`](../2026-12-25-issue675/README.md). `NP.5dii` counts
40 markers, as in the #675 run (24 in the grid-only run).
