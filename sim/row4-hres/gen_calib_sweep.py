#!/usr/bin/env python3
"""One-job calibration scan for the as-drawn row 1-4 campaign (issue #676).

`gen_calib_requests.py` (through sim/row4-layout-gap/gen.py calib) writes one static-source bench per (die, code),
so a scan needs one fleet job per code. On 2026-12-27 the Spot fleet took longer than the client's launch grace to
start them (19 of 20 `not_launched`), so this writes the same measurement -- `fosc` over clk edges 5 and 25 at VDD/2,
27 C / 3.3 V, `tran 200p 1200n` -- as ONE `corners.params` sweep of the top-level `.param code`, the bench
sim/pvt-postlayout/klt-trim/gen_requests.py (#693) ran on the same extraction. The static form measured
48.6766 MHz at `ff` / 0xAC on this deck and the sweep form 48.6766 MHz on the same raw SPICE (#693), so the two
benches read alike; `--codes` accepts any list to extend a scan in a fresh directory.

The as-drawn deck (`prepare_dut.py`) already carries the ideal-vsubs-to-vss return and the schematic pin order, so
the bench adds neither a second substrate return nor a header rewrite. Launches nothing; submit with
`klt sim --batch-set request_*.json --backend batch --wait-for-capacity 600`.

Usage: python3 -I gen_calib_sweep.py --dut DUT.spice --out OUTDIR [--codes 0xA9,0xAA,...] [--tag NAME]
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "sim"))
sys.path.insert(0, str(REPO / "sim" / "pvt"))
from _module_loader import load_module  # noqa: E402
from _request_builder import build_request  # noqa: E402
from harness.bench import STAT_PARAMS, fosc_meas  # noqa: E402
from pvt_sweep import process_sections  # noqa: E402

#: the `.param code` bit decode and `VT<i>` cards of the #693 sweep, imported rather than retyped
klt_trim = load_module("klt_trim_gen", REPO / "sim" / "pvt-postlayout" / "klt-trim" / "gen_requests.py", reuse=False)
bit_decode_params, trim_pin_param_sources = klt_trim.bit_decode_params, klt_trim.trim_pin_param_sources

#: The 20 codes of the first static scan (sim/row4-hres/results/20261227T171655Z-as-drawn/calib): the two `ff`
#: branches the 0xBC -> 0xC0 carry leaves (0xA9-0xAD, 0xBF-0xC2) and one window each for `tt` (0xD2-0xD6) and
#: `ss` (0xE7-0xEC), centred on the #693 sweep of the same raw SPICE.
DEFAULT_CODES = [0xA9, 0xAA, 0xAB, 0xAC, 0xAD, 0xBF, 0xC0, 0xC1, 0xC2,
                 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xE7, 0xE8, 0xE9, 0xEA, 0xEB, 0xEC]
VDD = 3.3
DIES = ("tt", "ff", "ss")


def bench(dut_name: str, vdd: float = VDD) -> str:
    return "\n".join([
        f"* rcosc_top as-drawn calibration sweep, VDD={vdd:g} V, trim code = .param code (gen_calib_sweep.py, issue #676)",
        STAT_PARAMS,
        ".param code=0",
        *bit_decode_params(),
        f'.include "{dut_name}"',
        "XXDUT vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7 rcosc_top",
        f"VDD vdd 0 DC {vdd:g}",
        *trim_pin_param_sources(vdd),
    ]) + "\n"


def request(tb: str, codes: list[int], vdd: float = VDD) -> dict:
    units = len(DIES) * len(codes)
    return build_request(
        tb, netlist_source="extracted",
        corners={"process": [{"name": n, "sections": process_sections(n)} for n in DIES],
                 "temperature_c": [27.0], "params": {"code": codes}},
        analysis={"kind": "tran", "args": "200p 1200n"},
        measurements=fosc_meas(vdd, ta="ta", tb="tb"),
        capacity_wait_s=600,
        # 60 units at 50 s, or any smaller scan, stays inside the fleet's 1 h whole-job ceiling
        timeout_s=max(20, min(50, int((3600 - 120) // units))))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dut", type=Path, required=True, help="the prepared as-drawn deck (prepare_dut.py)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--codes", default=None, help="comma-separated hex codes (default: the first static scan's 20)")
    ap.add_argument("--tag", default="calib", help="file stem for the bench and request")
    a = ap.parse_args()
    codes = DEFAULT_CODES if a.codes is None else sorted({int(c, 0) for c in a.codes.split(",")})
    if not all(0 <= c <= 255 for c in codes):
        ap.error("--codes must be 8-bit trim codes, 0x00-0xFF")
    a.out.mkdir(parents=True, exist_ok=False)
    dut = a.out / "rcosc_top_as_drawn.spice"
    dut.write_bytes(a.dut.read_bytes())
    (a.out / f"tb_{a.tag}.spice").write_text(bench(dut.name))
    (a.out / f"request_{a.tag}.json").write_text(json.dumps(request(f"tb_{a.tag}.spice", codes), indent=2) + "\n")
    print(f"{a.out / f'request_{a.tag}.json'}: {len(DIES)} dies x {len(codes)} codes = {len(DIES) * len(codes)} units")


if __name__ == "__main__":
    main()
