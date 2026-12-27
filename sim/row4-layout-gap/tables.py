#!/usr/bin/env python3
"""Offline tables for sim/row4-layout-gap runs (issue #612): reads `klt sim` reports, launches nothing, writes RUNDIR/table.md.
  tables.py stage RUNDIR [RUNDIR ...]   row 4 span per die present (27 C, 3.6-3.0 V) and the full error grid; subset of dies allowed
  tables.py calib RUNDIR                per-die frequency against trim code, 27 C / 3.3 V, code nearest 48 MHz; reads the static
                                        per-code requests and the `.param code` sweep of sim/row4-hres/gen_calib_sweep.py (issue #676)
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "sim"))
from _module_loader import load_module  # noqa: E402

T = load_module("row4_w25r75_tables", REPO / "sim" / "row4-w25r75" / "tables.py", reuse=False)


def stage(run: Path) -> None:
    T.stage(run, allow_subset=True)


def _sweep(run: Path) -> tuple[dict, list]:
    """`{(process, code): fosc}` measured and the `[(process, code)]` requested by a `.param code` sweep request."""
    freqs, requested = {}, []
    for p in run.glob("request_*.json"):
        if T.re.fullmatch(T.CALIB_RE, p.stem):
            continue
        corners = json.loads(p.read_text()).get("corners") or {}
        codes = (corners.get("params") or {}).get("code")
        if not codes:
            continue
        requested += [(x["name"], code) for x in corners.get("process", []) for code in codes]
        rep = run / "art" / p.stem / "report.json"
        if rep.is_file():
            for c in json.loads(rep.read_text())["corners"]:
                if (c.get("params") or {}).get("code") is not None:
                    freqs.setdefault((c["process"], c["params"]["code"]), T._fosc(c))
    return freqs, requested


def calib(run: Path) -> None:
    new = T._freqs(T._reports(run, T.CALIB_RE), T.CALIB_RE)
    sweep_freqs, sweep_requested = _sweep(run)
    for key, hz in sweep_freqs.items():
        new.setdefault(key, hz)
    requested = [(m.group(1), int(p.stem[-2:], 16)) for p in run.glob("request_*.json")
                 if (m := T.re.fullmatch(T.CALIB_RE, p.stem))] + sweep_requested
    requested = sorted(set(requested) | set(new))   # old report-only runs keep no request files
    if not requested:
        sys.exit(f"No calibration requests in {run}")
    lines = ["| die | code -> f (MHz), 27 C / 3.3 V | nearest 48 MHz |", "|---|---|---|"]
    for proc in T.PROCS:
        codes = sorted(c for p, c in requested if p == proc)
        if not codes:
            continue
        scan = " ".join(f"0x{c:02X} {T._mhz(new.get((proc, c)))}" for c in codes)
        got = {c: new[(proc, c)] for c in codes if new.get((proc, c)) is not None}
        if not got:
            lines.append(f"| {proc} | {scan} | no measurement |")
            continue
        b = min(got, key=lambda c: abs(got[c] - T.TARGET_HZ))
        lines.append(f"| {proc} | {scan} | **0x{b:02X} {T._mhz(got[b])} MHz** ({(got[b] / T.TARGET_HZ - 1) * 100:+.2f} %) |")
    T._write(run, lines)


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("stage", "calib"):
        sys.exit(__doc__)
    for d in sys.argv[2:]:
        {"stage": stage, "calib": calib}[sys.argv[1]](Path(d))
