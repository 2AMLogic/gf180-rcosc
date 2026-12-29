"""Offline tests for the MiM capacitor `gen_lib.Composer.add_mim_cap` draws (issue #678).

In this block's 5LM stack Metal5 is the top metal, and the PDK's own deck
gives the top metal rules of its own (`rule_decks/metaltop.rb`; for
`metal_top=9K` a 0.44 um minimum width, `MT.1`). The pinned curated deck
`layout/run_checks.sh` runs has no top-metal rule, so a too-narrow jumper
passed every committed check until the DRC cross-check
(`layout/drc-crosscheck/`) ran the PDK deck. These tests guard the width on
the geometry `add_mim_cap` draws, with the `klayout` module and the geometry
pin's `klayout_tools` only -- no PDK, no `klt`, nothing under layout/ written
(the composer's scratch directory is removed).

Run (CI: .github/workflows/offline-suites.yml, manufacturing-grid-offline):

    python3 -I -m pytest -p no:cacheprovider layout/test_gen_lib.py
"""
import shutil
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import gen_lib  # noqa: E402

#: `MT.1` for `metal_top=9K` (`rule_decks/metaltop.rb`), in um.
TOP_METAL_MIN_WIDTH_UM = 0.44
#: `MT.4`: minimum top-metal area, um^2.
TOP_METAL_MIN_AREA_UM2 = 0.5625
#: `metal5.enclosing.via4.1`: Metal5 must enclose a Via4 cut, in um.
METAL5_VIA4_ENCLOSURE_UM = 0.01


@pytest.fixture
def composer():
    c = gen_lib.Composer("mim_test")
    yield c
    shutil.rmtree(c._tmpdir, ignore_errors=True)


def _boxes(c, layer):
    """Every shape on `layer` in the composer's top cell, as (x0, y0, x1, y1) in um."""
    dbu = c.layout.dbu
    return sorted(
        tuple(v * dbu for v in (s.box.left, s.box.bottom, s.box.right, s.box.top))
        for s in c.top.shapes(c.layout.layer(*layer)).each()
    )


def test_top_metal_width_clears_the_pdk_minimum_on_the_manufacturing_grid():
    assert gen_lib.TOP_METAL_WIDTH_UM >= TOP_METAL_MIN_WIDTH_UM
    grid_steps = gen_lib.TOP_METAL_WIDTH_UM / gen_lib.MANUFACTURING_GRID_UM
    assert abs(grid_steps - round(grid_steps)) < 1e-9


def test_mim_jumper_is_drawn_at_the_top_metal_width(composer):
    """The one Metal5 shape is a run of `TOP_METAL_WIDTH_UM` whose ends
    overhang its two Via4 cuts by the enclosure rule or more, so its width
    clears `MT.1` and its area `MT.4`."""
    composer.add_mim_cap(100.0, 0.0, 20.0, 10.0)
    (jumper,) = _boxes(composer, gen_lib.METAL5)
    x0, y0, x1, y1 = jumper
    assert (y1 - y0) == pytest.approx(gen_lib.TOP_METAL_WIDTH_UM)
    assert (y1 - y0) >= TOP_METAL_MIN_WIDTH_UM
    assert (x1 - x0) * (y1 - y0) >= TOP_METAL_MIN_AREA_UM2
    cuts = _boxes(composer, gen_lib.VIA4)
    assert len(cuts) == 2
    for cx0, cy0, cx1, cy1 in cuts:
        assert cx0 - x0 >= METAL5_VIA4_ENCLOSURE_UM - 1e-9 and x1 - cx1 >= METAL5_VIA4_ENCLOSURE_UM - 1e-9
        assert cy0 - y0 >= METAL5_VIA4_ENCLOSURE_UM - 1e-9 and y1 - cy1 >= METAL5_VIA4_ENCLOSURE_UM - 1e-9


def test_mim_top_terminal_lands_on_a_pad_under_the_jumper_end(composer):
    """The returned top terminal is the centre of the second Via4, of a
    Metal4 landing as wide as the jumper, and of the jumper's east end:
    `Row.place_mim_cap` reserves the block out to that end plus half the
    jumper width (`build_cells.py`)."""
    bottom, top = composer.add_mim_cap(100.0, 0.0, 20.0, 10.0)
    half = gen_lib.TOP_METAL_WIDTH_UM / 2
    (jumper,) = _boxes(composer, gen_lib.METAL5)
    (landing,) = [b for b in _boxes(composer, gen_lib.METAL4) if b[0] > 100.0 + 20.0]
    assert jumper[2] == pytest.approx(top[0] + half)
    assert landing == pytest.approx((top[0] - half, top[1] - half, top[0] + half, top[1] + half))
    assert landing[0] < top[0] < landing[2] and landing[1] < top[1] < landing[3]
