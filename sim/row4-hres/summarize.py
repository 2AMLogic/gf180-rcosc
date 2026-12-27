#!/usr/bin/env python3
"""Rows 1-4 summary for an as-drawn sim/row4-hres run directory (issue #676). Offline: reads the `klt sim`
batch-set envelopes (`<set>/art/<request stem>/report.json`), launches nothing, writes `<RUN>/summary.md`.

  summarize.py RUNDIR [--codes tt=0xNN,ff=0xNN,ss=0xNN]

  calib*/  row 1: per-die scan at 27 C / 3.3 V, the nearest measured code to 48 MHz and every adjacent bracket
  stage/   row 4: each die's held code at 27 C over 3.0 / 3.3 / 3.6 V, signed margins to -2.9 % / +2.0 % (48 MHz
           reference) and the 3.6 - 3.0 V span against 4.9 pt of each die's own 3.3 V frequency
  item5/   rows 2 / 3 at 27 C / 3.3 V: tt trim ends (28.8 / 67.2 MHz), the signed adjacent-code step at the tt
           calibration code (38.4 MHz / 255 per code, DR-0003) and the 0x80 spread over seven processes relative
           to tt (+/-35 %)

Every attempt in every calib*, stage* and item5* directory of the run is read and merged point by point, so an
extended scan or a re-run is read beside the first attempt. A report counts only if the bench and deck hashes its
worker recorded match the bench beside it and the as-drawn deck; process, supply and trim code are read from that
bench (a sweep's codes from its request). Ratified limits are never relaxed. A row whose evidence is missing or
inconsistent (unbound report, stage code other than the calibrated one, attempts that disagree) is `incomplete`.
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
ROW2_STEP_HZ = 38.4e6 / 255      # DR-0003: trim span / 255 codes
AGREE_REL = 1e-4                 # repeated attempts at one point must read alike
ROW3_PCT = 35.0
ROW4_LO, ROW4_HI = -2.9, 2.0
ROW4_SPAN_PT = 4.9
CALIB_RE = r"request_(tt|ff|ss)_c[0-9A-F]{2}"
ANY_RE = r"request_.+"
#: prepare_dut.py's output for this extraction, the value sim/row4-hres/README.md records
EXPECTED_DECK = "454c5002332353cbd3123c1af14fc726512ce3cb43b0145a5f5735e6614a1498"
STAGE_RE = r"request_(tt|ff|ss)_v\d+"
ITEM5_RE = r"request_c[0-9a-f]{2}_v\d+"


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
    return "**incomplete**" if ok is None else ("pass" if ok else "**FAIL**")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def bind(d: Path, stem: str, r: dict) -> list[dict]:
    """The points of one report, each `{proc, code, vdd, temp, f}`, tied to what the worker executed. Raises
    `ValueError` when the report cannot be tied to a bench in `d`, the as-drawn deck and its request."""
    closure = (r.get("environment") or {}).get("netlist_closure") or []
    benches = [c for c in closure if Path(c["path"]).name.startswith("tb_")]
    decks = [c for c in closure if c not in benches]
    if len(benches) != 1 or len(decks) != 1:
        raise ValueError("the report does not record one bench and one deck hash")
    if decks[0]["sha256"] != EXPECTED_DECK:
        raise ValueError("the executed deck is not the as-drawn deck")
    tb = d / Path(benches[0]["path"]).name
    if not tb.is_file() or sha256(tb) != benches[0]["sha256"]:
        raise ValueError(f"the executed bench is not `{tb.name}` of this directory")
    req = d / f"{stem}.json"
    if not req.is_file():
        raise ValueError("no request beside the report")
    corners = json.loads(req.read_text()).get("corners") or {}
    swept = (corners.get("params") or {}).get("code")
    processes = [x["name"] for x in corners.get("process", [])]
    text = tb.read_text()
    m = re.search(r"^VDD vdd 0 DC (\S+)\s*$", text, re.M)
    if not m:
        raise ValueError("the bench has no `VDD` source")
    vdd = float(m.group(1))
    held = None
    if not swept:
        bits = dict(re.findall(r"^VT([0-7]) t\1 0 DC (\S+)\s*$", text, re.M))
        if len(bits) != 8 or any(float(v) not in (0.0, vdd) for v in bits.values()):
            raise ValueError("the bench does not hold an 8-bit trim code at its supply")
        held = sum(1 << int(i) for i, v in bits.items() if float(v) == vdd)
    named = re.fullmatch(r"request_(?:(tt|ff|ss)_)?(?:c([0-9A-Fa-f]{2}))?_?(?:v(\d+))?", stem)
    if named and not swept:
        proc, code, v = named.groups()
        if (code and int(code, 16) != held) or (v and int(v) / 10 != vdd) or (proc and processes != [proc]):
            raise ValueError(f"the request name disagrees with its bench (0x{held:02X}, {vdd:g} V) or process")
    points = []
    for c in r["corners"]:
        code = (c.get("params") or {}).get("code") if swept else held
        if c["process"] not in processes or (swept and code not in swept):
            raise ValueError("the report has a corner its request does not ask for")
        points.append({"proc": c["process"], "code": code, "vdd": vdd, "temp": c["temperature_c"], "f": fosc(c)})
    return points


def set_dirs(run: Path, name_re: str) -> list[Path]:
    """The run's directories matching `name_re`, in attempt order (`stage`, `stage-2`, ..., `stage-10`)."""
    found = [d for d in run.iterdir() if d.is_dir() and re.fullmatch(name_re, d.name)]
    return sorted(found, key=lambda d: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", d.name)])


def attempts(dirs: list[Path]) -> tuple[list[dict], list[dict], list[dict]]:
    """Every report under `dirs`: `(points, reports, problems)`. A report that does not bind supplies no point."""
    points, found, problems = [], [], []
    for d in dirs:
        for p in sorted(d.glob("art/*/report.json")):
            stem = p.parent.name
            if not re.fullmatch(ANY_RE, stem):
                continue
            r = json.loads(p.read_text())
            job = ((r.get("environment") or {}).get("remote") or {}).get("job_id") or f"{d.name}/{stem}"
            found.append({"set": d.name, "stem": stem, "job": job, "report": r})
            try:
                points += [dict(x, job=job) for x in bind(d, stem, r)]
            except ValueError as e:
                problems.append({"set": d.name, "stem": stem, "why": str(e)})
    return points, found, problems


def merge(points: list[dict], key) -> tuple[dict, set]:
    """`{key: (fosc, job)}` from the last attempt that measured each point, and the keys whose attempts disagree."""
    seen = {}
    for x in points:
        seen.setdefault(key(x), []).append(x)
    out, clash = {}, set()
    for k, xs in seen.items():
        got = [x for x in xs if x["f"] is not None]
        if got and max(x["f"] for x in got) - min(x["f"] for x in got) > AGREE_REL * min(x["f"] for x in got):
            clash.add(k)
        out[k] = (got[-1]["f"], got[-1]["job"]) if got else (None, xs[-1]["job"])
    return out, clash


def stem_dies(stem: str) -> tuple[str, ...]:
    m = re.match(r"request_(tt|ff|ss)_", stem)
    return (m.group(1),) if m else PROCS


def calib(run: Path) -> tuple[list[str], dict, dict, list[dict], set, list[str]]:
    """The row 1 table, `{proc: nearest code}`, `{proc: calibrated code}` (nearest, only where resolved and
    consistent), the reports, the jobs that supplied a value and the problems."""
    points, found, problems = attempts(set_dirs(run, r"calib.*"))
    notes = [f"`{p['set']}/{p['stem']}`: {p['why']}" for p in problems]
    bad = {d for p in problems for d in stem_dies(p["stem"])}
    for x in [x for x in points if (x["vdd"], x["temp"]) != (3.3, 27.0)]:
        notes.append(f"calibration {x['proc']} 0x{x['code']:02X} was not measured at 27 C / 3.3 V")
        bad.add(x["proc"])
    merged, clash = merge([x for x in points if (x["vdd"], x["temp"]) == (3.3, 27.0)], lambda x: (x["proc"], x["code"]))
    for proc, code in sorted(clash):
        notes.append(f"calibration attempts disagree at {proc} 0x{code:02X}")
        bad.add(proc)
    lines = ["| die | code -> f (MHz) (err from 48 MHz), 27 C / 3.3 V | nearest measured to 48 MHz | adjacent brackets of 48 MHz | resolution |",
             "|---|---|---|---|---|"]
    nearest, calibrated = {}, {}
    for proc in PROCS:
        codes = sorted(c for p, c in merged if p == proc)
        if not codes:
            lines.append(f"| {proc} | no measurements | - | - | **incomplete** |")
            continue
        measured = {c: merged[(proc, c)][0] for c in codes}
        scan = " ".join(f"0x{c:02X} {mhz(measured[c])} ({signed(pct(measured[c]))})" for c in codes)
        got = {c: f for c, f in measured.items() if f is not None}
        brackets = [(a, b) for a, b in zip(codes, codes[1:]) if b == a + 1 and a in got and b in got
                    and (got[a] < TARGET_HZ) != (got[b] < TARGET_HZ)]
        exact = [c for c, f in got.items() if f == TARGET_HZ]
        if got:
            code = min(got, key=lambda c: abs(got[c] - TARGET_HZ))
            nearest[proc] = code
            if proc not in bad and (exact or any(code in b for b in brackets)):
                calibrated[proc] = code
            near = f"**0x{code:02X} {mhz(got[code])} MHz** ({signed(pct(got[code]))} %)"
        else:
            near = "-"
        br = "; ".join(f"0x{a:02X} {mhz(got[a])} ({signed(pct(got[a]))} %) -> 0x{b:02X} {mhz(got[b])} ({signed(pct(got[b]))} %)"
                       for a, b in brackets) or "-"
        missing = [c for c in codes if measured[c] is None]
        note = f"{len(brackets)} adjacent bracket(s)" if brackets else ("exact hit" if exact else "**unresolved: extend the scan**")
        if missing:
            note += f"; no result for {', '.join(f'0x{c:02X}' for c in missing)}"
        if proc in bad:
            note += "; **incomplete**"
        lines.append(f"| {proc} | {scan} | {near} | {br} | {note} |")
    return lines, nearest, calibrated, found, {job for f, job in merged.values() if f is not None}, notes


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


def row4_line(proc: str, code: int, fs: dict, sound: bool) -> str:
    cells, span, e_lo, e_hi, ok = row4_cells(proc, code, fs)
    ok = ok if sound else None
    return (f"| {proc} | 0x{code:02X} | " + " | ".join(cells) + " | "
            f"{signed(span, '{:.2f}')} vs {ROW4_SPAN_PT} ({signed(None if span is None else ROW4_SPAN_PT - span)} pt); "
            f"3.0 V {signed(e_lo)} %, 3.6 V {signed(e_hi)} % | {verdict(ok)} |")


def die_row(proc: str, dirs: list[Path], expected: int | None) -> tuple[str | None, list[dict], set, list[str], set]:
    """One die's row 4 line from the stage attempts in `dirs`, graded only if every attempt for that die holds
    `expected` (the calibrated code) and binds. Returns the line, the reports, the supplying jobs, the problems
    and the codes held."""
    points, found, problems = attempts(dirs)
    found = [x for x in found if proc in stem_dies(x["stem"])]
    notes = [f"`{p['set']}/{p['stem']}`: {p['why']}" for p in problems if proc in stem_dies(p["stem"])]
    points = [x for x in points if x["proc"] == proc]
    held = {x["code"] for x in points}
    if not points:
        return None, found, set(), notes, held
    if expected is None:
        notes.append(f"row 4 {proc}: no resolved calibration to check the held code against")
    for code in sorted(held - {expected}) if expected is not None else []:
        notes.append(f"row 4 {proc}: a stage bench holds 0x{code:02X}, not 0x{expected:02X}")
    code = expected if expected in held else min(held)
    merged, clash = merge([x for x in points if x["code"] == code and x["temp"] == 27.0], lambda x: x["vdd"])
    notes += [f"row 4 {proc}: stage attempts disagree at {v:g} V" for v in sorted(clash)]
    fs = {v: merged.get(v, (None, None))[0] for v in VDDS}
    jobs = {job for f, job in merged.values() if f is not None}
    return row4_line(proc, code, fs, not notes), found, jobs, notes, held


def stage(run: Path, calibrated: dict) -> tuple[list[str], list[dict], set, list[str], dict]:
    """The row 4 table over every `stage` / `stage-<n>` directory."""
    lines, found, jobs, notes, held = list(ROW4_HEADER), [], set(), [], {}
    for proc in PROCS:
        line, f, j, n, codes = die_row(proc, set_dirs(run, r"stage(-\d+)?"), calibrated.get(proc))
        lines.append(line or f"| {proc} | - | no 27 C stage measurement | | | | **incomplete** |")
        found += [x for x in f if x not in found]
        jobs |= j
        notes += n
        held[proc] = codes
    return lines, found, jobs, notes, held


def supplementary(run: Path) -> tuple[list[str], list[dict], set, list[str]]:
    """`stage-<die>-<HEX>` directories: the same die's stage grid at another code (a neighbouring trim code), one
    row each, kept out of the calibration-code table above."""
    lines, found, jobs, notes = [], [], set(), []
    for d in set_dirs(run, r"stage-(tt|ff|ss)-[0-9A-F]{2}"):
        _, proc, code = d.name.split("-")
        line, f, j, n, _ = die_row(proc, [d], int(code, 16))
        lines.append(line or f"| {proc} | 0x{code} | no 27 C stage measurement | | | | **incomplete** |")
        found += f
        jobs |= j
        notes += n
    return lines, found, jobs, notes


def item5(run: Path, cal_code: int | None) -> tuple[list[str], list[dict], set, list[str]]:
    """Rows 2 / 3 from every item5* directory (`item5-c00-2400n` is a longer transient for the slow 0x00 code,
    `item5-c80` the members whose first fleet jobs never launched)."""
    points, found, problems = attempts(set_dirs(run, r"item5(-c.*)?"))
    notes = [f"`{p['set']}/{p['stem']}`: {p['why']}" for p in problems]
    merged, clash = merge(points, lambda x: (x["code"], x["vdd"], x["proc"], x["temp"]))
    unbound = set()
    for p in problems:
        m = re.fullmatch(r"request_c([0-9a-f]{2})_v33", p["stem"])
        if m:
            unbound.add(int(m.group(1), 16))
    jobs = set()

    def get(code: int | None, proc: str):
        """`(fosc, sound)` at 27 C / 3.3 V."""
        key = (code, 3.3, proc, 27.0)
        f, job = merged.get(key, (None, None))
        if f is not None:
            jobs.add(job)
        if key in clash:
            notes.append(f"item 5 attempts disagree at 0x{code:02X} `{proc}`")
        return f, key not in clash and code not in unbound

    def check(ok: bool, *got) -> str:
        return verdict(ok if all(f is not None and sound for f, sound in got) else None)

    lo, hi = get(0x00, "tt"), get(0xFF, "tt")
    fc = get(cal_code, "tt")
    fn = get(None if cal_code is None else cal_code + 1, "tt")
    step = None if fc[0] is None or fn[0] is None else fn[0] - fc[0]
    codes = "-" if cal_code is None else f"0x{cal_code:02X} -> 0x{cal_code + 1:02X}"
    lines = ["| row | point (27 C / 3.3 V) | measured | ratified | verdict |", "|---|---|---|---|---|",
             f"| 2 | `tt` f(0x00) | {mhz(lo[0])} MHz | <= {ROW2_LO / 1e6:.1f} MHz | "
             f"{check(lo[0] is not None and lo[0] <= ROW2_LO, lo)} |",
             f"| 2 | `tt` f(0xFF) | {mhz(hi[0])} MHz | >= {ROW2_HI / 1e6:.1f} MHz | "
             f"{check(hi[0] is not None and hi[0] >= ROW2_HI, hi)} |",
             f"| 2 | `tt` step {codes} | {mhz(fc[0])} -> {mhz(fn[0])} MHz, "
             f"{signed(None if step is None else step / 1e3, '{:+.3f}')} kHz/code "
             f"({signed(None if step is None else step / TARGET_HZ * 100, '{:+.3f}')} % of 48 MHz) | "
             f"<= {ROW2_STEP_HZ / 1e3:.3f} kHz/code (38.4 MHz / 255) | "
             f"{check(step is not None and abs(step) <= ROW2_STEP_HZ, fc, fn)} |"]
    ref = get(0x80, "tt")
    at80 = {p: get(0x80, p) for p in ALL_PROCS}
    devs = {p: (f - ref[0]) / ref[0] * 100.0 for p, (f, _) in at80.items() if ref[0] and f is not None}
    worst = max(devs, key=lambda p: abs(devs[p])) if devs else None
    for p in ALL_PROCS:
        lines.append(f"| 3 | `0x80` `{p}` vs `tt` ({mhz(ref[0])} MHz) | {signed(devs.get(p), '{:+.2f}')} % | +/-{ROW3_PCT:g} % | "
                     f"{check(p in devs and abs(devs[p]) <= ROW3_PCT, ref, at80[p])} |")
    lines.append(f"| 3 | `0x80` worst of {len(devs)} of 7 processes | `{worst}` {signed(devs.get(worst), '{:+.2f}')} % | "
                 f"+/-{ROW3_PCT:g} % | {check(len(devs) == 7 and abs(devs[worst]) <= ROW3_PCT, ref, *at80.values())} |")
    return lines, found, jobs, list(dict.fromkeys(notes))


def job_table(found: list[dict], used: set) -> list[str]:
    """One line per fleet job; a report copied into a second directory is the same job."""
    by_job = {}
    for x in found:
        by_job.setdefault(x["job"], []).append(x)
    lines = ["| set(s) | request | job | instance | runner / client klt | status | supplied a graded value |",
             "|---|---|---|---|---|---|---|"]
    for job, xs in by_job.items():
        r = xs[0]["report"]
        rem = (r.get("environment") or {}).get("remote") or {}
        sets = ", ".join(f"`{x['set']}`" for x in xs)
        lines.append(f"| {sets} | `{xs[0]['stem']}` | `{job}` | {rem.get('instance_type', '-')} | "
                     f"{rem.get('runner_klt_version', '-')} / {rem.get('client_klt_version', '-')} | {r.get('status')} | "
                     f"{'yes' if job in used else 'no'} |")
    return lines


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

    calib_lines, nearest, calibrated, calib_found, calib_used, calib_notes = calib(run)
    stage_lines, stage_found, stage_used, stage_notes, held = stage(run, calibrated)
    for proc, code in (cli or {}).items():
        if held.get(proc) and code not in held[proc]:
            sys.exit(f"--codes {proc}=0x{code:02X} disagrees with the stage bench "
                     f"({', '.join(f'0x{c:02X}' for c in sorted(held[proc]))})")
    item5_lines, item5_found, item5_used, item5_notes = item5(run, calibrated.get("tt"))
    sup_lines, sup_found, sup_used, sup_notes = supplementary(run)
    notes = calib_notes + stage_notes + sup_notes + item5_notes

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
            "Held by the stage set: " + ", ".join(
                f"{p} " + "/".join(f"0x{c:02X}" for c in sorted(cs)) for p, cs in held.items() if cs) + ".", "",
            "## Row 1: calibration at 27 C / 3.3 V", "", *calib_lines, "",
            f"## Row 4: each die's held code at 27 C over 3.0 / 3.3 / 3.6 V (48 MHz reference; limits {ROW4_LO} % / {ROW4_HI:+.1f} %, span {ROW4_SPAN_PT} pt)", "",
            "Margins are signed: positive is inside the limit. The span is relative to the same die's 3.3 V frequency.", "",
            *stage_lines, "",
            "Full stage grid (3 dies x 3 supplies x -40 / 27 / 85 C): `stage/table.md` (`stage-2/` holds the four members "
            "re-run after their first fleet jobs never launched).", ""]
    if sup_lines:
        out += ["### Supplementary: a neighbouring code of one die (not the calibration code)", "", *ROW4_HEADER, *sup_lines, ""]
    tt_code = "-" if "tt" not in calibrated else f"0x{calibrated['tt']:02X}"
    out += [f"## Rows 2 / 3 at 27 C / 3.3 V (tt calibration code {tt_code}; one code held across processes)", "",
            *item5_lines, ""]
    if notes:
        out += ["## Incomplete or inconsistent evidence", "", *[f"- {n}" for n in notes], ""]
    every = calib_found + stage_found + sup_found + item5_found
    out += [f"## Fleet jobs ({len({x['job'] for x in every})} distinct jobs with a report)", ""]
    for name, found, used in (("calibration", calib_found, calib_used), ("stage", stage_found, stage_used),
                              ("stage, neighbouring code", sup_found, sup_used), ("item 5", item5_found, item5_used)):
        if found:
            out += [f"### {name}", "", *job_table(found, used), ""]
    (run / "summary.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
