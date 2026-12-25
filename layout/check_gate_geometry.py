#!/usr/bin/env python3
"""Check the MOSFET gate dimensions the klt 0.4.0 curated deck has no rule for
(issue #675).

    python3 layout/check_gate_geometry.py [GDS ...]   (default: layout/cells/*.gds)

Needs only the `klayout` module: no PDK, no klt. Each cell is flattened and,
for every gate (Poly2 over COMP):

* `PL.4`  poly continues >= 0.22um past COMP at both ends of the gate;
* `CO.7`  no contact is closer than 0.15um to a gate;
* `PL.5`  field poly stays >= 0.1um from COMP, except where it is the gate's own
          continuation (the end cap and stem).

Gates in this design are vertical rectangles; anything else fails the check
rather than being silently skipped. The PDK's own deck remains the authority.
"""

from __future__ import annotations

import sys
from pathlib import Path

import klayout.db as kdb

COMP = (22, 0)
POLY2 = (30, 0)
CONTACT = (33, 0)

END_CAP_UM = 0.22
CONTACT_GATE_UM = 0.15
PAD_COMP_UM = 0.1


def check(path: Path) -> tuple[int, dict[str, int]]:
    """`(gate count, {rule: violation count})` for the GDS at `path`."""
    layout = kdb.Layout()
    layout.read(str(path))
    top = layout.top_cell()

    def region(layer: tuple[int, int]) -> kdb.Region:
        index = layout.find_layer(*layer)
        if index is None:
            return kdb.Region()
        return kdb.Region(top.begin_shapes_rec(index)).merged()

    def dbu(um: float) -> int:
        return int(round(um / layout.dbu))

    comp, poly, contact = region(COMP), region(POLY2), region(CONTACT)
    gates = (poly & comp).merged()
    cap, clear = dbu(END_CAP_UM), dbu(PAD_COMP_UM)
    short_caps = malformed = 0
    continuation = kdb.Region()
    for gate in gates.each():
        box = gate.bbox()
        ends = [
            kdb.Box(box.left, box.bottom - cap, box.right, box.bottom),
            kdb.Box(box.left, box.top, box.right, box.top + cap),
        ]
        # A vertical gate: a rectangle with no COMP directly above or below it.
        if not gate.is_box() or not (kdb.Region(ends) & comp).is_empty():
            malformed += 1
        short_caps += sum(not (kdb.Region(end) - poly).is_empty() for end in ends)
        continuation.insert(
            kdb.Box(box.left, box.bottom - clear, box.right, box.top + clear)
        )

    close_contacts = contact.separation_check(
        gates, dbu(CONTACT_GATE_UM), False, kdb.Region.Euclidian
    ).count() + contact.interacting(gates).count()
    near_comp = (poly & (comp.sized(clear) - comp)) - continuation
    return gates.count(), {
        "gate_not_vertical_rectangle": malformed,
        "PL.4": short_caps,
        "CO.7": close_contacts,
        "PL.5": near_comp.merged().count(),
    }


def main(argv: list[str]) -> int:
    cells = Path(__file__).resolve().parent / "cells"
    paths = [Path(a) for a in argv] or sorted(cells.glob("*.gds"))
    ok = bool(paths)
    for path in paths:
        gates, violations = check(path)
        bad = {rule: n for rule, n in violations.items() if n}
        passed = gates > 0 and not bad
        ok = ok and passed
        print(f"{path.name}: {'OK' if passed else 'FAIL'} ({gates} gates) {bad or ''}".rstrip())
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
