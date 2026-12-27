#!/usr/bin/env python3
"""Rows 1-4 summary for an as-drawn sim/row4-hres run directory (issue #676). Offline: reads the `klt sim`
batch-set envelopes (`<set>/art/<request stem>/report.json`), launches nothing, writes `<RUN>/summary.md`.

  summarize.py RUNDIR [--codes tt=0xNN,ff=0xNN,ss=0xNN]

  calib*/  row 1: per-die scan at 27 C / 3.3 V, the nearest measured code to 48 MHz and every adjacent bracket
  stage/   row 4: each die's held code at 27 C over 3.0 / 3.3 / 3.6 V, signed margins to -2.9 % / +2.0 % (48 MHz
           reference) and the 3.6 - 3.0 V span against 4.9 pt of each die's own 3.3 V frequency
  item5/   rows 2 / 3 at 27 C / 3.3 V: tt trim ends (28.8 / 67.2 MHz), the signed adjacent-code step at the tt
           calibration code (0.314 %/code) and the 0x80 spread over seven processes relative to tt (+/-35 %)

Every calib* directory of the run is merged, so an extended scan is read beside the first one. Ratified limits
are quoted from the README target-spec table and never relaxed; a missing or non-finite measurement is reported
as `-` and fails the row it is needed for.
"""
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PROCS = ("tt", "ff", "ss")
ALL_PROCS = ("tt", "ff", "ss", "fs", "sf", "rc_f", "rc_s")
VDDS = (3.0, 3.3, 3.6)
TARGET_HZ = 48.0e6
ROW2_LO, ROW2_HI = 28.8e6, 67.2e6
ROW2_STEP_PCT = 0.314
ROW3_PCT = 35.0
ROW4_LO, ROW4_HI = -2.9, 2.0
ROW4_SPAN_PT = 4.9
CALIB_RE = r"request_(tt|ff|ss)_c[0-9A-F]{2}"
CALIB_SWEEP_RE = r"request_[a-z][a-z0-9-]*"
#: prepare_dut.py's output for this extraction, the value sim/row4-hres/README.md records
EXPECTED_DECK = "454c5002332353cbd3123c1af14fc726512ce3cb43b0145a5f5735e6614a1498"
STAGE_RE = r"request_(tt|ff|ss)_v\d+"
ITEM5_RE = r"request_c[0-9a-f]{2}_v\d+"


def reports(d: Path, stem_re: str) -> dict:
    """`{request stem: envelope}` for every `art/<stem>/report.json` under `d` whose stem matches `stem_re`."""
    out = {}
    for p in sorted(d.glob("art/*/report.json")):
        if re.fullmatch(stem_re, p.parent.name):
            out[p.parent.name] = json.loads(p.read_text())
    return out


def fosc(corner: dict, name: str = "fosc"):
    v = next((m["value"] for m in corner["measurements"] if m["name"] == name), None)
    return v if v is not None and math.isfinite(v) else None


def mhz(x):
    return "-" if x is None else f"{x / 1e6:.3f}"


def pct(f, ref=TARGET_HZ):
    return None if f is None or ref is None else (f / ref - 1) * 100.0


def signed(x, fmt="{:+.2f}"):
    return "-" if x is None else fmt.format(x)


def verdict(ok):
    return "n/a" if ok is None else ("pass" if ok else "**FAIL**")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def job_table(envs: dict) -> list[str]:
    lines = ["| request | job | instance | runner / client klt | status |", "|---|---|---|---|---|"]
    for stem, r in envs.items():
        rem = (r.get("environment") or {}).get("remote") or {}
        lines.append(f"| `{stem}` | `{rem.get('job_id', '-')}` | {rem.get('instance_type', '-')} | "
                     f"{rem.get('runner_klt_version', '-')} / {rem.get('client_klt_version', '-')} | {r.get('status')} |")
    return lines


