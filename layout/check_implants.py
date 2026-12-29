#!/usr/bin/env python3
"""Check the implants and body taps of a committed cell (issue #674).

This reads the drawn geometry to check each individual device and tap:

* every COMP shape is wholly under exactly one of Nplus and Pplus;
* transistor COMP is Nplus outside an n-well and Pplus inside one; tap COMP
  (no Poly2 over it) is the opposite. The implant encloses each tap by
  the 0.16 um design margin, including the inner edges of ring taps;
* every substrate tap traces through Contact/metal/via to the net labelled
  `vss`, every n-well tap to the net labelled `vdd`;
* every NMOS has a substrate tap within 20um, and every PMOS has an n-well
  tap within 20um in its own well (DF.14_LV / DF.13_LV).

Needs only the `klayout` module (no PDK, no `klt`):

    python3 layout/check_implants.py [GDS ...]     # default: layout/cells/*.gds
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import klayout.db as kdb

CELLS_DIR = Path(__file__).resolve().parent / "cells"
MAX_TAP_DISTANCE_UM = 20.0
TAP_ENCLOSURE_UM = 0.16  # drawn margin for both polarities (NP.5d / PP.5d)

COMP, NWELL, POLY2 = (22, 0), (21, 0), (30, 0)
NPLUS, PPLUS, CONTACT = (32, 0), (31, 0), (33, 0)
# Conductors bottom-up: (layer, pin-label layer), then the vias between them.
METALS = [((34, 0), (34, 10)), ((36, 0), (36, 10)), ((42, 0), (42, 10))]
VIAS = [(35, 0), (38, 0)]


def check(layout: kdb.Layout) -> tuple[list[str], dict[str, int]]:
    """Return `(errors, counts)` for `layout`'s single top cell."""
    top = layout.top_cell()

    def region(layer: tuple[int, int]) -> kdb.Region:
        li = layout.find_layer(*layer)
        if li is None:
            return kdb.Region()
        return kdb.Region(top.begin_shapes_rec(li)).merged()

    comp, nwell, poly = region(COMP), region(NWELL), region(POLY2)
    nplus, pplus = region(NPLUS), region(PPLUS)
    um = lambda b: f"({b.left * layout.dbu:.3f}, {b.bottom * layout.dbu:.3f})"
    errors = [f"COMP without implant at {um(p.bbox())}" for p in (comp - nplus - pplus).each()]
    errors += [f"COMP under both implants at {um(p.bbox())}" for p in (comp & nplus & pplus).each()]

    active = comp.interacting(poly)
    taps = comp.not_interacting(poly)
    nmos, pmos = active - nwell, active & nwell
    ptap, ntap = taps - nwell, taps & nwell
    for name, shapes, wrong in (
        ("NMOS", nmos, pplus), ("PMOS", pmos, nplus),
        ("substrate tap", ptap, nplus), ("n-well tap", ntap, pplus),
    ):
        errors += [f"{name} has the wrong implant at {um(p.bbox())}" for p in (shapes & wrong).each()]

    # Check the merged implant, including overlays drawn in a parent cell.
    enclosure = math.ceil(TAP_ENCLOSURE_UM / layout.dbu)
    for name, shapes, implant in (("substrate tap", ptap, pplus), ("n-well tap", ntap, nplus)):
        for tap in shapes.each():
            if not (kdb.Region(tap).sized(enclosure) - implant).is_empty():
                errors.append(f"{name} at {um(tap.bbox())} lacks {TAP_ENCLOSURE_UM}um implant enclosure")

    # Metal-only connectivity from each tap: no Poly2 and no transistor COMP,
    # so a path cannot run through a resistor, a gate or a channel.
    l2n = kdb.LayoutToNetlist(kdb.RecursiveShapeIterator(layout, top, []))

    def conductor(layer: tuple[int, int], name: str) -> kdb.Region:
        li = layout.find_layer(*layer)
        r = l2n.make_layer(li, name) if li is not None else l2n.make_layer(name)
        l2n.connect(r)
        return r

    contact = conductor(CONTACT, "contact")
    metals = [conductor(m, f"metal{i + 1}") for i, (m, _) in enumerate(METALS)]
    for i, (_, label) in enumerate(METALS):
        li = layout.find_layer(*label)
        if li is not None:
            text = l2n.make_text_layer(li, f"label{i + 1}")
            l2n.connect(metals[i], text)
    l2n.connect(contact, metals[0])
    for i, via in enumerate(VIAS):
        v = conductor(via, f"via{i + 1}")
        l2n.connect(metals[i], v)
        l2n.connect(v, metals[i + 1])
    tap_layers = []
    for name, shapes, supply in (("ptap", ptap, "vss"), ("ntap", ntap, "vdd")):
        r = l2n.make_layer(name)
        r.insert(shapes)
        l2n.connect(r)
        l2n.connect(r, contact)
        tap_layers.append((r, shapes, supply))
    l2n.extract_netlist()

    for r, shapes, supply in tap_layers:
        for p in shapes.each():
            # A guard-ring tap has a hole, so take a point inside one of its parts.
            point = p.decompose_trapezoids()[0].bbox().center()
            net = l2n.probe_net(r, point)
            if net is None or net.expanded_name() != supply:
                found = "no net" if net is None else net.expanded_name()
                errors.append(f"tap at {um(p.bbox())} is on {found!r}, not {supply!r}")

    reach = int(round(MAX_TAP_DISTANCE_UM / layout.dbu))
    # DF.14_LV first accepts the diamond around each tap (mode 0), then
    # checks Euclidean edge separation for the remaining diagonal cases.
    candidates = nmos.not_interacting(ptap.sized(reach, 0))
    near = candidates.separation_check(ptap, reach).polygons()
    nmos_far = candidates.not_interacting(near)
    errors += [f"NMOS farther than {MAX_TAP_DISTANCE_UM}um from a substrate tap at {um(p.bbox())}"
               for p in nmos_far.each()]
    for polygon in nwell.each():
        well = kdb.Region(polygon)
        # DF.13_LV grows the tap in 0.5 um steps with octagonal corners
        # (mode 1), clipping to the well at each step to follow its contour.
        taps_in_well = ntap & well
        covered = taps_in_well.sized_inside(well, reach, round(MAX_TAP_DISTANCE_UM / 0.5), 1)
        far = (pmos & well).not_interacting(covered)
        errors += [f"PMOS has no tap within {MAX_TAP_DISTANCE_UM}um in its n-well at {um(p.bbox())}"
                   for p in far.each()]

    counts = {
        "nmos": nmos.count(), "pmos": pmos.count(),
        "substrate_taps": ptap.count(), "nwell_taps": ntap.count(),
    }
    return errors, counts


def main(argv: list[str]) -> int:
    failed = False
    for path in [Path(a) for a in argv] or sorted(CELLS_DIR.glob("*.gds")):
        layout = kdb.Layout()
        layout.read(str(path))
        errors, counts = check(layout)
        summary = " ".join(f"{k}={v}" for k, v in counts.items())
        print(f"{path.name}: {'FAIL' if errors else 'OK'} {summary}")
        for e in errors:
            print(f"  {e}")
        failed = failed or bool(errors)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
