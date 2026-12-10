"""Offline tests for the dense 256-code trim campaign tools of the landed `w2.5r20` bank (issue #614):
sim/row4-w25r20/gen_dense.py, dense_tables.py and run_sharded.py.

Every curve in here is a labeled SYNTHETIC FIXTURE built in memory or in tmp_path, never written under sim/*/results/.
Committed runs are replayed read-only: DR-0049's verdict (`ext` curves) and DR-0055's per-code benches (the parity
reference). No simulator, PDK, klt or network is used; nothing here is measured evidence.

Run:  python3 -I -m pytest -p no:cacheprovider sim/row4-w25r20/test_dense.py
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dense_tables as T  # noqa: E402
import gen_dense as G  # noqa: E402
import run_sharded as R  # noqa: E402

A, P = T.A, G.P
CORNER = ("tt", 27.0, 3.3)


# ------------------------------------------------------------------ gen_dense --
@pytest.mark.parametrize("code", [0x00, 0x01, 0x5A, 0x7F, 0x80, 0xA5, 0xFF])
def test_axis_pins_evaluate_to_the_static_sources(code):
    """Each VT card is `VDD * bit` with the DR-0049 bench's bit arithmetic: the axis only moves where the bit is evaluated."""
    from harness.bench import trim_pin_sources
    tb = G.tb_text("p3", 3.3, "rcosc_top_p3.spice", ["vdd", "vss", "clk"] + [f"t{i}" for i in range(8)])
    axis = {int(l[2]): l for l in tb.splitlines() if l.startswith("VT")}
    static = {int(l[2]): l for l in trim_pin_sources(code, 3.3)}
    for i in range(8):
        bit = math.floor(code / (1 << i)) - 2 * math.floor(code / (1 << (i + 1)))
        expr = axis[i].split("DC {")[1].rstrip("}")
        assert expr == f"3.3*(floor(tcode/{1 << i})-2*floor(tcode/{1 << (i + 1)}))"
        assert eval(expr, {"floor": math.floor, "tcode": code}) == float(static[i].split("DC ")[1])  # noqa: S307
        assert f"t{i} 0 DC" in axis[i]


def test_request_is_prepare_py_s_plus_the_code_axis():
    """Against sim/trim-dense/prepare.py's own request for the same corner, only the code axis, the sharding and the
    per-unit timeout differ: process sections, analysis and measurement cards are DR-0049's."""
    mine = G.request("p3", "tb.spice", "tt", 27.0, 3.3, [7, 9])
    theirs = P.request("ext", "tb.spice", "tt", 27.0, 3.3, P.grid_definition(), P.DEFAULTS)
    assert mine["corners"]["params"] == {"tcode": [7, 9]}
    assert {k: v for k, v in mine["corners"].items() if k != "params"} == theirs["corners"]
    assert mine["analysis"] == theirs["analysis"] == {"kind": "tran", "args": "200p 2000n"}
    assert mine["measurements"] == theirs["measurements"]
    assert (mine["models"], mine["engine"], mine["netlist_source"], mine["backend"]) == (
        theirs["models"], theirs["engine"], theirs["netlist_source"], theirs["backend"])
    assert mine["batch"] == {"capacity_wait_s": 600, "max_units_per_job": 52, "max_concurrent_jobs": 5}
    assert theirs["batch"] == {"capacity_wait_s": 1200}
    assert mine["options"] == {"timeout_s": 60, "keep_artifacts": False, "ngspice_init": ["set measureprec=8"]}
    assert G.SETTINGS["max_units_per_job"] * G.SETTINGS["timeout_s"] + 120 <= 3600  # the fleet's whole-job ceiling


