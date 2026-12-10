#!/usr/bin/env python3
"""The AS-DRAWN simulation model of the landed `w2.5r20` bank (issue #614).

`sim/cmph-fix/gen_dut.py` turns the raw extraction of `layout/cells/rcosc_top.gds` into the campaign's P3 model:
the PDK `cap_mim_1f0fF` 20u x 10u subckt in place of the extractor's fixed timing capacitor, the pin order of the
schematic, and the nine trim-ladder resistor lengths x0.70 (DR-0023, still `proposed`). This script applies the same
recipe WITHOUT the ladder scaling, so the nine lengths stay as the committed GDS draws them (`RFIX` 3.44U as
extracted, against 2.408U simulated on the P3 model). It reads the committed raw extraction, so it needs no
`klt extract` and no pinned geometry toolchain. Launches nothing.

Usage: python3 -I gen_asdrawn.py [--pex RAW.spice] --out DIR [--title TEXT]
    writes DIR/rcosc_top_asdrawn.spice; refuses a directory that already holds it (append-only)
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim" / "recentre"))
sys.path.insert(0, str(REPO / "sim" / "pvt-postlayout"))
import pexlib as L  # noqa: E402

RAW = HERE / "results" / "20261210T080251Z-extract-w25r20" / "pex" / "rcosc_top.pex.spice"
DUT_NAME = "rcosc_top_asdrawn.spice"
TITLE = "rcosc_top, AS-DRAWN ladder of the landed w2.5r20 bank on its committed layout (issue #614):"
HEADER_LINES = 4
PINS = ["vdd", "vss", "clk"] + [f"t{i}" for i in range(8)]


def model(pex: Path, r_scale: float) -> str:
    """The gen_dut.py recipe on one raw extraction: PDK timing MiM, schematic pin order, ladder lengths x `r_scale`."""
    cards = L.sizing(L.load_cards(pex), mim_wl=(20.0, 10.0), r_scale=r_scale)
    text, _ = L.pex.strip_capacitor_model_annotations("\n".join(cards) + "\n")
    return L.pex.reorder_extracted_header(text, PINS)


def write(pex: Path, out: Path, title: str = TITLE) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    dst = out / DUT_NAME
    if dst.exists():
        raise FileExistsError(f"{dst} exists (append-only)")
    dst.write_text(
        f"* {title}\n"
        "* parasitic-annotated extraction of layout/cells/rcosc_top.gds with the PDK cap_mim_1f0fF 20u x 10u timing\n"
        "* MiM and the nine trim-ladder poly resistor lengths AS EXTRACTED: no DR-0023 x0.70 transform, so this is\n"
        "* the bank the committed GDS draws (RFIX 3.44U). Same recipe as sim/cmph-fix/gen_dut.py with r_scale 1.0.\n"
        + model(pex, 1.0))
    return dst


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pex", type=Path, default=RAW, help="raw `klt extract --parasitics` netlist of the committed GDS")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--title", default=TITLE)
    a = ap.parse_args(argv)
    print(write(a.pex, a.out, a.title))


if __name__ == "__main__":
    main(sys.argv[1:])
