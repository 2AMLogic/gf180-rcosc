#!/usr/bin/env python3
"""Tables for the sim/row4-w25r75 request sets on the extraction of the rebuilt layout (issue #337). Offline: reads `klt sim` reports, launches
nothing, and writes `<RUNDIR>/table.md`.

  tables.py calib CALIBDIR     per-die frequency against trim code (27 C / 3.3 V), with the November row45-rerun values for comparison.
                               Exits nonzero if a requested die needs a wider or finer interior scan to resolve 48 MHz.
  tables.py stage STAGEDIR     error against the same die's 3.3 V / 27 C frequency, percent; the 27 C (3.6 - 3.0 V) span is the row 4 figure,
                               ff 85 C / 3.0 V (+8.8 limit) and ff -40 C (-10.8 limit) the row 5 figures (DR-0043's table)
  tables.py iq IQDIR           running Iq (uA) per code and die over 3.0 / 3.3 / 3.6 V x -40 / 27 / 85 C; the per-die row 8 reading uses each
                               die at its own calibrated code (codes read from the calib table named by --calib)
"""
import json
import math
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RERUN = REPO / "sim" / "row45-rerun" / "results"
BASE_ENDS = RERUN / "20261113T064105Z-ends-extracted-l07"
BASE_STAGE = RERUN / "20261112T203500Z-stage-extracted-l07"
PROCS = ("tt", "ff", "ss")
VDDS = (3.0, 3.3, 3.6)
TEMPS = (-40.0, 27.0, 85.0)
TARGET_HZ = 48.0e6
ROW4_LIMIT_PT = 4.9
ROW5_LIMITS_PT = {"hot": 8.8, "cold": -10.8}
CALIB_RE = r"request_(tt|ff|ss)_c[0-9A-F]{2}"
IQ_RE = r"request_c[0-9A-F]{2}_v\d+"


def _reports(run: Path, stem_re: str) -> dict:
    """`{request stem: report}` for every `<stem>/report.json` directly under `run` or its `art/` whose stem matches `stem_re`."""
    out = {}
    for p in sorted(list(run.glob("*/report.json")) + list(run.glob("art/*/report.json"))):
        if re.fullmatch(stem_re, p.parent.name):
            out[p.parent.name] = json.loads(p.read_text())
    return out


def _fosc(corner: dict, name: str = "fosc"):
    return next((m["value"] for m in corner["measurements"] if m["name"] == name), None)


def _write(run: Path, lines: list[str]) -> None:
    text = "\n".join(lines) + "\n"
    (run / "table.md").write_text(text)
    print(text, end="")


def _freqs(reports: dict, stem_re: str) -> dict:
    """`{(process, code): fosc}` from single-corner calibration reports (`request_<proc>_c<HEX>`)."""
    out = {}
    for stem, r in reports.items():
        m = re.fullmatch(stem_re, stem)
        if m and r["corners"]:
            out[(m.group(1), int(stem[-2:], 16))] = _fosc(r["corners"][0])
    return out


def _mhz(x):
    return "-" if x is None else f"{x / 1e6:.3f}"


def _brackets_target(measured: dict[int, float]) -> bool:
    """A trim carry can cross the target again. Resolve every observed crossing to one code step."""
    if TARGET_HZ in measured.values():
        return True
    codes = sorted(measured)
    crossings = [(a, b) for a, b in zip(codes, codes[1:])
                 if (measured[a] < TARGET_HZ) != (measured[b] < TARGET_HZ)]
    return bool(crossings) and all(b == a + 1 for a, b in crossings)


def calib(run: Path) -> None:
    new = _freqs(_reports(run, CALIB_RE), CALIB_RE)
    requested = [(m.group(1), int(p.stem[-2:], 16)) for p in run.glob("request_*.json")
                 if (m := re.fullmatch(CALIB_RE, p.stem))]
    if not requested:
        sys.exit(f"No calibration requests in {run}")
    base = _freqs(_reports(BASE_ENDS, CALIB_RE), CALIB_RE)
    base_ref = {}
    for proc in PROCS:
        r = _reports(BASE_STAGE, rf"request_{proc}_v33").get(f"request_{proc}_v33")
        base_ref[proc] = next((_fosc(c) for c in r["corners"] if c["temperature_c"] == 27.0), None)
    base_code = {"tt": 0xA4, "ff": 0x4F, "ss": 0xD4}  # DR-0043's per-die codes

    unresolved = []
    lines = ["| die | code -> f (MHz), 27 C / 3.3 V | nearest measured to 48 MHz | DR-0043 reference |", "|---|---|---|---|"]
    for proc in PROCS:
        requested_codes = sorted(c for p, c in requested if p == proc)
        if not requested_codes:
            lines.append(f"| {proc} | no requests | - | - |")
            continue
        codes = [c for c in requested_codes if c not in (0x00, 0xFF)]
        scan = " ".join(f"0x{c:02X} {_mhz(new.get((proc, c)))}" for c in codes)
        measured = {c: hz for c in codes if (hz := new.get((proc, c))) is not None and math.isfinite(hz)}
        nonmono = [f"0x{a:02X}->0x{b:02X}" for a, b in zip(codes, codes[1:])
                   if a in measured and b in measured and measured[b] <= measured[a]]
        note = f" (dips: {', '.join(nonmono)})" if nonmono else ""
        if len(measured) < len(codes):
            note += f" (no result: {len(codes) - len(measured)} of {len(codes)})"
        if _brackets_target(measured):
            code = min(measured, key=lambda c: abs(measured[c] - TARGET_HZ))
            hz = measured[code]
            choice = f"**0x{code:02X} {_mhz(hz)} MHz** ({(hz / TARGET_HZ - 1) * 100:+.2f} %)"
        else:
            choice = "extend or refine the interior scan around 48 MHz"
            unresolved.append(proc)
        lines.append(f"| {proc} | {scan}{note} | {choice} | 0x{base_code[proc]:02X} {_mhz(base_ref[proc])} MHz |")
    lines += ["", "Trim ends in MHz, relative to the November row45-rerun extraction", "",
              "| die | 0x00 this run | 0x00 November | 0xFF this run | 0xFF November |", "|---|---|---|---|---|"]
    for proc in PROCS:
        cells = []
        for end in (0x00, 0xFF):
            a, b = new.get((proc, end)), base.get((proc, end))
            cells.append(_mhz(a) + (f" ({(a / b - 1) * 100:+.2f} %)" if a is not None and b else ""))
            cells.append(_mhz(b))
        lines.append(f"| {proc} | " + " | ".join(cells) + " |")
    _write(run, lines)
    if unresolved:
        sys.exit(f"48 MHz calibration unresolved for {', '.join(unresolved)}. See {run / 'table.md'}")