def calib(run: Path) -> tuple[dict, list[str], dict, dict]:
    """`{(proc, code): fosc}`, the row 1 table lines, `{proc: nearest code}` and the envelopes over every calib*
    directory. Both bench forms are read: the static per-code requests (`request_<proc>_c<HEX>`, one corner) and the
    `.param code` sweep of gen_calib_sweep.py (one request, one corner per die and code)."""
    new, envs, form = {}, {}, {}
    for d in sorted(run.glob("calib*")):
        if not d.is_dir():
            continue
        envs.update(reports(d, CALIB_RE))
        envs.update(reports(d, CALIB_SWEEP_RE))
    for stem, r in envs.items():
        m = re.fullmatch(CALIB_RE, stem)
        if m and r["corners"]:
            new[(m.group(1), int(stem[-2:], 16))] = fosc(r["corners"][0])
            form[(m.group(1), int(stem[-2:], 16))] = stem
        else:
            for c in r["corners"]:
                if (c.get("params") or {}).get("code") is not None:
                    key = (c["process"], c["params"]["code"])
                    new[key] = fosc(c)
                    form[key] = stem
    lines = ["| die | code -> f (MHz) (err from 48 MHz), 27 C / 3.3 V | nearest measured to 48 MHz | adjacent brackets of 48 MHz | resolution |",
             "|---|---|---|---|---|"]
    nearest = {}
    for proc in PROCS:
        codes = sorted(c for p, c in new if p == proc)
        if not codes:
            lines.append(f"| {proc} | no measurements | - | - | - |")
            continue
        measured = {c: new[(proc, c)] for c in codes}
        scan = " ".join(f"0x{c:02X} {mhz(measured[c])} ({signed(pct(measured[c]))})" for c in codes)
        got = {c: f for c, f in measured.items() if f is not None}
        brackets = [(a, b) for a, b in zip(codes, codes[1:]) if b == a + 1 and a in got and b in got
                    and (got[a] < TARGET_HZ) != (got[b] < TARGET_HZ)]
        exact = [c for c, f in got.items() if f == TARGET_HZ]
        if got:
            code = min(got, key=lambda c: abs(got[c] - TARGET_HZ))
            nearest[proc] = code
            near = f"**0x{code:02X} {mhz(got[code])} MHz** ({signed(pct(got[code]))} %)"
        else:
            near = "-"
        br = "; ".join(f"0x{a:02X} {mhz(got[a])} ({signed(pct(got[a]))} %) -> 0x{b:02X} {mhz(got[b])} ({signed(pct(got[b]))} %)"
                       for a, b in brackets) or "-"
        missing = [c for c in codes if measured[c] is None]
        note = f"{len(brackets)} adjacent bracket(s)" if brackets else ("exact hit" if exact else "**unresolved: extend the scan**")
        if missing:
            note += f"; no result for {', '.join(f'0x{c:02X}' for c in missing)}"
        lines.append(f"| {proc} | {scan} | {near} | {br} | {note} |")
    return new, lines, nearest, envs


def held_codes(run: Path, cli: dict | None) -> dict:
    """The code each stage bench holds, read from its testbench header (the `--codes` override must agree)."""
    out = {}
    for proc in PROCS:
        tb = run / "stage" / f"tb_{proc}_v33.spice"
        m = re.search(rf"{proc} code 0x([0-9A-F]{{2}})", tb.read_text().splitlines()[0]) if tb.is_file() else None
        if m:
            out[proc] = int(m.group(1), 16)
    if cli:
        for proc, code in cli.items():
            if proc in out and out[proc] != code:
                sys.exit(f"--codes {proc}=0x{code:02X} disagrees with the stage bench (0x{out[proc]:02X})")
            out[proc] = code
    return out


