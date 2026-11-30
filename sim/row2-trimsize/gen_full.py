#!/usr/bin/env python3
"""Offline full-curve (256 codes x the three dense-campaign corners) bench
generator for the row-2 finalists (issue #460, step 3).

Same mechanism as gen_screen.py (sizing names from variant.py, testbench and
request bytes from sim/trim-dense/prepare.py unchanged, so a `ctrl` variant
reproduces the committed #87 campaign numbers), but the full 0x00..0xFF code
set at all three dense-campaign corners, in the layout run_set.py reads
(<bench>/<variant>/<corner>/{rcosc_top_<variant>.spice, tb_cXX.spice,
request_cXX.json}).  provenance.json uses the trim-dense request-entry shape,
so sim/trim-dense/analyze.py consumes the bench directly (with a filled
manifest).  Nothing here runs a simulator.

    python3 -I sim/row2-trimsize/gen_full.py --sizing NAME [--sizing NAME] \
        --out /tmp/full-bench
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from gen_screen import SRC, write_bench  # noqa: E402

CORNERS = (("tt", 27.0, 3.3), ("ss", -40.0, 3.0), ("ff", 85.0, 3.6))   # dense-campaign corners


def main() -> int:
    ap = argparse.ArgumentParser(description="row-2 full-curve bench generator (offline)")
    ap.add_argument("--sizing", action="append", required=True, help="sizing name (repeatable)")
    ap.add_argument("--source-netlist", type=Path, default=SRC)
    ap.add_argument("--out", required=True, type=Path, help="NEW (or empty) bench directory")
    args = ap.parse_args()

    names = list(dict.fromkeys(args.sizing))
    return write_bench(args.out, source_netlist=args.source_netlist, names=names,
                       corner_specs=CORNERS, codes=range(256), tb_label="ext",
                       kind="row2-trimsize-full-requests",
                       prov_fields=lambda corners: {"corners": corners},
                       summary="{requests} requests across {variants} variants x {corners} corners -> {out}",
                       include_corner_count=True)


if __name__ == "__main__":
    raise SystemExit(main())
