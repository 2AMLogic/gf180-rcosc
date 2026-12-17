"""Offline regression tests for the calibrated-Iq control deck generator (issue #626).

sim/row4-calibrated-iq/gen.py renders the deck-mode control decks' ordered `.lib` directives from the shared PDK
settings -- `pvt_sweep.PDK_MODELS` and `process_sections(proc)`, the one definition the candidate request already
reads -- under the literal `$PDK_ROOT/` prefix.  It used to re-type the PDK directory, the library path, the three
corner mappings and `cap_mim`, so a change to the shared definition alone moved the candidate onto other models than
its matched-die control.  These tests pin the explicit directives, that they follow the shared definition, that both
legs carry the model sections of the committed pilot decks, and that the control request still advertises only the
PDK name.  Simulator- and PDK-free: nothing is launched, the committed n=2 pilot run (`20261119T220451Z-pilot-w3r65`
and its control decks, `20261119T220451Z-pilot-ctl-w3r65`) is replayed read-only and nothing is written under
sim/*/results/.

Run:  python3 -I -m pytest -p no:cacheprovider sim/row4-calibrated-iq/test_gen.py
"""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim"))
sys.path.insert(0, str(REPO / "sim" / "pvt"))
from _module_loader import load_module  # noqa: E402
import pvt_sweep  # noqa: E402

g = load_module("row4_calibrated_iq_gen", HERE / "gen.py", reuse=False)

PROCS = ("tt", "ff", "ss")
DICE = (0, 1)
PILOT_CAND = HERE / "results" / "20261119T220451Z-pilot-w3r65"
PILOT_CTL = HERE / "results" / "20261119T220451Z-pilot-ctl-w3r65"
PILOT_LIB = ".lib $PDK_ROOT/gf180mcuC/libs.tech/ngspice/sm141064.ngspice"
PILOT_DIRECTIVES = {
    "tt": [f"{PILOT_LIB} typical", f"{PILOT_LIB} res_typical", f"{PILOT_LIB} mimcap_typical", f"{PILOT_LIB} cap_mim"],
    "ff": [f"{PILOT_LIB} ff", f"{PILOT_LIB} res_ff", f"{PILOT_LIB} mimcap_ff", f"{PILOT_LIB} cap_mim"],
    "ss": [f"{PILOT_LIB} ss", f"{PILOT_LIB} res_ss", f"{PILOT_LIB} mimcap_ss", f"{PILOT_LIB} cap_mim"],
}
SHARED_DIRECTIVES = {
    p: [f".lib $PDK_ROOT/{pvt_sweep.PDK_MODELS['pdk']}/{pvt_sweep.PDK_MODELS['lib']} {s}"
        for s in pvt_sweep.process_sections(p)]
    for p in PROCS
}
REQUEST_KEYS = ["backend", "engine", "models", "decks", "batch"]


def directives(text: str) -> list[str]:
    """The `.lib` lines of a deck or bench, in order."""
    return [line for line in text.splitlines() if line.startswith(".lib ")]


def preamble(text: str) -> list[str]:
    """A control deck's lines up to its DUT include: banner, seed, model directives, parameter line."""
    lines = text.splitlines()
    return lines[:next(i for i, line in enumerate(lines) if line.startswith(".include "))]


def deck(out: Path, proc: str, k: int) -> str:
    return (out / f"{proc}_die{k:03d}.spice").read_text()


@pytest.mark.parametrize("proc", PROCS)
def test_pilot_control_decks_carry_the_pinned_directives(proc):
    """The golden: the committed n=2 pilot control decks, one per process and die."""
    assert SHARED_DIRECTIVES[proc] == PILOT_DIRECTIVES[proc]
    for k in DICE:
        assert directives(deck(PILOT_CTL, proc, k)) == PILOT_DIRECTIVES[proc]


@pytest.mark.parametrize("proc", PROCS)
def test_deck_libs_are_the_shared_sections_under_the_pdk_root_prefix(proc):
    assert g.deck_libs(proc) == PILOT_DIRECTIVES[proc]
    a, b = g.deck_libs(proc), g.deck_libs(proc)
    assert a == b and a is not b


