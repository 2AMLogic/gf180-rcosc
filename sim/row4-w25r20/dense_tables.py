#!/usr/bin/env python3
"""Tables for the dense 256-code trim campaign on the landed `w2.5r20` bank (issue #614). Offline: reads the `klt sim`
reports of a gen_dense.py run, launches nothing, and writes results.json / steps.csv / summary.md into a NEW directory.

Per (model, corner) curve the step, carry and resolution statistics are sim/trim-dense/analyze.py's own functions
(`normalize_curve`, `step_table`, `summarize`: DR-0049's arithmetic), fed from ONE multi-corner report instead of 256
single-corner ones. The report gates follow analyze.py `entry_from_report`: report `pass`, executed on the batch fleet
(`environment.remote`), an identified engine version and one version across the campaign, the report's `netlist_sha256`
equal to the generated testbench's, and per corner the request's process and temperature, a distinct `tcode` in 0..255,
corner `pass` and exactly one passing `fosc`.

  dense_tables.py RUNDIR OUTDIR    every curve of the run; the `p3` curves against DR-0049's `ext` curves of the committed
                                   layout on the three shared corners; `parity` (the `tcode` axis against the per-code
                                   benches it replaces, on the committed `p3` points at tt / 27 C / 3.3 V); the as-drawn
                                   calibration table (code nearest 48 MHz per die at 27 C / 3.3 V)
  --require-parity                 require a successful comparison of all 21 reference points
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim"))
import evidence_common  # noqa: E402
from _module_loader import load_module  # noqa: E402

A = load_module("row4_w25r20_trim_dense_analyze", REPO / "sim" / "trim-dense" / "analyze.py", reuse=False)
PARAM = "tcode"
N = A.N_CODES
TARGET_HZ = 48.0e6
PROCS = ("tt", "ff", "ss")
#: DR-0049's verdict: the committed layout's `ext` (P3) curves this campaign's `p3` model is read against.
DR0049 = REPO / "sim" / "trim-dense" / "results" / "20261120T2330Z-verdict" / "results.json"
#: DR-0055's per-code static-source benches of the same `p3` model at tt / 27 C / 3.3 V (the parity reference).
PARITY_SCANS = (
    ("20261210T022643Z-calib-w2.5r20-coarse", (0x00, *range(0x88, 0xC1, 4), 0xFF)),
    ("20261210T024746Z-calib-w2.5r20-fine", (0xA1, 0xA2, 0xA3, 0xA5)),
)
PARITY_SOURCES = tuple(REPO / "sim" / "row4-layout-gap" / "results" / name for name, _ in PARITY_SCANS)
PARITY_POINT_COUNT = sum(len(codes) for _, codes in PARITY_SCANS)
#: The two benches are the same circuit, sources and `.meas` cards, so the axis is accepted only when they agree to
#: 10 ppm of frequency: 0.3 % of the half-LSB (0.156863 %), far under the engine A/B DR-0049 accepted (0.1328 %).
PARITY_TOL_PCT = 1.0e-3


def _fosc(corner: dict):
    """The corner's one `fosc` value, only when that measurement passed."""
    measurements = corner.get("measurements")
    if not isinstance(measurements, list):
        return None
    ms = [m for m in measurements if isinstance(m, dict) and m.get("name") == "fosc"]
    return ms[0].get("value") if len(ms) == 1 and ms[0].get("status") == "pass" else None


