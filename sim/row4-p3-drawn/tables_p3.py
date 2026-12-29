#!/usr/bin/env python3
"""Row 4 on the drawn DR-0023 ladder: frequencies, the span, and the signed errors from 48 MHz with their limits (issue #633).

sim/row4-layout-gap/tables.py `stage` reports every cell against the die's own 3.3 V / 27 C frequency, so its span cannot see a
calibration that lands off 48 MHz. This table reads the same reports and writes, per die, the measured frequencies at 27 C over
3.0 / 3.3 / 3.6 V, the signed endpoint difference and the measured range (limit 4.9 pt), and the signed errors at all three
supplies against the 48 MHz window of -2.9 % / +2.0 %. It also reports the row 5 figures, hashes and batch receipts.
Offline: reads `klt sim` reports, launches nothing.

Usage: python3 -I tables_p3.py BUILD_DIR CALIB_DIR STAGE_DIR OUTDIR [--bisect-probes DIR]
Each optional directory supplements the scan for a DR-0032 bisection replay. Without it, selection is within the supplied scan.
"""
import argparse
import hashlib
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harness.bench import trim_pin_sources  # noqa: E402

PROCS = ("tt", "ff", "ss")
VDDS = (3.0, 3.3, 3.6)
TEMPS = (-40.0, 27.0, 85.0)
TARGET_HZ = 48_000_000
SPAN_LIMIT_PT = Decimal("4.9")
ERR_LO_PCT, ERR_HI_PCT = Decimal("-2.9"), Decimal("2.0")
WINDOW_LO_HZ = TARGET_HZ * (1 + ERR_LO_PCT / 100)
WINDOW_HI_HZ = TARGET_HZ * (1 + ERR_HI_PCT / 100)
ROW5_LIMITS_PCT = {"ff_hot_30": 8.8, "ff_cold_30": -10.8}
CALIB_RE = r"request_(tt|ff|ss)_c[0-9A-F]{2}"
STAGE_RE = r"request_(tt|ff|ss)_v(\d+)"


def _load(path: Path) -> dict:
    d = json.loads(path.read_text(), parse_float=Decimal)
    if d.get("status") != "pass" or d.get("refused") or d.get("synthetic"):
        raise SystemExit(f"{path}: report status {d.get('status')!r} is not a clean pass")
    if not (d.get("environment") or {}).get("remote"):
        raise SystemExit(f"{path}: not executed on the batch fleet (environment.remote missing)")
    return d


def _fosc(corner: dict, name: str = "fosc"):
    ms = [m for m in corner.get("measurements") or [] if m.get("name") == name]
    return ms[0]["value"] if len(ms) == 1 and ms[0].get("status") == "pass" else None


def _report(run: Path, stem: str) -> Path:
    for directory in (run / stem, run / "art" / stem):
        if (directory / "report.json").is_file():
            return directory / "report.json"
    raise SystemExit(f"{stem}: no batch report in {run}")


def verify_bench(req: Path, report: dict, code: int, supply: float, dut_hash: str) -> None:
    """Bind the source cards to the executed bench and the candidate extraction."""
    bench = req.parent / json.loads(req.read_text())["netlist"]
    raw = bench.read_bytes()
    env = report["environment"]
    digest = hashlib.sha256(raw).hexdigest()
    closure = {entry["sha256"] for entry in env["netlist_closure"]}
    if digest != env["netlist_sha256"] or not {dut_hash, digest} <= closure:
        raise SystemExit(f"{req.stem}: bench or DUT does not match report provenance")

    # Compare the active supply and trim sources, including their pins. A stale
    # comment or request filename cannot relabel a measurement at another code.
    cards = [line.lower().split() for line in raw.decode().splitlines()]
    sources = [card for card in cards if card and re.fullmatch(r"vdd|vt[0-7]", card[0])]
    expected = [f"VDD vdd 0 DC {supply:g}", *trim_pin_sources(code, supply)]
    if sorted(sources) != sorted(line.lower().split() for line in expected):
        raise SystemExit(f"{req.stem}: expected trim 0x{code:02X} at {supply:g} V in the executed bench")


