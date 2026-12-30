"""Offline tests for sim/startup-settled (issue #346).

The regen/trim-pattern checks run the real `gen_requests.py`; the manifest
checks feed `settled_report.py` small SYNTHETIC report + waveform fixtures
from the shared `sim/_synthetic.py` writers. Nothing here is measured
evidence and no simulator, klt, or cloud operation is invoked (the klt
--version lookup is stubbed).  Run:
  python3 -I -m pytest -p no:cacheprovider sim/startup-settled/test_startup_settled.py
"""
import hashlib
import json
import subprocess
import sys
import types
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
REPO = SIM.parent
GEN = HERE / "gen_requests.py"
REPORT = HERE / "settled_report.py"
EXTRACTION = REPO / "sim" / "row45-rerun" / "results" / "20261112T200335Z-extract-l07" / "rcosc_top_p3_cmphfix.spice"

sys.path.insert(0, str(SIM))
from _module_loader import load_module  # noqa: E402
from _synthetic import corner, write_report, write_wf  # noqa: E402
from harness.bench import startup_bench  # noqa: E402

GENERATED = ["rcosc_top_p3.spice", "tb_v30.spice", "tb_v33.spice", "tb_v36.spice",
             "request_v30.json", "request_v33.json", "request_v36.json"]


# ------------------------------------------------------------ fixtures -----

@pytest.fixture
def report_mod(request, monkeypatch, tmp_path):
    """Load a reporter with a temporary output directory and klt stubbed."""
    script = getattr(request, "param", REPORT)
    mod = load_module(script.stem + "_t", script, reuse=False)
    monkeypatch.setattr(mod, "HERE", tmp_path)
    monkeypatch.setattr(mod, "subprocess",
                        types.SimpleNamespace(run=lambda *a, **k: types.SimpleNamespace(stdout="klt 0.0.0-synthetic")))
    return mod


@pytest.fixture
def passing_report(tmp_path):
    """One SYNTHETIC 3.3 V report + waveform (shared writers) that passes the
    primary band: a 48 MHz clock alternating low/high every half period for 96
    samples, so all 48 edges sit inside the 2 us tail window."""
    half = 1.0 / 48e6 / 2
    wf = write_wf(tmp_path, "tt_27C", ([i * half for i in range(96)], [3.3 * (i % 2) for i in range(96)], [3.3] * 96))
    return write_report(tmp_path, [corner("tt", wf=wf)])


def _run_report(mod, tmp_path, report, runid, dut, code):
    """Run the real reporter over ``report``: one 3.3 V supply, artifacts under ``tmp_path``."""
    argv = [REPORT.name, str(report), "--vdd", "3.3", "--artifacts-root", str(tmp_path),
            "--dut", str(dut), "--code", code, "--runid", runid]
    old = sys.argv
    sys.argv = argv
    try:
        mod.main()
    finally:
        sys.argv = old
    return tmp_path / "results" / runid


# -------------------------------------------------- gen_requests.py --------

def test_regeneration_with_defaults_is_byte_identical(tmp_path):
    """No flags -> the committed 0xA9 requests/testbenches reproduce exactly."""
    subprocess.run([sys.executable, "-I", str(GEN), "--out", str(tmp_path)], check=True)
    for name in GENERATED:
        assert (tmp_path / name).read_bytes() == (HERE / name).read_bytes(), name


def test_row8_startup_files_match_archived_control(tmp_path):
    """The row 8 screen uses only fs at -40 C and its shorter capacity wait.

    A foreign ``gen_requests`` module (the schematic generator) is preloaded:
    the screen must not pick up whatever holds that bare name (#715)."""
    screen = SIM / "row45-rerun"
    control = screen / "results/20261120T211042Z-row8-cmph-iq-screen/control/startup"
    code = ("import runpy, sys, types; sys.modules['gen_requests'] = types.ModuleType('gen_requests'); "
            "sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')")
    subprocess.run([sys.executable, "-I", "-c", code, str(screen / "gen_row8_screen.py"),
                    "startup", str(tmp_path), "control", "0xA4"], check=True)
    names = ["rcosc_top_p3.spice", "request_v33.json", "request_v36.json", "tb_v33.spice", "tb_v36.spice"]
    assert sorted(p.name for p in tmp_path.iterdir()) == names
    for name in names:
        assert (tmp_path / name).read_bytes() == (control / name).read_bytes(), name


def test_code_flag_drives_the_trim_pattern(tmp_path):
    """--code 0xA4 ramps trim bits 2, 5, 7 and holds the rest at DC 0 (#346)."""
    subprocess.run([sys.executable, "-I", str(GEN), "--out", str(tmp_path), "--code", "0xA4",
                    "--dut", str(EXTRACTION)], check=True)
    tb = (tmp_path / "tb_v33.spice").read_text()
    assert "trim 0xA4" in tb
    ramp = {f"VT{i}" for i in range(8) if f"VT{i} t{i} 0 PWL" in tb}
    dc = {f"VT{i}" for i in range(8) if f"VT{i} t{i} 0 DC 0" in tb}
    assert ramp == {"VT2", "VT5", "VT7"} and dc == {"VT0", "VT1", "VT3", "VT4", "VT6"}
    # the copied DUT is the committed extraction, byte for byte
    assert (tmp_path / "rcosc_top_p3.spice").read_bytes() == EXTRACTION.read_bytes()
    # the committed 0xA9 default ramps bits 0, 3, 5, 7 instead
    tb9 = (HERE / "tb_v33.spice").read_text()
    assert {f"VT{i}" for i in range(8) if f"VT{i} t{i} 0 PWL" in tb9} == {"VT0", "VT3", "VT5", "VT7"}


