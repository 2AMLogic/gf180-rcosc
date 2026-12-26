"""Offline tests for sim/pvt-postlayout/klt-trim (issue #693): the request
generator and the analyzer.

Pure text and synthetic fixtures; no simulator, PDK or fleet. The committed
`sim/pvt-postlayout/klt-trim/` requests and testbenches are read, never
written. The synthetic reports are labeled and are not evidence.
Run:  python3 -I -m pytest -p no:cacheprovider sim/pvt-postlayout/klt-trim/test_klt_trim.py
"""
import hashlib
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO_ROOT / "sim"))
sys.path.insert(0, str(REPO_ROOT / "sim" / "pvt"))


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


gen = _load("klt_trim_gen_requests", "gen_requests.py")
an = _load("klt_trim_analyze", "analyze.py")
from harness.bench import trim_pin_sources  # noqa: E402

VDDS = (("v30", 3.0), ("v33", 3.3), ("v36", 3.6))


# ---------------------------------------------------------------- generator

def test_regenerating_reproduces_the_committed_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(gen, "here", tmp_path)
    gen.main()
    for tag, _ in VDDS:
        for stem in (f"tb_{tag}.spice", f"request_{tag}.json"):
            assert (tmp_path / stem).read_bytes() == (HERE / stem).read_bytes(), stem


def test_code_set_is_every_fourth_plus_endpoints_and_the_pex_code():
    assert gen.CODES == sorted(set(range(0, 256, 4)) | {0xFF, 0xA3})
    assert len(gen.CODES) == 66


@pytest.mark.parametrize("code", [0x00, 0x01, 0x0F, 0xA3, 0x80, 0xFE, 0xFF])
def test_bit_decode_matches_the_static_trim_sources(code):
    """The param-driven VT cards evaluate to the static VT cards klt-pex holds."""
    params = {}
    for card in gen.bit_decode_params():
        name, expr = card.removeprefix(".param ").split("=")
        params[name] = eval(expr, {"floor": math.floor, "code": code, **params})  # noqa: S307 - fixture expression
    assert params == {f"b{i}": (code >> i) & 1 for i in range(8)}
    vdd = 3.3
    driven = [eval(card.split(" DC ")[1].strip("{}"), {**params, str(vdd): vdd}) for card in gen.trim_pin_param_sources(vdd)]
    static = [float(card.split(" DC ")[1]) for card in trim_pin_sources(code, vdd)]
    assert driven == static


def test_requests_are_extracted_param_sweeps_of_the_whole_subset():
    for tag, vdd in VDDS:
        req = json.loads((HERE / f"request_{tag}.json").read_text())
        assert req["netlist_source"] == "extracted"
        assert [p["name"] for p in req["corners"]["process"]] == ["tt", "ff", "ss"]
        assert req["corners"]["temperature_c"] == [-40, 27, 85]
        assert req["corners"]["params"] == {"code": gen.CODES}
        assert req["options"]["keep_artifacts"] is False
        assert [m["name"] for m in req["measurements"]] == ["ta", "tb", "fosc"]
        assert f"v(clk)={vdd / 2:.4f}" in req["measurements"][0]["spice"]
        bench = (HERE / f"tb_{tag}.spice").read_text()
        assert bench.count(f"VDD vdd 0 DC {vdd:g}") == 1
        assert gen.EXTRACTION in bench and ".param code=0" in bench
        assert "Vsubstrate_return vsubs 0 0" in bench


# ------------------------------------------------------------------ analyzer

def _curve(proc, temp, vdd):
    """A monotone staircase with a 4 %/16-code slope: f = f0 * 1.04 ** (code / 16)."""
    f0 = {"tt": 30e6, "ff": 36e6, "ss": 24e6}[proc] * (1 + 0.01 * (temp + 40) / 125) * (1 + 0.1 * (vdd - 3.3))
    return {code: f0 * 1.04 ** (code / 16) for code in an.CODES}


