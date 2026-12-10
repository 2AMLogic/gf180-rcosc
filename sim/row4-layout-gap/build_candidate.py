#!/usr/bin/env python3
"""Build a bank candidate's OWN layout and extraction, in a scratch tree (issue #612, row 4).

Candidate `w<K>r<P>`: the sixteen bank pass devices at K x the pre-#337 widths (24/16/12/8/6/5/4/3 um) and RFIX at P % of the pre-#337
length (17.198 um), K decimal, P percent. The committed design/ and layout/ are NOT touched: the generator and the schematic netlist are copied
to OUT/src, edited there, and the cells are drawn by the copy. Needs the pinned geometry toolchain on PATH (klayout-tools 0.4.0 / klayout 0.30.12).
Then the committed recipe applies (sim/cmph-fix/gen_dut.py: `klt extract --parasitics`, P3 ladder x0.70).

Usage: python3 -I build_candidate.py w3r65 OUT [--title TEXT]
"""
import argparse, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim" / "recentre"))
sys.path.insert(0, str(REPO / "sim" / "pvt-postlayout"))
import pexlib as L  # noqa: E402

BASE_W = [24, 16, 12, 8, 6, 5, 4, 3]
BASE_RFIX_UM = 17.198
PINS = "vdd,vss,clk,t0,t1,t2,t3,t4,t5,t6,t7"
DECK = ["poly_res=1k", "mim_cap=cap_mim_1f0_m4m5_noshield"]


def fmt(x):
    return f"{x:.4f}".rstrip("0").rstrip(".")


def edit_netlist(text, k, p):
    rf = round(BASE_RFIX_UM * p / 100, 4)
    n = 0
    def sw(m):
        nonlocal n
        n += 1
        return f"{m.group(1)}{m.group(2)} {m.group(3)} L=0.28u W={fmt(BASE_W[int(m.group(2))] * k)}uu"
    out = re.sub(r"^(X(?:SW|PW))(\d)( \S+ \S+ \S+ \S+ (?:nfet|pfet)_03v3) L=0\.28u W=[\d.]+uu", lambda m: sw(m), text, flags=re.M)
    assert n == 16, n
    out, m = re.subn(r"^(XRFIX \S+ \S+ \S+ ppolyf_u_1k r_width=2u r_length=)[\d.]+u", lambda mo: f"{mo.group(1)}{fmt(rf)}u", out, flags=re.M)
    assert m == 1
    return out, rf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("out", type=Path)
    ap.add_argument("--title", default=None)
    a = ap.parse_args()
    mo = re.fullmatch(r"w([\d.]+)r(\d+)", a.name)
    if not mo:
        sys.exit("name must be w<K>r<P>")
    k, p = float(mo.group(1)), float(mo.group(2))
    src = a.out / "src"
    if a.out.exists():
        sys.exit(f"{a.out} exists (append-only)")
    (src / "layout").mkdir(parents=True)
    (src / "design" / "netlist").mkdir(parents=True)
    for f in ("build_cells.py", "gen_lib.py", "netlist_parse.py"):
        shutil.copy(REPO / "layout" / f, src / "layout" / f)
    text, rf = edit_netlist((REPO / "design/netlist/rcosc_top.spice").read_text(), k, p)
    (src / "design/netlist/rcosc_top.spice").write_text(text)
    # klayout-tools#1551: the generator carries a 0.1 nm layout-only nudge on RFIX; keep it relative to the candidate's own length.
    bc = (src / "layout/build_cells.py").read_text()
    bc, n = re.subn(r"^_RFIX_LENGTH_NUDGE_UM = [\d.]+", f"_RFIX_LENGTH_NUDGE_UM = {rf + 0.0001:.4f}", bc, flags=re.M)
    assert n == 1
    (src / "layout/build_cells.py").write_text(bc)
    r = subprocess.run([sys.executable, str(src / "layout/build_cells.py")], capture_output=True, text=True)
    (a.out / "build_cells.log").write_text(r.stdout + r.stderr)
    if r.returncode:
        sys.exit(r.stderr)
    gds = src / "layout/cells/rcosc_top.gds"
    pexdir = a.out / "pex"
    pexdir.mkdir()
    pex = pexdir / "rcosc_top.pex.spice"
    cmd = ["klt", "extract", str(gds), "--deck", "gf180mcu", "--top", "rcosc_top", "--pdk", "gf180mcuC",
           *[x for o in DECK for x in ("--deck-option", o)], "--pins", PINS, "--parasitics", "-o", str(pex), "--format", "json"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode:
        sys.exit(r.stderr)
    (pexdir / "rcosc_top.pex.extract.json").write_text(r.stdout)
    cards = L.sizing(L.load_cards(pex), mim_wl=(20.0, 10.0), r_scale=0.70)
    t, _ = L.pex.strip_capacitor_model_annotations("\n".join(cards) + "\n")
    t = L.pex.reorder_extracted_header(t, ["vdd", "vss", "clk"] + [f"t{i}" for i in range(8)])
    title = a.title or f"rcosc_top, settled P3 sizing on the candidate {a.name}'s own rebuilt layout (issue #612):"
    (a.out / "rcosc_top_p3_cmphfix.spice").write_text(
        f"* {title}\n* extraction of the candidate's own layout (build_candidate.py), nine ladder lengths x0.70, cap_mim_1f0fF 20u x 10u.\n" + t)
    shutil.copy(gds, a.out / "rcosc_top.gds")
    print("built", a.name, "RFIX", rf, "um")


if __name__ == "__main__":
    main()
