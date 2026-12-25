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


@pytest.mark.parametrize("path", sorted(ci.CELLS_DIR.glob("*.gds")), ids=lambda p: p.stem)
def test_committed_cell_passes(path):
    errors, counts = ci.check(_load(path.stem))
    assert errors == []
    assert counts["substrate_taps"] >= counts["nmos"] > 0
    assert counts["nwell_taps"] >= counts["pmos"] > 0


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