def _report(run, tag, vdd, mutate=None):
    f = {}
    for proc in an.PROCESS:
        for temp in an.TEMPS:
            f.update({(proc, temp, c): v for c, v in _curve(proc, temp, vdd).items()})
    corners = [
        {"corner_id": f"{p}/novdd/{t}C/params:code={c}", "process": p, "temperature_c": t,
         "params": {"code": c}, "status": "pass", "runtime_s": 12.5,
         "measurements": [{"name": "fosc", "value": f[(p, t, c)], "status": "pass"}]}
        for p in an.PROCESS for t in an.TEMPS for c in an.CODES
    ]
    report = {
        "status": "pass", "corners": corners,
        "environment": {
            "engine_version": "47",
            "netlist_closure": [
                {"path": f"sim/pvt-postlayout/klt-trim/tb_{tag}.spice", "scope": "repo",
                 "sha256": hashlib.sha256((HERE / f"tb_{tag}.spice").read_bytes()).hexdigest()},
                {"path": "sim/pvt-postlayout/results/20260101T000000Z-klt-pex/rcosc_top.pex.spice", "scope": "repo",
                 "sha256": "e" * 64},
            ],
            "remote": {"job_id": f"klt-sim-{tag}", "state": "done", "exit_code": "0",
                       "runner_compatibility": "match", "instance_type": "m6i.4xlarge",
                       "runner_klt_version": "0.0.0", "client_klt_version": "0.0.0",
                       "worker_environment": {"pdk": {"variant": "gf180mcuC", "stamp_text": "synthetic"}}},
        },
        "synthetic": True,
    }
    if mutate:
        mutate(report)
    (run / tag).mkdir(parents=True, exist_ok=True)
    (run / tag / "report.json").write_text(json.dumps(report))


def _run(tmp_path, mutate_v30=None):
    run = tmp_path / "20260101T000000Z-klt-trim"
    for tag, vdd in VDDS:
        _report(run, tag, vdd, mutate_v30 if tag == "v30" else None)
    return run


def test_point_verdict_brackets_the_target_and_misses_the_step():
    curve = _curve("tt", 27, 3.3)
    v = an.point_verdict(curve)
    assert v["f_0x00_hz"] == curve[0] and v["f_0xFF_hz"] == curve[255]
    assert v["target_inside"] and len(v["target_crossings"]) == 1
    x = v["target_crossings"][0]
    assert 0 < x["codes_apart"] <= 4 and curve[x["code_lo"]] < an.TARGET_HZ < curve[x["code_hi"]]
    assert x["direction"] == "rising"
    assert x["step_pct_per_code"] == pytest.approx(100 * (1.04 ** (1 / 16) - 1), rel=1e-12)
    assert v["mean_step_pct_per_code"] == pytest.approx(100 * (1.04 ** (1 / 16) - 1), rel=1e-9)
    assert curve[x["code_lo"]] <= curve[v["nearest_code"]] <= curve[x["code_hi"]]
    assert v["nearest_residual_pct"] == pytest.approx(
        100 * (curve[v["nearest_code"]] - an.TARGET_HZ) / an.TARGET_HZ)
    assert v["non_monotonic_steps"] == []


def test_point_verdict_reports_target_outside_range():
    curve = {c: 1e6 * (1 + c / 255) for c in an.CODES}   # 1..2 MHz, never 48
    v = an.point_verdict(curve)
    assert v["target_inside"] is False and v["target_crossings"] == []
    assert "nearest_code" not in v
    assert v["ratified_range_inside"] is False