def stage(run: Path, *, allow_subset: bool = False) -> None:
    """Reports every die in `PROCS`, or with `allow_subset` the dies that have at least one stage report under `run`.
    A reported die needs its whole grid, the 3.3 V / 27 C reference included: a missing cell raises `KeyError`."""
    f = {}
    included = []
    for proc in PROCS:
        r = _reports(run, rf"request_{proc}_v\d+")
        if r or not allow_subset:
            included.append(proc)
        for stem, rep in r.items():
            v = int(stem.rsplit("_v", 1)[1]) / 10
            for c in rep["corners"]:
                f[(proc, v, c["temperature_c"])] = _fosc(c)
    lines = ["| die | T C | 3.0 V | 3.3 V | 3.6 V | span (3.6-3.0) |", "|---|---|---|---|---|---|"]
    spans = {}
    for proc in included:
        ref = f[(proc, 3.3, 27.0)]
        lines.append(f"| {proc} | ref f(3.3 V, 27 C) = {ref / 1e6:.3f} MHz | | | | |")
        for t in TEMPS:
            e = [100 * (f[(proc, v, t)] / ref - 1) for v in VDDS]
            lines.append(f"| {proc} | {t:g} | {e[0]:+.2f} | {e[1]:+.2f} | {e[2]:+.2f} | {e[2] - e[0]:.2f} |")
            if t == 27.0:
                spans[proc] = e[2] - e[0]
    footer = f"Row 4 span at 27 C (limit {ROW4_LIMIT_PT} pt): " + ", ".join(
        f"{proc} {span:.2f}" for proc, span in spans.items()
    )
    if "ff" in spans:
        ff_ref = f[("ff", 3.3, 27.0)]
        ff_hot = 100 * (f[("ff", 3.0, 85.0)] / ff_ref - 1)
        ff_cold = 100 * (f[("ff", 3.0, -40.0)] / ff_ref - 1)
        footer += (f"; ff 85 C / 3.0 V {ff_hot:+.2f} pt (limit {ROW5_LIMITS_PT['hot']:+})"
                   f"; ff -40 C / 3.0 V {ff_cold:+.2f} pt (limit {ROW5_LIMITS_PT['cold']})")
    if not allow_subset:
        footer += "."
    lines += ["", footer]
    _write(run, lines)


def iq(run: Path, calib_dir: Path) -> None:
    codes = {}
    for line in (calib_dir / "table.md").read_text().splitlines():
        m = re.match(r"\| (tt|ff|ss) \| .*?\*\*0x([0-9A-F]{2}) ", line)
        if m:
            codes[m.group(1)] = int(m.group(2), 16)
    vals = {}
    for stem, rep in _reports(run, IQ_RE).items():
        m = re.fullmatch(r"request_c([0-9A-F]{2})_v(\d+)", stem)
        for c in rep["corners"]:
            q = _fosc(c, "iq_run")
            vals[(int(m.group(1), 16), int(m.group(2)) / 10, c["process"], c["temperature_c"])] = None if q is None else q * 1e6
    lines = ["| code | die | Iq min..max (uA) over 3.0/3.3/3.6 V x -40/27/85 C | 3.3 V 27 C | cells >= 500 uA |", "|---|---|---|---|---|"]
    for code in sorted({k[0] for k in vals}):
        for proc in PROCS:
            cells = [v for k, v in vals.items() if k[0] == code and k[2] == proc and v is not None]
            tag = " (calibrated code)" if codes.get(proc) == code else ""
            over = sorted(f"{k[1]:g} V {k[3]:g} C {v:.1f}" for k, v in vals.items() if k[0] == code and k[2] == proc and v is not None and v >= 500)
            lines.append(f"| 0x{code:02X} | {proc}{tag} | {min(cells):.1f}..{max(cells):.1f} (n={len(cells)}) | "
                         f"{vals[(code, 3.3, proc, 27.0)]:.1f} | {len(over)}{(':' + '; '.join(over)) if over else ''} |")
    _write(run, lines)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] in ("calib", "stage"):
        globals()[sys.argv[1]](Path(sys.argv[2]).resolve())
    elif len(sys.argv) >= 4 and sys.argv[1] == "iq" and "--calib" in sys.argv:
        iq(Path(sys.argv[2]).resolve(), Path(sys.argv[sys.argv.index("--calib") + 1]).resolve())
    else:
        sys.exit(__doc__)