def verify_receipt(report_path: Path, report: dict, dut_hash: str) -> dict:
    """The receipt beside the selected report must be that report's own completed job."""
    path = report_path.with_name("batch-receipt.json")
    if not path.is_file():
        raise SystemExit(f"{report_path}: no batch receipt beside the report")
    r = json.loads(path.read_text())
    env = report["environment"]
    remote = env["remote"]
    closure = {entry["sha256"] for entry in r.get("netlist_closure") or []}
    checks = {"job_id": bool(r.get("job_id")) and r["job_id"] == remote.get("job_id"),
              "state": r.get("state") == remote.get("state") == "done",
              "unit_count": r.get("unit_count") == len(report["corners"]),
              "netlist_sha256": r.get("netlist_sha256") == env["netlist_sha256"],
              "netlist_closure": dut_hash in closure and closure <= {e["sha256"] for e in env["netlist_closure"]}}
    bad = [name for name, ok in checks.items() if not ok]
    if bad:
        raise SystemExit(f"{path}: receipt does not match its report ({', '.join(bad)})")
    return r


def _engine_identity(report: dict) -> tuple[str, str | None]:
    env = report["environment"]
    digest = (env.get("engine_build") or {}).get("binary_sha256")
    return env.get("engine_version") or "unknown", digest or None


def calib(run: Path, dut_hash: str) -> tuple[dict, set[tuple[str, str | None]]]:
    """`{(process, code): Hz}` at 27 C / 3.3 V and the engine builds behind them."""
    out, engines = {}, set()
    for req in sorted(run.glob("request_*.json")):
        m = re.fullmatch(CALIB_RE, req.stem)
        if not m:
            continue
        path = _report(run, req.stem)
        d = _load(path)
        code = int(req.stem[-2:], 16)
        verify_bench(req, d, code, 3.3, dut_hash)
        verify_receipt(path, d, dut_hash)
        c, = d["corners"]
        if c["process"] != m.group(1) or c["temperature_c"] != 27.0 or c["status"] != "pass":
            raise SystemExit(f"{req.stem}: corner {c['process']}/{c['temperature_c']}/{c['status']}")
        f = _fosc(c)
        if f is None:
            raise SystemExit(f"{req.stem}: no passing fosc")
        out[(m.group(1), code)] = float(f)
        engines.add(_engine_identity(d))
    return out, engines


def bisect_code(scan: dict, proc: str) -> tuple[int, list[int]]:
    """Replay sim/mc-groundwork/calib_control.py on measured nominal-die probes."""
    low, high = -1, 256
    trace = []
    while high - low > 1:
        mid = (low + high) // 2
        if (proc, mid) not in scan:
            raise SystemExit(f"{proc}: DR-0032 bisection needs a probe at 0x{mid:02X}")
        trace.append(mid)
        if scan[proc, mid] < TARGET_HZ:
            low = mid
        else:
            high = mid
    bracket = [c for c in (low, high) if 0 <= c <= 255]
    return min(bracket, key=lambda c: abs(scan[proc, c] - TARGET_HZ)), trace


def stage(run: Path, selected: dict, dut_hash: str) -> tuple[dict, set[tuple[str, str | None]], dict]:
    """`{(process, vdd, temp): Hz}`, the engine builds, and `{(process, vdd): receipt}`."""
    out, engines, receipts = {}, set(), {}
    for req in sorted(run.glob("request_*.json")):
        m = re.fullmatch(STAGE_RE, req.stem)
        if not m:
            continue
        path = _report(run, req.stem)
        d = _load(path)
        proc, v = m.group(1), int(m.group(2)) / 10
        verify_bench(req, d, selected[proc], v, dut_hash)
        for c in d["corners"]:
            if c["process"] != proc or c["status"] != "pass":
                raise SystemExit(f"{req.stem}: corner {c['process']}/{c['status']}")
            f = _fosc(c)
            if f is None:
                raise SystemExit(f"{req.stem} {c['temperature_c']} C: no passing fosc")
            out[(proc, v, c["temperature_c"])] = f
        engines.add(_engine_identity(d))
        receipts[(proc, v)] = verify_receipt(path, d, dut_hash)
    return out, engines, receipts


