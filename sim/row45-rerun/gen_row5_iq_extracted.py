#!/usr/bin/env python3
"""Row-8 (ratified Iq, DR-0003 Row 4 "< 500 uA running") on the EXTRACTION of the rebuilt layout (issue #321, DR-0043 follow-up): same
integrator-based iq_run as gen_row5_iq_schematic.py, but the DUT is results/20261112T200335Z-extract-l07/rcosc_top_p3_cmphfix.spice.
Launches nothing.  Usage: gen_row5_iq_extracted.py OUTDIR [CODE ...]   (default codes 0x00 0x80 0xC0 0xFF)"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_row5_iq_schematic as gi  # noqa: E402

import os  # noqa: E402
CONTROL_L1 = os.environ.get("CONTROL_L1") == "1"  # same-recipe extraction of the OLD layout (L=1u loads), sim/cmph-fix/
SRC = (HERE.parent / "cmph-fix" / "rcosc_top_p3_cmphfix.spice") if CONTROL_L1 else (HERE / "results" / "20261112T200335Z-extract-l07" / "rcosc_top_p3_cmphfix.spice")

if __name__ == "__main__":
    codes = [int(c, 0) for c in sys.argv[2:]] or [0x00, 0x80, 0xC0, 0xFF]
    gi.write_iq(Path(sys.argv[1]), SRC.read_text(), codes, netlist_source="extracted")