def test_point_verdict_lists_non_monotonic_steps_and_every_crossing():
    """A carry dip that takes the staircase back through the target makes a
    second, falling crossing: both are reported with signed steps."""
    curve = _curve("ff", -40, 3.6)
    crossing = min(c for c in an.CODES if curve[c] >= an.TARGET_HZ)
    curve[crossing + 4] = curve[crossing] * 0.97       # the dip: back below the target
    v = an.point_verdict(curve)
    assert [(s["from"], s["to"]) for s in v["non_monotonic_steps"]] == [(crossing, crossing + 4)]
    assert v["non_monotonic_steps"][0]["step_pct"] == pytest.approx(-3.0)
    assert [(x["code_lo"], x["code_hi"], x["direction"]) for x in v["target_crossings"]] == [
        (crossing - 4, crossing, "rising"),
        (crossing, crossing + 4, "falling"),
        (crossing + 4, crossing + 8, "rising"),
    ]
    falling = v["target_crossings"][1]
    assert falling["step_pct_per_code"] < 0 and falling["lsb_hz"] < 0
    assert v["nearest_code"] in (crossing - 4, crossing)


def _main(run, *extra):
    argv = sys.argv
    sys.argv = ["analyze.py", str(run), *extra]
    try:
        return an.main()
    finally:
        sys.argv = argv


def test_analyzer_accepts_a_complete_run_and_writes_the_record(tmp_path, capsys):
    run = _run(tmp_path)
    assert _main(run, "--write") == 0
    analysis = json.loads((run / "analysis.json").read_text())
    assert analysis["summary"]["points"] == 27 and analysis["codes"] == an.CODES
    assert analysis["extraction_sha256"] == "e" * 64
    rows = (run / "trim.csv").read_text().splitlines()
    assert rows[0] == "vdd_v,process,temp_c,code,fosc_hz" and len(rows) == 1 + 27 * 66
    summary = (run / "summary.md").read_text()
    assert f"{analysis['summary']['points_with_target_inside']} of 27 points" in summary
    assert "Non-monotonic" in summary and "Row 3" in summary


def test_analyzer_cross_checks_against_the_pex_report(tmp_path):
    run = _run(tmp_path)
    sides = {"extracted": {"corners": [
        {"corner_id": f"{p}/novdd/{t}C", "measurements": [{"name": "fosc", "value": _curve(p, t, 3.3)[0xA3]}]}
        for p in an.PROCESS for t in an.TEMPS]}}
    pex = tmp_path / "rcosc_top.klt-pex.json"
    pex.write_text(json.dumps({"testbenches": [
        {"request": {"path": "sim/pvt-postlayout/klt-pex/request_v30.json"}, "sides": {"extracted": {"corners": []}}},
        {"request": {"path": "sim/pvt-postlayout/klt-pex/request_v33.json"}, "sides": sides},
        {"request": {"path": "sim/pvt-postlayout/klt-pex/request_v36.json"}, "sides": {"extracted": {"corners": []}}},
    ]}))
    assert _main(run, "--pex-report", str(pex), "--write") == 0
    cross = json.loads((run / "analysis.json").read_text())["crosscheck_0xA3_vs_klt_pex"]
    assert cross["points"] == 9 and cross["max_abs_delta_pct"] == 0


@pytest.mark.parametrize("mutate, needle", [
    (lambda r: r.update(status="fail"), "status is 'fail'"),
    (lambda r: r["corners"].pop(5), "grid points missing"),
    (lambda r: r["corners"][7].update(status="error"), "not one finite passing fosc"),
    (lambda r: r["corners"][9]["measurements"][0].update(value=float("nan")), "not one finite passing fosc"),
    (lambda r: r["environment"]["remote"].update(state="failed", exit_code="87"), "not a clean batch job"),
    (lambda r: r["environment"]["remote"].update(runner_compatibility="mismatch"), "not a clean batch job"),
    (lambda r: r["environment"]["remote"]["worker_environment"]["pdk"].update(variant="gf180mcuD"), "PDK variant"),
    (lambda r: r["environment"]["netlist_closure"].pop(1), "for the extraction"),
    (lambda r: r["environment"]["netlist_closure"][1].update(sha256="f" * 64), "different extractions"),
    (lambda r: r["environment"]["netlist_closure"][0].update(sha256="0" * 64), "testbench digest"),
])
def test_analyzer_rejects_a_report_that_is_not_the_evidence(tmp_path, capsys, mutate, needle):
    run = _run(tmp_path, mutate_v30=mutate)
    assert _main(run) == 1
    assert needle in capsys.readouterr().err