def analyse(build: Path, calib_dir: Path, stage_dir: Path, bisect_dirs: tuple[Path, ...] = ()) -> dict:
    b = json.loads((build / "build.json").read_text())
    dut = Path(b["dut"])
    dut_hash = b["hashes"][dut.name]
    scan, eng_c = calib(calib_dir, dut_hash)
    traces = {}
    selected = {}
    for run in bisect_dirs:
        extra, engines = calib(run, dut_hash)
        for key in extra.keys() & scan.keys():
            if scan[key] != extra[key]:
                raise SystemExit(f"conflicting calibration measurements at {key}")
        scan.update(extra)
        eng_c.update(engines)
    if bisect_dirs:
        for proc in PROCS:
            selected[proc], traces[proc] = bisect_code(scan, proc)
    else:
        for proc in PROCS:
            candidates = (code for p, code in scan if p == proc)
            selected[proc] = min(candidates, key=lambda c: (abs(scan[proc, c] - TARGET_HZ), c))
    f, eng_s, receipts = stage(stage_dir, selected, dut_hash)
    dies = {}
    for proc in PROCS:
        codes = sorted(c for p, c in scan if p == proc)
        code = selected[proc]
        hz = {v: Decimal(f[(proc, v, 27.0)]) for v in VDDS}
        ref = hz[3.3]
        cells = {f"{v:g} V": {f"{t:g} C": float(f[(proc, v, t)]) for t in TEMPS} for v in VDDS}
        err_cal = {v: float(100 * (freq - ref) / ref) for v, freq in hz.items()}
        err_48 = {v: float(100 * (freq - TARGET_HZ) / TARGET_HZ) for v, freq in hz.items()}
        span_hz = hz[3.6] - hz[3.0]
        width_hz = max(hz.values()) - min(hz.values())
        # Compare the margins in Hz so exact equality to any limit passes.
        span_margin_hz = SPAN_LIMIT_PT * ref / 100 - width_hz
        window_margins_hz = {f"{v:.1f}": min(freq - WINDOW_LO_HZ, WINDOW_HI_HZ - freq) for v, freq in hz.items()}
        margins = {"span_pt": float(100 * span_margin_hz / ref),
                   **{v: float(100 * margin / TARGET_HZ) for v, margin in window_margins_hz.items()}}
        calibration_hz = float(ref)
        dies[proc] = {"code": code, "code_hex": f"0x{code:02X}", "scan": {f"0x{c:02X}": scan[(proc, c)] for c in codes},
                      "calibration_mhz": calibration_hz / 1e6, "calibration_error_pct": err_48[3.3],
                      "cells_hz": cells, "error_vs_calibration_pct": {f"{v:g}": err_cal[v] for v in VDDS},
                      "error_vs_48mhz_pct": {f"{v:g}": err_48[v] for v in VDDS}, "span_pt": float(100 * span_hz / ref),
                      "width_pt": float(100 * width_hz / ref), "span_fits": span_margin_hz >= 0,
                      "window_fits": {v: margin >= 0 for v, margin in window_margins_hz.items()},
                      "margin_pt": margins,
                      "row5_pct": {"ff_85C_3.0V": 100 * (float(f[(proc, 3.0, 85.0)]) / calibration_hz - 1),
                                   "ff_-40C_3.0V": 100 * (float(f[(proc, 3.0, -40.0)]) / calibration_hz - 1)}}
    engines = eng_c | eng_s
    digests = {digest for _, digest in engines}
    return {"kind": "row4-p3-drawn-row4", "target_hz": float(TARGET_HZ), "span_limit_pt": float(SPAN_LIMIT_PT),
            "error_limits_pct": [float(ERR_LO_PCT), float(ERR_HI_PCT)],
            "selection": "DR-0032 bisection" if traces else "nearest in supplied scan", "bisection_trace": traces,
            "dies": dies, "engine_versions": sorted({version for version, _ in engines}),
            "engine_binary_hashes": sorted(digests - {None}), "one_engine": len(digests) == 1 and None not in digests,
            "dut": {"path": str(dut), "sha256": dut_hash, "in_every_stage_closure": True},
            "gds_sha256": b["hashes"]["rcosc_top.gds"], "trim_bank_gds_sha256": b["hashes"]["rcosc_trim_bank.gds"],
            "pex_sha256": b["hashes"]["pex/rcosc_top.pex.spice"],
            "lengths": b["lengths"], "drc": b["drc"], "lvs": b["lvs"], "erc": b["erc"],
            "stage_receipts": {f"{p}_{v:g}V": {k: r.get(k) for k in ("job_id", "state", "unit_count", "launched_at", "completed_at", "netlist_sha256")}
                               for (p, v), r in sorted(receipts.items())}}


