#!/usr/bin/env python3
"""Population running-Iq tables for the landed `w2.5r20` bank (issue #614). Offline: reads run dirs, writes markdown + JSON
into a NEW directory; launches nothing.

  population_tables.py CANDDIR OUTDIR      per-process tables for a gen_population.py run, against DR-0052's `w2.5r75` campaign

Every die of the DR-0032 population (500 per process, seed 20261008) calibrates at 27 C / 3.3 V on its own DUT and holds that
code across the 9-point grid 3.0/3.3/3.6 V x -40/27/85 C. Iq in uA. The baseline (`sim/row4-calibrated-iq/results/
20261119T220503Z-cand-w25r75`, the adopted `w2.5r75` bank as netlist text on the old extraction) is matched draw for draw: per
sample index the derived seeds must agree on both DUTs, so each delta `w2.5r20 - w2.5r75` is taken on (die, grid point) with each
DUT at its own calibrated code. The limit is DR-0003 Row 4's < 500 uA running, read on the absolute figure (DR-0052). Rows 4 and 5
yields are NOT graded here: the Monte Carlo rows belong to #317.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim"))
sys.path.insert(0, str(HERE))
import evidence_common  # noqa: E402
from _module_loader import load_module  # noqa: E402
import gen_population as G  # noqa: E402

T = load_module("row4_w25r20_calibrated_iq_tables", REPO / "sim" / "row4-calibrated-iq" / "tables.py", reuse=False)
A = load_module("row4_w25r20_trim_dense_analyze2", REPO / "sim" / "trim-dense" / "analyze.py", reuse=False)
BASE = REPO / "sim" / "row4-calibrated-iq" / "results" / "20261119T220503Z-cand-w25r75"
N_DICE = 500
MONTE_CARLO = {"n": N_DICE, "seed": G.G.SEED, "vary": "mismatch"}
PROCS, LABS, LIMIT_UA = T.PROCS, T.LABS, T.LIMIT_UA
TGT = 48.0e6
#: sha256 of DR-0052's committed `w2.5r75` benches (`tb_<proc>.spice` in BASE): the input each baseline report must have run.
BASE_BENCH_SHA = {"tt": "f90d93ad8ca852a276dfcee40c52ceb86eae04e36e6c9128d4f5af91f106ffc1",
                  "ff": "d108a95633e1e41a45a31850319d163239f3dbb168d5f65294c04f73e94fb180",
                  "ss": "dedb9b1284a01c12b13fca7343c55dacdc2dc980d02917e4de12cfb50e268566"}
SEED_KEYS = ("seed", "process_seed", "mismatch_seed")
# klt's default hash-based Monte Carlo seed derivation reduces modulo this value.
SEED_MODULUS = 2_147_483_647


def landed_bench_sha() -> dict[str, str]:
    """sha256 of the bench each landed-bank report must have run: gen_population.py's own bench text on the landed extraction."""
    import hashlib
    body, _ = G.G.dut_body(G.DUT, None)
    return {proc: hashlib.sha256(G.G.tb_skeleton(proc, body, G.G.control_calib()).encode()).hexdigest() for proc in PROCS}


