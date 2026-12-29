"""Offline tests for gen_bench.py --inject-mismatch (issue #186). Pure text;
no simulator/PDK. Not evidence."""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_bench as gb  # noqa: E402

COVERED = re.compile(r"\b(ppolyf_u_1k|cap_mim_1f0fF)\b")


def _covered_cards(text):
    return [l for l in text.splitlines() if l[:1] in "xX" and COVERED.search(l)]


def test_default_benches_unchanged():
    assert gb.bench(0) == (HERE / "tb_trimsel_nomm.spice").read_text()
    assert gb.bench(1) == (HERE / "tb_trimsel_mm.spice").read_text()
    assert gb.fixed_code_bench() == (HERE / "tb_fixedcode.spice").read_text()


def test_injected_benches_have_no_bare_m1_and_full_manifest():
    dut, manifest = gb.inject(gb.DUT_TEXT)
    for text in (gb.bench(1, dut), gb.bench(0, dut), gb.fixed_code_bench(dut)):
        cards = _covered_cards(text)
        assert cards
        assert not [c for c in cards if re.search(r"\bm=1\b", c)]
    assert {m["instance"].lower() for m in manifest} == {
        c.split()[0].lower() for c in _covered_cards(gb.DUT_TEXT)}


def test_cli_flag_writes_tagged_files_and_manifest(tmp_path, monkeypatch):
    monkeypatch.setattr(gb, "here", tmp_path)
    gb.write_set("_inj", True)
    for stem in ("tb_trimsel_nomm", "tb_trimsel_mm", "tb_fixedcode"):
        assert (tmp_path / f"{stem}_inj.spice").exists()
        assert json.loads((tmp_path / f"{stem}_inj.spice.mismatch.json").read_text())
    req = json.loads((tmp_path / "request_smoke_mm_inj.json").read_text())
    assert req["netlist"] == "tb_trimsel_mm_inj.spice"


def test_default_run_leaves_committed_files_identical():
    r = subprocess.run(["git", "diff", "--exit-code", "--", str(HERE)], capture_output=True)
    before = r.returncode
    subprocess.run([sys.executable, "-I", str(HERE / "gen_bench.py")], check=True)
    r = subprocess.run(["git", "diff", "--exit-code", "--", str(HERE)], capture_output=True)
    assert r.returncode == before


def test_calibration_control_builder_is_shared_by_both_generators():
    # issue #548: one set_code / probe / 8-bit search (calib_control.py) bound by BOTH
    # generators, not a copy per generator to keep in sync by hand; what it emits is
    # pinned byte for byte by test_default_benches_unchanged and sim/mc/test_gen_campaign.py
    sys.path.insert(0, str(HERE.parent / "mc"))
    import gen_campaign as gc
    import calib_control as cc
    assert gb.probe is gc.probe is cc.probe
    assert gb.calibration_search is gc.calibration_search is cc.calibration_search


def test_calibration_search_runs_around_the_callers_trial_probe():
    # issue #652: a generator that measures more than frequency per solve (the calibrated-Iq
    # probe also reads the supply-charge integrator) hands the search its own probe of the
    # trial code; every other line of the search is the one both Monte Carlo generators run
    import calib_control as cc
    default = cc.calibration_search(27, 3.3)
    own = cc.probe("mid", "fm", 27, 3.3)
    at = default.index(own[0])
    assert default[at:at + len(own)] == own
    trial = ["  * the caller's solve at code mid", "  let fm = 48e6"]
    assert cc.calibration_search(27, 3.3, trial=trial) == default[:at] + trial + default[at + len(own):]
    assert cc.calibration_search(27, 3.3, trial=own) == default
    # the optional head line sits before the search plot is created, comment or command
    for line in ("* a netlist comment", "set numdgt=10"):
        withline = cc.calibration_search(27, 3.3, head_line=line)
        assert withline == default[:3] + [line] + default[3:] and default[3] == "setplot new"