def test_generate_layout_provenance_and_append_only(tmp_path):
    out = tmp_path / "run"
    prov = G.generate(out, ["p3", "asd"], {v: [CORNER] for v in ("p3", "asd")}, G.parse_codes("0xFC..0xFF"))
    tags = [e["tag"] for e in prov["curves"]]
    assert tags == ["p3_tt_27C_3p3V", "asd_tt_27C_3p3V"]
    e = prov["curves"][1]
    d = out / e["tag"]
    assert sorted(p.name for p in d.iterdir()) == ["rcosc_top_asd.spice", "request_asd_tt_27C_3p3V.spice".replace(".spice", ".json"),
                                                   "tb_asd_tt_27C_3p3V.spice"]
    assert (d / "rcosc_top_asd.spice").read_bytes() == G.DUTS["asd"].read_bytes()
    assert e["codes"] == [0xFC, 0xFD, 0xFE, 0xFF] and e["dut_sha256"] == prov["inputs"]["asd"]["sha256"]
    req = json.loads((d / "request_asd_tt_27C_3p3V.json").read_text())
    assert req["corners"]["params"]["tcode"] == [252, 253, 254, 255]
    assert prov["inputs"] == {v: prov["inputs"][v] for v in ("p3", "asd")}
    with pytest.raises(FileExistsError):
        G.generate(out, ["p3"], G.CORNERS, G.parse_codes(None))
    assert [e["codes"] for e in G.generate(tmp_path / "full", ["p3"], {"p3": [CORNER]}, G.parse_codes(None))["curves"]] == [list(range(256))]


def test_default_corners_and_codes():
    assert [P.corner_tag(*c) for c in G.CORNERS["p3"]] == ["tt_27C_3p3V", "ss_m40C_3p0V", "ff_85C_3p6V"]  # DR-0049's grid
    assert [P.corner_tag(*c) for c in G.CORNERS["asd"]] == ["tt_27C_3p3V", "ss_m40C_3p0V", "ff_85C_3p6V", "ff_27C_3p3V", "ss_27C_3p3V"]
    assert G.parse_codes(None) == list(range(256)) and G.parse_codes("0,0xFF") == [0, 255]
    for bad in ("", "3,3", "256", "-1"):
        with pytest.raises(ValueError):
            G.parse_codes(bad)


# --------------------------------------------------------------- dense_tables --

def _fixture_report(freqs: dict, *, status="pass", remote=True, engine="47", sha=None, proc="tt", temp=27.0):
    return {
        "status": status,
        "environment": {"engine_version": engine, "netlist_sha256": sha,
                        "netlist_closure": [{"sha256": sha}, {"sha256": "d" * 64}],
                        "remote": {"provider": "aws-batch-fleet", "job_ids": ["klt-sim-0"]} if remote else None},
        "corners": [{"params": {"tcode": c}, "process": proc, "temperature_c": temp, "status": "pass",
                     "measurements": [{"name": "fosc", "value": f, "status": "pass"}]} for c, f in freqs.items()],
    }


def _provenance(codes, proc="tt", temp=27.0, vdd=3.3, variant="p3", sha="abc"):
    tag = f"{variant}_{P.corner_tag(proc, temp, vdd)}"
    return {"curves": [{"tag": tag, "variant": variant, "corner": tag.split("_", 1)[1], "process": proc,
                        "temperature_c": temp, "vdd_v": vdd, "codes": codes, "dut_sha256": "d" * 64,
                        "sha256": {"request": "r" * 64, "netlist": sha}}]}


def _ramp(base=20e6, step=0.4e6):
    """A SYNTHETIC FIXTURE curve: linear in code, one dip at 0x7F->0x80."""
    f = {c: base + step * c for c in range(256)}
    f[0x80] = f[0x7F] * 0.9
    return f