def row4_cells(proc: str, code: int, fs: dict) -> tuple[list[str], float | None, float | None, float | None, bool | None]:
    """The row 4 table cells of one die at 27 C: the three supply cells, the span, its two ends and the verdict."""
    cells = []
    for v in VDDS:
        e = pct(fs[v])
        cells.append(f"{mhz(fs[v])}, {signed(e)}, {signed(None if e is None else e - ROW4_LO)} / "
                     f"{signed(None if e is None else ROW4_HI - e)}")
    e_lo, e_hi = pct(fs[3.0], fs[3.3]), pct(fs[3.6], fs[3.3])
    span = None if e_lo is None or e_hi is None else e_hi - e_lo
    inside = [pct(x) for x in fs.values()]
    ok = None if any(x is None for x in inside) or span is None else \
        all(ROW4_LO <= x <= ROW4_HI for x in inside) and span <= ROW4_SPAN_PT
    return cells, span, e_lo, e_hi, ok


ROW4_HEADER = ["| die | code | 3.0 V: f (MHz), err %, margin to -2.9 / +2.0 | 3.3 V: f (MHz), err %, margins | "
               "3.6 V: f (MHz), err %, margins | span 3.6-3.0 (pt) vs 4.9; ends of f(3.3 V) | verdict |",
               "|---|---|---|---|---|---|---|"]


def row4_line(proc: str, code: int, fs: dict) -> str:
    cells, span, e_lo, e_hi, ok = row4_cells(proc, code, fs)
    return (f"| {proc} | 0x{code:02X} | " + " | ".join(cells) + " | "
            f"{signed(span, '{:.2f}')} vs {ROW4_SPAN_PT} ({signed(None if span is None else ROW4_SPAN_PT - span)} pt); "
            f"3.0 V {signed(e_lo)} %, 3.6 V {signed(e_hi)} % | {verdict(ok)} |")


def supplementary(run: Path) -> tuple[list[str], dict]:
    """`stage-<die>-<HEX>` directories: the same die's stage grid at another code (a neighbouring trim code), one
    row each, kept out of the calibration-code table above."""
    envs, lines = {}, []
    for d in sorted(run.glob("stage-*-*")):
        m = re.fullmatch(r"stage-(tt|ff|ss)-([0-9A-F]{2})", d.name)
        if not (d.is_dir() and m):
            continue
        envs.update(reports(d, STAGE_RE))
        fs = {}
        for stem, r in reports(d, rf"request_{m.group(1)}_v\d+").items():
            v = int(stem.rsplit("_v", 1)[1]) / 10
            for c in r["corners"]:
                if c["temperature_c"] == 27.0:
                    fs[v] = fosc(c)
        fs = {v: fs.get(v) for v in VDDS}
        if all(x is None for x in fs.values()):
            lines.append(f"| {m.group(1)} | 0x{int(m.group(2), 16):02X} | no 27 C stage measurement | | | | |")
            continue
        lines.append(row4_line(m.group(1), int(m.group(2), 16), fs))
    return lines, envs


def stage(run: Path, codes: dict) -> tuple[dict, dict, list[str]]:
    """`{(proc, vdd, T): fosc}`, the envelopes and the row 4 table lines at 27 C, over every stage* directory (a
    `stage-<n>` directory re-runs the requests whose earlier fleet jobs never launched; its envelopes win)."""
    f, envs = {}, {}
    for d in sorted(run.glob("stage*")):
        if d.is_dir() and re.fullmatch(r"stage(-\d+)?", d.name):
            envs.update(reports(d, STAGE_RE))
    for stem, r in envs.items():
        m = re.fullmatch(STAGE_RE, stem)
        v = int(stem.rsplit("_v", 1)[1]) / 10
        for c in r["corners"]:
            f[(m.group(1), v, c["temperature_c"])] = fosc(c)
    lines = list(ROW4_HEADER)
    for proc in PROCS:
        fs = {v: f.get((proc, v, 27.0)) for v in VDDS}
        if all(x is None for x in fs.values()):
            lines.append(f"| {proc} | 0x{codes.get(proc, 0):02X} | no 27 C stage measurement | | | | |" if proc in codes
                         else f"| {proc} | - | no 27 C stage measurement | | | | |")
            continue
        lines.append(row4_line(proc, codes[proc], fs))
    return f, envs, lines


