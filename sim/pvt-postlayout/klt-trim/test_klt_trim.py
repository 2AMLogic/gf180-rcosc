"""Offline tests for sim/pvt-postlayout/klt-trim (issue #693): the request
generator and the analyzer.

Pure text and synthetic fixtures; no simulator, PDK or fleet. The committed
`sim/pvt-postlayout/klt-trim/` requests and testbenches are read, never
written. The synthetic reports are labeled and are not evidence.
Run:  python3 -I -m pytest -p no:cacheprovider sim/pvt-postlayout/klt-trim/test_klt_trim.py
"""
from collections import Counter
import hashlib
import importlib.util
import json
import math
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
from harness.bench import (  # noqa: E402
    PVT_SUBSTRATE_RETURN, bit_decode_params, trim_pin_param_sources, trim_pin_sources)

EXTRACTION = (HERE / gen.EXTRACTION).resolve()
EXTRACTION_SHA = hashlib.sha256(EXTRACTION.read_bytes()).hexdigest()
RESULTS = HERE.parent / "results"
COMMITTED_RUN = RESULTS / "20261226T071133Z-klt-trim"
HISTORICAL_PEX = RESULTS / "20261219T162816Z-klt-pex" / "rcosc_top.klt-pex.json"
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
    for card in bit_decode_params():
        name, expr = card.removeprefix(".param ").split("=")
        params[name] = eval(expr, {"floor": math.floor, "code": code, **params})  # noqa: S307 - fixture expression
    assert params == {f"b{i}": (code >> i) & 1 for i in range(8)}
    vdd = 3.3
    driven = [eval(card.split(" DC ")[1].strip("{}"), {**params, str(vdd): vdd}) for card in trim_pin_param_sources(vdd)]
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