def test_read_curve_ok_and_the_dr0049_statistics(tmp_path):
    f = _ramp()
    run = tmp_path / "run"
    (run / "p3_tt_27C_3p3V").mkdir(parents=True)
    (run / "provenance.json").write_text(json.dumps(_provenance(list(f), sha="abc")))
    (run / "p3_tt_27C_3p3V" / "report.json").write_text(json.dumps(_fixture_report(f, sha="abc")))
    c = T.read_curve(run, json.loads((run / "provenance.json").read_text())["curves"][0])
    assert c["status"] == "OK" and c["engine_version"] == "47" and c["freqs_hz"] == [f[k] for k in range(256)]
    s = c["summary"]
    assert s["carry_transitions"][0]["carry"] == "0x7F->0x80"
    assert s["carry_transitions"][0]["step_pct"] == pytest.approx(-10.0)
    assert s["strictly_increasing"] is False and len(s["non_positive_transitions"]) == 1
    assert s["worst_positive_step"]["step_pct"] == pytest.approx(100 * (f[0x81] / f[0x80] - 1))  # the dip's recovery
    assert c["mean_step_pct"] == pytest.approx(
        sum(100 * (f[k + 1] / f[k] - 1) for k in range(255)) / 255)


@pytest.mark.parametrize("mutate, kinds", [
    (lambda r: r.update(status="error"), ["failed"]),
    (lambda r: r.update(status="inconclusive"), ["failed"]),
    (lambda r: r.pop("status"), ["failed"]),
    (lambda r: r["environment"].update(remote=None), ["failed"]),
    (lambda r: r["environment"].update(engine_version="ngspice-47.x"), ["failed"]),
    (lambda r: r["environment"].update(netlist_sha256="zzz"), ["failed"]),
    (lambda r: r["environment"].update(netlist_sha256=None), ["failed"]),
    (lambda r: r["environment"].update(netlist_closure=[{"sha256": "abc"}, {"sha256": "e" * 64}]), ["failed"]),  # another DUT
    (lambda r: r["corners"][5]["measurements"][0].update(status="fail"), ["failed"]),  # numeric value kept, status failed
    (lambda r: r.update(synthetic=True), ["synthetic"]),
    (lambda r: r["corners"].pop(5), ["missing"]),
    (lambda r: r["corners"][5]["params"].update(tcode=6), ["duplicate"]),
    (lambda r: r["corners"][5].update(status="fail"), ["failed"]),
    (lambda r: r["corners"][5]["measurements"].clear(), ["failed"]),
    (lambda r: r["corners"][5].update(temperature_c=85.0), ["failed"]),
    (lambda r: r["corners"][5]["params"].update(tcode=256), ["bad_code", "missing"]),
])
def test_read_curve_refuses_every_gap(tmp_path, mutate, kinds):
    """A curve is read only from a passing fleet report whose every corner is a distinct in-range passing `fosc`."""
    f = _ramp()
    r = _fixture_report(f, sha="abc")
    mutate(r)
    run = tmp_path / "run"
    (run / "p3_tt_27C_3p3V").mkdir(parents=True)
    (run / "p3_tt_27C_3p3V" / "report.json").write_text(json.dumps(r))
    c = T.read_curve(run, _provenance(list(f), sha="abc")["curves"][0])
    assert c["status"] in ("INVALID", "INCOMPLETE") and "summary" not in c
    assert c["problems"][0]["kind"] == kinds[0]


def test_read_curve_without_a_report_is_incomplete(tmp_path):
    c = T.read_curve(tmp_path, _provenance([0])["curves"][0])
    assert c["status"] == "INCOMPLETE" and c["problems"][0]["kind"] == "missing"


def test_parity_calibration_and_comparison():
    f = _ramp(base=47.9e6, step=1e3)
    curve = {"freqs_hz": [f[k] for k in range(256)], "summary": A.summarize([f[k] for k in range(256)]),
             "mean_step_pct": 0.1}
    pts, problems = T.static_points()
    assert problems == []
    p = T.parity(curve)
    assert p["n_points"] == len(pts) == 21 and p["within_tolerance"] is False
    assert p["max_abs_delta_pct"] > T.PARITY_TOL_PCT
    exact = {"freqs_hz": [pts.get(k, 1.0) for k in range(256)], "summary": None, "mean_step_pct": 0.0}
    assert T.parity(exact)["within_tolerance"] is True and T.parity(exact)["max_abs_delta_pct"] == 0.0
    k = T.calibration(curve)
    assert k == {"code": 100, "code_hex": "0x64", "f_hz": 48.0e6, "error_pct": 0.0, "f_00_hz": 47.9e6,
                 "f_ff_hz": 47.9e6 + 255e3}
    hi = {"freqs_hz": [60e6 + 1e5 * k for k in range(256)], "summary": A.summarize([60e6 + 1e5 * k for k in range(256)]),
          "mean_step_pct": 0.1}
    assert T.calibration(hi)["code"] == 0
    assert T.calibration(hi)["f_ff_hz"] == 60e6 + 255e5


