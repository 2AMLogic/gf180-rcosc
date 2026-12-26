#!/usr/bin/env python3
"""Write the as-drawn #676 extraction with the pin order used by the benches."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "sim" / "pvt-postlayout"))
from pex_pvt_sweep import EXTRACT_PINS, reorder_extracted_header  # noqa: E402

EXTRACTION = HERE / "results" / "20261226T021200Z-extract-as-drawn"
GDS = REPO / "layout" / "cells" / "rcosc_top.gds"


def prepare(extraction: Path, gds: Path, out: Path) -> None:
    report = json.loads((extraction / "rcosc_top.pex.extract.json").read_text())
    gds_hash = hashlib.sha256(gds.read_bytes()).hexdigest()
    if report["provenance"]["input"]["content_hash"] != f"sha256:{gds_hash}":
        raise ValueError("extraction report does not match the GDS")
    source = (extraction / "rcosc_top.pex.spice").read_bytes()
    if report["netlist_sha256"] != hashlib.sha256(source).hexdigest():
        raise ValueError("extraction report does not match the SPICE deck")
    dut = reorder_extracted_header(source.decode(), EXTRACT_PINS.split(","))
    with out.open("x") as f:
        f.write(dut)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new SPICE file")
    prepare(EXTRACTION, GDS, parser.parse_args().out)
