# DRC on the redrawn resistors and widened MiM jumper

The GF180MCU C native deck reports 662 markers in 15 rules on top GDS
`6edb63c0ba4bda4f51fb880c5f4d4729be2bc3ecf987914fbf5e5a64636ed915`.
The single `MT.1` marker in the previous resistor/grid run is gone.
The remaining rule counts are unchanged. The top cell has zero `HRES.*`,
`SB.*` and manufacturing-grid markers. Device and contact geometry (#674
and #675) and eight density rules still contribute findings.

The [marker table and planted Metal3 spacing control](markers.md) compare
both decks. The [original cross-check](../2026-12-25/README.md) documents
the deck and settings. To reproduce from the repository root, pass a fresh
output directory to `layout/drc-crosscheck/2026-12-25/run.sh`.

Removing the left 100 nm implant strip from `rfix_1` up through the top
of poly, while leaving the overlap above poly and the contact intact, makes
`layout/check_hres.py` fail at x = 422.360 µm. The same native deck on that
scratch copy adds one `HRES.12a`, two `SB.15a`, two `SB.15b`, one `PP.1`
and two `PP.7` markers. The offline geometry suite covers this notch and
an interior hole that preserves the overlap bounding box.
