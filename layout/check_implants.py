#!/usr/bin/env python3
"""Check the implants and body taps of a committed cell (issue #674).

Neither `klt lvs` (its reference ties NMOS bulks to a synthesized `vsubs`)
nor the supply ERC (no substrate tie is declared) notices a missing implant or
a floating substrate tap, so this reads the drawn geometry itself:

* every COMP shape is wholly under exactly one of Nplus and Pplus;
* transistor COMP is Nplus outside an n-well and Pplus inside one; tap COMP
  (no Poly2 over it) is the opposite;
* every substrate tap traces through Contact/metal/via to the net labelled
  `vss`, every n-well tap to the net labelled `vdd`;
* every NMOS has a substrate tap, and every PMOS an n-well tap, within 20um
  (the distance DF.14_LV / DF.13_LV allow).

Needs only the `klayout` module (no PDK, no `klt`):

    python3 layout/check_implants.py [GDS ...]     # default: layout/cells/*.gds
"""
from __future__ import annotations

import sys
from pathlib import Path

import klayout.db as kdb

CELLS_DIR = Path(__file__).resolve().parent / "cells"
MAX_TAP_DISTANCE_UM = 20.0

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
    for name, devices, ties in (("NMOS", nmos, ptap), ("PMOS", pmos, ntap)):
        far = devices.not_interacting(ties.sized(reach))
        errors += [f"{name} farther than {MAX_TAP_DISTANCE_UM}um from a tap at {um(p.bbox())}" for p in far.each()]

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
