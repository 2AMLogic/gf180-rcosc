"""Tests of layout/check_hres.py (issue #676) on small synthetic resistors.

    python3 -I -m pytest -p no:cacheprovider layout/test_check_hres.py
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import klayout.db as kdb
import pytest

_SPEC = importlib.util.spec_from_file_location(
    "check_hres", Path(__file__).resolve().parent / "check_hres.py"
)
check_hres = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check_hres)

# A 10um x 2um resistor with 0.64um heads, in nm: the fixed geometry.
GOOD = {
    "poly": [(0, 0, 11280, 2000)],
    "res_mk": [(640, 0, 10640, 2000)],
    "sab": [(540, -280, 10740, 2280)],
    "pplus": [(-180, -180, 640, 2180), (10640, -180, 11460, 2180)],
    "resistor": [(-400, -400, 11680, 2400)],
    "contact": [(100, 890, 320, 1110), (10960, 890, 11180, 1110)],
}
# The geometry issue #676 reports: one box for every body layer, flush with the
# poly width, 0.1um from the contacts, Pplus over the whole body.
_BOX = [(420, 0, 10420, 2000)]
OLD = {
    "poly": [(0, 0, 10840, 2000)],
    "res_mk": _BOX,
    "sab": _BOX,
    "pplus": _BOX,
    "resistor": _BOX,
    "contact": [(100, 890, 320, 1110), (10520, 890, 10740, 1110)],
}


def _write(path: Path, shapes: dict) -> Path:
    layout = kdb.Layout()
    layout.dbu = 0.001
    top = layout.create_cell("t")
    for name, boxes in shapes.items():
        for box in boxes:
            top.shapes(layout.layer(*check_hres.LAYERS[name])).insert(kdb.Box(*box))
    layout.write(str(path))
    return path


def _problems(tmp_path: Path, shapes: dict) -> str:
    count, problems = check_hres.check(_write(tmp_path / "t.gds", shapes))
    assert count == 1
    return "\n".join(problems)


def test_fixed_geometry_passes(tmp_path):
    assert _problems(tmp_path, GOOD) == ""


def test_issue_676_geometry_fails(tmp_path):
    out = _problems(tmp_path, OLD)
    for expected in (
        "Pplus on the body",
        "Pplus/SAB overlap",
        "0.28um margin along both poly edges",
        "SAB to contact 0.100um",
        "Resistor marker encloses",
    ):
        assert expected in out


@pytest.mark.parametrize(
    "layer, boxes, expected",
    [
        # Body Pplus alone: everything else right, the case LVS cannot see.
        ("pplus", GOOD["pplus"] + [(640, 0, 10640, 2000)], "Pplus on the body"),
        ("pplus", [(-180, -180, 540, 2180), GOOD["pplus"][1]], "Pplus/SAB overlap"),
        ("sab", [(540, 0, 10740, 2000)], "0.28um margin along both poly edges"),
        ("resistor", [(0, 0, 11280, 2000)], "Resistor marker encloses"),
    ],
)
def test_single_defect_fails(tmp_path, layer, boxes, expected):
    assert expected in _problems(tmp_path, {**GOOD, layer: boxes})


def test_implant_above_poly_cannot_supply_the_left_overlap(tmp_path):
    # The contact stays covered. Only the part above poly reaches RES_MK.
    heads = [(-180, -180, 540, 2180), (540, 2000, 640, 2180), GOOD["pplus"][1]]
    problems = _problems(tmp_path, {**GOOD, "pplus": heads})
    assert "Pplus/SAB overlap" in problems
    assert "contact outside Pplus" not in problems


def test_hole_in_overlap_with_intact_bounding_box_fails(tmp_path):
    # Both ends still span the original x and y extrema.
    left = [(-180, -180, 540, 2180), (540, -180, 640, 100), (540, 200, 640, 2180)]
    assert "Pplus/SAB overlap" in _problems(tmp_path, {**GOOD, "pplus": left + [GOOD["pplus"][1]]})


@pytest.mark.parametrize(
    "bottom, top", [(-280, 2000), (-275, 2280)], ids=["upper-edge", "lower-edge"]
)
def test_sab_notch_between_heads_fails(tmp_path, bottom, top):
    # Narrow a 1 um stretch of SAB without changing its bounding box or heads.
    sab = [(540, -280, 1200, 2280), (1200, bottom, 2200, top), (2200, -280, 10740, 2280)]
    assert "0.28um margin along both poly edges" in _problems(tmp_path, {**GOOD, "sab": sab})


def test_wrong_count_fails(tmp_path, capsys):
    gds = _write(tmp_path / "t.gds", GOOD)
    assert check_hres.main([str(gds), "--expect", "1"]) == 0
    assert check_hres.main([str(gds), "--expect", "13"]) == 1


def test_committed_top_passes():
    assert check_hres.main([]) == 0
