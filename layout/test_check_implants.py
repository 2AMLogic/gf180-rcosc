"""check_implants.py passes the committed cells and fails on planted defects."""
from __future__ import annotations

import sys
from pathlib import Path

import klayout.db as kdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_implants as ci  # noqa: E402


def _load(name: str = "rcosc_top") -> kdb.Layout:
    layout = kdb.Layout()
    layout.read(str(ci.CELLS_DIR / f"{name}.gds"))
    return layout


def _clear(layout: kdb.Layout, layer: tuple[int, int]) -> None:
    for cell in layout.each_cell():
        cell.shapes(layout.layer(*layer)).clear()


#: (nmos, pmos, substrate_taps, nwell_taps) per committed cell. Pinned so that a
#: transistor read as a tap (or the reverse) fails instead of shifting both.
COUNTS = {
    "rcosc_bias": (3, 2, 3, 3),
    "rcosc_comparator": (4, 3, 4, 4),
    "rcosc_comparator_p": (4, 5, 4, 6),
    "rcosc_top": (32, 30, 32, 35),
    "rcosc_trim_bank": (16, 16, 16, 17),
}


@pytest.mark.parametrize("path", sorted(ci.CELLS_DIR.glob("*.gds")), ids=lambda p: p.stem)
def test_committed_cell_passes(path):
    errors, counts = ci.check(_load(path.stem))
    assert errors == []
    keys = ("nmos", "pmos", "substrate_taps", "nwell_taps")
    assert tuple(counts[k] for k in keys) == COUNTS[path.stem]


@pytest.mark.parametrize(
    "layer, message",
    [(ci.PPLUS, "without implant"), (ci.CONTACT, "not 'vss'"), ((34, 0), "not 'vss'")],
    ids=["no-pplus", "no-contact", "no-metal1"],
)
def test_removed_layer_fails(layer, message):
    layout = _load()
    _clear(layout, layer)
    errors, _ = ci.check(layout)
    assert any(message in e for e in errors)


def test_swapped_implants_fail():
    layout = _load()
    n, p = layout.layer(*ci.NPLUS), layout.layer(*ci.PPLUS)
    layout.swap_layers(n, p)
    errors, _ = ci.check(layout)
    assert any("NMOS has the wrong implant" in e for e in errors)
    assert any("substrate tap has the wrong implant" in e for e in errors)


def _region(layout, layer):
    return kdb.Region(layout.top_cell().begin_shapes_rec(layout.layer(*layer))).merged()


@pytest.mark.parametrize("implant, tap_name", [(ci.NPLUS, "n-well tap"), (ci.PPLUS, "substrate tap")])
@pytest.mark.parametrize("inset_nm", [0, 155, 160], ids=["flush", "one-grid-short", "at-margin"])
def test_tap_enclosure(implant, tap_name, inset_nm):
    layout = _load("rcosc_bias")
    top = layout.top_cell()
    taps = _region(layout, ci.COMP).not_interacting(_region(layout, ci.POLY2))
    # For Nplus use the existing hierarchical well_island ring. Removing
    # the parent's overlay exposes the flush implant in the child.
    if implant == ci.NPLUS:
        tap = next(p for p in taps.each() if p.holes())
    else:
        substrate_taps = taps - _region(layout, ci.NWELL)
        tap = min(substrate_taps.each(), key=lambda p: p.bbox().left)
    masks = top.shapes(layout.layer(*implant))
    overlay, = list(masks.each_overlapping(tap.bbox()))
    overlay.delete()
    if implant == ci.NPLUS:
        assert ((_region(layout, implant) & kdb.Region(tap.bbox())) ^ kdb.Region(tap)).is_empty()
    masks.insert(kdb.Region(tap).sized(inset_nm))
    errors, _ = ci.check(layout)
    if inset_nm == 160:
        assert errors == []
    else:
        error, = errors
        assert tap_name in error and "implant enclosure" in error


def test_nearby_tap_in_another_well_cannot_feed_a_pmos():
    layout = _load("rcosc_bias")
    top = layout.top_cell()
    well_layer = layout.layer(*ci.NWELL)
    well = kdb.Region(top.begin_shapes_rec(well_layer)).merged()
    # Surround the leftmost PMOS with a 0.6 um break in the well. Its own
    # strapped tap, 0.8 um below COMP, stays in the neighbouring well.
    active = _region(layout, ci.COMP).interacting(_region(layout, ci.POLY2))
    pmos = kdb.Region(min((active & well).each(), key=lambda p: p.bbox().left))
    island = pmos.sized(200)
    split_well = well - (island.sized(600) - island)
    assert split_well.count() == 2
    _clear(layout, ci.NWELL)
    top.shapes(well_layer).insert(split_well)

    errors, counts = ci.check(layout)
    assert counts == {"nmos": 3, "pmos": 2, "substrate_taps": 3, "nwell_taps": 3}
    assert len(errors) == 1
    assert "PMOS has no tap" in errors[0]


def _diagonal_gap(dx, dy):
    layout = _load("rcosc_bias")
    top = layout.top_cell()
    # Move the rightmost strapped P+ tap in the bias cell to its
    # lower left. Keep the implant and cuts with it, and extend the strap.
    taps = _region(layout, ci.COMP).not_interacting(_region(layout, ci.POLY2))
    tap = max((p.bbox() for p in (taps - _region(layout, ci.NWELL)).each()), key=lambda b: b.left)
    shift = kdb.Trans(-tap.width() - dx * 1000, 800 - dy * 1000)
    for layer in (ci.COMP, ci.PPLUS, ci.CONTACT):
        shapes = top.shapes(layout.layer(*layer))
        for shape in list(shapes.each_overlapping(tap)):
            shape.transform(shift)
    moved = shift * tap
    metal = top.shapes(layout.layer(34, 0))
    metal.insert(kdb.Box(moved.left, moved.bottom + 90, moved.right, moved.top - 90))
    metal.insert(kdb.Box(moved.left, moved.bottom + 90, moved.left + 420, -890))
    return layout


@pytest.mark.parametrize("dx, dy, too_far", [(16, 16, True), (12, 15, False)])
def test_diagonal_substrate_gap_uses_edge_separation(dx, dy, too_far):
    errors, counts = ci.check(_diagonal_gap(dx, dy))
    assert counts == {"nmos": 3, "pmos": 2, "substrate_taps": 3, "nwell_taps": 3}
    if too_far:
        assert len(errors) == 1
        assert "NMOS farther than 20.0um" in errors[0]
    else:
        assert errors == []