def read_curve(run: Path, e: dict) -> dict:
    """One provenance curve: its frequency table and DR-0049 statistics, or the problems that stop it being read."""
    rec = {"tag": e["tag"], "variant": e["variant"], "corner": e["corner"], "process": e["process"],
           "temperature_c": e["temperature_c"], "vdd_v": e["vdd_v"], "n_codes": len(e["codes"]),
           "dut_sha256": e["dut_sha256"]}
    problems, entries = [], []
    d, err = evidence_common.load_klt_report(run / e["tag"] / "report.json")
    if d is None:
        return rec | {"status": "INCOMPLETE", "problems": [{"kind": "missing", "code": None, "detail": err}]}
    env = d.get("environment") or {}
    rec |= {"synthetic": bool(d.get("synthetic")), "engine_version": A.engine_version_or_none(env.get("engine_version")),
            "remote_job_ids": (env.get("remote") or {}).get("job_ids"), "netlist_sha256": env.get("netlist_sha256")}
    bad = lambda kind, detail: problems.append({"kind": kind, "code": None, "detail": detail})  # noqa: E731
    if rec["synthetic"]:
        bad("synthetic", "synthetic report inside a measured run")
    if d.get("status") != "pass" or d.get("refused"):
        bad("failed", f"report status {d.get('status')!r} {d.get('error') or ''}".rstrip())
    if not env.get("remote"):
        bad("failed", "report was not executed on the batch fleet (environment.remote missing)")
    if "engine_version" in rec and rec["engine_version"] is None:
        bad("failed", f"environment.engine_version {env.get('engine_version')!r} does not identify the engine")
    closure = [x.get("sha256") for x in env.get("netlist_closure") or [] if isinstance(x, dict)]
    if rec["netlist_sha256"] is None or rec["netlist_sha256"] != e["sha256"]["netlist"] or e["sha256"]["netlist"] not in closure:
        bad("failed", "report bench hash is missing or does not match the generated testbench")
    if e["dut_sha256"] not in closure:
        bad("failed", "report netlist_closure does not include the recorded DUT hash")
    if problems:
        return rec | {"status": "INVALID", "problems": problems}
    for c in d.get("corners") or []:
        code = (c.get("params") or {}).get(PARAM)
        if isinstance(code, bool) or not isinstance(code, int) or not 0 <= code < N:
            bad("bad_code", f"{PARAM}={code!r} is not an int in 0..255")
            continue
        if c.get("process") != e["process"] or c.get("temperature_c") != e["temperature_c"]:
            bad("failed", f"code {code}: corner {c.get('process')}/{c.get('temperature_c')} does not match the request")
            continue
        if c.get("status") != "pass":
            bad("failed", f"code {code}: klt corner status {c.get('status')!r}")
        f = _fosc(c)
        if f is None:
            bad("failed", f"code {code}: expected exactly one passing fosc measurement")
        entries.append({"code": code, "freq_hz": f, "status": "pass" if c.get("status") == "pass" and f is not None else "failed"})
    if problems:
        return rec | {"status": "INVALID", "problems": problems}
    try:
        f = A.normalize_curve(entries)
    except A.CurveError as ce:
        return rec | {"status": A.curve_status(ce.problems), "problems": ce.problems}
    return rec | {"status": "OK", "freqs_hz": f, "table": A.step_table(f), "summary": A.summarize(f),
                  "mean_step_pct": sum(r["step_to_next_pct"] for r in A.step_table(f)[:-1]) / (N - 1)}


def dr0049_ext() -> dict:
    """DR-0049's `ext` curves: corner -> {"freqs_hz", "summary"} (the committed layout's P3 model)."""
    out = {}
    for c in json.loads(DR0049.read_text())["curves"]:
        if c["variant"] == "ext" and c["status"] == "OK":
            out[c["corner"]] = {"freqs_hz": [r["freq_hz"] for r in c["table"]], "summary": c["summary"]}
    return out


def compare(curve: dict, base: dict) -> dict:
    """DR-0049's headline figures for the adopted bank's `p3` model and for the committed layout on one corner."""
    def figs(s):
        rc = s["ratified_comparison"]
        return {"f_00_mhz": s["f_first_hz"] / 1e6, "f_ff_mhz": s["f_last_hz"] / 1e6,
                "endpoint_step_x_nominal": rc["mean_step_over_nominal"],
                "worst_positive_pct": None if s["worst_positive_step"] is None else s["worst_positive_step"]["step_pct"],
                "non_positive_count": len(s["non_positive_transitions"]),
                "steps_outside_half_lsb": rc["steps_outside_half_lsb_count"],
                "carries_pct": {t["carry"]: t["step_pct"] for t in s["carry_transitions"]}}
    return {"w2.5r20_p3": figs(curve["summary"]) | {"mean_step_pct": curve["mean_step_pct"]},
            "committed_layout_ext": figs(base["summary"]) | {
                "mean_step_pct": sum(A.step_pct(base["freqs_hz"][c], base["freqs_hz"][c + 1]) for c in range(N - 1)) / (N - 1)},
            "non_positive": {"w2.5r20_p3": [A._fmt_tr(t) for t in curve["summary"]["non_positive_transitions"]],
                             "committed_layout_ext": [A._fmt_tr(t) for t in base["summary"]["non_positive_transitions"]]}}