def write(out: Path, r: dict) -> None:
    out.mkdir(parents=True, exist_ok=False)
    (out / "row4.json").write_text(json.dumps(r, indent=2) + "\n")
    lo, hi = r["error_limits_pct"]
    L = ["# Row 4 on the drawn DR-0023 ladder (27 C, codes held across supply)", "",
         "Signed difference = 100 x (f(3.6 V) - f(3.0 V)) / f(3.3 V, 27 C) on each die's calibration frequency. Width = the "
         f"same ratio over the largest minus the smallest of the three supplies; the {r['span_limit_pt']} pt limit applies to "
         f"the width. Signed error = 100 x (f / 48 MHz - 1) on a fixed 48 MHz; every supply must lie within {lo:+.1f} % / "
         f"{hi:+.1f} %.", "",
         "| die | code | 3.0 V: MHz, err-48, margin | 3.3 V: MHz, err-48, margin | 3.6 V: MHz, err-48, margin | "
         f"signed 3.6-3.0 (pt) | width pt (limit {r['span_limit_pt']}) | span | window at 3.0 / 3.3 / 3.6 V |",
         "|---|---|---|---|---|---|---|---|---|"]
    for p in PROCS:
        d = r["dies"][p]
        e, m = d["error_vs_48mhz_pct"], d["margin_pt"]
        cells = [f"{d['cells_hz'][f'{v:g} V']['27 C'] / 1e6:.4f}, {e[f'{v:g}']:+.2f} %, {m[f'{v:.1f}']:+.2f} pt" for v in VDDS]
        window = ", ".join(f"{v:.1f} V {'ok' if d['window_fits'][f'{v:.1f}'] else 'MISS'}" for v in VDDS)
        L.append(f"| {p} | {d['code_hex']} | " + " | ".join(cells) + f" | {d['span_pt']:+.2f} | {d['width_pt']:.2f} | "
                 f"{'fits' if d['span_fits'] else 'MISS'} | {window} |")
    L += ["", f"Positive margin is inside the limit. Each die holds its code across supply and temperature. Code selection at "
          f"27 C / 3.3 V: {r['selection']}.", "", "## Full grid, MHz and error from each die's calibration frequency", ""]
    for p in PROCS:
        d = r["dies"][p]
        if p in r["bisection_trace"]:
            L.append(f"DR-0032 {p} probe order: " + ", ".join(f"0x{c:02X}" for c in r["bisection_trace"][p]) + ".")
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
          f"- Engine: ngspice {', '.join(r['engine_versions'])} ({'one build' if r['one_engine'] else 'multiple or unverified builds'}); every unit a "
          "`klt sim` batch submission (`--backend batch --wait-for-capacity 600`).",
          f"- Simulated netlist `{r['dut']['path']}`: sha256 `{r['dut']['sha256']}`, in every stage report's netlist closure: "
          f"{r['dut']['in_every_stage_closure']}.",
          f"- `rcosc_top.gds` sha256 `{r['gds_sha256']}`; `rcosc_trim_bank.gds` `{r['trim_bank_gds_sha256']}`; raw extraction `{r['pex_sha256']}`.",
          "- Ladder lengths (um), schematic / extracted: " + "; ".join(f"{x['name'][1:]} {x['schematic_um']} / {x['extracted_um']}" for x in r["lengths"]) + ".",
          f"- Pinned deck: DRC {', '.join(f'{k} {v}' for k, v in r['drc'].items())}; LVS {', '.join(f'{k} {v}' for k, v in r['lvs'].items())}; "
          f"supply ERC findings {r['erc']['supply_findings']} (floating-gate {r['erc']['floating_gate_findings']}, the disclosed artifact).", "",
          "| stage unit | batch job | state | units | launched | completed |", "|---|---|---|---|---|---|"]
    L += [f"| {k} | {v['job_id']} | {v['state']} | {v['unit_count']} | {v['launched_at']} | {v['completed_at']} |" for k, v in r["stage_receipts"].items()]
    (out / "row4.md").write_text("\n".join(L) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("build", "calib", "stage", "out"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--bisect-probes", type=Path, action="append", default=[])
    args = parser.parse_args()
    out = args.out
    r = analyse(args.build, args.calib, args.stage, tuple(args.bisect_probes))
    write(out, r)
    print((out / "row4.md").read_text())
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
