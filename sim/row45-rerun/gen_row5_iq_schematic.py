#!/usr/bin/env python3
"""Row-8 (ratified Iq, DR-0003 Row 4 "< 500 uA running") on the REAL regenerated schematic netlist (issue #321): the running supply current
-i(VDD) averaged over 20 whole periods (clk rising edges 5..25, the sim/iq/iq_sweep.py `iq_run` window), as a `klt sim` request set instead of
the local sim/iq driver.  Grid per request: tt/ff/ss x -40/27/85 C at one supply; one request per (code, supply).  CONTROL_L1=1 = same-netlist
control with MLOADA/MLOADB at L=1u.  Reuses gen_row5_schematic.py's DUT text.  Launches nothing.
Usage: gen_row5_iq_schematic.py OUTDIR [CODE ...]   (default codes 0x00 0x80 0xC0 0xFF)"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim"))
sys.path.insert(0, str(REPO / "sim" / "pvt"))
sys.path.insert(0, str(HERE))
from _request_builder import build_request  # noqa: E402
from harness.bench import INTEG_LINES, fosc_meas, iq_run_measurements, vdd_tag  # noqa: E402
from pvt_sweep import process_sections  # noqa: E402
import gen_calib_requests as gc  # noqa: E402
import gen_row5_schematic as g5  # noqa: E402

VDDS = (3.0, 3.3, 3.6)
PROCS = ("tt", "ff", "ss")
TEMPS = [-40.0, 27.0, 85.0]


def request(proc_list, code, vdd, *, netlist=None, netlist_source="schematic"):
    netlist = f"tb_c{code:02X}_{vdd_tag(vdd)}.spice" if netlist is None else netlist
    # f_ta / f_tb give the 20-period window (clk rising edges 5..25).  klt sim emits every .meas at deck level, so neither FROM='f_ta' nor an
    # AVG with TRIG/TARG works; instead the bench integrates the supply current on a 1 nF capacitor (INTEG_LINES) and iq_run is the charge
    # gained between the same two edges over their time difference (positive = current drawn from VDD).
    return build_request(netlist, netlist_source=netlist_source,
                         corners={"process": [{"name": p, "sections": process_sections(p)} for p in proc_list],
                                  "temperature_c": TEMPS},
                         analysis={"kind": "tran", "args": "200p 4000n"},
                         measurements=fosc_meas(vdd)[:2] + iq_run_measurements(vdd),
                         capacity_wait_s=600, timeout_s=1800)


def write_iq(out: Path, dut: str, codes, *, netlist_source: str = "schematic", req_prefix: str = "request") -> list:
    """Write the DUT text plus the integrator bench and request of every code over VDDS / PROCS / TEMPS; returns the request
    paths (`<req_prefix>_c<code>_v<vdd>.json`).  Callers pass their own DUT text and `netlist_source` instead of re-emitting."""
    out.mkdir(parents=True, exist_ok=True)
    (out / gc.DUT).write_text(dut)
    names = []
    for code in codes:
        for vdd in VDDS:
            r = request(PROCS, code, vdd, netlist_source=netlist_source)
            (out / r["netlist"]).write_text(gc.bench(code, vdd) + INTEG_LINES)
            p = out / f"{req_prefix}_c{code:02X}_{vdd_tag(vdd)}.json"
            p.write_text(json.dumps(r, indent=2) + "\n")
            names.append(p)
    return names


if __name__ == "__main__":
    codes = [int(c, 0) for c in sys.argv[2:]] or [0x00, 0x80, 0xC0, 0xFF]
    write_iq(Path(sys.argv[1]), g5.dut_text(False), codes)