def _read_static_point(scan: Path | None, code: int) -> tuple[float | None, str | None]:
    if scan is None:
        return None, "missing reference scan"
    request = f"request_tt_c{code:02X}/report.json"
    path = next((p for p in (scan / request, scan / "art" / request) if p.is_file()), None)
    if path is None:
        return None, "missing reference report"
    report, error = evidence_common.load_klt_report(path)
    if report is None:
        return None, error
    if report.get("status") != "pass" or report.get("refused"):
        return None, f"reference report status {report.get('status')!r}, expected 'pass'"
    if report.get("synthetic"):
        return None, "reference report is marked synthetic"
    corners = report.get("corners")
    if not isinstance(corners, list) or len(corners) != 1 or not isinstance(corners[0], dict):
        return None, "expected one reference corner"
    corner = corners[0]
    if corner.get("status") != "pass":
        return None, f"reference corner status {corner.get('status')!r}, expected 'pass'"
    if corner.get("process") != "tt" or corner.get("temperature_c") != 27.0:
        return None, "expected the tt reference corner at 27 C"
    frequency = _fosc(corner)
    if type(frequency) not in (int, float) or not math.isfinite(frequency) or frequency <= 0:
        return None, "expected exactly one passing fosc with a positive, finite frequency"
    return frequency, None


def static_points() -> tuple[dict[int, float], list[str]]:
    """Read all 21 expected DR-0055 points and identify reports that cannot be used for parity."""
    sources = {path.name: path for path in PARITY_SOURCES}
    points, problems = {}, []
    for name, codes in PARITY_SCANS:
        for code in codes:
            frequency, error = _read_static_point(sources.get(name), code)
            if error is not None:
                problems.append(f"DR-0055 {name} code 0x{code:02X}: {error}")
            else:
                points[code] = frequency
    return points, problems


def parity(curve: dict) -> dict:
    """The `tcode` axis against the per-code benches: every committed `tt` point re-read from the dense curve."""
    points, problems = static_points()
    pairs = []
    for code, fs in sorted(points.items()):
        fd = curve["freqs_hz"][code]
        pairs.append({"code": code, "code_hex": f"0x{code:02X}", "static_hz": fs, "axis_hz": fd,
                      "delta_pct": 100.0 * (fd / fs - 1.0)})
    worst = max(pairs, key=lambda p: abs(p["delta_pct"])) if pairs else None
    max_delta = None if worst is None else abs(worst["delta_pct"])
    result = {"reference": [str(d.relative_to(REPO) if d.is_relative_to(REPO) else d) for d in PARITY_SOURCES],
              "tolerance_pct": PARITY_TOL_PCT, "n_points": len(pairs), "max_abs_delta_pct": max_delta,
              "within_tolerance": not problems and len(pairs) == PARITY_POINT_COUNT and max_delta is not None
              and max_delta <= PARITY_TOL_PCT, "pairs": pairs}
    if problems:
        result["problems"] = problems
    return result


def calibration(curve: dict) -> dict:
    """The die's code nearest 48.000 MHz at 27 C / 3.3 V, read from its own 256-code curve."""
    f = curve["freqs_hz"]
    c = min(range(N), key=lambda k: abs(f[k] - TARGET_HZ))
    return {"code": c, "code_hex": f"0x{c:02X}", "f_hz": f[c], "error_pct": (f[c] / TARGET_HZ - 1.0) * 100.0,
            "f_00_hz": f[0], "f_ff_hz": f[N - 1]}


