"""Negative control: copy a GDS and plant one Metal3 spacing violation in it.

Two 1 um x 1 um Metal3 squares, 0.10 um apart (minimum space 0.28 um), well
above the block so they touch nothing else.
"""

import sys

import klayout.db as kdb

src, dst = sys.argv[1], sys.argv[2]
layout = kdb.Layout()
layout.read(src)
metal3 = layout.layer(42, 0)
top = layout.cell("rcosc_top")
top.shapes(metal3).insert(kdb.Box(500000, 200000, 501000, 201000))
top.shapes(metal3).insert(kdb.Box(501100, 200000, 502100, 201000))
layout.write(dst)
