#!/usr/bin/env python3
"""Row 4 on the drawn DR-0023 ladder: frequencies, the span, and the SIGNED errors from 48 MHz with their limits (issue #633).

sim/row4-layout-gap/tables.py `stage` reports every cell against the die's own 3.3 V / 27 C frequency, so its span cannot see a
calibration that lands off 48 MHz. This table reads the same reports and writes, per die, the measured frequencies at 27 C over
3.0 / 3.3 / 3.6 V, the row 4 span (3.6 V - 3.0 V, on the calibration frequency, limit 4.9 pt), each endpoint's signed error from a
fixed 48 MHz against -2.9 % / +2.0 %, and the row 5 figures; then the hashes and the batch receipts the measurement stands on.
Offline: reads `klt sim` reports, launches nothing.

Usage: python3 -I tables_p3.py BUILD_DIR CALIB_DIR STAGE_DIR OUTDIR     writes OUTDIR/row4.md and OUTDIR/row4.json (new dir only)
"""
import hashlib
import json
import re
import sys
from pathlib import Path

PROCS = ("tt", "ff", "ss")
VDDS = (3.0, 3.3, 3.6)
TEMPS = (-40.0, 27.0, 85.0)
TARGET_HZ = 48.0e6
SPAN_LIMIT_PT = 4.9
ERR_LIMITS_PCT = {3.0: -2.9, 3.6: 2.0}  # signed error from 48 MHz at 27 C: low-supply / high-supply
ROW5_LIMITS_PCT = {"ff_hot_30": 8.8, "ff_cold_30": -10.8}
CALIB_RE = r"request_(tt|ff|ss)_c[0-9A-F]{2}"
STAGE_RE = r"request_(tt|ff|ss)_v(\d+)"


def _load(path: Path) -> dict:
    d = json.loads(path.read_text())
    if d.get("status") != "pass" or d.get("refused") or d.get("synthetic"):
        raise SystemExit(f"{path}: report status {d.get('status')!r} is not a clean pass")
    if not (d.get("environment") or {}).get("remote"):
        raise SystemExit(f"{path}: not executed on the batch fleet (environment.remote missing)")
    return d


def _fosc(corner: dict, name: str = "fosc"):
    ms = [m for m in corner.get("measurements") or [] if m.get("name") == name]
    return ms[0]["value"] if len(ms) == 1 and ms[0].get("status") == "pass" else None


def _report(run: Path, stem: str) -> Path:
    return next(p for p in (run / stem / "report.json", run / "art" / stem / "report.json") if p.is_file())


def calib(run: Path) -> dict:
    """`{(process, code): MHz}` at 27 C / 3.3 V and the engine builds behind them."""
    out, engines = {}, set()
    for req in sorted(run.glob("request_*.json")):
        m = re.fullmatch(CALIB_RE, req.stem)
        if not m:
            continue
        d = _load(_report(run, req.stem))
        c = d["corners"][0]
        if c["process"] != m.group(1) or c["temperature_c"] != 27.0 or c["status"] != "pass":
            raise SystemExit(f"{req.stem}: corner {c['process']}/{c['temperature_c']}/{c['status']}")
        f = _fosc(c)
        if f is None:
            raise SystemExit(f"{req.stem}: no passing fosc")
        out[(m.group(1), int(req.stem[-2:], 16))] = f
        engines.add(d["environment"].get("engine_version"))
    return out, sorted(engines)


def stage(run: Path) -> tuple[dict, set, dict]:
    """`{(process, vdd, temp): Hz}`, the engine builds, and `{(process, vdd): receipt}`."""
    out, engines, receipts = {}, set(), {}
    for req in sorted(run.glob("request_*.json")):
        m = re.fullmatch(STAGE_RE, req.stem)
        if not m:
            continue
        d = _load(_report(run, req.stem))
        proc, v = m.group(1), int(m.group(2)) / 10
        for c in d["corners"]:
            if c["process"] != proc or c["status"] != "pass":
                raise SystemExit(f"{req.stem}: corner {c['process']}/{c['status']}")
            f = _fosc(c)
            if f is None:
                raise SystemExit(f"{req.stem} {c['temperature_c']} C: no passing fosc")
            out[(proc, v, c["temperature_c"])] = f
        engines.add(d["environment"].get("engine_version"))
        rc = next((p for p in (run / req.stem / "batch-receipt.json", run / "art" / req.stem / "batch-receipt.json") if p.is_file()), None)
        receipts[(proc, v)] = json.loads(rc.read_text()) if rc else None
    return out, sorted(engines), receipts


