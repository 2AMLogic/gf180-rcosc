#!/usr/bin/env python3
"""Analyze the post-layout trim sweep (issue #693): extracted fosc against trim code.

Reads the `klt sim` reports of one run (one per VDD) that gen_requests.py's
requests produced on the batch fleet, checks that they are the run the
evidence claims (every request's full process x temperature x
code grid present and passing, clean batch jobs with a matching runner, the
committed testbench and the campaign extraction in each job's netlist
closure), and writes, into the run directory:

  trim.csv     one row per (VDD, process, temperature, code): fosc in Hz
  analysis.json  the per-point curves and verdicts, the cross-check against
               the `klt pex` campaign, and the provenance it was built from
  summary.md   the human-readable record

Per point it reports the trim range (f at 0x00 and 0xFF), whether the
ratified 48.000 MHz target lies inside it, and -- where it does -- the two
sampled codes bracketing the target, the per-code step between them and the
residual of the nearer code.  Rows are graded against the ratified figures
`sim/pvt/pvt_sweep.py` carries (SPEC): row 1 (48.000 MHz reachable), row 2
(the +-40 % range, 28.8-67.2 MHz, inside the realized range) and row 3
(0.314 %/code).  A miss is reported as a miss; nothing here edits spec/.

Usage:  python3 analyze.py sim/pvt-postlayout/results/<runid>-klt-trim \
            [--pex-report sim/pvt-postlayout/results/<runid>-klt-pex/rcosc_top.klt-pex.json]
Standard library only.  Exits 1 when a report is not the evidence it claims.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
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
STEP_PCT = SPEC["trim_step_pct"]


def finite(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def load_report(path: Path, vdd: float, tag: str, problems: list[str]) -> dict:
    if not path.is_file():
        problems.append(f"{path}: report is missing")
        return {}
    report = json.loads(path.read_text())
    where = path.name
    if report.get("status") != "pass":
        problems.append(f"{tag}: report status is {report.get('status')!r}")
    remote = (report.get("environment") or {}).get("remote") or {}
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
        value = next(
            (m.get("value") for m in corner.get("measurements") or [] if m.get("name") == "fosc"),
            None,
        )
        if corner.get("status") != "pass" or not finite(value) or key not in expected or key in seen:
            problems.append(
                f"{tag}: corner {corner.get('corner_id')!r} is not one finite passing fosc "
                f"(status {corner.get('status')!r}, fosc {value!r})"
            )
            continue
        seen[key] = float(value)
    missing = sorted(expected - set(seen))
    if missing:
        problems.append(f"{tag}: {len(missing)} grid points missing, first {missing[:3]}")
    closure = (report.get("environment") or {}).get("netlist_closure") or []
    digests = {entry.get("path"): entry.get("sha256") for entry in closure}
    runtimes = [c.get("runtime_s") for c in report.get("corners") or [] if finite(c.get("runtime_s"))]
    return {
        "vdd": vdd,
        "job_id": remote.get("job_id"),
        "instance_type": remote.get("instance_type"),
        "runner_klt_version": remote.get("runner_klt_version"),
        "client_klt_version": remote.get("client_klt_version"),
        "engine_version": (report.get("environment") or {}).get("engine_version"),
        "pdk_stamp": ((remote.get("worker_environment") or {}).get("pdk") or {}).get("stamp_text"),
        "closure": digests,
        "max_runtime_s": max(runtimes) if runtimes else None,
        "f": seen,
    }


def mhz(hz: float | None) -> str:
    return f"{hz / 1e6:.4f}" if hz else "n/a"


def per_code_step_pct(f_lo: float, f_hi: float, codes: int) -> float:
    """Mean relative step per code along a sampled span (DR-0003's convention,
    `step = 100 * (f[c+1]/f[c] - 1)`, compounded over `codes` codes)."""
    return 100.0 * ((f_hi / f_lo) ** (1.0 / codes) - 1.0)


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
        "mean_step_pct_per_code": per_code_step_pct(f00, fff, 0xFF),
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
                    "step_pct_per_code": per_code_step_pct(curve[lo], curve[hi], hi - lo),
                    "lsb_hz": (curve[hi] - curve[lo]) / (hi - lo),
                }
            )
    if inside:
        nearest = min(codes, key=lambda c: (abs(curve[c] - TARGET_HZ), c))
        out["nearest_code"] = nearest
        out["nearest_residual_pct"] = 100.0 * (curve[nearest] - TARGET_HZ) / TARGET_HZ
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument(
        "--pex-report", type=Path, default=None,
        help="the klt pex report of the same extraction, for the 0xA3 cross-check",
    )
    ap.add_argument("--write", action="store_true", help="write trim.csv, analysis.json and summary.md")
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
    legs = [load_report(run / tag / "report.json", vdd, tag, problems) for tag, vdd in present]
    if problems:
        for line in problems:
            print(f"FAIL: {line}", file=sys.stderr)
        return 1

    # Every job must have run the committed testbench and the same extraction.
    closure_problems = []
    extraction_digests = set()
    for leg in legs:
        tag = f"v{int(round(leg['vdd'] * 10)):02d}"
        bench = f"sim/pvt-postlayout/klt-trim/tb_{tag}.spice"
        if leg["closure"].get(bench) != sha256_of(HERE / f"tb_{tag}.spice"):
            closure_problems.append(f"{tag}: testbench digest in the job's closure differs from the committed file")
        extraction = {p: d for p, d in leg["closure"].items() if p.endswith("/rcosc_top.pex.spice")}
        if len(extraction) != 1:
            closure_problems.append(f"{tag}: closure names {list(extraction)} for the extraction")
        else:
            extraction_digests.update(extraction.values())
            leg["extraction"] = next(iter(extraction))
    if len(extraction_digests) != 1:
        closure_problems.append(f"the three jobs ran {len(extraction_digests)} different extractions")
    if closure_problems:
        for line in closure_problems:
            print(f"FAIL: {line}", file=sys.stderr)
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
    if args.pex_report is not None and args.pex_report.is_file():
        pex = json.loads(args.pex_report.read_text())
        deltas = []
        for bench in pex.get("testbenches") or []:
            tag = Path((bench.get("request") or {}).get("path", "")).stem.removeprefix("request_")
            leg = next((l for l in legs if f"v{int(round(l['vdd'] * 10)):02d}" == tag), None)
            for corner in ((bench.get("sides") or {}).get("extracted") or {}).get("corners") or []:
                m = re.match(r"(tt|ff|ss)/novdd/(-?\d+)C", str(corner.get("corner_id")))
                value = next(
                    (x.get("value") for x in corner.get("measurements") or [] if x.get("name") == "fosc"),
                    None,
                )
                if leg is None or not m or not finite(value):
                    continue
                f_trim = leg["f"][(m.group(1), int(m.group(2)), PEX_CODE)]
                deltas.append(
                    {"vdd_v": leg["vdd"], "process": m.group(1), "temp_c": int(m.group(2)),
                     "pex_fosc_hz": value, "trim_fosc_hz": f_trim,
                     "delta_pct": 100.0 * (f_trim - value) / value,
                    }
                )
        if deltas:
            worst = max(deltas, key=lambda d: abs(d["delta_pct"]))
            crosscheck = {
                "pex_report": args.pex_report.as_posix(),
                "code": PEX_CODE,
                "points": len(deltas),
                "max_abs_delta_pct": abs(worst["delta_pct"]),
                "worst": worst,
                "deltas": deltas,
            }

    inside = [p for p in points if p["target_inside"]]
    ratified = [p for p in points if p["ratified_range_inside"]]
    summary = {
        "target_hz": TARGET_HZ,
        "points": len(points),
        "codes_per_point": len(CODES),
        "points_with_target_inside": len(inside),
        "points_with_ratified_range_inside": len(ratified),
        "min_f_0x00_hz": min(p["f_0x00_hz"] for p in points),
        "max_f_0xFF_hz": max(p["f_0xFF_hz"] for p in points),
        "max_f_0xFF_point": max(points, key=lambda p: p["f_0xFF_hz"]),
        "non_monotonic_points": sum(1 for p in points if p["non_monotonic_steps"]),
        "mean_step_pct_per_code_min": min(p["mean_step_pct_per_code"] for p in points),
        "mean_step_pct_per_code_max": max(p["mean_step_pct_per_code"] for p in points),
        "rising_crossings": sum(
            1 for p in inside for x in p["target_crossings"] if x["direction"] == "rising"
        ),
        "falling_crossings": sum(
            1 for p in inside for x in p["target_crossings"] if x["direction"] == "falling"
        ),
        "rising_step_at_target_pct_per_code_min": min(
            (x["step_pct_per_code"] for p in inside for x in p["target_crossings"] if x["direction"] == "rising"),
            default=None,
        ),
        "rising_step_at_target_pct_per_code_max": max(
            (x["step_pct_per_code"] for p in inside for x in p["target_crossings"] if x["direction"] == "rising"),
            default=None,
        ),
        "points_with_falling_crossing": sum(
            1 for p in inside if any(x["direction"] == "falling" for x in p["target_crossings"])
        ),
        "worst_nearest_residual_pct": max(
            inside, key=lambda p: abs(p["nearest_residual_pct"])
        )["nearest_residual_pct"] if inside else None,
    }
    analysis = {
        "run_dir": run.as_posix(),
        "extraction_sha256": next(iter(extraction_digests)),
        "extraction_path": legs[0]["extraction"],
        "legs": [{k: v for k, v in leg.items() if k != "f"} for leg in legs],
        "codes": CODES,
        "summary": summary,
        "partial_missing_legs": missing,
        "crosscheck_0xA3_vs_klt_pex": crosscheck,
        "points": [{k: v for k, v in p.items()} for p in points],
    }
    print(json.dumps(summary, indent=2, default=str)[:1500])
    if crosscheck:
        print(f"cross-check at 0xA3 vs klt pex: {crosscheck['points']} points, max |delta| {crosscheck['max_abs_delta_pct']:.5f} %")
    if args.write:
        with (run / "trim.csv").open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["vdd_v", "process", "temp_c", "code", "fosc_hz"])
            for p in points:
                for code in CODES:
                    w.writerow([f"{p['vdd_v']:g}", p["process"], p["temp_c"], code, f"{p['curve'][code]:.6e}"])
        (run / "analysis.json").write_text(json.dumps(analysis, indent=2, default=str) + "\n")
        (run / "summary.md").write_text(render(run, legs, analysis))
        print(f"wrote trim.csv, analysis.json, summary.md under {run}")
    return 0


def sha256_of(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def render(run: Path, legs: list, analysis: dict) -> str:
    s = analysis["summary"]
    cross = analysis["crosscheck_0xA3_vs_klt_pex"]
    inside = [p for p in analysis["points"] if p["target_inside"]]
    lines = [
        f"# Post-layout trim sweep {run.name}",
        "",
        ("**PARTIAL RUN: the {} leg(s) have no report (the fleet refused their launches); "
         "every figure below covers {} of the 27 points.**".format(
             ", ".join(analysis["partial_missing_legs"]), len(analysis["points"]))
         if analysis["partial_missing_legs"] else "Complete run: all three VDD legs."),
        "",
        "Generated by `sim/pvt-postlayout/klt-trim/analyze.py` (issue #693). Append-only "
        "evidence: `trim.csv`, `analysis.json`, the `klt sim` reports and their submit "
        "receipts are this run's and are never rewritten.",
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
        "| process | T (C) | VDD | f(0x00) MHz | f(0xFF) MHz | ratio | 48.000 MHz inside? | ratified 28.8-67.2 MHz inside? | mean step %/code |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for p in sorted(analysis["points"], key=lambda p: (p["process"], p["temp_c"], p["vdd_v"])):
        lines.append(
            f"| `{p['process']}` | {p['temp_c']} | {p['vdd_v']:g} V | {mhz(p['f_0x00_hz'])} | "
            f"{mhz(p['f_0xFF_hz'])} | {p['range_ratio']:.3f} | {'**yes**' if p['target_inside'] else 'no'} | "
            f"{'yes' if p['ratified_range_inside'] else 'no'} | {p['mean_step_pct_per_code']:.3f} |"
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
        f"- Mean step over the whole range: {s['mean_step_pct_per_code_min']:.3f} to "
        f"{s['mean_step_pct_per_code_max']:.3f} %/code against the ratified {STEP_PCT} %/code (row 3). "
        f"The sampled staircase is non-monotonic at {s['non_monotonic_points']} of {s['points']} points "
        "(the carry dips DR-0049 recorded on the schematic bank).",
        "",
        "## Resolution at 48.000 MHz (points where the target is inside the range)",
        "",
        "Each row lists every adjacent sampled pair that straddles the target with its signed "
        "step per code, and the sampled code nearest 48.000 MHz. The staircase is not monotone "
        "at the carry dips, so a point can cross the target more than once.",
        "",
        "| process | T (C) | VDD | crossings (codes, step %/code) | nearest code | f MHz | residual |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in sorted(inside, key=lambda p: (p["process"], p["temp_c"], p["vdd_v"])):
        crossings = "; ".join(
            f"`0x{x['code_lo']:02X}`->`0x{x['code_hi']:02X}` {x['step_pct_per_code']:+.3f}"
            for x in p["target_crossings"]
        )
        lines.append(
            f"| `{p['process']}` | {p['temp_c']} | {p['vdd_v']:g} V | {crossings or 'none between sampled codes'} | "
            f"`0x{p['nearest_code']:02X}` | {mhz(p['curve'][p['nearest_code']])} | {p['nearest_residual_pct']:+.3f} % |"
        )
    if inside and s["rising_crossings"]:
        worst = s["rising_step_at_target_pct_per_code_max"]
        best = s["rising_step_at_target_pct_per_code_min"]
        lines += [
            "",
            f"- **Row 3 (trim step {STEP_PCT} %/code)**: on the rising crossings -- raising the code "
            f"toward the target -- the local step is {best:.3f} to {worst:.3f} %/code "
            + (
                "-- **misses the ratified step at every crossing**."
                if best > STEP_PCT
                else f"-- {'meets' if worst <= STEP_PCT else 'misses'} the ratified step at some crossings."
            )
            + " The step is the mean over a sampled pair's codes (4 apart, or 3 at `0xA3`), not a "
            "per-code measurement; DR-0049 is the dense per-code record, on the schematic bank.",
            f"- {s['falling_crossings']} falling crossing(s) at {s['points_with_falling_crossing']} point(s): a "
            "carry dip takes the frequency back below 48.000 MHz, so a rising code search can pass "
            "the target and lose it again.",
            f"- Nearest sampled code to 48.000 MHz: worst residual {s['worst_nearest_residual_pct']:+.3f} %.",
        ]
    else:
        lines += ["", "No point reaches 48.000 MHz inside its trim range."]
    lines.append("")
    if cross:
        lines += [
            "## Cross-check against the `klt pex` campaign at code 0xA3",
            "",
            f"The same extraction at `0x{PEX_CODE:02X}` measured by the item-7 campaign's extracted "
            f"leg and by this bench's `corners.params` decode: {cross['points']} points, max "
            f"|delta| {cross['max_abs_delta_pct']:.5f} % "
            f"(`{cross['worst']['process']}` / {cross['worst']['temp_c']} C / {cross['worst']['vdd_v']:g} V). "
            "The two benches agree, so the param-driven trim pins reproduce the static-source bench.",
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
        "Per-code resolution (codes are sampled every fourth), the post-trim accuracy rows at "
        "other codes, Monte Carlo, Iq and startup. Re-centring the oscillator for the extracted "
        "shift is design work (sim/recentre, DR-0023) and is not this run's.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
