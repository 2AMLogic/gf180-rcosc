"""Offline tests for sim/row4-w25r75/compare_dut.py (issue #337): the DUT extracted from the rebuilt layout is the
simulated `w2.5r75` variant at the device level, and the comparison can tell the difference.

Every input is a committed netlist replayed read-only: the old-layout P3 extraction
(`sim/row45-rerun/results/20261112T200335Z-extract-l07/`, the DR-0043..0052 basis), the variant built from it in memory,
and the rebuilt-layout extraction under `sim/row4-w25r75/results/`. Nothing is measured evidence; no ngspice, PDK, klt or
network is used and nothing is written under sim/*/results/.

Run:  python3 -I -m pytest -p no:cacheprovider sim/row4-w25r75/test_compare_dut.py
"""
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim"))
sys.path.insert(0, str(HERE))
import compare_dut as cd  # noqa: E402

REBUILT = HERE / "results" / "20261207T112213Z-extract-w25r75" / "rcosc_top_p3_cmphfix.spice"


@pytest.fixture(scope="module")
def old() -> str:
    return cd.OLD_DUT.read_text()


def test_rebuilt_extraction_is_the_variant_at_device_level(old):
    counts, model_diffs, param_diffs, within, same_nets = cd.compare(old, REBUILT.read_text())
    assert counts == {"variant_devices": 98, "new_devices": 98}
    assert model_diffs == []
    assert param_diffs == []
    assert same_nets
    # the one within-tolerance delta: RFIX 12.0386 x 0.75 = 9.02895 um as simulated, 9.0293 um on the
    # extractor's 1 nm grid (12.8986 um drawn, x 0.70)
    assert [(r[0], r[1]) for r in within] == [("X$91", "r_length")]
    assert within[0][2] == pytest.approx(9.02895)
    assert within[0][3] == pytest.approx(9.0293, abs=1e-9)


def test_comparison_tells_the_old_layout_dut_apart(old):
    """Negative control: without the variant the 16 pass devices (5 parameters each) and RFIX differ."""
    _counts, model_diffs, param_diffs, within, same_nets = cd.compare(old, old)
    assert model_diffs == []
    assert len(param_diffs) == 16 * 5 + 1
    assert within == []
    assert same_nets  # same layout, so the wiring is the same; only the devices differ


def test_parasitic_cards_are_counted_not_matched(old):
    var, new = cd.parasitics(cd.variant.build(old, cd.NAME)), cd.parasitics(REBUILT.read_text())
    assert var["caps"] == new["caps"] == 475
    assert var["res"] == new["res"] == 322
    assert new["cap_f"] > var["cap_f"]  # the wider switches add wiring and junction capacitance