@pytest.mark.parametrize("proc", PROCS)
def test_control_decks_follow_the_shared_pdk_settings(tmp_path, monkeypatch, proc):
    """A change to the shared definition reaches the control deck: PDK, library path and section order."""
    monkeypatch.setattr(g, "PDK_MODELS", {"pdk": "gf180mcuD", "lib": "libs.tech/ngspice/other.ngspice"})
    monkeypatch.setattr(g, "process_sections", lambda name: ["fets", "res", "mimcap", "cap_mim", "always_on"])
    g.ctl(tmp_path, PILOT_CAND, 2)
    expected = [f".lib $PDK_ROOT/gf180mcuD/libs.tech/ngspice/other.ngspice {s}"
                for s in ("fets", "res", "mimcap", "cap_mim", "always_on")]
    for k in DICE:
        assert directives(deck(tmp_path, proc, k)) == expected
    request = json.loads((tmp_path / f"request_decks_{proc}.json").read_text())
    assert request["models"] == {"pdk": "gf180mcuD"}


@pytest.mark.parametrize("proc", PROCS)
def test_regenerated_control_decks_reproduce_the_pilot_directives(tmp_path, proc):
    """The explicit directives come out as the pilot decks spell them, where the pilot decks put them."""
    g.ctl(tmp_path, PILOT_CAND, 2)
    for k in DICE:
        regenerated = deck(tmp_path, proc, k)
        assert directives(regenerated) == PILOT_DIRECTIVES[proc]
        assert preamble(regenerated) == preamble(deck(PILOT_CTL, proc, k))


@pytest.mark.parametrize("proc", PROCS)
def test_control_directives_are_the_candidate_request_sections(tmp_path, proc):
    """Both legs of the matched comparison name one model configuration: corner mode through the request's
    `corners.process.sections` (no `.lib` line in the bench), deck mode through the explicit directives the
    control decks carry when built from the candidate run's reports."""
    cand, ctl = tmp_path / "cand", tmp_path / "ctl"
    g.cand("w3r65", cand, 2)
    g.ctl(ctl, PILOT_CAND, 2)
    for request in (json.loads((out / f"request_{proc}.json").read_text()) for out in (cand, PILOT_CAND)):
        assert request["models"] == pvt_sweep.PDK_MODELS
        assert request["corners"]["process"] == [{"name": proc, "sections": pvt_sweep.process_sections(proc)}]
    for bench in (cand / f"tb_{proc}.spice", PILOT_CAND / f"tb_{proc}.spice"):
        assert directives(bench.read_text()) == []
    for k in DICE:
        assert directives(deck(ctl, proc, k)) == SHARED_DIRECTIVES[proc] == PILOT_DIRECTIVES[proc]


@pytest.mark.parametrize("proc", PROCS)
def test_control_request_advertises_only_the_pdk_name(tmp_path, proc):
    """Deck-mode request envelope, unchanged: the pdk name only, no corner lib path."""
    g.ctl(tmp_path, PILOT_CAND, 2)
    request = json.loads((tmp_path / f"request_decks_{proc}.json").read_text())
    assert list(request) == REQUEST_KEYS
    assert request["models"] == {"pdk": pvt_sweep.PDK_MODELS["pdk"]}
    assert (tmp_path / f"request_decks_{proc}.json").read_bytes() == (PILOT_CTL / f"request_decks_{proc}.json").read_bytes()


@pytest.mark.parametrize("proc", PROCS)
def test_tb_skeleton_carries_the_directives_only_in_deck_mode(proc):
    lines = [".control", ".endc"]
    corner = g.tb_skeleton(proc, "* DUT", lines).splitlines()
    deck_mode = g.tb_skeleton(proc, "* DUT", lines, libs=True).splitlines()
    assert directives("\n".join(corner)) == []
    assert deck_mode[1:5] == PILOT_DIRECTIVES[proc]
    assert deck_mode[:1] + deck_mode[5:] == corner
