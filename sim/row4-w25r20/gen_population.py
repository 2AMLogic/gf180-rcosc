#!/usr/bin/env python3
"""Population running-Iq campaign for the landed `w2.5r20` bank on its own layout (issue #614; the DR-0052 method).

DR-0052 measured 500 mismatch draws per process (seed 20261008) at per-die calibrated codes with
sim/row4-calibrated-iq/gen.py, on the bank candidates applied as netlist text to the OLD layout's extraction. The adopted bank
has its own rebuilt layout, so this generator runs the same bench on the landed extraction
(results/20261210T080251Z-extract-w25r20/rcosc_top_p3_cmphfix.spice) with no text variant: each die calibrates inside ONE
ngspice session (bisection for the code nearest 48.000 MHz at 27 C / 3.3 V), then holds it across the 9-point grid
3.0/3.3/3.6 V x -40/27/85 C, measuring frequency and running Iq at every point. The bench text and the DR-0022 injection are
gen.py's own functions, loaded by path; only the request assembly is here (it adds the request-level batch pin and the
sharding: 40 dice per fleet job, at most 5 jobs of a leg at once, an 85 s per-die timeout, so no job nears the fleet's 3600 s
ceiling and the three legs together stay near the fleet's instance budget).

Launches nothing.  Usage: python3 -I gen_population.py OUTDIR [N]      # N dice per process, default 500
    writes mismatch-manifest.json and, per process, OUTDIR/<proc>/{tb_<proc>.spice, request_<proc>.json}: one request per
    directory, the layout run_sharded.py and population_tables.py read (report, ledger and collected trees beside the request)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim"))
from _module_loader import load_module  # noqa: E402

G = load_module("row4_w25r20_calibrated_iq_gen", REPO / "sim" / "row4-calibrated-iq" / "gen.py", reuse=False)
DUT = HERE / "results" / "20261210T080251Z-extract-w25r20" / "rcosc_top_p3_cmphfix.spice"
SHARD = {"max_units_per_job": 40, "max_concurrent_jobs": 5, "timeout_s": 85}


def _rel(p: Path) -> str:
    try:
        return str(Path(p).resolve().relative_to(REPO))
    except ValueError:
        return str(p)


def measurements() -> list[dict]:
    """gen.py `cand`'s measurement list: the selected and clamped code, the calibration frequency, then f and Iq per point."""
    meas = [{"name": "code_sel", "expr": "$v_code", "unit": ""},
            {"name": "code_clamped", "expr": "$v_ccode", "unit": ""},
            {"name": "f_cal_hz", "expr": "$v_fcal", "unit": "Hz"}]
    for lab, _, _ in G.POINTS:
        meas.append({"name": f"f_{lab}_hz", "expr": f"$v_f_{lab}", "unit": "Hz"})
        meas.append({"name": f"iq_{lab}_a", "expr": f"$v_iq_{lab}", "unit": "A"})
    return meas


def request(proc: str, n: int) -> dict:
    req = G.build_request(
        f"tb_{proc}.spice", netlist_source="extracted",
        corners={"process": [{"name": proc, "sections": G.process_sections(proc)}], "temperature_c": [27]},
        analysis={"kind": "op", "args": ""}, measurements=measurements(),
        backend="batch", capacity_wait_s=600, timeout_s=SHARD["timeout_s"], keep_artifacts=False, measureprec=False)
    req["batch"] |= {k: SHARD[k] for k in ("max_units_per_job", "max_concurrent_jobs")}
    req["monte_carlo"] = {"n": n, "seed": G.SEED, "vary": "mismatch"}
    return req


def generate(out: Path, n: int, dut: Path = DUT) -> dict:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise FileExistsError(f"{out} is not empty (append-only)")
    body, manifest = G.dut_body(dut, None)
    terms = {"source": _rel(dut), "variant": None, "injector": "sim/mc-groundwork/mismatch_inject.py", "terms": manifest}
    (out / "mismatch-manifest.json").write_text(json.dumps(terms, indent=2) + "\n")
    benches = {}
    for proc in G.PROCS:
        d = out / proc
        d.mkdir()
        benches[proc] = G.tb_skeleton(proc, body, G.control_calib())
        (d / f"tb_{proc}.spice").write_text(benches[proc])
        (d / f"request_{proc}.json").write_text(json.dumps(request(proc, n), indent=2) + "\n")
    return terms | {"benches": benches}


def main(argv: list[str]) -> None:
    if not 1 <= len(argv) <= 2:
        sys.exit(__doc__)
    generate(Path(argv[0]), int(argv[1]) if len(argv) > 1 else 500)
    print("wrote", Path(argv[0]))


if __name__ == "__main__":
    main(sys.argv[1:])