def read_process(rundir: Path, proc: str, bench_sha: str | None = None) -> tuple[list[dict], list[str]]:
    """The dice of one process from a gen.py cand / gen_population.py report, and the problems that stop it being read as evidence.

    `bench_sha` is the sha256 of the bench this bank and process must have run; the report is refused unless its reported bench
    hash (environment.netlist_sha256 and every environment.netlist_closure entry's bench) matches it, and every die's corner is `proc`."""
    problems = []
    # this directory's layout (one request per process directory) or DR-0052's flat `report_<proc>.json`
    report = next((p for p in (rundir / proc / "report.json", rundir / f"report_{proc}.json") if p.is_file()), None)
    d, err = evidence_common.load_klt_report(report) if report else (None, f"no report for {proc} under {rundir}")
    if d is None:
        return [], [err]
    env = d.get("environment") or {}
    if d.get("status") != "pass" or d.get("refused"):
        problems.append(f"report status {d.get('status')!r}, expected 'pass'")
    settings = env.get("monte_carlo")
    if not isinstance(settings, dict):
        problems.append("environment.monte_carlo is missing or not an object")
    else:
        for field, expected in MONTE_CARLO.items():
            actual = settings.get(field)
            if type(actual) is not type(expected) or actual != expected:
                problems.append(f"environment.monte_carlo.{field} is {actual!r}, expected {expected!r}")
    if not env.get("remote"):
        problems.append("report was not executed on the batch fleet (environment.remote missing)")
    if d.get("synthetic") or env.get("synthetic"):
        problems.append("report is marked synthetic")
    if bench_sha is not None:
        closure = [x.get("sha256") for x in env.get("netlist_closure") or [] if isinstance(x, dict)]
        if env.get("netlist_sha256") != bench_sha or bench_sha not in closure:
            problems.append(f"report bench hash {env.get('netlist_sha256')!r} is not the expected {proc} bench {bench_sha[:12]}")
    if A.engine_version_or_none(env.get("engine_version")) is None:
        problems.append(f"environment.engine_version {env.get('engine_version')!r} does not identify the engine")
    if problems:
        return [], problems
    corners = d.get("corners") or []
    ids, out = [], []
    for c in corners:
        mc = c.get("monte_carlo")
        k = mc.get("sample_index") if isinstance(mc, dict) else None
        if type(k) is not int or not 0 <= k < N_DICE:
            problems.append(f"invalid die sample index {k!r}, expected an integer in 0..{N_DICE - 1}")
            continue
        ids.append(k)
        try:
            if c.get("status") != "pass":
                raise ValueError(f"klt corner status {c.get('status')!r}")
            if c.get("process") != proc:
                raise ValueError(f"corner process {c.get('process')!r} is not {proc!r}")
            seeds = {key: mc.get(key) for key in SEED_KEYS}
            for key, seed in seeds.items():
                if type(seed) is not int or not 0 <= seed < SEED_MODULUS:
                    raise ValueError(f"monte_carlo.{key} is {seed!r}, expected an integer in 0..{SEED_MODULUS - 1}")
            bad = [x.get("name") for x in c["measurements"] if x.get("status") != "pass"]
            if bad:
                raise ValueError(f"measurement(s) not passing: {', '.join(map(str, bad))}")
            m = {x["name"]: x["value"] for x in c["measurements"]}
            out.append({"k": k, "seeds": seeds,
                        "code": int(m["code_clamped"]), "fcal": m["f_cal_hz"],
                        "f": {lab: m[f"f_{lab}_hz"] for lab in LABS}, "iq": {lab: m[f"iq_{lab}_a"] * 1e6 for lab in LABS}})
        except (KeyError, TypeError, ValueError) as e:
            problems.append(f"die {k}: {e}")
    ids.sort()
    if ids != list(range(N_DICE)):
        problems.append(f"{len(corners)} dice with sample indices {ids[:3]}..{ids[-3:]}: expected 0..{N_DICE - 1}")
    return out, problems


def seed_parity(cand: list[dict], base: list[dict]) -> int:
    """Count matched seed triplets after both process reports pass read_process."""
    base_seeds = {d["k"]: d["seeds"] for d in base}
    return sum(d["seeds"] == base_seeds.get(d["k"]) for d in cand)