def item5(run: Path, cal_code: int) -> tuple[list[str], dict]:
    """Rows 2 / 3 from every item5* directory; an `item5-c<code>-*` re-run directory (`item5-c00-2400n`, a longer
    transient for the slow 0x00 code; `item5-c80`, the members whose first fleet jobs never launched) replaces the
    first envelopes of `item5/` for that code."""
    envs = reports(run / "item5", ITEM5_RE)
    for d in sorted(run.glob("item5-c*")):
        if d.is_dir():
            envs.update(reports(d, ITEM5_RE))
    if not envs:
        return ["| point | f (MHz) | against | verdict |", "|---|---|---|---|", "| no item5 measurements | - | - | - |"], envs

    def get(code: int, vdd: float, proc: str, t: float):
        r = envs.get(f"request_c{code:02x}_v{round(vdd * 10)}")
        if r is None:
            return None
        return next((fosc(c) for c in r["corners"] if c["process"] == proc and c["temperature_c"] == t), None)

    lo, hi = get(0x00, 3.3, "tt", 27.0), get(0xFF, 3.3, "tt", 27.0)
    fc, fn = get(cal_code, 3.3, "tt", 27.0), get(cal_code + 1, 3.3, "tt", 27.0)
    step = None if fc is None or fn is None or fc == 0 else (fn - fc) / fc * 100.0
    ref = get(0x80, 3.3, "tt", 27.0)
    devs = {p: (get(0x80, 3.3, p, 27.0) - ref) / ref * 100.0 for p in ALL_PROCS
            if ref and get(0x80, 3.3, p, 27.0) is not None}
    worst = max(devs, key=lambda p: abs(devs[p])) if devs else None
    lines = ["| row | point (27 C / 3.3 V) | measured | ratified | verdict |", "|---|---|---|---|---|",
             f"| 2 | `tt` f(0x00) | {mhz(lo)} MHz | <= {ROW2_LO / 1e6:.1f} MHz | "
             f"{verdict(None if lo is None else lo <= ROW2_LO)} |",
             f"| 2 | `tt` f(0xFF) | {mhz(hi)} MHz | >= {ROW2_HI / 1e6:.1f} MHz | "
             f"{verdict(None if hi is None else hi >= ROW2_HI)} |",
             f"| 2 | `tt` step 0x{cal_code:02X} -> 0x{cal_code + 1:02X} | {mhz(fc)} -> {mhz(fn)} MHz, "
             f"{signed(step, '{:+.3f}')} %/code | <= {ROW2_STEP_PCT} %/code | "
             f"{verdict(None if step is None else abs(step) <= ROW2_STEP_PCT)} |"]
    for p in ALL_PROCS:
        lines.append(f"| 3 | `0x80` `{p}` vs `tt` ({mhz(ref)} MHz) | {signed(devs.get(p), '{:+.2f}')} % | +/-{ROW3_PCT:g} % | "
                     f"{verdict(None if p not in devs else abs(devs[p]) <= ROW3_PCT)} |")
    lines.append(f"| 3 | `0x80` worst of {len(devs)} of 7 processes | `{worst}` {signed(devs.get(worst), '{:+.2f}')} % | "
                 f"+/-{ROW3_PCT:g} % | {verdict(None if len(devs) < 7 else abs(devs[worst]) <= ROW3_PCT)} |")
    return lines, envs


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--codes", default=None, help="tt=0xNN,ff=0xNN,ss=0xNN held by the stage set (checked against its benches)")
    a = ap.parse_args()
    run = a.run.resolve()
    cli = {k: int(v, 0) for k, v in (p.split("=") for p in a.codes.split(","))} if a.codes else None

    dut = run / "rcosc_top_as_drawn.spice"
    extraction = REPO / "sim" / "pvt-postlayout" / "results" / "20261226T045955Z-extract"
    rep = json.loads((extraction / "rcosc_top.pex.extract.json").read_text())
    gds_hash = sha256(REPO / "layout" / "cells" / "rcosc_top.gds")
    spice_hash = sha256(extraction / "rcosc_top.pex.spice")
    deck_hash = sha256(dut)
    checks = [("GDS", gds_hash, rep["provenance"]["input"]["content_hash"] == f"sha256:{gds_hash}"),
              ("raw SPICE", spice_hash, rep["netlist_sha256"] == spice_hash),
              ("as-drawn deck (pin order only)", deck_hash, deck_hash == EXPECTED_DECK)]

    _, calib_lines, nearest, calib_envs = calib(run)
    codes = held_codes(run, cli)
    f, stage_envs, stage_lines = stage(run, codes)
    # the item-5 calibration code is the one whose request declares the row-8 Iq limit on iq_run_ua (gen_requests.py)
    cal_code = codes.get("tt", 0)
    for req in sorted((run / "item5").glob("request_*.json")):
        if any(m["name"] == "iq_run_ua" and m.get("limits") for m in json.loads(req.read_text())["measurements"]):
            cal_code = int(req.stem[len("request_c"):len("request_c") + 2], 16)
    item5_lines, item5_envs = item5(run, cal_code)

    out = [f"# Rows 1-4 on the as-drawn high-sheet resistors: `{run.name}`", "",
           "Generated by `sim/row4-hres/summarize.py` (issue #676) from the `klt sim` batch-set envelopes under this "
           "directory. Append-only evidence: the requests, testbenches, `batch-report.json`, `batch-stderr.txt` and "
           "`art/<request>/` (report + batch receipt) are this run's and are never rewritten.", "",
           "## Inputs", "",
           "| input | SHA-256 | checked against |", "|---|---|---|"]
    for name, h, ok in checks:
        against = "extraction report" if name != "as-drawn deck (pin order only)" else "the expected deck hash in README.md"
        out.append(f"| {name} | `{h}` | {'verified' if ok else '**MISMATCH**'} ({against}) |")
    out += ["", "Extraction report: `sim/pvt-postlayout/results/20261226T045955Z-extract/rcosc_top.pex.extract.json`. "
            "Calibration codes nearest 48 MHz: " + ", ".join(f"{p} 0x{c:02X}" for p, c in nearest.items()) + ". "
            "Held by the stage set: " + ", ".join(f"{p} 0x{c:02X}" for p, c in codes.items()) + ".", "",
            "## Row 1: calibration at 27 C / 3.3 V", "", *calib_lines, "",
            f"## Row 4: each die's held code at 27 C over 3.0 / 3.3 / 3.6 V (48 MHz reference; limits {ROW4_LO} % / {ROW4_HI:+.1f} %, span {ROW4_SPAN_PT} pt)", "",
            "Margins are signed: positive is inside the limit. The span is relative to the same die's 3.3 V frequency.", "",
            *stage_lines, "",
            "Full stage grid (3 dies x 3 supplies x -40 / 27 / 85 C): `stage/table.md` (`stage-2/` holds the four members "
            "re-run after their first fleet jobs never launched).", ""]
    sup_lines, sup_envs = supplementary(run)
    if sup_lines:
        out += ["### Supplementary: a neighbouring code of one die (not the calibration code)", "", *ROW4_HEADER, *sup_lines, ""]
    out += [f"## Rows 2 / 3 at 27 C / 3.3 V (tt calibration code 0x{cal_code:02X}; one code held across processes)", "",
            *item5_lines, "",
            "## Fleet jobs", ""]
    for name, e in (("calibration", calib_envs), ("stage", stage_envs), ("stage, neighbouring code", sup_envs), ("item 5", item5_envs)):
        if e:
            out += [f"### {name} ({len(e)} envelopes)", "", *job_table(e), ""]
    (run / "summary.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