def test_committed_references_replay():
    """Read-only: DR-0049's three `ext` curves and DR-0055's per-code `tt` points at 27 C / 3.3 V (the scans' table.md)."""
    base = T.dr0049_ext()
    assert sorted(base) == ["ff_85C_3p6V", "ss_m40C_3p0V", "tt_27C_3p3V"]
    assert round(base["tt_27C_3p3V"]["summary"]["f_first_hz"] / 1e6, 3) == 28.652
    pts, problems = T.static_points()
    assert problems == []
    assert sorted(pts) == [0x00, 0x88, 0x8C, 0x90, 0x94, 0x98, 0x9C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0xA8, 0xAC,
                           0xB0, 0xB4, 0xB8, 0xBC, 0xC0, 0xFF]
    assert round(pts[0xA3] / 1e6, 3) == 47.881 and round(pts[0xFF] / 1e6, 3) == 116.959


@pytest.mark.parametrize("problem", ["missing coarse scan", "report failed", "corner failed",
                                     "measurement failed", "zero frequency", "non-finite frequency"])
def test_dense_analysis_refuses_incomplete_or_unusable_reference(tmp_path, monkeypatch, problem):
    run = HERE / "results" / "20261210T202949Z-row2-dense"
    coarse, fine = T.PARITY_SOURCES
    copied_scan = tmp_path / coarse.name
    monkeypatch.setattr(T, "PARITY_SOURCES", (copied_scan, fine))
    if problem != "missing coarse scan":
        shutil.copytree(coarse, copied_scan)
        path = copied_scan / "art" / "request_tt_c00" / "report.json"
        report = json.loads(path.read_text())
        corner = report["corners"][0]
        result = next(m for m in corner["measurements"] if m["name"] == "fosc")
        if problem == "report failed":
            report["status"] = "fail"
        elif problem == "corner failed":
            corner["status"] = "fail"
        elif problem == "measurement failed":
            result["status"] = "fail"
        elif problem == "zero frequency":
            result["value"] = 0
        else:
            result["value"] = float("nan")
        path.write_text(json.dumps(report))

    out = tmp_path / "analysis"
    assert T.main([str(run), str(out), "--require-parity"]) == 1
    data = json.loads((out / "results.json").read_text())
    assert data["all_curves_valid"] is False
    assert data["parity"]["within_tolerance"] is False
    assert data["parity"]["n_points"] == (4 if problem == "missing coarse scan" else 20)
    assert any("0x00" in err for err in data["parity"]["problems"])
    assert any("0x00" in err for err in data["run_errors"])
    assert "0x00" in (out / "summary.md").read_text()


def test_asdrawn_only_run_reports_unverified_axis_parity(tmp_path, capsys):
    committed = HERE / "results" / "20261210T202949Z-row2-dense"
    tag = "asd_tt_27C_3p3V"
    run = tmp_path / "asdrawn"
    (run / tag).mkdir(parents=True)
    prov = json.loads((committed / "provenance.json").read_text())
    prov["curves"] = [curve for curve in prov["curves"] if curve["tag"] == tag]
    (run / "provenance.json").write_text(json.dumps(prov))
    shutil.copyfile(committed / tag / "report.json", run / tag / "report.json")

    out = tmp_path / "analysis"
    assert T.main([str(run), str(out)]) == 0
    data = json.loads((out / "results.json").read_text())
    assert data["all_curves_valid"] is True and data["run_errors"] == []
    assert data["parity"]["within_tolerance"] is False and data["parity"]["n_points"] == 0
    assert "nominal P3 curve" in data["parity"]["skipped"]
    assert "Parity unverified" in (out / "summary.md").read_text()
    assert "Trim-axis parity: unverified" in capsys.readouterr().out
    assert T.main([str(run), str(tmp_path / "verified"), "--require-parity"]) == 1