def analyse(build: Path, calib_dir: Path, stage_dir: Path) -> dict:
    b = json.loads((build / "build.json").read_text())
    scan, eng_c = calib(calib_dir)
    f, eng_s, receipts = stage(stage_dir)
    dies = {}
    for proc in PROCS:
        codes = sorted(c for p, c in scan if p == proc)
        code = min(codes, key=lambda c: (abs(scan[(proc, c)] - TARGET_HZ), c))
        ref = f[(proc, 3.3, 27.0)]
        cells = {f"{v:g} V": {f"{t:g} C": f[(proc, v, t)] for t in TEMPS} for v in VDDS}
        err_cal = {v: 100 * (f[(proc, v, 27.0)] / ref - 1) for v in VDDS}
        err_48 = {v: 100 * (f[(proc, v, 27.0)] / TARGET_HZ - 1) for v in VDDS}
        span = err_cal[3.6] - err_cal[3.0]
        # margin = limit minus reading on the side that binds: positive is inside the window
        margins = {"span_pt": SPAN_LIMIT_PT - span,
                   "3.0": err_48[3.0] - ERR_LIMITS_PCT[3.0],   # must stay at or above the lower limit
                   "3.6": ERR_LIMITS_PCT[3.6] - err_48[3.6]}   # must stay at or below the upper limit
        dies[proc] = {"code": code, "code_hex": f"0x{code:02X}", "scan": {f"0x{c:02X}": scan[(proc, c)] for c in codes},
                      "calibration_mhz": ref / 1e6, "calibration_error_pct": err_48[3.3],
                      "cells_hz": cells, "error_vs_calibration_pct": {f"{v:g}": err_cal[v] for v in VDDS},
                      "error_vs_48mhz_pct": {f"{v:g}": err_48[v] for v in VDDS}, "span_pt": span,
                      "span_fits": span <= SPAN_LIMIT_PT,
                      "endpoint_fits": {"3.0": err_48[3.0] >= ERR_LIMITS_PCT[3.0], "3.6": err_48[3.6] <= ERR_LIMITS_PCT[3.6]},
                      "margin_pt": margins,
                      "row5_pct": {"ff_85C_3.0V": 100 * (f[(proc, 3.0, 85.0)] / ref - 1), "ff_-40C_3.0V": 100 * (f[(proc, 3.0, -40.0)] / ref - 1)}}
    dut = Path(b["dut"])
    dut_hash = b["hashes"][dut.name]
    closure_ok = all(any(x.get("sha256") == dut_hash for x in (_load(_report(stage_dir, rf"request_{p}_v{int(v * 10):d}"))["environment"].get("netlist_closure") or []))
                     for p in PROCS for v in VDDS)
    return {"kind": "row4-p3-drawn-row4", "target_hz": TARGET_HZ, "span_limit_pt": SPAN_LIMIT_PT, "error_limits_pct": ERR_LIMITS_PCT,
            "dies": dies, "engine_versions": sorted(set(eng_c) | set(eng_s)), "one_engine": len(set(eng_c) | set(eng_s)) == 1,
            "dut": {"path": str(dut), "sha256": dut_hash, "in_every_stage_closure": closure_ok},
            "gds_sha256": b["hashes"]["rcosc_top.gds"], "trim_bank_gds_sha256": b["hashes"]["rcosc_trim_bank.gds"],
            "pex_sha256": b["hashes"]["pex/rcosc_top.pex.spice"],
            "lengths": b["lengths"], "drc": b["drc"], "lvs": b["lvs"], "erc": b["erc"],
            "stage_receipts": {f"{p}_{v:g}V": {k: r.get(k) for k in ("job_id", "state", "unit_count", "launched_at", "completed_at", "netlist_sha256")}
                               for (p, v), r in sorted(receipts.items())}}


