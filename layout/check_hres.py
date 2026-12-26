#!/usr/bin/env python3
"""Check the drawn shape of every high-sheet-rho poly resistor (issue #676).

    python3 layout/check_hres.py [GDS] [--expect N]

The PDK's LVS derivation recognises `ppolyf_u_1k` from Poly2, SAB, RES_MK and
`Resistor` alone, so LVS and `klt extract` match a body that carries Pplus and
is therefore doped as a different resistor. This script checks the geometry
they do not: the shape of the PDK's `draw_ppolyf_u_high_Rs_res` PCell and the
HRES.*/SB.* dimensions that define it. Needs only the `klayout` module.

A resistor is every RES_MK shape, with current along x (how
`gen_lib.Composer.place_high_sheet_resistor` draws it).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import klayout.db as kdb

DEFAULT_GDS = Path(__file__).resolve().parent / "cells" / "rcosc_top.gds"
DEFAULT_EXPECT = 13  # resistors in rcosc_top

LAYERS = {
    "poly": (30, 0),
    "pplus": (31, 0),
    "contact": (33, 0),
    "sab": (49, 0),
    "resistor": (62, 0),
    "res_mk": (110, 5),
}

# Database units are 1 nm.
PPLUS_SAB_OVERLAP = 100  # HRES.10, exact
SAB_WIDTH_EXT = 280  # HRES.9
SAB_CONTACT = 220  # HRES.8 (covers SB.4's 150)
RESISTOR_ENC = 400  # HRES.4
SAB_MIN_AREA = 2_000_000  # SB.13, nm^2


def check(gds: Path) -> tuple[int, list[str]]:
    """Return `(resistor_count, problems)` for the flattened `gds`."""
    layout = kdb.Layout()
    layout.read(str(gds))
    if abs(layout.dbu - 0.001) > 1e-12:
        return 0, [f"database unit is {layout.dbu} um, expected 0.001"]
    tops = layout.top_cells()
    if len(tops) != 1:
        return 0, [f"expected one top cell, got {sorted(c.name for c in tops)}"]
    top = tops[0]
    reg = {
        name: kdb.Region(top.begin_shapes_rec(layout.layer(*ld))).merged()
        for name, ld in LAYERS.items()
    }

    problems: list[str] = []
    count = 0
    for marker in reg["res_mk"].each():
        count += 1
        body = marker.bbox()
        where = f"resistor at x={body.left / 1000:.3f}um ({top.name})"
        bad = lambda msg: problems.append(f"{where}: {msg}")  # noqa: E731
        one = kdb.Region(marker)

        polys = reg["poly"].interacting(one)
        sabs = reg["sab"].interacting(one)
        if polys.count() != 1 or sabs.count() != 1:
            bad(f"expected one poly and one SAB, got {polys.count()} and {sabs.count()}")
            continue
        # The builder draws separate rectangular poly and SAB shapes per resistor.
        poly, sab = polys.bbox(), sabs.bbox()
        if (body.bottom, body.top) != (poly.bottom, poly.top):
            bad("RES_MK does not span exactly the poly width")
        if body.left <= poly.left or body.right >= poly.right:
            bad("no contact head beyond RES_MK")
        if not (reg["pplus"] & one).is_empty():
            bad("Pplus on the body (between the heads)")

        # Each 100 nm head strip must cover the full poly width. The implant
        # may extend past poly in y, but may not overlap SAB further in x.
        ends = kdb.Region()
        for left in (body.left - PPLUS_SAB_OVERLAP, body.right):
            ends.insert(kdb.Box(left, sab.bottom, left + PPLUS_SAB_OVERLAP, sab.top))
        overlap = reg["pplus"] & sabs
        required = ends & kdb.Region(poly)
        if not ((overlap & polys) ^ required).is_empty() or not (overlap - ends).is_empty():
            bad("Pplus/SAB overlap must be 0.1um at each end across the full poly width")

        # Include the 100 nm of SAB under each head. A notch along either
        # poly edge can leave the SAB bounding box intact.
        required_sab = kdb.Region(body.enlarged(PPLUS_SAB_OVERLAP, SAB_WIDTH_EXT))
        if not (required_sab - sabs).is_empty():
            bad("SAB must cover the body and end overlaps with a 0.28um margin along both poly edges")
        if sabs.area() < SAB_MIN_AREA:
            bad(f"SAB area {sabs.area() / 1e6:.3f}um^2 is below 2um^2")

        cuts = reg["contact"] & polys
        if cuts.count() < 2:
            bad("fewer than two contacts")
        for cut in cuts.each():
            c = cut.bbox()
            gap = max(sab.left - c.right, c.left - sab.right)
            if gap < SAB_CONTACT:
                bad(f"SAB to contact {gap / 1000:.3f}um is below 0.22um")
            if not (kdb.Region(cut) - reg["pplus"]).is_empty():
                bad("contact outside Pplus")

        grown = kdb.Region(poly.enlarged(RESISTOR_ENC, RESISTOR_ENC))
        if not (grown - reg["resistor"]).is_empty():
            bad("Resistor marker encloses the poly by less than 0.4um")

    return count, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("gds", nargs="?", type=Path, default=DEFAULT_GDS)
    parser.add_argument("--expect", type=int, default=DEFAULT_EXPECT)
    args = parser.parse_args(argv)

    count, problems = check(args.gds)
    if count != args.expect:
        problems.append(f"found {count} resistors, expected {args.expect}")
    for line in problems:
        print(line, file=sys.stderr)
    if problems:
        print(f"check_hres: FAIL ({len(problems)} problem(s))", file=sys.stderr)
        return 1
    print(f"check_hres: {count} resistors OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
