#!/usr/bin/env python3
"""Row-5 margin check for the L 0.7 um candidate (issue #321): deterministic mirror-load length mismatch.  MLOADA (X$65, diode) and
MLOADB (X$66) get independent lengths around 0.7 um (+/-0.1 um, and a common-mode +0.1 um with the opposite device at nominal);
ff median die at calibration code 0x4F, 3.3 V / 27 C reference + 3.0 V at -40 / 85 C, metric as gen_screen.py / screen_table.py.
Usage: gen_row5_mismatch.py OUTDIR   (launches nothing)"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_screen as gs  # noqa: E402
import variant  # noqa: E402

CODE = 0x4F
VARIANTS = {"a07b07": (0.7, 0.7), "a08b07": (0.8, 0.7), "a06b07": (0.6, 0.7), "a07b08": (0.7, 0.8), "a07b06": (0.7, 0.6),
            "a08b08": (0.8, 0.8)}


if __name__ == "__main__":
    src = gs.SRC.read_text()
    duts = {
        name: variant.resize(variant.resize(src, (variant.LOAD[0],), l=la), (variant.LOAD[1],), l=lb)
        for name, (la, lb) in VARIANTS.items()
    }
    gs.write_screen(Path(sys.argv[1]), duts, code=CODE)
