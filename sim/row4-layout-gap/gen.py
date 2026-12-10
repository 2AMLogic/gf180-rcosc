#!/usr/bin/env python3
"""Request generator for a candidate's OWN rebuilt-layout extraction (issue #612). Same benches as sim/row4-w25r75/gen.py (calib / stage / iq),
with the DUT named on the command line instead of fixed.  Launches nothing; submit with sim/row4-w25r75/run.sh.

  gen.py DUT.spice calib OUTDIR PROC:CODE[,CODE...] ...    gen.py DUT.spice stage OUTDIR tt=CODE,ff=CODE,ss=CODE    gen.py DUT.spice iq OUTDIR CODE ...
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "sim"))
from _module_loader import load_module  # noqa: E402

base = load_module("row4_w25r75_gen", REPO / "sim" / "row4-w25r75" / "gen.py", reuse=False)

if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    base.DUT = Path(sys.argv[1])
    base.main([sys.argv[0]] + sys.argv[2:])
