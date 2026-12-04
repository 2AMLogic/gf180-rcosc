#!/usr/bin/env python3
"""Row-5 screening requests (issue #321): comparator-H output-inverter variants on the ff median die (code 0x4E = 78).
Per variant two requests: <v>_v33 (27 C, 3.3 V reference) and <v>_v30 (-40 / 85 C, 3.0 V).  The metric is the frequency change
against the same die's 3.3 V / 27 C frequency (the DR-0033 basis).  Usage: gen_screen.py OUTDIR [SET=a]   (launches nothing)"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim"))
sys.path.insert(0, str(REPO / "sim" / "pvt"))
sys.path.insert(0, str(HERE))
from _request_builder import build_request  # noqa: E402
from harness.bench import STAT_PARAMS, fosc_meas, trim_pin_sources  # noqa: E402
from pvt_sweep import process_sections  # noqa: E402
import variant  # noqa: E402

SRC = REPO / "sim" / "cmph-fix" / "rcosc_top_p3_cmphfix.spice"
PROC, CODE = "ff", 78
# name -> (wn, wp, ln, lp) of the comparator-H output inverter; "base" is the DR-0028 netlist (1, 4, 0.5, 0.5)
SETS = {"a": {"base": (1, 4, .5, .5), "p3": (1, 3, .5, .5), "p25": (1, 2.5, .5, .5), "p2": (1, 2, .5, .5),
              "n07": (0.7, 4, .5, .5), "pl07": (1, 4, .5, .7), "p3n07": (0.7, 3, .5, .5)},
        "b": {"base": (1, 4, .5, .5), "p6": (1, 6, .5, .5), "p8": (1, 8, .5, .5), "n15": (1.5, 4, .5, .5),
              "n2": (2, 4, .5, .5), "p8n15": (1.5, 8, .5, .5), "nl07": (1, 4, .7, .5), "nl1": (1, 4, 1, .5)}}
# first-stage sets (round 2): name -> (pair W um, mirror-load L um, tail W factor); None = as extracted (4, 1, 1)
FIRST = {"c": {"base": (None, None, None), "pw3": (3, None, None), "pw6": (6, None, None), "pw8": (8, None, None),
               "ll07": (None, 0.7, None), "ll15": (None, 1.5, None), "tk15": (None, None, 1.5), "tk07": (None, None, 0.7)},
         "d": {"base": (None, None, None), "ll05": (None, 0.5, None), "ll06": (None, 0.6, None), "ll08": (None, 0.8, None),
               "ll09": (None, 0.9, None), "ll11": (None, 1.1, None), "tk085": (None, None, 0.85), "tk055": (None, None, 0.55)}}


def bench(name: str, vdd: float, code: int = CODE) -> str:
    L = [f"* #321 row-5 screen {name} ff code 0x{code:02X} VDD={vdd:g}",
         STAT_PARAMS,
         f'.include "dut_{name}.spice"', "XXDUT vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7 rcosc_top", f"VDD vdd 0 DC {vdd:g}",
         *trim_pin_sources(code, vdd)]
    return "\n".join(L) + "\n"


def request(name: str, vdd: float, temps) -> dict:
    return build_request(f"tb_{name}_v{int(round(vdd * 10)):02d}.spice", netlist_source="extracted",
                         corners={"process": [{"name": PROC, "sections": process_sections(PROC)}], "temperature_c": temps},
                         analysis={"kind": "tran", "args": "200p 1200n"}, measurements=fosc_meas(vdd),
                         capacity_wait_s=600, timeout_s=1800)


def write_screen(out: Path, duts, code: int = CODE) -> list:
    """Write each variant's DUT text plus its 3.3 V / 27 C reference and 3.0 V / -40, 85 C benches and requests; returns
    the request paths.  Callers supply their own sized DUT map and pass `code` explicitly."""
    out.mkdir(parents=True, exist_ok=True)
    names = []
    for name, text in duts.items():
        (out / f"dut_{name}.spice").write_text(text)
        for vdd, temps in ((3.3, [27.0]), (3.0, [-40.0, 85.0])):
            t = f"{name}_v{int(round(vdd * 10)):02d}"
            (out / f"tb_{t}.spice").write_text(bench(name, vdd, code))
            p = out / f"request_{t}.json"
            p.write_text(json.dumps(request(name, vdd, temps), indent=2) + "\n")
            names.append(p)
    return names


if __name__ == "__main__":
    which = sys.argv[2] if len(sys.argv) > 2 else "a"
    src = SRC.read_text()
    duts = ({n: variant.first_stage(src, *a) for n, a in FIRST[which].items()} if which in FIRST else
            {n: variant.comparator_h_buffer(src, *a) for n, a in SETS[which].items()})
    write_screen(Path(sys.argv[1]), duts)
