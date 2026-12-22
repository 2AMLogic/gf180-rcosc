#!/usr/bin/env python3
"""Offline tables for sim/row4-layout-gap runs (issue #612): reads `klt sim` reports, launches nothing, writes RUNDIR/table.md.
  tables.py stage RUNDIR [RUNDIR ...]   row 4 span per die present (27 C, 3.6-3.0 V) and the full error grid; subset of dies allowed
  tables.py calib RUNDIR                per-die frequency against trim code, 27 C / 3.3 V, code nearest 48 MHz
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "sim"))
from _module_loader import load_module  # noqa: E402

T = load_module("row4_w25r75_tables", REPO / "sim" / "row4-w25r75" / "tables.py", reuse=False)


def stage(run: Path) -> None:
    T.stage(run, allow_subset=True)


def calib(run: Path) -> None:
    new = T._freqs(T._reports(run, T.CALIB_RE), T.CALIB_RE)
    lines = ["| die | code -> f (MHz), 27 C / 3.3 V | nearest 48 MHz |", "|---|---|---|"]
    for proc in T.PROCS:
        codes = sorted(c for p, c in new if p == proc and new[(p, c)] is not None)
        if not codes:
            continue
        scan = " ".join(f"0x{c:02X} {T._mhz(new[(proc, c)])}" for c in codes)
        b = min(codes, key=lambda c: abs(new[(proc, c)] - T.TARGET_HZ))
        lines.append(f"| {proc} | {scan} | **0x{b:02X} {T._mhz(new[(proc, b)])} MHz** ({(new[(proc, b)] / T.TARGET_HZ - 1) * 100:+.2f} %) |")
    T._write(run, lines)


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("stage", "calib"):
        sys.exit(__doc__)
    for d in sys.argv[2:]:
        {"stage": stage, "calib": calib}[sys.argv[1]](Path(d))
