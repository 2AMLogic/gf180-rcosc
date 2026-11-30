"""Offline regression tests for the parameterised row-4/5/8 request generators (issue #523).

sim/row4-w3r65/gen.py:main() is callable in one process (sim/row4-iq-variant/gen.py loads and calls it), so repeated runs
must not accumulate state in the shared base generators: no module global of gen_stage_requests / gen_calib_requests may be
rebound or mutated, and a default gen_stage_requests.generate() afterwards must still emit the full probed,
17-measurement stage set.  Simulator- and PDK-free: these generators only write files."""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim"))
sys.path.insert(0, str(REPO / "sim" / "row45-attribution"))
sys.path.insert(0, str(REPO / "sim" / "row45-rerun"))
from _module_loader import load_module  # noqa: E402

import gen_calib_requests as gc  # noqa: E402
import gen_stage_requests as gs  # noqa: E402

w3 = load_module("w3gen_test", HERE / "gen.py", reuse=False)

# every module global a caller used to patch in place (issue #523)
PATCHED = {gs: ("SRC", "DUT", "CODES", "PROBES", "TEMPS_C", "VDDS_V", "probed_dut", "request", "generate"),
           gc: ("SRC", "DUT", "dut_text", "bench", "request")}
ARGS = {"stage": ["tt=167,ff=75,ss=212"], "calib": ["tt:0xA5", "ff:0x50", "ss:0xD4"], "iq": ["0x00", "0xFF"]}
PINS = "pvc pvh pvl pcmph pcmpl pqbar pibias ppb"
FULL_MEASUREMENTS = ["ev_a", "ev_a2", "ev_a3", "ev_b", "ev_c", "ev_d", "ev_e", "ev_f", "v0", "vh", "vl", "vib", "vpb",
                     "vcpk", "f_ta", "f_tb", "fosc"]


def snapshot(module, names):
    """The named globals with dicts / lists copied, so an in-place clear() + update() shows up as a content diff."""
    return {n: dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v
            for n in names for v in (getattr(module, n),)}


def tree(out: Path) -> dict:
    return {p.name: p.read_bytes() for p in sorted(out.iterdir())}


@pytest.mark.parametrize("mode", sorted(ARGS))
def test_w3r65_main_is_reentrant_and_leaves_the_base_generators_untouched(tmp_path, mode):
    before = {m: snapshot(m, names) for m, names in PATCHED.items()}
    identity = {m: [id(getattr(m, n)) for n in names] for m, names in PATCHED.items()}
    runs = [tmp_path / f"run{i}" for i in range(2)]
    for out in runs:
        w3.main(["gen.py", mode, str(out), *ARGS[mode]])

    # nothing rebound (identity) and nothing cleared / refilled in place (content)
    assert {m: [id(getattr(m, n)) for n in names] for m, names in PATCHED.items()} == identity
    assert {m: snapshot(m, names) for m, names in PATCHED.items()} == before
    # repeated calls produce the same files, and no scratch netlist is written to feed a patched SRC
    assert tree(runs[0]) == tree(runs[1])
    assert "rcosc_top_variant_src.spice" not in tree(runs[1])
    # the base generator's default run still carries every probe pin and every measurement
    names = gs.generate(tmp_path / "base")
    assert len(names) == 9
    request = json.loads((tmp_path / "base" / "request_tt_v30.json").read_text())
    assert [m["name"] for m in request["measurements"]] == FULL_MEASUREMENTS
    assert request["corners"]["temperature_c"] == [-40.0, 27.0, 85.0]
    assert (tmp_path / "base" / "tb_tt_v30.spice").read_text().splitlines()[3] == \
        "XXDUT vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7 " + PINS + " rcosc_top"
    # trim bit 1 is clear in the module CODES (tt 165) and set in the w3r65 codes (tt 167)
    assert "VT1 t1 0 DC 0" in (tmp_path / "base" / "tb_tt_v30.spice").read_text()


def test_freq_only_stage_is_the_full_request_filtered_over_an_unprobed_dut(tmp_path):
    """The contract the frequency-only stage callers (gen_row5_extracted.py, row4-w3r65/gen.py) used to patch in:
    DUT text written verbatim, no probe pins on the bench, only the f_* measurements kept."""
    dut = gs.SRC.read_text()
    full, freq_only = tmp_path / "full", tmp_path / "freq_only"
    names = gs.generate(full)
    assert gs.generate(freq_only, dut_text=dut, probes=(), probe_dut=False, freq_only=True) == names
    assert (freq_only / gs.DUT).read_text() == dut
    assert (full / gs.DUT).read_text() != dut  # the default run still adds the probe taps
    for n in names:
        a = json.loads((full / n).read_text())
        b = json.loads((freq_only / n).read_text())
        assert [m["name"] for m in b["measurements"]] == ["f_ta", "f_tb", "fosc"]
        assert b["measurements"] == [m for m in a["measurements"] if m["name"].startswith("f")]
        assert {k: v for k, v in b.items() if k != "measurements"} == {k: v for k, v in a.items() if k != "measurements"}
    bench = (freq_only / "tb_tt_v30.spice").read_text().splitlines()[3]
    assert bench == "XXDUT vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7  rcosc_top"
