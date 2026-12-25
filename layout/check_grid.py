#!/usr/bin/env python3
"""Fail if any vertex of a cell GDS is off gf180mcu's 0.005 um manufacturing
grid (issue #677).

    python3 -I layout/check_grid.py                  # every layout/cells/*.gds
    python3 -I layout/check_grid.py CELL.gds ...
    python3 -I layout/check_grid.py --json           # same verdict, counts as JSON

Needs the ``klayout`` module only -- no PDK, no ``klt``. Reads the GDS and
writes nothing: exit 0 when every file is clean, 1 when any vertex is off
grid. ``layout/run_checks.sh`` runs it right after it rebuilds the cells, and
CI runs it on the committed cells.

What it counts, per layer: with the hierarchy flattened and **not** merged,
every polygon vertex that is off the grid. That is the defect the PDK deck's
``*_OFFGRID`` rules and a current curated deck's ``*.ongrid.*`` rules report
(one marker per off-grid vertex -- so an off-grid placement of an on-grid
box is four). On the committed ``2452839b...`` cells this checker reports
5944 and 2526 against the decks' 4820 and 2268: the decks count each
off-grid vertex once after merging overlapping shapes, this counts every
shape's vertices, so its count is never lower and its verdict never differs.
It does not use KLayout's own ``Region.grid_check``, which merges first and
so hides any off-grid vertex of a shape a neighbour on the same layer
swallows. Flattening is what catches an off-grid *placement*: a sub-cell
that is on grid in its own frame but placed 1 nm off is off grid in the top
cell, the frame a deck checks.

Why it exists: the pinned ``klt 0.4.0`` curated deck ``layout/run_checks.sh``
runs has no grid rule, so the committed cells carried 4820 off-grid markers
under a `clean` item 3 report until the cross-check of issue #672 ran the PDK
deck. The geometry snap that fixes them is ``gen_lib._um_to_dbu`` and
``build_cells._res_params``; this checker is what keeps a regression from
being committed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import klayout.db as kdb

#: The grid, in micrometres. The same value as ``gen_lib.MANUFACTURING_GRID_UM``
#: (duplicated because that module imports ``klayout_tools`` and this checker
#: must not); ``layout/test_check_grid.py`` asserts the two agree.
GRID_UM = 0.005
CELLS_DIR = Path(__file__).resolve().parent / "cells"


def offgrid_by_layer(
    layout: kdb.Layout, grid_um: float = GRID_UM
) -> dict[tuple[int, int], list[kdb.Point]]:
    """`{(layer, datatype): [off-grid vertex, ...]}` over every top cell's
    flattened, unmerged geometry, in database units. Empty when the layout
    is on grid."""
    grid_dbu = int(round(grid_um / layout.dbu))
    assert grid_dbu >= 1 and abs(grid_dbu * layout.dbu - grid_um) < 1e-12, grid_um
    out: dict[tuple[int, int], list[kdb.Point]] = {}
    for top in layout.top_cells():
        for li in layout.layer_indexes():
            info = layout.get_info(li)
            it = top.begin_shapes_rec(li)
            while not it.at_end():
                shape = it.shape()
                if not shape.is_text():  # a pin label is not geometry
                    polygon = shape.polygon.transformed(it.trans())
                    points = list(polygon.each_point_hull())
                    for hole in range(polygon.holes()):
                        points += polygon.each_point_hole(hole)
                    for point in points:
                        if point.x % grid_dbu or point.y % grid_dbu:
                            out.setdefault((info.layer, info.datatype), []).append(point)
                it.next()
    return out


def check_file(path: Path, grid_um: float = GRID_UM) -> dict:
    """The per-file report: the file's sha256, its off-grid vertex count, the
    count per layer and the lowest-leftmost off-grid vertex, in micrometres."""
    layout = kdb.Layout()
    layout.read(str(path))
    by_layer = offgrid_by_layer(layout, grid_um)
    example = min(
        (point for points in by_layer.values() for point in points),
        key=lambda p: (p.x, p.y),
        default=None,
    )
    return {
        "file": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "grid_um": grid_um,
        "offgrid_vertices": sum(len(points) for points in by_layer.values()),
        "layers": {f"{layer}/{datatype}": len(points) for (layer, datatype), points in sorted(by_layer.items())},
        "example_um": None if example is None else [example.x * layout.dbu, example.y * layout.dbu],
    }


def _line(report: dict) -> str:
    name = Path(report["file"]).name
    if report["offgrid_vertices"] == 0:
        return f"PASS {name}: 0 off-grid vertices ({report['grid_um']} um grid)"
    layers = ", ".join(f"{layer} x{count}" for layer, count in report["layers"].items())
    where = report["example_um"]
    return (
        f"FAIL {name}: {report['offgrid_vertices']} off-grid vertices: {layers}; "
        f"first at ({where[0]:.3f}, {where[1]:.3f}) um"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("gds", nargs="*", type=Path, help="cell GDS files (default: every layout/cells/*.gds)")
    parser.add_argument("--grid-um", type=float, default=GRID_UM)
    parser.add_argument("--json", action="store_true", help="print the per-file reports as JSON")
    args = parser.parse_args(argv)
    files = args.gds or sorted(CELLS_DIR.glob("*.gds"))
    if not files:
        print(f"error: no GDS files to check ({args.gds or CELLS_DIR})", file=sys.stderr)
        return 2

    reports = [check_file(path, args.grid_um) for path in files]
    if args.json:
        print(json.dumps(reports, indent=1))
    else:
        for report in reports:
            print(_line(report))
    return 0 if all(report["offgrid_vertices"] == 0 for report in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