def test_analyzer_partial_run_is_refused_unless_allowed_and_then_labelled(tmp_path):
    run = _run(tmp_path)
    (run / "v36" / "report.json").unlink()
    assert _main(run, "--write") == 1
    assert not (run / "summary.md").exists()
    assert _main(run, "--allow-partial", "--write") == 0
    analysis = json.loads((run / "analysis.json").read_text())
    assert analysis["partial_missing_legs"] == ["v36"] and analysis["summary"]["points"] == 18
    assert "PARTIAL RUN: the v36 leg(s) have no report" in (run / "summary.md").read_text()
    assert len((run / "trim.csv").read_text().splitlines()) == 1 + 18 * 66


def test_analyzer_without_writes_changes_nothing(tmp_path):
    run = _run(tmp_path)
    before = sorted(p.relative_to(run) for p in run.rglob("*"))
    assert _main(run) == 0
    assert sorted(p.relative_to(run) for p in run.rglob("*")) == before


# ------------------------------------------------------- the committed run

COMMITTED_RUN = REPO_ROOT / "sim" / "pvt-postlayout" / "results" / "20261226T071133Z-klt-trim"
COMMITTED_PEX = REPO_ROOT / "sim" / "pvt-postlayout" / "results" / "20261226T065843Z-klt-pex" / "rcosc_top.klt-pex.json"


@pytest.mark.skipif(not (COMMITTED_RUN / "analysis.json").is_file(), reason="the committed run is not in the tree")
def test_committed_run_analyzes_clean_and_matches_its_record():
    """The committed evidence is what analyze.py says it is: every report
    present re-reads to the recorded curves and verdicts, and, where the
    item-7 campaign's report exists, the 0xA3 point agrees with its extracted
    leg on the same extraction."""
    recorded = json.loads((COMMITTED_RUN / "analysis.json").read_text())
    missing = recorded["partial_missing_legs"]
    extra = ["--allow-partial"] if missing else []
    assert not missing or missing == [tag for tag, _ in VDDS if not (COMMITTED_RUN / tag / "report.json").is_file()]
    if COMMITTED_PEX.is_file():
        extra += ["--pex-report", str(COMMITTED_PEX)]
    assert _main(COMMITTED_RUN, *extra) == 0
    assert len(recorded["points"]) == 27 - 9 * len(missing)
    rows = (COMMITTED_RUN / "trim.csv").read_text().splitlines()[1:]
    assert len(rows) == 27 * 66 - 9 * len(missing) * 66
    curves = {}
    for tag, vdd in VDDS:
        if tag in missing:
            continue
        for (proc, temp, code), f in an.load_report(COMMITTED_RUN / tag / "report.json", vdd, tag, [])["f"].items():
            curves[f"{vdd:g},{proc},{temp},{code}"] = f"{f:.6e}"
    assert {",".join(r.split(",")[:4]): r.split(",")[4] for r in rows} == curves
    for p in recorded["points"]:
        verdict = an.point_verdict({int(c): f for c, f in p["curve"].items()})
        for key in ("f_0x00_hz", "f_0xFF_hz", "range_ratio", "target_inside", "target_crossings",
                    "mean_step_pct_per_code", "ratified_range_inside", "non_monotonic_steps",
                    "nearest_code", "nearest_residual_pct"):
            assert verdict[key] == p[key], (p["process"], p["temp_c"], p["vdd_v"], key)
    if COMMITTED_PEX.is_file():
        cross = recorded["crosscheck_0xA3_vs_klt_pex"]
        assert cross and cross["points"] == 27 - 9 * len(missing)
        assert cross["max_abs_delta_pct"] < 0.01, cross["worst"]
    else:
        assert recorded["crosscheck_0xA3_vs_klt_pex"] is None
    extraction = REPO_ROOT / recorded["extraction_path"]
    assert hashlib.sha256(extraction.read_bytes()).hexdigest() == recorded["extraction_sha256"]