def analyse(run: Path) -> dict:
    prov = json.loads((run / "provenance.json").read_text())
    curves = [read_curve(run, e) for e in prov["curves"]]
    engines = sorted({c["engine_version"] for c in curves if c.get("engine_version") is not None})
    errors = [] if len(engines) <= 1 else [f"mixed simulator versions across reports: {engines}"]
    base = dr0049_ext()
    calib = {}
    for c in curves:
        if c["status"] != "OK":
            continue
        if c["variant"] == "p3" and c["corner"] in base:
            c["vs_dr0049"] = compare(c, base[c["corner"]])
        if c["variant"] == "asd" and c["temperature_c"] == 27.0 and c["vdd_v"] == 3.3 and c["process"] in PROCS:
            calib[c["process"]] = calibration(c)
    nominal = [c for c in curves if c["variant"] == "p3" and c["process"] == "tt"
               and c["temperature_c"] == 27.0 and c["vdd_v"] == 3.3]
    if len(nominal) == 1 and nominal[0]["status"] == "OK":
        par = parity(nominal[0])
        errors.extend(par.get("problems", []))
        if par["max_abs_delta_pct"] is not None and par["max_abs_delta_pct"] > PARITY_TOL_PCT:
            errors.append(f"tcode axis and the per-code benches disagree by more than {PARITY_TOL_PCT} % "
                          f"(max {par['max_abs_delta_pct']} %)")
    else:
        par = {"n_points": 0, "within_tolerance": False,
               "skipped": "requires one valid nominal P3 curve at tt / 27 C / 3.3 V"}
        if len(nominal) > 1:
            errors.append("multiple nominal P3 curves at tt / 27 C / 3.3 V")
    valid = bool(curves) and all(c["status"] == "OK" for c in curves) and not errors
    return {"banner": evidence_common.banner(False) if valid else A.NOPROV_BANNER, "synthetic": False,
            "all_curves_valid": valid, "run_errors": errors, "engine_versions_in_reports": engines,
            "method": prov["method"], "settings": prov["settings"], "inputs": prov["inputs"],
            "provenance_sha256": evidence_common.sha256_file(run / "provenance.json"),
            "dr0049": str(DR0049.relative_to(REPO)), "parity": par, "asdrawn_calibration": calib, "curves": curves}


def _fmt_tr(t) -> str:
    return A._fmt_tr(t)


