#!/usr/bin/env python3
"""Analyze the post-layout trim sweep (issue #693): extracted fosc against trim code.

Reads the `klt sim` reports of one run (one per VDD) that gen_requests.py's
requests produced on the batch fleet, checks that they are the run the
evidence claims (every request's full process x temperature x
code grid present and passing, clean batch jobs with a matching runner, the
committed testbench and the campaign extraction in each job's netlist
closure), and optionally writes:

  trim.csv     one row per (VDD, process, temperature, code): fosc in Hz
  analysis.json  the per-point curves and verdicts, the cross-check against
               the `klt pex` campaign, and the provenance it was built from
  summary.md   the human-readable record

Per point it reports the trim range (f at 0x00 and 0xFF), whether the
ratified 48.000 MHz target lies inside it, every sampled bracket around the
target, and the nearest sampled code. Compare the mean Hz/code of each rising
bracket to the DR-0003 LSB (item-5 row 2). A bracket spanning multiple codes
leaves the individual step across the target unmeasured.

Usage:  python3 analyze.py sim/pvt-postlayout/results/<runid>-klt-trim \
            [--pex-report sim/pvt-postlayout/results/<runid>-klt-pex/rcosc_top.klt-pex.json]
Standard library only.  Exits 1 when a report is not the evidence it claims.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent.parent))
sys.path.insert(0, str(HERE.parent.parent / "pvt"))
from pvt_sweep import SPEC  # noqa: E402

TAGS = (("v30", 3.0), ("v33", 3.3), ("v36", 3.6))
PROCESS = ("tt", "ff", "ss")
TEMPS = (-40, 27, 85)
CODES = sorted(set(range(0x00, 0x100, 4)) | {0xFF, 0xA3})
PEX_CODE = 0xA3
TARGET_HZ = SPEC["f_target_hz"]
RANGE_LO_HZ = SPEC["trim_f_min_hz"]
RANGE_HI_HZ = SPEC["trim_f_max_hz"]
RATIFIED_LSB_HZ = (RANGE_HI_HZ - RANGE_LO_HZ) / 255  # DR-0003, item-5 row 2
PEX_TOLERANCE_PCT = 0.01


def finite(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def validate_netlist_closure(tag: str, environment: dict, problems: list[str]) -> tuple[str, dict]:
    bench = HERE / f"tb_{tag}.spice"
    includes = re.findall(r'^\.include "([^"]+)"$', bench.read_text(), re.MULTILINE)
    if len(includes) != 1:
        raise ValueError(f"{bench}: expected one extraction include")
    extraction = (bench.parent / includes[0]).resolve()
    extraction_path = extraction.relative_to(REPO_ROOT).as_posix()
    extraction_sha = sha256_of(extraction)
    expected_inputs = {
        bench.relative_to(REPO_ROOT).as_posix(): sha256_of(bench),
        extraction_path: extraction_sha,
    }
    closure = environment.get("netlist_closure") or []
    digests = {entry.get("path"): entry.get("sha256") for entry in closure if entry.get("scope") == "repo"}
    if digests != expected_inputs or len(closure) != len(expected_inputs):
        problems.append(f"{tag}: netlist closure differs from the committed testbench and included extraction {extraction_path}")
    # The worker stages the testbench with rewritten include paths. The
    # extraction itself must arrive byte-for-byte, even on the worker.
    worker_inputs = (environment.get("remote") or {}).get("runner_netlist_closure") or []
    if not any(entry.get("sha256") == extraction_sha for entry in worker_inputs):
        problems.append(f"{tag}: worker closure lacks the committed extraction digest")
    return extraction_path, digests


def load_report(path: Path, vdd: float, tag: str, problems: list[str]) -> dict:
    if not path.is_file():
        problems.append(f"{path}: report is missing")
        return {}
    report = json.loads(path.read_text())
    if report.get("status") != "pass":
        problems.append(f"{tag}: report status is {report.get('status')!r}")
    environment = report.get("environment") or {}
    remote = environment.get("remote") or {}
    pdk = ((remote.get("worker_environment") or {}).get("pdk") or {}).get("variant")
    if (
        not remote.get("job_id")
        or remote.get("state") != "done"
        or str(remote.get("exit_code")) != "0"
        or remote.get("runner_compatibility") != "match"
    ):
        problems.append(
            f"{tag}: not a clean batch job (job {remote.get('job_id')!r}, state "
            f"{remote.get('state')!r}, exit {remote.get('exit_code')!r}, "
            f"runner_compatibility {remote.get('runner_compatibility')!r})"
        )
    if pdk != "gf180mcuC":
        problems.append(f"{tag}: ran on PDK variant {pdk!r}, expected 'gf180mcuC'")
    expected = {
        (proc, temp, code)
        for proc in PROCESS
        for temp in TEMPS
        for code in CODES
    }
    seen: dict[tuple, float] = {}
    for corner in report.get("corners") or []:
        key = (
            corner.get("process"),
            corner.get("temperature_c"),
            (corner.get("params") or {}).get("code"),
        )
        fosc = [m for m in corner.get("measurements") or [] if m.get("name") == "fosc"]
        value = fosc[0].get("value") if len(fosc) == 1 and fosc[0].get("status") == "pass" else None
        if corner.get("status") != "pass" or not finite(value) or value <= 0 or key not in expected or key in seen:
            problems.append(
                f"{tag}: corner {corner.get('corner_id')!r} is not one finite passing fosc "
                f"(status {corner.get('status')!r}, fosc {value!r})"
            )
            continue
        seen[key] = float(value)
    missing = sorted(expected - set(seen))
    if missing:
        problems.append(f"{tag}: {len(missing)} grid points missing, first {missing[:3]}")
    extraction_path, digests = validate_netlist_closure(tag, environment, problems)
    runtimes = [c.get("runtime_s") for c in report.get("corners") or [] if finite(c.get("runtime_s"))]
    return {
        "vdd": vdd,
        "extraction": extraction_path,
        "job_id": remote.get("job_id"),
        "instance_type": remote.get("instance_type"),
        "runner_klt_version": remote.get("runner_klt_version"),
        "client_klt_version": remote.get("client_klt_version"),
        "engine_version": environment.get("engine_version"),
        "pdk_stamp": ((remote.get("worker_environment") or {}).get("pdk") or {}).get("stamp_text"),
        "closure": digests,
        "max_runtime_s": max(runtimes) if runtimes else None,
        "f": seen,
    }


def mhz(hz: float | None) -> str:
    return f"{hz / 1e6:.4f}" if hz else "n/a"


def exceeds_lsb(hz_per_code: float) -> bool:
    # Subtracting two MHz-scale frequencies can round an ideal LSB up by a few ulps.
    return hz_per_code > RATIFIED_LSB_HZ and not math.isclose(hz_per_code, RATIFIED_LSB_HZ, rel_tol=1e-12)


def point_verdict(curve: dict[int, float]) -> dict:
    codes = sorted(curve)
    f00, fff = curve[0x00], curve[0xFF]
    inside = f00 <= TARGET_HZ <= fff
    out = {
        "f_0x00_hz": f00,
        "f_0xFF_hz": fff,
        "range_ratio": fff / f00,
        "target_inside": inside,
        "target_crossings": [],
        "full_range_mean_hz_per_code": (fff - f00) / 255,
        "ratified_range_inside": f00 <= RANGE_LO_HZ and RANGE_HI_HZ <= fff,
        "ratified_range_low_gap_hz": f00 - RANGE_LO_HZ,
        "ratified_range_high_gap_hz": fff - RANGE_HI_HZ,
        "non_monotonic_steps": [],
    }
    for lo, hi in zip(codes, codes[1:]):
        if curve[hi] < curve[lo]:
            out["non_monotonic_steps"].append(
                {"from": lo, "to": hi, "step_pct": 100.0 * (curve[hi] / curve[lo] - 1.0)}
            )
        below_lo, below_hi = curve[lo] < TARGET_HZ, curve[hi] < TARGET_HZ
        if inside and below_lo != below_hi:
            # The staircase crosses the target between these two sampled codes.
            # A carry dip can cross it again (falling), so a point may have
            # several crossings; each is reported with its own signed step.
            out["target_crossings"].append(
                {
                    "code_lo": lo,
                    "code_hi": hi,
                    "f_lo_hz": curve[lo],
                    "f_hi_hz": curve[hi],
                    "codes_apart": hi - lo,
                    "direction": "rising" if curve[hi] > curve[lo] else "falling",
                    "span_mean_hz_per_code": (curve[hi] - curve[lo]) / (hi - lo),
                }
            )
    if inside:
        nearest = min(codes, key=lambda c: (abs(curve[c] - TARGET_HZ), c))
        out["nearest_code"] = nearest
        out["nearest_residual_pct"] = 100.0 * (curve[nearest] - TARGET_HZ) / TARGET_HZ
    return out


def crosscheck_pex(path: Path, points: list, extraction_sha: str) -> dict:
    """Compare the static-code campaign's extracted fosc to the trim sweep."""
    report = json.loads(path.read_text())
    if not isinstance(report, dict) or report.get("status") != "pass":
        raise ValueError(f"{path}: expected a passing klt pex report")
    extraction = report.get("extraction")
    if not isinstance(extraction, dict) or extraction.get("netlist_sha256") != extraction_sha:
        raise ValueError(f"{path}: PEX extraction digest differs from the trim extraction")

    # klt pex 0.10.0 records the numbers in delta, keyed by the request
    # stem, corner ID and measurement. Side-corner records carry status.
    expected = {
        (f"request_{tag}", f"{proc}/novdd/{temp}C"): (vdd, proc, temp)
        for tag, vdd in TAGS for proc in PROCESS for temp in TEMPS
    }
    rows = report.get("delta")
    if not isinstance(rows, list):
        raise ValueError(f"{path}: expected a list of PEX delta rows")
    frequencies = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"{path}: invalid PEX delta row")
        if row.get("measurement") != "fosc":
            continue
        key = (row.get("testbench"), row.get("corner_id"))
        if key not in expected or expected[key] in frequencies:
            raise ValueError(f"{path}: unexpected or duplicate PEX fosc at {key}")
        value = row.get("extracted_value")
        if row.get("status") != "pass" or row.get("extracted_status") != "pass" or not finite(value) or value <= 0:
            raise ValueError(f"{path}: invalid extracted fosc at {key}")
        frequencies[expected[key]] = value
    missing = set(expected.values()) - frequencies.keys()
    if missing:
        raise ValueError(f"{path}: missing PEX fosc at {sorted(missing)}")

    deltas = []
    for point in points:
        vdd, proc, temp = point["vdd_v"], point["process"], point["temp_c"]
        value = frequencies[vdd, proc, temp]
        trim = point["curve"][PEX_CODE]
        deltas.append({
            "vdd_v": vdd, "process": proc, "temp_c": temp,
            "pex_fosc_hz": value, "trim_fosc_hz": trim, "delta_pct": 100 * (trim - value) / value,
        })
    worst = max(deltas, key=lambda d: abs(d["delta_pct"]))
    difference = abs(worst["delta_pct"])
    if difference >= PEX_TOLERANCE_PCT:
        raise ValueError(
            f"{path}: PEX fosc disagrees at {worst['process']}, {worst['temp_c']} C, {worst['vdd_v']} V "
            f"(|delta| {difference:.6g}%, required < {PEX_TOLERANCE_PCT}%)"
        )
    return {
        "pex_report": path.as_posix(), "code": PEX_CODE, "points": len(deltas),
        "tolerance_pct": PEX_TOLERANCE_PCT, "max_abs_delta_pct": difference, "worst": worst, "deltas": deltas,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument(
        "--pex-report", type=Path, default=None,
        help="the klt pex report of the same extraction, for the 0xA3 cross-check",
    )
    output = ap.add_mutually_exclusive_group()
    output.add_argument("--write", action="store_true", help="write trim.csv, analysis.json and summary.md in the run")
    output.add_argument("--output-dir", type=Path, help="write those outputs separately when reanalyzing archived reports")
    ap.add_argument(
        "--allow-partial", action="store_true",
        help="analyze the VDD legs whose report exists and name the missing ones; every "
        "output is then labelled partial (the fleet admits one leg at a time)",
    )
    args = ap.parse_args()
    run = args.run_dir.resolve()
    problems: list[str] = []
    present = [(tag, vdd) for tag, vdd in TAGS if (run / tag / "report.json").is_file()]
    missing = [tag for tag, _ in TAGS if tag not in {t for t, _ in present}]
    if not present or (missing and not args.allow_partial):
        problems += [f"{run / tag / 'report.json'}: report is missing" for tag in missing]
    try:
        legs = [load_report(run / tag / "report.json", vdd, tag, problems) for tag, vdd in present]
    except (OSError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    if problems:
        for line in problems:
            print(f"FAIL: {line}", file=sys.stderr)
        return 1

    extraction = legs[0]["extraction"]
    extraction_sha = legs[0]["closure"][extraction]
    if any(leg["extraction"] != extraction for leg in legs):
        print("FAIL: committed testbenches include different extractions", file=sys.stderr)
        return 1

    points = []
    for leg in legs:
        for proc in PROCESS:
            for temp in TEMPS:
                curve = {code: leg["f"][(proc, temp, code)] for code in CODES}
                points.append(
                    {"vdd_v": leg["vdd"], "process": proc, "temp_c": temp, **point_verdict(curve), "curve": curve}
                )

    crosscheck = None
    if args.pex_report is not None:
        try:
            crosscheck = crosscheck_pex(args.pex_report, points, extraction_sha)
        except (OSError, ValueError) as exc:
            print(f"FAIL: {exc}", file=sys.stderr)
            return 1

    inside = [p for p in points if p["target_inside"]]
    ratified = [p for p in points if p["ratified_range_inside"]]
    rising = [x for p in inside for x in p["target_crossings"] if x["direction"] == "rising"]
    span_means = [x["span_mean_hz_per_code"] for x in rising]
    fastest = max(points, key=lambda p: p["f_0xFF_hz"])
    summary = {
        "ratified_lsb_hz": RATIFIED_LSB_HZ,
        "target_hz": TARGET_HZ,
        "points": len(points),
        "codes_per_point": len(CODES),
        "points_with_target_inside": len(inside),
        "points_with_ratified_range_inside": len(ratified),
        "min_f_0x00_hz": min(p["f_0x00_hz"] for p in points),
        "max_f_0xFF_hz": fastest["f_0xFF_hz"],
        "max_f_0xFF_point": {k: fastest[k] for k in ("vdd_v", "process", "temp_c")},
        "non_monotonic_points": sum(1 for p in points if p["non_monotonic_steps"]),
        "rising_crossings": len(rising),
        "rising_span_mean_hz_per_code_min": min(span_means, default=None),
        "rising_span_mean_hz_per_code_max": max(span_means, default=None),
        "rising_span_means_above_lsb": sum(exceeds_lsb(rate) for rate in span_means),
        "rising_brackets_with_unmeasured_step": sum(x["codes_apart"] > 1 for x in rising),
        "falling_crossings": sum(
            1 for p in inside for x in p["target_crossings"] if x["direction"] == "falling"
        ),
        "points_with_falling_crossing": sum(
            1 for p in inside if any(x["direction"] == "falling" for x in p["target_crossings"])
        ),
        "worst_nearest_residual_pct": max(
            inside, key=lambda p: abs(p["nearest_residual_pct"])
        )["nearest_residual_pct"] if inside else None,
    }
    analysis = {
        "run_dir": str(run.relative_to(REPO_ROOT) if run.is_relative_to(REPO_ROOT) else run),
        "extraction_sha256": extraction_sha,
        "extraction_path": extraction,
        "legs": [{k: v for k, v in leg.items() if k != "f"} for leg in legs],
        "codes": CODES,
        "summary": summary,
        "partial_missing_legs": missing,
        "crosscheck_0xA3_vs_klt_pex": crosscheck,
        "points": points,
    }
    print(json.dumps(summary, indent=2))
    if crosscheck:
        print(f"cross-check at 0xA3 vs klt pex: {crosscheck['points']} points, max |delta| {crosscheck['max_abs_delta_pct']:.5f} %")
    if args.write or args.output_dir:
        destination = args.output_dir or run
        destination.mkdir(parents=True, exist_ok=True)
        with (destination / "trim.csv").open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["vdd_v", "process", "temp_c", "code", "fosc_hz"])
            for p in points:
                for code in CODES:
                    w.writerow([f"{p['vdd_v']:g}", p["process"], p["temp_c"], code, f"{p['curve'][code]:.6e}"])
        (destination / "analysis.json").write_text(json.dumps(analysis, indent=2) + "\n")
        (destination / "summary.md").write_text(render(run, legs, analysis))
        print(f"wrote trim.csv, analysis.json, summary.md under {destination}")
    return 0


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render(run: Path, legs: list, analysis: dict) -> str:
    s = analysis["summary"]
    cross = analysis["crosscheck_0xA3_vs_klt_pex"]
    inside = [p for p in analysis["points"] if p["target_inside"]]
    lines = [
        f"# Post-layout trim sweep {run.name}",
        "",
        ("**PARTIAL RUN: the {} leg(s) have no report. "
         "The figures below cover {} of the 27 points.**".format(
             ", ".join(analysis["partial_missing_legs"]), len(analysis["points"]))
         if analysis["partial_missing_legs"] else "Complete run: all three VDD legs."),
        "",
        f"Reproduced from the fleet reports in `{analysis['run_dir']}` with "
        "`sim/pvt-postlayout/klt-trim/analyze.py` (issue #693).",
        "",
        f"Extraction: `{analysis['extraction_path']}` (sha256 `{analysis['extraction_sha256']}`), "
        "the client-side `klt pex` extraction of `layout/cells/rcosc_top.gds` written for the "
        "item-7 rerun of 2026-12-26 (issue #693). "
        "Substrate model `ideal-vsubs-to-vss`. Trim code swept through `.param code` "
        "(`corners.params`), 66 codes per point: every fourth code, `0xFF` and `0xA3`. "
        "`tran 200p 2400n`, fosc over rising edges 5..25 at VDD/2, the klt-pex bench's measurement.",
        "",
        "| VDD | batch job | instance | runner / client klt | ngspice | max unit runtime |",
        "|---|---|---|---|---|---|",
    ]
    for leg in legs:
        runtime = f"{leg['max_runtime_s']:.0f} s" if leg["max_runtime_s"] is not None else "n/a"
        lines.append(
            f"| {leg['vdd']:g} V | `{leg['job_id']}` | {leg['instance_type']} | "
            f"{leg['runner_klt_version']} / {leg['client_klt_version']} | {leg['engine_version']} | "
            f"{runtime} |"
        )
    lines += [
        "",
        f"Every job `done` with exit 0, `runner_compatibility: match`, worker PDK "
        f"`gf180mcuC` ({legs[0]['pdk_stamp']}); each job's netlist closure names the committed "
        "testbench and the extraction above. "
        f"{s['points']} points x {s['codes_per_point']} codes, every one a finite passing `fosc`.",
        "",
        "## Trim range per point (f at code 0x00 and 0xFF)",
        "",
        "| process | T (C) | VDD | f(0x00) MHz | f(0xFF) MHz | ratio | 48.000 MHz inside? | ratified 28.8-67.2 MHz inside? | endpoint span mean (kHz/code) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for p in sorted(analysis["points"], key=lambda p: (p["process"], p["temp_c"], p["vdd_v"])):
        lines.append(
            f"| `{p['process']}` | {p['temp_c']} | {p['vdd_v']:g} V | {mhz(p['f_0x00_hz'])} | "
            f"{mhz(p['f_0xFF_hz'])} | {p['range_ratio']:.3f} | {'**yes**' if p['target_inside'] else 'no'} | "
            f"{'yes' if p['ratified_range_inside'] else 'no'} | {p['full_range_mean_hz_per_code'] / 1000:.3f} |"
        )
    worst = s["max_f_0xFF_point"]
    lines += [
        "",
        f"- **Row 1 (output frequency 48.000 MHz)**: the target is inside the extracted trim range "
        f"at **{s['points_with_target_inside']} of {s['points']} points**. The highest code-0xFF "
        f"frequency is {mhz(s['max_f_0xFF_hz'])} MHz (`{worst['process']}` / {worst['temp_c']} C / "
        f"{worst['vdd_v']:g} V); f(0x00) runs {mhz(s['min_f_0x00_hz'])} to "
        f"{mhz(max(p['f_0x00_hz'] for p in analysis['points']))} MHz.",
        f"- **Row 2 (trim range +-40 %)**: the ratified 28.8-67.2 MHz window lies inside the realized "
        f"range at **{s['points_with_ratified_range_inside']} of {s['points']} points**.",
        f"- At {s['non_monotonic_points']} of {s['points']} points, at least one sampled pair "
        "decreases in frequency as the code rises.",
        "",
        "## Resolution at 48.000 MHz (points where the target is inside the range)",
        "",
        "For each bracket the signed span mean is the difference in Hz divided by the "
        "difference in codes. When the bracket spans several codes, the step at the individual "
        "transition across 48 MHz is unmeasured. Carry dips can produce multiple brackets at one point.",
        "",
        "| process | T (C) | VDD | target brackets (codes, span mean in kHz/code) | nearest sampled code | f MHz | residual |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in sorted(inside, key=lambda p: (p["process"], p["temp_c"], p["vdd_v"])):
        crossings = "; ".join(
            f"`0x{x['code_lo']:02X}`->`0x{x['code_hi']:02X}` {x['span_mean_hz_per_code'] / 1000:+.3f}"
            for x in p["target_crossings"]
        )
        lines.append(
            f"| `{p['process']}` | {p['temp_c']} | {p['vdd_v']:g} V | {crossings or 'none between sampled codes'} | "
            f"`0x{p['nearest_code']:02X}` | {mhz(p['curve'][p['nearest_code']])} | {p['nearest_residual_pct']:+.3f} % |"
        )
    if s["rising_crossings"]:
        lines += [
            "",
            f"- **Item-5 row 2 (trim resolution).** DR-0003 gives {RATIFIED_LSB_HZ / 1000:.3f} kHz/code "
            f"(38.4 MHz / 255, or {100 * RATIFIED_LSB_HZ / TARGET_HZ:.5f}% of nominal per code). "
            f"The rising span means range from {s['rising_span_mean_hz_per_code_min'] / 1000:.3f} to "
            f"{s['rising_span_mean_hz_per_code_max'] / 1000:.3f} kHz/code. "
            f"{s['rising_span_means_above_lsb']} of {s['rising_crossings']} span means exceed the ratified LSB. "
            f"The individual crossing step is unmeasured in {s['rising_brackets_with_unmeasured_step']} "
            f"of these {s['rising_crossings']} brackets.",
            f"- {s['falling_crossings']} falling brackets at {s['points_with_falling_crossing']} points.",
            f"- The worst residual of the nearest sampled code is {s['worst_nearest_residual_pct']:+.3f}%.",
        ]
    else:
        lines += ["", "The sampled curves contain no rising target bracket inside their endpoint ranges."]
    lines.append("")
    if cross:
        lines += [
            "## Cross-check against the `klt pex` campaign at code 0xA3",
            "",
            f"The same extraction at `0x{PEX_CODE:02X}` measured by the item-7 campaign's extracted "
            f"leg and by this bench's `corners.params` decode: {cross['points']} points, max "
            f"|delta| {cross['max_abs_delta_pct']:.5f} % "
            f"(`{cross['worst']['process']}` / {cross['worst']['temp_c']} C / {cross['worst']['vdd_v']:g} V). "
            f"All compared points agree within the {cross['tolerance_pct']}% cross-check tolerance.",
            "",
        ]
    lines += [
        "## Non-monotonic sampled steps",
        "",
        "Adjacent sampled codes where the frequency falls as the code rises (the carry dips):",
        "",
        "| step | points | delta |",
        "|---|---|---|",
    ]
    dips: dict[tuple[int, int], list[float]] = {}
    for p in analysis["points"]:
        for st in p["non_monotonic_steps"]:
            dips.setdefault((st["from"], st["to"]), []).append(st["step_pct"])
    for (lo, hi), deltas in sorted(dips.items()):
        lines.append(
            f"| `0x{lo:02X}` -> `0x{hi:02X}` | {len(deltas)} of {len(analysis['points'])} | "
            f"{min(deltas):+.3f} % to {max(deltas):+.3f} % |"
        )
    if not dips:
        lines.append("| (none) | 0 | |")
    lines += [
        "",
        "## What this does not cover",
        "",
        "The unsampled single-code transitions, the post-trim accuracy rows at "
        "other codes, Monte Carlo, Iq and startup. Re-centring the oscillator for the extracted "
        "shift is design work (sim/recentre, DR-0023) and is not this run's.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