def tables(canddir: Path, outdir: Path, base: Path = BASE, cand_sha: dict | None = None, base_sha: dict | None = None) -> dict:
    outdir = Path(outdir)
    cand_sha = landed_bench_sha() if cand_sha is None else cand_sha
    base_sha = BASE_BENCH_SHA if base_sha is None else base_sha
    outdir.mkdir(parents=True, exist_ok=False)
    summary = {"candidate_run": Path(canddir).name, "baseline_run": Path(base).name, "limit_ua": LIMIT_UA, "n_dice": N_DICE,
               "procs": {}}
    L = ["# P3-model population running Iq at per-die calibrated codes: `w2.5r20` (P3 ladder, 2.408 um fixed resistor) vs `w2.5r75` (issue #614)", "",
         "**Scope: P3-model result.** The candidate run simulates `rcosc_top_p3_cmphfix.spice` (fixed resistor 2.408 um), not the as-drawn bank (3.440 um, DR-0057); its figures establish P3 only.", "",
         f"Candidate run `{Path(canddir).name}` (the `w2.5r20` P3 model on its rebuilt layout, DR-0022 mismatch injected), "
         f"baseline `{Path(base).name}` (DR-0052 `w2.5r75`). Same population on both: DR-0032 draws, {N_DICE} per process, seed "
         "20261008; each die calibrated at 27 C / 3.3 V on its own DUT and held across 3.0/3.3/3.6 V x -40/27/85 C. Iq in uA. "
         "Delta = (w2.5r20 - w2.5r75) / w2.5r75 * 100 on (die, grid point). Ratified row (DR-0003 Row 4): < 500 uA running, "
         "graded on the absolute figure (DR-0052). Rows 4 and 5 yields are not graded here (#317).", ""]
    for proc in PROCS:
        cand, problems = read_process(canddir, proc, cand_sha.get(proc))
        base_dies, base_problems = read_process(base, proc, base_sha.get(proc))
        problems = problems + [f"baseline {x}" for x in base_problems]
        par = None if problems else seed_parity(cand, base_dies)
        if par is not None and par != N_DICE:
            problems.append(f"seed parity with the baseline: {par} of {N_DICE} dice")
        p = {"dice": len(cand), "seed_parity_with_baseline": par, "problems": problems}
        summary["procs"][proc] = p
        L += [f"## {proc}", ""]
        if problems:
            L += [f"- PROBLEM: {x}" for x in problems] + [""]
            continue
        b = {d["k"]: d for d in base_dies}
        rows = [(d["iq"][lab], pct(d["iq"][lab], b[d["k"]]["iq"][lab]), d, lab) for d in cand for lab in LABS]
        over = [r for r in rows if r[0] >= LIMIT_UA]
        over_b = [r for r in rows if b[r[2]["k"]]["iq"][r[3]] >= LIMIT_UA]
        worst = max(rows, key=lambda r: r[0])
        codes = {}
        for d in cand:
            codes[d["code"]] = codes.get(d["code"], 0) + 1
        dc, db, dd = T.dist([r[0] for r in rows]), T.dist([b[r[2]["k"]]["iq"][r[3]] for r in rows]), T.dist([r[1] for r in rows])
        cal = T.dist([d["iq"]["27_33"] for d in cand])
        res = sorted(100.0 * (d["fcal"] / TGT - 1.0) for d in cand)
        p |= {
            "code_occupancy": {f"0x{k:02X}": v for k, v in sorted(codes.items())}, "dice_at_0xFF": codes.get(255, 0),
            "dice_at_0x00": codes.get(0, 0), "cal_residual_pct": {"max_abs": max(abs(x) for x in res), "p95_abs": T.dist([abs(x) for x in res])["p95"]},
            "iq_ua": dc, "iq_at_27C_3p3V_ua": cal, "baseline_iq_ua": db, "delta_pct": dd,
            "cells_ge_limit": len(over), "dice_with_a_cell_ge_limit": len({r[2]["k"] for r in over}),
            "baseline_cells_ge_limit": len(over_b), "baseline_dice_with_a_cell_ge_limit": len({r[2]["k"] for r in over_b}),
            "worst_cell": {"iq_ua": worst[0], "die": worst[2]["k"], "code": worst[2]["code"], "vdd": T.TEMPV[worst[3]][1],
                           "temp_c": T.TEMPV[worst[3]][0], "baseline_iq_ua": b[worst[2]["k"]]["iq"][worst[3]], "delta_pct": worst[1]},
        }
        w = p["worst_cell"]
        over_cells = sorted({(r[3]) for r in over}, key=T.TEMPV.get)
        L += [
            f"- dice: {p['dice']} (seed parity with the baseline {par}/{N_DICE}); calibrated-code occupancy: "
            + ", ".join(f"0x{k:02X} x{v}" for k, v in sorted(codes.items()))
            + f"; dice at 0xFF: {p['dice_at_0xFF']}, at 0x00: {p['dice_at_0x00']}",
            f"- calibration residual at 27 C / 3.3 V: max |e| {p['cal_residual_pct']['max_abs']:.3f} %, p95 {p['cal_residual_pct']['p95_abs']:.3f} %",
            f"- Iq over the 9-point grid, uA: min {dc['min']:.1f} / p50 {dc['p50']:.1f} / p95 {dc['p95']:.1f} / max {dc['max']:.1f} "
            f"(baseline {db['min']:.1f} / {db['p50']:.1f} / {db['p95']:.1f} / {db['max']:.1f}); at 27 C / 3.3 V: "
            f"min {cal['min']:.1f} / p50 {cal['p50']:.1f} / max {cal['max']:.1f}",
            f"- delta vs the matched `w2.5r75` die, %: min {dd['min']:+.2f} / p50 {dd['p50']:+.2f} / p95 {dd['p95']:+.2f} / max {dd['max']:+.2f}",
            f"- cells >= {LIMIT_UA:.0f} uA: {len(over)} of {len(rows)}, in {p['dice_with_a_cell_ge_limit']} dice"
            + (f" ({', '.join(f'{T.TEMPV[c][1]:g} V {T.TEMPV[c][0]:g} C' for c in over_cells)})" if over_cells else "")
            + f"; baseline {len(over_b)} in {p['baseline_dice_with_a_cell_ge_limit']} dice",
            f"- worst cell: {w['iq_ua']:.1f} uA (die {w['die']}, code 0x{w['code']:02X}, {w['vdd']:.1f} V, {w['temp_c']:.0f} C; "
            f"`w2.5r75` die {w['baseline_iq_ua']:.1f} uA at its own code 0x{b[w['die']]['code']:02X}, {w['delta_pct']:+.2f} %)", ""]
    (outdir / "table_vs_w25r75.md").write_text("\n".join(L) + "\n")
    (outdir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"wrote {outdir}/table_vs_w25r75.md and summary.json")
    return summary


def pct(a: float, b: float) -> float:
    return (a - b) / b * 100.0 if b else float("nan")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        sys.exit(__doc__)
    s = tables(Path(argv[0]).resolve(), Path(argv[1]).resolve())
    bad = [(proc, p["problems"]) for proc, p in s["procs"].items() if p["problems"]]
    for proc, problems in bad:
        print(f"{proc}: " + "; ".join(problems))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