def write(out: Path, res: dict) -> None:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    (out / "results.json").write_text(json.dumps(res, indent=2) + "\n")
    with open(out / "steps.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["variant", "corner", "code", "code_hex", "freq_hz", "step_to_next_pct"])
        for c in res["curves"]:
            for r in c.get("table", []):
                w.writerow([c["variant"], c["corner"], r["code"], r["code_hex"], repr(r["freq_hz"]),
                            "" if r["step_to_next_pct"] is None else repr(r["step_to_next_pct"])])
    L = ["# Dense 256-code trim analysis of the landed `w2.5r20` bank (issue #614)", "", f"**{res['banner']}**", ""]
    L += [f"Method: {res['method']}. Step = 100*(f[c+1]/f[c]-1); nominal 0.313725 %/code, half-LSB 0.156863 % "
          "(DR-0003). Statistics are sim/trim-dense/analyze.py's (DR-0049).", ""]
    for e in res["run_errors"]:
        L.append(f"- RUN ERROR: {e}")
    p = res["parity"]
    L += ["## `tcode` axis against the per-code benches (DR-0055, tt / 27 C / 3.3 V)", ""]
    if "skipped" in p:
        L += [f"Parity unverified. Comparison skipped because it {p['skipped']}.", ""]
    else:
        parity_status = "INCOMPLETE" if p.get("problems") else ("within" if p["within_tolerance"] else "OUTSIDE")
        L += [f"{p['n_points']} committed points re-read from the dense curve; max |delta| "
              f"{'n/a' if p['max_abs_delta_pct'] is None else format(p['max_abs_delta_pct'], '.3g')} % against a "
              f"{p['tolerance_pct']} % tolerance: {parity_status}.", ""]
    for c in res["curves"]:
        L += [f"## {c['tag']}: {c['status']}", ""]
        for pr in c.get("problems", [])[:50]:
            L.append(f"- {pr['kind']} code {pr['code']}: {pr['detail']}")
        if c["status"] != "OK":
            L.append("")
            continue
        s, rc = c["summary"], c["summary"]["ratified_comparison"]
        L += [f"- f[0x00] = {s['f_first_hz'] / 1e6:.6f} MHz, f[0xFF] = {s['f_last_hz'] / 1e6:.6f} MHz, span {s['span_pct']:+.4f} %",
              f"- worst positive step: {_fmt_tr(s['worst_positive_step'])}",
              f"- worst negative step: {_fmt_tr(s['worst_negative_step'])}",
              f"- smallest / largest signed step: {_fmt_tr(s['min_step'])} / {_fmt_tr(s['max_step'])}",
              f"- non-positive transitions: {len(s['non_positive_transitions'])}"]
        L += [f"  - {_fmt_tr(t)}" for t in s["non_positive_transitions"]]
        L.append("- carry transitions:")
        L += [f"  - {t['carry']}: {t['step_pct']:+.5f} %" for t in s["carry_transitions"]]
        L += [f"- mean step {rc['mean_step_pct']:.5f} %/code ({rc['mean_step_over_nominal']:.4f} x nominal); "
              f"arithmetic mean of the 255 steps {c['mean_step_pct']:.5f} %",
              f"- steps outside nominal +/- half-LSB: {rc['steps_outside_half_lsb_count']}; "
              f"max |deviation| {rc['max_abs_deviation_pct']:.5f} % ({rc['max_abs_dnl_lsb']:.3f} LSB) at {rc['max_abs_deviation_at']}", ""]
        if "vs_dr0049" in c:
            v = c["vs_dr0049"]
            L += ["Against DR-0049's `ext` curve of the committed layout on this corner:", "",
                  "| | `w2.5r20` P3 model | committed layout (DR-0049 `ext`) |", "|---|---|---|"]
            for k, lab in (("f_00_mhz", "f[0x00], MHz"), ("f_ff_mhz", "f[0xFF], MHz"),
                           ("endpoint_step_x_nominal", "endpoint-span step (x nominal)"),
                           ("worst_positive_pct", "worst positive step, %"), ("non_positive_count", "non-positive transitions"),
                           ("steps_outside_half_lsb", "steps outside half-LSB")):
                L.append(f"| {lab} | {v['w2.5r20_p3'][k]:.4f} | {v['committed_layout_ext'][k]:.4f} |")
            for carry, x in v["w2.5r20_p3"]["carries_pct"].items():
                L.append(f"| carry {carry}, % | {x:+.4f} | {v['committed_layout_ext']['carries_pct'][carry]:+.4f} |")
            L += ["", "Non-positive transitions: `w2.5r20` " + ("; ".join(v["non_positive"]["w2.5r20_p3"]) or "none")
                  + ". Committed layout: " + ("; ".join(v["non_positive"]["committed_layout_ext"]) or "none") + ".", ""]
    if res["asdrawn_calibration"]:
        L += ["## As-drawn model: code nearest 48.000 MHz at 27 C / 3.3 V", "",
              "| die | code | f (MHz) | error | f[0x00], MHz | f[0xFF], MHz |", "|---|---|---|---|---|---|"]
        for proc in PROCS:
            if proc in res["asdrawn_calibration"]:
                k = res["asdrawn_calibration"][proc]
                L.append(f"| {proc} | {k['code_hex']} | {k['f_hz'] / 1e6:.3f} | {k['error_pct']:+.2f} % | "
                         f"{k['f_00_hz'] / 1e6:.3f} | {k['f_ff_hz'] / 1e6:.3f} |")
        L.append("")
    (out / "summary.md").write_text("\n".join(L) + "\n")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Analyse dense trim reports and write tables to a new directory.")
    parser.add_argument("rundir", type=Path)
    parser.add_argument("outdir", type=Path)
    parser.add_argument("--require-parity", action="store_true",
                        help=f"require axis parity on all {PARITY_POINT_COUNT} DR-0055 reference points")
    args = parser.parse_args(argv)
    res = analyse(args.rundir.resolve())
    write(args.outdir.resolve(), res)
    p = res["parity"]
    parity_status = f"verified on {p['n_points']} points" if p["within_tolerance"] else "unverified"
    print(f"{res['banner']}: {len(res['curves'])} curve(s), all valid: {res['all_curves_valid']}. "
          f"Trim-axis parity: {parity_status}.")
    return 0 if res["all_curves_valid"] and (p["within_tolerance"] or not args.require_parity) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
