#!/usr/bin/env python3
"""Nominal-die row 2 / 4 / 5 / 8 requests on the DUT extracted from the REBUILT layout (issue #337; the adopted `w2.5r75` bank, DR-0054).

Same benches as sim/row4-w3r65/gen.py, on `results/20261207T112213Z-extract-w25r75/rcosc_top_p3_cmphfix.spice` (extraction of the rebuilt
layout/cells/rcosc_top.gds + the DR-0023 P3 transform) instead of netlist text on the old extraction. The new extraction renumbers its nets, so
the stage run is frequency-only (no probe pins), as sim/row45-rerun/gen_row5_extracted.py does. Launches nothing; submit with run.sh.

  gen.py calib OUTDIR PROC:CODE[,CODE...] [PROC:CODE,...]   per-die calibration scan (27 C / 3.3 V), one request per code
  gen.py stage OUTDIR tt=CODE,ff=CODE,ss=CODE               9 requests: 3 dies x 3 supplies, each over -40 / 27 / 85 C
  gen.py iq OUTDIR [CODE ...]                               running Iq (row 8): all three dies at each code, 3 supplies x 3 temperatures
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim" / "row45-attribution"))
sys.path.insert(0, str(REPO / "sim" / "row45-rerun"))
import gen_calib_requests as gc  # noqa: E402
import gen_stage_requests as gs  # noqa: E402

#: `ROW4_DUT` selects a later layout revision's extraction (issue #675).
DUT = Path(os.environ.get("ROW4_DUT") or HERE / "results" / "20261207T112213Z-extract-w25r75" / "rcosc_top_p3_cmphfix.spice")


def main(argv: list[str]) -> None:
    if len(argv) < 3 or (len(argv) < 4 and argv[1] != "iq"):
        sys.exit(__doc__)
    mode, out = argv[1], Path(argv[2])
    text = DUT.read_text()
    if mode == "calib":
        gc.write_calib(out, text, argv[3:])
    elif mode == "stage":
        codes = {k: int(v, 0) for k, v in (p.split("=") for p in argv[3].split(","))}
        for n in gs.generate(out, dut_text=text, codes=codes, probes=(), probe_dut=False, freq_only=True):
            print(n)
    elif mode == "iq":
        import gen_row5_iq_schematic as gi
        codes = [int(c, 0) for c in argv[3:]]
        gi.write_iq(out, text, codes, netlist_source="extracted")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