def test_analyse_and_write_on_a_synthetic_run(tmp_path):
    f = _ramp()
    run = tmp_path / "run"
    codes = list(range(256))
    prov = _provenance(codes, sha="abc")
    (run / "p3_tt_27C_3p3V").mkdir(parents=True)
    prov["curves"].append(_provenance(codes, variant="asd", sha="def")["curves"][0])
    (run / "asd_tt_27C_3p3V").mkdir()
    prov |= {"method": "synthetic fixture", "settings": {}, "inputs": {}}
    (run / "provenance.json").write_text(json.dumps(prov))
    (run / "p3_tt_27C_3p3V" / "report.json").write_text(json.dumps(_fixture_report(f, sha="abc")))
    (run / "asd_tt_27C_3p3V" / "report.json").write_text(json.dumps(_fixture_report({c: 2 * f[c] for c in codes}, sha="def")))
    res = T.analyse(run)
    assert [c["tag"] for c in res["curves"]] == ["p3_tt_27C_3p3V", "asd_tt_27C_3p3V"]
    assert res["all_curves_valid"] is False and res["parity"]["within_tolerance"] is False  # the fixture is not DR-0055's circuit
    assert res["asdrawn_calibration"]["tt"]["code"] == 10 and res["asdrawn_calibration"]["tt"]["f_hz"] == 48.0e6
    assert "vs_dr0049" in res["curves"][0] and res["curves"][1].get("vs_dr0049") is None
    T.write(tmp_path / "out", res)
    text = (tmp_path / "out" / "summary.md").read_text()
    assert T.A.NOPROV_BANNER in text and "As-drawn model: code nearest 48.000 MHz" in text
    assert len((tmp_path / "out" / "steps.csv").read_text().splitlines()) == 1 + 512
    with pytest.raises(FileExistsError):
        T.write(tmp_path / "out", res)


def test_analyse_accepts_a_curve_only_on_one_engine_version(tmp_path):
    f = _ramp()
    run = tmp_path / "run"
    prov = _provenance(list(f), sha="abc")
    (run / "p3_tt_27C_3p3V").mkdir(parents=True)
    prov["curves"].append(_provenance(list(f), temp=85.0, vdd=3.6, proc="ff", sha="abc")["curves"][0])
    prov |= {"method": "synthetic fixture", "settings": {}, "inputs": {}}
    (run / "provenance.json").write_text(json.dumps(prov))
    (run / "p3_tt_27C_3p3V" / "report.json").write_text(json.dumps(_fixture_report(f, sha="abc")))
    (run / "p3_ff_85C_3p6V").mkdir()
    (run / "p3_ff_85C_3p6V" / "report.json").write_text(json.dumps(_fixture_report(f, sha="abc", engine="46", proc="ff", temp=85.0)))
    assert any("mixed simulator versions" in e for e in T.analyse(run)["run_errors"])


# ---------------------------------------------------------------- run_sharded --

def _stub_klt(ok=True, dup="same"):
    """A SYNTHETIC FIXTURE `klt`: records the command line, prints a report envelope and, like the fleet client, writes its
    own copy under the `-o` directory (`dup="same"`: byte-identical; `"other"`: a different document)."""
    calls = []

    def run(cmd, capture_output, text):
        calls.append(cmd)
        out = json.dumps({"status": "pass" if ok else "error", "corner_count": 3, "passed": 3 if ok else 0,
                          "failed": 0, "errored": 0 if ok else 3,
                          "environment": {"remote": {"job_ids": ["klt-sim-1", "klt-sim-2"]}}})
        art = Path(cmd[cmd.index("-o") + 1])
        art.mkdir(parents=True, exist_ok=True)
        (art / "report.json").write_text(out if dup == "same" else "{}")
        return subprocess.CompletedProcess(cmd, 0 if ok else 4, out, "")

    return calls, run


