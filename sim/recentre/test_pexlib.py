"""Offline tests for sim/recentre/pexlib.py `sizing`, the DR-0023 P3 ladder transform (issue #337).

`sizing` re-scales the nine trim-ladder poly resistors (RFIX + R0..R7) and leaves the four
bias-divider resistors (RBA/RBB/RBC 100u, RZ 32u) alone. It used to recognise the ladder by a
frozen allow-list of the committed extraction's literal lengths, so a rebuilt layout whose RFIX
extracts at a new length (the adopted `w2.5r75` bank, 12.899U) left RFIX unscaled silently. The
tests pin the structural rule and its guard.

Inputs are SYNTHETIC FIXTURE cards built in memory, plus one read-only replay of the committed
extraction `pexlib.PEX_SRC` (append-only evidence, only ever read). Nothing is measured evidence;
no ngspice, PDK, klt or network is used and nothing is written under sim/*/results/.

Run:  python3 -I -m pytest -p no:cacheprovider sim/recentre/test_pexlib.py
"""
import sys
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "recentre"))
import pexlib as L  # noqa: E402

#: The bias divider's four `ppolyf_u_1k` cards as the extractor writes them.
BIAS = [
    "X$87 vdd__t0 $6__t0 vsubs ppolyf_u_1k r_length=100U r_width=2U",
    "X$88 $6__t2 $7__t5 vsubs ppolyf_u_1k r_length=100U r_width=2U",
    "X$89 $7__t6 vss__t24 vsubs ppolyf_u_1k r_length=100U r_width=2U",
    "X$90 $1__t0 vss__t1 vsubs ppolyf_u_1k r_length=32U r_width=2U",
]
#: The committed (pre-P3) ladder as the extractor writes it.
LADDER_COMMITTED = ["17.198U", "0.748U", "1.497U", "2.993U", "5.986U", "11.972U", "23.944U", "47.888U", "95.775U"]
#: The same ladder after the w2.5r75 rebuild: RFIX at 75 % length (12.8985 um schematic, 12.8986 um
#: drawn, 12.899U as extracted), R0..R7 unchanged.
LADDER_W25R75 = ["12.899U"] + LADDER_COMMITTED[1:]
MOS = "X$3 $9__t2 t0__t0 $10__t1 vsubs nfet_03v3 L=0.28U W=60U AS=25.2P AD=25.2P PS=120.84U PD=120.84U"


def _cards(ladder):
    return BIAS[:4] + [f"X${91 + i} n{i}__t0 n{i + 1}__t0 vsubs ppolyf_u_1k r_length={len_} r_width=2U"
                       for i, len_ in enumerate(ladder)] + [MOS]


def _lengths(cards):
    return [c.split("r_length=")[1].split()[0] for c in cards if c.startswith("X$") and "ppolyf_u_1k" in c]


def test_w25r75_rfix_is_scaled_with_the_ladder():
    """The regression: the rebuilt layout's RFIX (12.899U) is not in the old allow-list."""
    out = L.sizing(_cards(LADDER_W25R75), r_scale=0.70)
    assert _lengths(out) == ["100U", "100U", "100U", "32U",
                             "9.02930U", "0.52360U", "1.04790U", "2.09510U", "4.19020U", "8.38040U",
                             "16.76080U", "33.52160U", "67.04250U"]


def test_bias_divider_and_devices_untouched():
    cards = _cards(LADDER_COMMITTED)
    out = L.sizing(cards, r_scale=0.70)
    assert out[:4] == BIAS
    assert out[-1] == MOS
    assert cards == _cards(LADDER_COMMITTED)  # the input is not mutated


def test_r_scale_one_is_a_noop_without_the_guard():
    cards = BIAS + _cards(LADDER_COMMITTED)[4:8]  # four ladder resistors only
    assert L.sizing(cards, r_scale=1.0) == cards


@pytest.mark.parametrize("ladder", [LADDER_COMMITTED[:8], LADDER_COMMITTED + ["5U"]])
def test_ladder_count_other_than_nine_raises(ladder):
    """A silently partial transform is the failure mode: exactly RFIX + R0..R7 must scale."""
    with pytest.raises(ValueError, match="trim-ladder"):
        L.sizing(_cards(ladder), r_scale=0.70)


def test_committed_extraction_replays_the_p3_lengths():
    """Read-only replay: the committed PEX still transforms to the committed P3 lengths."""
    cards = L.load_cards()
    out = L.sizing(cards, mim_wl=(20.0, 10.0), r_scale=0.70)
    assert _lengths(out) == ["100U", "100U", "100U", "32U",
                             "12.03860U", "0.52360U", "1.04790U", "2.09510U", "4.19020U", "8.38040U",
                             "16.76080U", "33.52160U", "67.04250U"]
    # the four bias-divider cards come out byte-identical to the committed extraction's own
    bias = [c for c in cards if c.startswith("X$") and "ppolyf_u_1k" in c][:4]
    assert bias == [c for c in out if c.startswith("X$") and "ppolyf_u_1k" in c][:4]
    assert all(c in out for c in bias)
    assert sum(c.startswith("XCTIMING") for c in out) == 1