def write(out: Path, r: dict) -> None:
    out.mkdir(parents=True, exist_ok=False)
    (out / "row4.json").write_text(json.dumps(r, indent=2) + "\n")
    L = ["# Row 4 on the drawn DR-0023 ladder (27 C, codes held across supply)", "",
         "Span = 100 x (f(3.6 V) - f(3.0 V)) / f(3.3 V, 27 C) on each die's calibration frequency, limit "
         f"{r['span_limit_pt']} pt. Signed error = 100 x (f / 48 MHz - 1) on a fixed 48 MHz, limits "
         f"{r['error_limits_pct'][3.0]:+.1f} % / {r['error_limits_pct'][3.6]:+.1f} %.", "",
         "| die | code | f(3.3 V) MHz | 3.0 V: MHz, err-48, margin | 3.6 V: MHz, err-48, margin | span pt (limit 4.9) | span | endpoints |",
         "|---|---|---|---|---|---|---|---|"]
    for p in PROCS:
        d = r["dies"][p]
        e, m = d["error_vs_48mhz_pct"], d["margin_pt"]
        L.append(f"| {p} | {d['code_hex']} | {d['calibration_mhz']:.3f} ({d['calibration_error_pct']:+.2f} %) | "
                 f"{d['cells_hz']['3 V']['27 C'] / 1e6:.4f}, {e['3']:+.2f} %, {m['3.0']:+.2f} pt | "
                 f"{d['cells_hz']['3.6 V']['27 C'] / 1e6:.4f}, {e['3.6']:+.2f} %, {m['3.6']:+.2f} pt | "
                 f"{d['span_pt']:.2f} | {'fits' if d['span_fits'] else 'MISS'} | "
                 f"3.0 V {'ok' if d['endpoint_fits']['3.0'] else 'MISS'}, 3.6 V {'ok' if d['endpoint_fits']['3.6'] else 'MISS'} |")
    L += ["", "Margin is limit minus reading: positive is inside. Each die keeps its calibration code (nearest 48 MHz at 27 C / 3.3 V) "
          "throughout; no per-corner trim.", "", "## Full grid, MHz and error from each die's calibration frequency", ""]
    for p in PROCS:
        d = r["dies"][p]
        L += [f"**{p}, {d['code_hex']}** (scan at 27 C / 3.3 V: " + ", ".join(f"{c} {v / 1e6:.3f}" for c, v in d["scan"].items()) + ")", "",
              "| T C | 3.0 V | 3.3 V | 3.6 V | span (3.6-3.0) |", "|---|---|---|---|---|"]
        for t in TEMPS:
            cell = [d["cells_hz"][f"{v:g} V"][f"{t:g} C"] for v in VDDS]
            e = [100 * (x / d["cells_hz"]["3.3 V"]["27 C"] - 1) for x in cell]
            L.append(f"| {t:g} | {cell[0] / 1e6:.4f} ({e[0]:+.2f} %) | {cell[1] / 1e6:.4f} ({e[1]:+.2f} %) | {cell[2] / 1e6:.4f} ({e[2]:+.2f} %) | {e[2] - e[0]:.2f} |")
        L.append("")
    ff = r["dies"]["ff"]["row5_pct"]
    L += ["Row 5 (against the calibration frequency): `ff` 85 C / 3.0 V "
          f"{ff['ff_85C_3.0V']:+.2f} pt (limit +{ROW5_LIMITS_PCT['ff_hot_30']}), `ff` -40 C / 3.0 V {ff['ff_-40C_3.0V']:+.2f} pt "
          f"(limit {ROW5_LIMITS_PCT['ff_cold_30']}).", "",
          "## Provenance", "",
          f"- Engine: ngspice {', '.join(r['engine_versions'])} on every report ({'one build' if r['one_engine'] else 'MIXED'}); every unit a "
          "`klt sim` batch submission (`--backend batch --wait-for-capacity 600`).",
          f"- Simulated netlist `{r['dut']['path']}`: sha256 `{r['dut']['sha256']}`, in every stage report's netlist closure: "
          f"{r['dut']['in_every_stage_closure']}.",
          f"- `rcosc_top.gds` sha256 `{r['gds_sha256']}`; `rcosc_trim_bank.gds` `{r['trim_bank_gds_sha256']}`; raw extraction `{r['pex_sha256']}`.",
          "- Ladder lengths (um), schematic / extracted: " + "; ".join(f"{x['name'][1:]} {x['schematic_um']} / {x['extracted_um']}" for x in r["lengths"]) + ".",
          f"- Geometry: DRC {', '.join(f'{k} {v}' for k, v in r['drc'].items())}; LVS {', '.join(f'{k} {v}' for k, v in r['lvs'].items())}; "
          f"supply ERC findings {r['erc']['supply_findings']} (floating-gate {r['erc']['floating_gate_findings']}, the disclosed artifact).", "",
          "| stage unit | batch job | state | units | launched | completed |", "|---|---|---|---|---|---|"]
    L += [f"| {k} | {v['job_id']} | {v['state']} | {v['unit_count']} | {v['launched_at']} | {v['completed_at']} |" for k, v in r["stage_receipts"].items()]
    (out / "row4.md").write_text("\n".join(L) + "\n")


def main() -> None:
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    build, c, s, out = (Path(x).resolve() for x in sys.argv[1:])
    r = analyse(build, c, s)
    write(out, r)
    print((out / "row4.md").read_text())
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