def test_each_bench_supplies_the_only_substrate_return():
    """The raw extraction has no return of its own, so each setup gets exactly one, from the bench."""
    assert "Vsubstrate_return" not in EXTRACTION.read_text()
    for _, vdd in VDDS:
        deck = gen.bench(vdd)
        assert deck.count(PVT_SUBSTRATE_RETURN) == 1 and deck.count("Vsubstrate_return") == 1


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
                {"path": EXTRACTION.relative_to(REPO_ROOT).as_posix(), "scope": "repo", "sha256": EXTRACTION_SHA},
            ],
            "remote": {"job_id": f"klt-sim-{tag}", "state": "done", "exit_code": "0",
                       "runner_compatibility": "match", "instance_type": "m6i.4xlarge",
                       "runner_klt_version": "0.0.0", "client_klt_version": "0.0.0",
                       "runner_netlist_closure": [{"sha256": EXTRACTION_SHA}],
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


def test_point_verdict_reports_the_signed_span_mean_and_nearest_sample():
    curve = _curve("tt", 27, 3.3)
    v = an.point_verdict(curve)
    assert v["f_0x00_hz"] == curve[0] and v["f_0xFF_hz"] == curve[255]
    assert v["target_inside"] and len(v["target_crossings"]) == 1
    x = v["target_crossings"][0]
    assert 0 < x["codes_apart"] <= 4 and curve[x["code_lo"]] < an.TARGET_HZ < curve[x["code_hi"]]
    assert x["direction"] == "rising"
    assert x["span_mean_hz_per_code"] == pytest.approx((curve[x["code_hi"]] - curve[x["code_lo"]]) / x["codes_apart"])
    assert v["full_range_mean_hz_per_code"] == pytest.approx((curve[255] - curve[0]) / 255)
    assert curve[x["code_lo"]] <= curve[v["nearest_code"]] <= curve[x["code_hi"]]
    assert v["nearest_residual_pct"] == pytest.approx(
        100 * (curve[v["nearest_code"]] - an.TARGET_HZ) / an.TARGET_HZ)
    assert v["non_monotonic_steps"] == []


@pytest.mark.parametrize("codes", [an.CODES, range(256)])
def test_ratified_linear_curve_has_one_ideal_lsb_per_code(codes):
    curve = {code: 28.8e6 + code * 38.4e6 / 255 for code in codes}
    crossing, = an.point_verdict(curve)["target_crossings"]
    assert crossing["span_mean_hz_per_code"] == pytest.approx(38.4e6 / 255)
    assert not an.exceeds_lsb(crossing["span_mean_hz_per_code"])
    assert an.exceeds_lsb(151e3)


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
    assert falling["span_mean_hz_per_code"] < 0
    assert v["nearest_code"] in (crossing - 4, crossing)


def _main(run, *extra):
    argv = sys.argv
    sys.argv = ["analyze.py", str(run), *extra]
    try:
        return an.main()
    finally:
        sys.argv = argv


def test_analyzer_accepts_a_complete_run_and_writes_the_record(tmp_path):
    run = _run(tmp_path)
    assert _main(run, "--write") == 0
    analysis = json.loads((run / "analysis.json").read_text())
    assert analysis["summary"]["points"] == 27 and analysis["codes"] == an.CODES
    assert analysis["extraction_sha256"] == EXTRACTION_SHA
    rows = (run / "trim.csv").read_text().splitlines()
    assert rows[0] == "vdd_v,process,temp_c,code,fosc_hz" and len(rows) == 1 + 27 * 66
    summary = (run / "summary.md").read_text()
    assert f"{analysis['summary']['points_with_target_inside']} of 27 points" in summary
    assert "Non-monotonic" in summary and "Item-5 row 2 (trim resolution)" in summary


def _matching_pex():
    """Use the producer's real report shape with synthetic matching frequencies."""
    report = json.loads(HISTORICAL_PEX.read_text())
    report["synthetic"] = True
    report["extraction"]["netlist_sha256"] = EXTRACTION_SHA
    for row in report["delta"]:
        if row["measurement"] == "fosc":
            proc, _, temp = row["corner_id"].split("/")
            vdd = dict(VDDS)[row["testbench"].removeprefix("request_")]
            row["extracted_value"] = _curve(proc, int(temp.removesuffix("C")), vdd)[0xA3]
    return report


@pytest.mark.parametrize("offset_pct", [0, 0.005])
def test_analyzer_cross_checks_all_27_pex_delta_frequencies(tmp_path, offset_pct):
    run = _run(tmp_path)
    pex = tmp_path / "synthetic-pex.json"
    report = _matching_pex()
    row = next(r for r in report["delta"] if r["measurement"] == "fosc")
    row["extracted_value"] *= 1 + offset_pct / 100
    report["delta"].reverse()  # match by operating point, independent of producer order
    pex.write_text(json.dumps(report))
    assert _main(run, "--pex-report", str(pex), "--write") == 0
    cross = json.loads((run / "analysis.json").read_text())["crosscheck_0xA3_vs_klt_pex"]
    assert cross["points"] == 27 and cross["max_abs_delta_pct"] == pytest.approx(offset_pct / (1 + offset_pct / 100))
    assert {(d["vdd_v"], d["process"], d["temp_c"]) for d in cross["deltas"]} == {
        (vdd, proc, temp) for _, vdd in VDDS for proc in an.PROCESS for temp in an.TEMPS
    }


@pytest.mark.parametrize("filename, needle", [
    (HISTORICAL_PEX, "PEX extraction digest"),
    ("absent.json", "No such file"),
])
def test_requested_pex_must_exist_and_match_the_extraction(tmp_path, capsys, filename, needle):
    run = _run(tmp_path)
    assert _main(run, "--pex-report", str(tmp_path / filename), "--write") == 1
    assert needle in capsys.readouterr().err
    assert not (run / "summary.md").exists()


@pytest.mark.parametrize("mutate, needle", [
    (lambda rows, row: rows.remove(row), "missing PEX fosc"),
    (lambda rows, row: rows.append(row), "duplicate PEX fosc"),
    (lambda rows, row: row.update(extracted_status="error"), "invalid extracted fosc"),
    (lambda rows, row: row.update(extracted_value=None), "invalid extracted fosc"),
    (lambda rows, row: row.update(extracted_value=row["extracted_value"] * 1.0002), "PEX fosc disagrees"),
])
def test_invalid_pex_delta_fails_before_writing(tmp_path, capsys, mutate, needle):
    run = _run(tmp_path)
    report = _matching_pex()
    row = next(r for r in report["delta"] if r["measurement"] == "fosc")
    mutate(report["delta"], row)
    pex = tmp_path / "synthetic-pex.json"
    pex.write_text(json.dumps(report))
    assert _main(run, "--pex-report", str(pex), "--write") == 1
    assert needle in capsys.readouterr().err
    assert not any((run / name).exists() for name in ("analysis.json", "summary.md", "trim.csv"))


@pytest.mark.parametrize("field, wrong", [("sha256", "0" * 64), ("path", "other/rcosc_top.pex.spice")])
def test_three_legs_agreeing_on_the_wrong_extraction_are_rejected(tmp_path, capsys, field, wrong):
    run = tmp_path / "wrong-extraction"

    def mutate(report):
        report["environment"]["netlist_closure"][1][field] = wrong
        if field == "sha256":
            report["environment"]["remote"]["runner_netlist_closure"][0]["sha256"] = wrong

    for tag, vdd in VDDS:
        _report(run, tag, vdd, mutate)
    assert _main(run, "--write") == 1
    assert "differs from the committed testbench and included extraction" in capsys.readouterr().err
    assert not (run / "analysis.json").exists()


@pytest.mark.parametrize("mutate, needle", [
    (lambda r: r.update(status="fail"), "status is 'fail'"),
    (lambda r: r["corners"].pop(5), "grid points missing"),
    (lambda r: r["corners"][7].update(status="error"), "not one finite passing fosc"),
    (lambda r: r["corners"][9]["measurements"][0].update(value=float("nan")), "not one finite passing fosc"),
    (lambda r: r["corners"][9]["measurements"][0].update(status="error"), "not one finite passing fosc"),
    (lambda r: r["environment"]["remote"].update(runner_netlist_closure=[]), "worker closure"),
    (lambda r: r["environment"]["remote"].update(state="failed", exit_code="87"), "not a clean batch job"),
    (lambda r: r["environment"]["remote"].update(runner_compatibility="mismatch"), "not a clean batch job"),
    (lambda r: r["environment"]["remote"]["worker_environment"]["pdk"].update(variant="gf180mcuD"), "PDK variant"),
    (lambda r: r["environment"]["netlist_closure"].pop(1), "netlist closure differs"),
    (lambda r: r["environment"]["netlist_closure"][1].update(sha256="f" * 64), "netlist closure differs"),
    (lambda r: r["environment"]["netlist_closure"][0].update(sha256="0" * 64), "netlist closure differs"),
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

def test_committed_run_reproduces_the_corrected_record(tmp_path):
    assert _main(COMMITTED_RUN, "--output-dir", str(tmp_path)) == 0
    for name in ("analysis.json", "summary.md"):
        assert (tmp_path / name).read_bytes() == (COMMITTED_RUN / "row2-reanalysis" / name).read_bytes()
    assert (tmp_path / "trim.csv").read_bytes() == (COMMITTED_RUN / "trim.csv").read_bytes()

    analysis = json.loads((tmp_path / "analysis.json").read_text())
    assert analysis["crosscheck_0xA3_vs_klt_pex"] is None
    summary = analysis["summary"]
    assert summary["points_with_target_inside"] == summary["points_with_ratified_range_inside"] == 27
    assert summary["rising_brackets_with_unmeasured_step"] == summary["rising_span_means_above_lsb"] == 34
    crossings = [x for p in analysis["points"] for x in p["target_crossings"]]
    assert {x["codes_apart"] for x in crossings if x["direction"] == "rising"} == {4}
    assert Counter((x["code_lo"], x["code_hi"]) for x in crossings if x["direction"] == "falling") == {
        (0xBC, 0xC0): 5, (0xDC, 0xE0): 2,
    }