def test_run_sharded_submits_to_the_fleet_and_keeps_a_ledger(tmp_path, monkeypatch):
    calls, stub = _stub_klt()
    monkeypatch.setattr(R.subprocess, "run", stub)
    reqs = []
    for i in range(3):
        d = tmp_path / f"curve{i}"
        d.mkdir()
        reqs.append(d / "request.json")
        reqs[-1].write_text("{}")
    assert R.main([str(r) for r in reqs] + ["--workers", "2"]) == 0
    assert sorted(Path(c[2]).parent.name for c in calls) == ["curve0", "curve1", "curve2"]
    assert all(c[1:7] == ["sim", c[2], "--backend", "batch", "--wait-for-capacity", "600"] for c in calls)
    assert all("--resume" not in c and "local" not in " ".join(c) for c in calls)
    rows = [json.loads((tmp_path / f"curve{i}" / "ledger.jsonl").read_text()) for i in range(3)]
    assert [r | {"dir": None, "utc": None} for r in rows] == [
        {"request": "request.json", "dir": None, "exit": 0, "job_ids": ["klt-sim-1", "klt-sim-2"], "status": "pass",
         "units": 3, "passed": 3, "utc": None}] * 3
    assert [r["dir"] for r in rows] == ["curve0", "curve1", "curve2"]
    assert all(r["utc"].endswith("Z") and len(r["utc"]) == 20 for r in rows)
    assert json.loads((tmp_path / "curve0" / "report.json").read_text())["status"] == "pass"
    assert not any((tmp_path / f"curve{i}" / "art" / "report.json").exists() for i in range(3))  # one report per request
    calls, stub = _stub_klt(dup="other")
    monkeypatch.setattr(R.subprocess, "run", stub)
    (tmp_path / "curve0" / "report.json").unlink()
    assert R.main([str(reqs[0])]) == 0
    assert (tmp_path / "curve0" / "art" / "report.json").read_text() == "{}"  # a different document is never dropped


def test_run_sharded_is_append_only_and_resumes_only_what_failed(tmp_path, monkeypatch):
    calls, stub = _stub_klt()
    monkeypatch.setattr(R.subprocess, "run", stub)
    d = tmp_path / "c"
    d.mkdir()
    req = d / "request.json"
    req.write_text("{}")
    (d / "report.json").write_text(json.dumps({"status": "pass"}))
    assert R.main([str(req)]) == 1 and calls == []          # a reported request is never resubmitted...
    assert R.main([str(req), "--resume"]) == 0 and calls == []  # ...and a passing one is skipped on --resume
    (d / "report.json").write_text(json.dumps({"status": "error"}))
    (d / "art").mkdir()
    assert R.main([str(req), "--resume"]) == 0
    assert calls[0][-1] == "--resume" and calls[0][calls[0].index("-o") + 1] == str(d / "art")


def test_run_sharded_reports_a_failed_leg_and_never_falls_back_locally(tmp_path, monkeypatch):
    calls, stub = _stub_klt(ok=False)
    monkeypatch.setattr(R.subprocess, "run", stub)
    d = tmp_path / "c"
    d.mkdir()
    req = d / "request.json"
    req.write_text("{}")
    assert R.main([str(req)]) == 1
    assert len(calls) == 1 and calls[0][1] == "sim" and "local" not in calls[0]
    row = json.loads((d / "ledger.jsonl").read_text())
    assert "ok" not in row and row["exit"] == 4 and row["status"] == "error"
    with pytest.raises(SystemExit):
        R.main([str(req), "--workers", "5"])
    (d / "request_two.json").write_text("{}")
    with pytest.raises(SystemExit, match="own directory"):
        R.main([str(req), str(d / "request_two.json")])
