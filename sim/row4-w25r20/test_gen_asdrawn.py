"""Offline tests for sim/row4-w25r20/gen_asdrawn.py, the as-drawn model of the landed `w2.5r20` bank (issue #614).

The as-drawn model is the committed raw extraction with the PDK timing MiM and the schematic pin order, and
NONE of the DR-0023 ladder scaling. The tests pin that against committed evidence, read-only: the same recipe at
x0.70 must reproduce the committed P3 model byte for byte, and at x1.00 the nine ladder cards must equal the raw
extraction's. Inputs are committed runs (append-only evidence, only ever read); nothing is measured evidence here
and no ngspice, PDK, klt or network is used.

Run:  python3 -I -m pytest -p no:cacheprovider sim/row4-w25r20/test_gen_asdrawn.py
"""
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_asdrawn as G  # noqa: E402

RUN = HERE / "results" / "20261210T080251Z-extract-w25r20"
PEX = RUN / "pex" / "rcosc_top.pex.spice"
P3 = RUN / "rcosc_top_p3_cmphfix.spice"
#: The committed P3 model's four header lines (title + three recipe lines); everything after them is the recipe's body.
P3_HEADER_LINES = 4
LADDER = ["3.44U", "0.748U", "1.497U", "2.993U", "5.986U", "11.972U", "23.944U", "47.888U", "95.775U"]


def _ladder(text):
    return [ln for ln in text.splitlines() if ln.startswith("X$") and "ppolyf_u_1k" in ln]


def test_recipe_replays_the_committed_p3_model():
    """x0.70 is sim/cmph-fix/gen_dut.py's own step: it must give the committed P3 model's body exactly."""
    assert G.model(PEX, 0.70) == "".join(P3.read_text().splitlines(keepends=True)[P3_HEADER_LINES:])


def test_asdrawn_keeps_the_extracted_ladder_lengths():
    text = G.model(PEX, 1.0)
    cards = _ladder(text)
    assert [c.split("r_length=")[1].split()[0] for c in cards[4:]] == LADDER
    assert cards[:4] == _ladder(PEX.read_text())[:4]  # bias divider untouched
    assert text.count("XCTIMING") == 1 and "cap_mim_1f0fF c_width=20u c_length=10u m=1" in text
    assert ".SUBCKT rcosc_top vdd vss clk t0 t1 t2 t3 t4 t5 t6 t7" in text


def test_asdrawn_differs_from_p3_in_exactly_the_nine_ladder_cards():
    a, b = G.model(PEX, 1.0).splitlines(), G.model(PEX, 0.70).splitlines()
    assert len(a) == len(b)
    diff = [(x, y) for x, y in zip(a, b, strict=True) if x != y]
    assert len(diff) == 9
    assert all(x.split()[:5] == y.split()[:5] and "ppolyf_u_1k" in x for x, y in diff)


def test_write_refuses_to_overwrite(tmp_path):
    out = tmp_path / "run"
    G.write(PEX, out)
    assert (out / G.DUT_NAME).is_file()
    with pytest.raises(FileExistsError):
        G.write(PEX, out)
    text = (out / G.DUT_NAME).read_text()
    assert text.startswith("* " + G.TITLE + "\n")
    assert "".join(text.splitlines(keepends=True)[G.HEADER_LINES:]) == G.model(PEX, 1.0)