def test_schematic_decks_match_committed():
    """The schematic bench (no --out option) renders its committed decks (#715)."""
    sch = SIM / "startup"
    for vdd, name in ((3.0, "tb_v30.spice"), (3.3, "tb_v33.spice"), (3.6, "tb_v36.spice")):
        deck = startup_bench(vdd, 0xA3, dut="rcosc_top_schematic.spice",
                             title="rcosc_top startup bench", generator="generated by gen_requests.py")
        assert deck.encode() == (sch / name).read_bytes(), name


# ------------------------------------------------ settled_report.py --------

@pytest.mark.parametrize("report_mod", [SIM / "startup/startup_report.py", REPORT],
                         indirect=True, ids=["startup", "settled"])
@pytest.mark.parametrize("root, trailing_error", [("", False), (".", True)],
                         ids=["empty-root", "missing-root-for-failed-report"])
def test_startup_waveform_resolution(report_mod, tmp_path, monkeypatch, root, trailing_error):
    monkeypatch.chdir(tmp_path)
    recorded = tmp_path / "recorded"
    recorded.mkdir()
    t, vdd = [0, 1e-9], [3.3, 3.3]
    original = write_wf(recorded, "tt", (t, [0, 0], vdd))
    write_wf(tmp_path, "tt", (t, [0, 3.3], vdd))
    reports = [str(write_report(recorded, [corner("tt", wf=original)]))]
    supplies = ["3.3"]
    if trailing_error:
        reports.append(str(write_report(tmp_path, [corner("ss", status="error")], status="error")))
        supplies.append("3.0")
    argv = [report_mod.__file__, *reports, "--vdd", *supplies, "--artifacts-root", root, "--runid", "TEST"]
    if Path(report_mod.__file__) == REPORT:
        argv.extend(["--dut", str(HERE / "rcosc_top_p3.spice"), "--code", "0xA9"])
    monkeypatch.setattr(sys, "argv", argv)
    report_mod.main()

    rows = json.loads((tmp_path / "results/TEST/manifest.json").read_text())["points"]
    assert len(rows) == len(reports)
    assert rows[0]["n_edges"] == 1
    if trailing_error:
        assert rows[1]["klt_status"] == "error"
        assert rows[1]["status"].startswith("NO-DATA")


def test_manifest_records_actual_provenance(report_mod, passing_report, tmp_path):
    """manifest.json dut/dut_sha256/trim_code match the caller's inputs (#346).

    The synthetic point is asserted to pass as well, so a missing waveform
    (recorded as NO-DATA, provenance intact) cannot satisfy this test silently."""
    dut = tmp_path / "dut.spice"
    dut.write_text("* synthetic DUT for the provenance test\n.end\n")
    out = _run_report(report_mod, tmp_path, passing_report, "TEST01", dut, "0xA4")
    m = json.load(open(out / "manifest.json"))
    assert m["dut"] == str(dut)
    assert m["dut_sha256"] == hashlib.sha256(dut.read_bytes()).hexdigest()
    assert m["trim_code"] == "0xA4"
    summary = (out / "summary.md").read_text()
    assert str(dut) in summary and "trim code 0xA4" in summary
    assert m["total"] == 1 and m["primary_band_pass"] == 1
    assert m["points"][0]["status"] == "STARTED"


def test_report_refuses_to_overwrite_runid(report_mod, passing_report, tmp_path):
    """A second run with the same run ID is refused; the first one really passed."""
    dut = tmp_path / "dut.spice"
    dut.write_text("* synthetic DUT\n.end\n")
    out = _run_report(report_mod, tmp_path, passing_report, "TEST02", dut, "0xA9")
    assert json.load(open(out / "manifest.json"))["primary_band_pass"] == 1
    with pytest.raises(SystemExit):
        _run_report(report_mod, tmp_path, passing_report, "TEST02", dut, "0xA9")


def test_verdict_surfaces_nonstart_and_overbound_as_fail():
    """NON-START / out-of-band points are FAIL verdicts, never dropped (#346)."""
    mod = load_module("settled_report_verdict_t", REPORT, reuse=False)
    sr = mod.sr
    started = {"status": "STARTED", f"t_settle_{sr.PRIMARY}_ns": 9000}
    assert mod.verdict(started) == "pass"
    assert mod.verdict({**started, f"t_settle_{sr.PRIMARY}_ns": sr.SPEC_US * 1e3 + 1}) == "FAIL: > 10 us"
    assert mod.verdict({**started, f"t_settle_{sr.PRIMARY}_ns": None}) == "FAIL: not within band at end of run"
    assert mod.verdict({"status": "NON-START"}) == "FAIL: NON-START"
