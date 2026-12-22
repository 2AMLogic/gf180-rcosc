#!/usr/bin/env python3
"""Build the DR-0023 ladder DRAWN at 0.70x: the candidate's own layout, DRC / LVS / supply ERC and extraction, in a scratch tree (issue #633).

The landed `w2.5r20` bank (DR-0056) with the nine trim-ladder resistor lengths (RFIX, R0..R7) scaled in the NETLIST, so
`layout/build_cells.py` draws them at that length; the switch sizing, the resistor widths and the timing MiM are the landed bank's.
The P3 model of DR-0055 / DR-0056 applies the same factor to the extracted lengths in software; this is that ladder as geometry.

The committed design/ and layout/ are NOT touched: the generator, the LVS references, the ERC spec and the schematic netlist are
copied to a scratch tree, the netlist (and, for the candidate, the two explicit ladder length overrides) is edited in the copy, and
the cells are drawn by the copy under the pinned geometry toolchain (layout/run_checks.sh's pair). Then the layout/run_checks.sh
recipe, in OUT/reports: DRC on all five cells, LVS on all five, the supply ERC on rcosc_top; then the parasitic extraction of
rcosc_top (sim/cmph-fix/gen_dut.py's `klt extract --parasitics`) and the simulated DUT, which is the gen_dut.py recipe with the ladder
left AS EXTRACTED (r_scale 1.0): the actual resistor lengths. A DRC or LVS failure is recorded, not asserted away (a geometry
failure is a reportable outcome of #633); a tool crash is.

Needs the pinned geometry toolchain on PATH. `--control` (scale 1.0, no override edit) reproduces the committed
layout/cells/rcosc_top.gds and the committed raw extraction byte for byte: the proof that the toolchain and this builder are faithful.

Usage: python3 -I build_p3.py OUT [--scale 0.70] [--control] [--scratch DIR]
    writes OUT/build.json, OUT/lengths.md, OUT/design/, OUT/build_cells.diff, OUT/build.txt, OUT/reports/, OUT/pex/, the two GDS and
    the DUT; refuses an OUT that exists (append-only). The scratch tree (default: a temp dir, removed after) holds the edited copies.
"""
import argparse
import difflib
import hashlib
import importlib.metadata as md
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim" / "recentre"))
sys.path.insert(0, str(REPO / "sim" / "pvt-postlayout"))
import pexlib as L  # noqa: E402

LADDER = ["XRFIX"] + [f"XR{i}" for i in range(8)]
#: The two explicit ladder length overrides layout/build_cells.py carries (the klayout-tools#1551 0.1 nm nudges).
OVERRIDES = {"_R1_LENGTH_NUDGE_UM": "XR1", "_RFIX_LENGTH_NUDGE_UM": "XRFIX"}
COPIED = ("layout/build_cells.py", "layout/gen_lib.py", "layout/netlist_parse.py", "layout/erc-supply-spec.json",
          "design/netlist/rcosc_top.spice")
CELLS = ["rcosc_bias", "rcosc_trim_bank", "rcosc_comparator", "rcosc_comparator_p", "rcosc_top"]
PINS = {"rcosc_bias": "vdd,vh,vl,vss,ibias,pb", "rcosc_trim_bank": "p,m,vdd,vss,t0,t1,t2,t3,t4,t5,t6,t7",
        "rcosc_comparator": "vdd,vss,ibias,inp,inn,out", "rcosc_comparator_p": "vdd,vss,pb,inp,inn,out",
        "rcosc_top": "vdd,vss,clk,t0,t1,t2,t3,t4,t5,t6,t7"}
DECK_OPTIONS = {"rcosc_top": ["--deck-option", "poly_res=1k", "--deck-option", "mim_cap=cap_mim_1f0_m4m5_noshield"]}
LVS_OPTIONS = {"rcosc_bias": {"combine_devices": ["nfet"]}, "rcosc_trim_bank": {"parameter_tolerance": 0.001},
               "rcosc_comparator": {"combine_devices": ["nfet"]}, "rcosc_comparator_p": {"combine_devices": ["pfet"]},
               "rcosc_top": {"combine_devices": ["nfet", "pfet"], "flatten_reference": True, "parameter_tolerance": 0.001}}
#: layout/run_checks.sh's ERC build (its ERC_KLT line): the geometry pins above cannot write the provenance block item 11 pins.
ERC_KLT = ["uv", "run", "--quiet", "--with", "klayout-tools==0.8.0", "klt"]
ERC_SUPPLY_RULES = ("erc.unconnected_net", "erc.supply_short", "erc.multiply_driven_net", "erc.missing_tie")
#: sim/cmph-fix/gen_dut.py's parasitic extraction of the top.
PEX_PINS = "vdd,vss,clk,t0,t1,t2,t3,t4,t5,t6,t7"
PEX_DECK = ["poly_res=1k", "mim_cap=cap_mim_1f0_m4m5_noshield"]
RESISTOR_LAYER = (62, 0)
#: what `--control` must reproduce, byte for byte (DR-0056: the committed GDS is the w2.5r20 candidate build's).
COMMITTED_PEX = REPO / "sim" / "row4-w25r20" / "results" / "20261210T080251Z-extract-w25r20" / "pex" / "rcosc_top.pex.spice"
COMMITTED_BUILD_GDS = REPO / "sim" / "row4-layout-gap" / "results" / "20261210T030348Z-build-w2.5r20" / "rcosc_top.gds"
COMMITTED_NETLIST = REPO / "design/netlist/rcosc_top.spice"


def fmt(x: Decimal) -> str:
    """The schematic's own `r_length` text form: 4 decimals, trailing zeros stripped."""
    return f"{x:.4f}".rstrip("0").rstrip(".")


def scale_length(um: str, scale: Decimal) -> str:
    """One ladder length x `scale`, on the schematic's 0.0001 um grid (half-up)."""
    return fmt((Decimal(um) * scale).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def half_nm_tie(um: str) -> bool:
    """True when the 4-decimal length is an exact odd multiple of 0.5 nm (klayout-tools#1551: a 219 nm end contact)."""
    return int(Decimal(um).scaleb(4).to_integral_value()) % 10 == 5


def override_value(um: str) -> str:
    """The drawn length of a ladder resistor the generator overrides: its schematic length, +0.1 nm on a half-nm tie."""
    return fmt(Decimal(um) + Decimal("0.0001")) if half_nm_tie(um) else um


def edit_netlist(text: str, scale: Decimal) -> tuple[str, dict[str, str]]:
    """Scale the nine ladder `r_length`s in a copy of design/netlist/rcosc_top.spice; the bias divider is not touched."""
    lengths: dict[str, str] = {}

    def sw(m: re.Match) -> str:
        assert m.group(1) not in lengths, m.group(1)
        lengths[m.group(1)] = scale_length(m.group(3), scale)
        return f"{m.group(1)} {m.group(2)} ppolyf_u_1k r_width=2u r_length={lengths[m.group(1)]}u"

    out = re.sub(r"^(XRFIX|XR[0-7]) (\S+ \S+ \S+) ppolyf_u_1k r_width=2u r_length=([\d.]+)u", sw, text, flags=re.M)
    assert sorted(lengths) == sorted(LADDER), sorted(lengths)
    assert len(re.findall(r"^XR[A-Z]+ \S+ \S+ \S+ ppolyf_u_1k r_width=2u r_length=(?:100|32)u", out, flags=re.M)) == 4, "bias divider moved"
    return out, lengths


def override_constants(bc: str) -> dict[str, str]:
    """`{ladder name: drawn length}` for the two explicit overrides a build_cells.py text carries."""
    found = {OVERRIDES[c]: v for c, v in re.findall(r"^(_R1_LENGTH_NUDGE_UM|_RFIX_LENGTH_NUDGE_UM) = ([\d.]+)", bc, flags=re.M)}
    assert sorted(found) == sorted(OVERRIDES.values()), found
    return found


def edit_build_cells(bc: str, lengths: dict[str, str]) -> tuple[str, dict[str, str]]:
    """Point the two explicit ladder length overrides at the candidate's own schematic lengths (the 0.1 nm nudge only on a tie)."""
    for const, name in OVERRIDES.items():
        bc, n = re.subn(rf"^{const} = [\d.]+", f"{const} = {override_value(lengths[name])}", bc, flags=re.M)
        assert n == 1, const
    return bc, override_constants(bc)


def run(cmd: list[str], cwd: Path | None = None, timeout: int = 900) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=timeout)
    if r.returncode:
        sys.stderr.write(f"{' '.join(cmd)} exited {r.returncode}\n{r.stderr}")
        raise SystemExit(r.returncode)
    return r.stdout


def check_report(cmd: list[str], path: Path) -> dict:
    """Archive klt DRC/LVS stdout before interpreting its finding or error status."""
    with path.open("x") as report:
        result = subprocess.run(cmd, stdout=report, stderr=subprocess.PIPE, text=True, timeout=900)
    if result.returncode not in (0, 3):
        sys.stderr.write(f"{' '.join(cmd)} exited {result.returncode}\n{result.stderr}")
        raise SystemExit(result.returncode)
    return json.loads(path.read_text())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ladder_cards(pex: Path) -> list[tuple[str, str]]:
    """(instance, r_length_um) of the nine ladder resistors in a raw extraction, in the extractor's own order."""
    out = []
    for c in L.load_cards(pex):
        m = re.match(r"^X\$(\d+) .* ppolyf_u_1k r_length=([\d.]+)U ", c)
        if m and f"{m.group(2)}U" not in L.BIAS_DIVIDER_LENGTHS:
            out.append((m.group(1), m.group(2)))
    return out


def match_extracted(lengths: dict[str, str], ext: list[tuple[str, str]]) -> dict[str, list[str]]:
    """`{ladder name: [instance, extracted length]}`: each resistor takes the extracted card nearest its schematic length
    (the extraction names nothing), one card per resistor, every extracted length within 1.5 nm of the schematic one."""
    assert len(ext) == len(LADDER), ext
    order = sorted((abs(float(e) - float(s)), n, i, e) for n, s in lengths.items() for i, e in ext)
    out: dict[str, list[str]] = {}
    for _, n, i, e in order:
        if n not in out and not any(v[0] == i for v in out.values()):
            out[n] = [i, e]
    assert sorted(out) == sorted(LADDER), out
    for n, (_, e) in out.items():
        assert abs(float(e) - float(lengths[n])) <= 0.0015, (n, lengths[n], e)
    return out


def drawn_lengths(gds: Path, kdb) -> dict[str, str]:
    """The Resistor-marker (62/0) body width of each ladder `res_array` instance of the trim bank, by instance name."""
    ly = kdb.Layout()
    ly.read(str(gds))
    res = ly.find_layer(kdb.LayerInfo(*RESISTOR_LAYER))
    names = {"rfix": "XRFIX", **{f"r{i}": f"XR{i}" for i in range(8)}}
    out = {}
    for inst in ly.top_cell().each_inst():
        m = re.fullmatch(r"(rfix|r[0-7])_\d+", inst.cell.name)
        if m:
            boxes = []  # read each shape while the live iterator is on it
            for s in inst.cell.begin_shapes_rec(res):
                sh = s.shape()
                assert sh.is_box() or sh.is_polygon(), (inst.cell.name, sh.is_null())
                boxes.append(sh.box if sh.is_box() else sh.polygon.bbox())
            assert len(boxes) == 1, (inst.cell.name, len(boxes))
            out[names[m.group(1)]] = fmt(Decimal(str(boxes[0].width())) * Decimal(str(ly.dbu)))
    assert sorted(out) == sorted(LADDER), sorted(out)
    return out


def drc_summary(d: dict) -> dict:
    return {"status": d["status"], "violation_count": d["violation_count"], "rule_counts": d.get("rule_counts"),
            "violations": [{k: x.get(k) for k in ("rule", "layer", "message", "description", "location", "bbox")}
                           for x in (d.get("violations") or [])[:20]]}


def lvs_summary(d: dict) -> dict:
    return {"status": d["status"], "mismatch_count": d.get("mismatch_count"), "error_count": d.get("error_count"),
            "category_counts": d.get("category_counts"), "counts": d.get("counts"),
            "mismatches": [{k: x.get(k) for k in ("category", "severity", "description", "layout", "reference")}
                           for x in (d.get("mismatches") or [])[:20]]}


def checks(src: Path, out: Path, log) -> dict:
    """The layout/run_checks.sh loop (DRC, extract, LVS per cell) and its supply-ERC step, on the scratch tree; recorded, not asserted."""
    reports = out / "reports"
    reports.mkdir()
    cells, refdir = src / "layout" / "cells", src / "layout" / "lvs_ref"
    res: dict = {"cells": {}, "erc": {}}
    for cell in CELLS:
        gds, ref, extracted = cells / f"{cell}.gds", refdir / f"{cell}.spice", reports / f"{cell}.extracted.spice"
        d = check_report(["klt", "drc", str(gds), "--deck", "gf180mcu", "--top", cell, "--format", "json"],
                         reports / f"{cell}.drc.json")
        r = run(["klt", "extract", str(gds), "--deck", "gf180mcu", "--top", cell,
                 *DECK_OPTIONS.get(cell, ["--deck-option", "poly_res=1k"]), "--pins", PINS[cell], "--format", "json",
                 "-o", str(extracted)])
        (reports / f"{cell}.extract.json").write_text(r)
        request = json.dumps({"layout": {"netlist": str(extracted), "top": cell},
                              "reference": {"netlist": str(ref), "top": cell, "form": "subckt-call", "deck": "gf180mcu"},
                              "options": LVS_OPTIONS[cell]})
        l = check_report(["klt", "lvs", request, "--format", "json"], reports / f"{cell}.lvs.json")
        res["cells"][cell] = {"drc": drc_summary(d), "lvs": lvs_summary(l)}
        log.write(f"{cell}: DRC {d['status']} ({d['violation_count']} violation(s)); LVS {l['status']} "
                  f"{l.get('category_counts') or '(no tolerated deltas)'}\n")
    r = subprocess.run(ERC_KLT + ["erc", "layout/cells/rcosc_top.gds", "layout/erc-supply-spec.json", "--format", "json"],
                       capture_output=True, text=True, cwd=src, timeout=1800)
    if r.returncode not in (0, 3):  # klt erc exits 3 whenever the report carries any finding
        sys.stderr.write(f"klt erc exited {r.returncode}\n{r.stderr}")
        raise SystemExit(1)
    (reports / "rcosc_top.erc.json").write_text(r.stdout)
    d = json.loads(r.stdout)
    findings = d.get("erc_findings") or []
    prov = d.get("provenance") or {}
    res["erc"] = {"status": d.get("status"), "exit_code": r.returncode,
                  "supply_findings": len([f for f in findings if f["rule"] in ERC_SUPPLY_RULES]),
                  "floating_gate_findings": len([f for f in findings if f["rule"] == "erc.floating_gate"]),
                  "finding_rules": sorted({f["rule"] for f in findings}),
                  "provenance_klt_version": prov.get("klt_version"),
                  "input_content_hash": (prov.get("input") or {}).get("content_hash"),
                  "spec_content_hash": (prov.get("spec") or {}).get("content_hash")}
    log.write(f"ERC: {json.dumps(res['erc'])}\n")
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--scale", default="0.70")
    ap.add_argument("--control", action="store_true", help="scale 1.0, no override edit: reproduce the committed GDS and extraction")
    ap.add_argument("--scratch", type=Path, default=None, help="where the edited copies live (default: a temp dir, removed after)")
    a = ap.parse_args()
    out = a.out.resolve()
    if out.exists():
        sys.exit(f"{out} exists (append-only)")
    scratch = a.scratch.resolve() if a.scratch else Path(tempfile.mkdtemp(prefix="p3drawn-"))
    if a.scratch and scratch.exists():
        sys.exit(f"{scratch} exists")
    scale = Decimal("1.0") if a.control else Decimal(a.scale)
    dut_name = "rcosc_top_asdrawn.spice" if a.control else "rcosc_top_p3drawn.spice"
    import klayout.db as kdb
    tool = {"klt": md.version("klayout-tools"), "klayout": md.version("klayout")}
    out.mkdir(parents=True)
    src = scratch / "src"
    for f in COPIED:
        (src / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / f, src / f)
    (src / "layout" / "cells").mkdir()
    net_in = (src / "design/netlist/rcosc_top.spice").read_text()
    net, lengths = edit_netlist(net_in, scale)
    (src / "design/netlist/rcosc_top.spice").write_text(net)
    bc_in = (src / "layout/build_cells.py").read_text()
    if a.control:
        bc, drawn = bc_in, override_constants(bc_in)
    else:
        bc, drawn = edit_build_cells(bc_in, lengths)
    (src / "layout/build_cells.py").write_text(bc)
    (out / "design").mkdir()
    shutil.copy(src / "design/netlist/rcosc_top.spice", out / "design/rcosc_top.spice")
    diff = list(difflib.unified_diff(net_in.splitlines(), net.splitlines(), "a/design/netlist/rcosc_top.spice",
                                     "b/design/netlist/rcosc_top.spice", lineterm="", n=0))
    diff += list(difflib.unified_diff(bc_in.splitlines(), bc.splitlines(), "a/layout/build_cells.py",
                                      "b/layout/build_cells.py", lineterm="", n=0))
    (out / "build_cells.diff").write_text("\n".join(diff) + "\n")
    with open(out / "build.txt", "w") as log:
        log.write(f"builder runtime: klayout-tools {tool['klt']}, klayout {tool['klayout']}\n")
        log.write(run([sys.executable, str(src / "layout/build_cells.py")]))
        log.write("\n")
        res = checks(src, out, log)
    cells = src / "layout" / "cells"
    for f in ("rcosc_top.gds", "rcosc_trim_bank.gds"):
        shutil.copy(cells / f, out / f)
    pexdir = out / "pex"
    pexdir.mkdir()
    pex = pexdir / "rcosc_top.pex.spice"
    r = run(["klt", "extract", str(cells / "rcosc_top.gds"), "--deck", "gf180mcu", "--top", "rcosc_top", "--pdk", "gf180mcuC",
             *[x for o in PEX_DECK for x in ("--deck-option", o)], "--pins", PEX_PINS, "--parasitics", "-o", str(pex),
             "--format", "json"], timeout=1800)
    (pexdir / "rcosc_top.pex.extract.json").write_text(r)
    cards = L.sizing(L.load_cards(pex), mim_wl=(20.0, 10.0), r_scale=1.0)
    t, _ = L.pex.strip_capacitor_model_annotations("\n".join(cards) + "\n")
    t = L.pex.reorder_extracted_header(t, ["vdd", "vss", "clk"] + [f"t{i}" for i in range(8)])
    what = ("the committed bank AS DRAWN (control)" if a.control
            else f"the DR-0023 ladder drawn at {a.scale}x of the landed w2.5r20 lengths (issue #633)")
    dut = out / dut_name
    dut.write_text(f"* rcosc_top, {what} on its own rebuilt layout:\n"
                   "* parasitic-annotated extraction of this build's rcosc_top.gds with the PDK cap_mim_1f0fF 20u x 10u timing\n"
                   "* MiM and the nine trim-ladder poly resistor lengths AS EXTRACTED (r_scale 1.0): the gen_dut.py recipe without the\n"
                   "* x0.70 ladder transform, so the simulated resistors are the drawn ones. Nothing else edited.\n" + t)
    gds = drawn_lengths(cells / "rcosc_trim_bank.gds", kdb)
    ext = match_extracted(lengths, ladder_cards(pex))
    table = [{"name": n, "schematic_um": lengths[n], "drawn_um": drawn.get(n, lengths[n]), "override_um": drawn.get(n),
              "marker_um": gds[n], "extracted_um": ext[n][1], "pex_instance": f"${ext[n][0]}"} for n in LADDER]
    ctrl = None
    if a.control:
        top = (cells / "rcosc_top.gds").read_bytes()
        ctrl = {"gds_sha256": sha256(cells / "rcosc_top.gds"), "committed_gds_sha256": sha256(REPO / "layout/cells/rcosc_top.gds"),
                "gds_identical": top == (REPO / "layout/cells/rcosc_top.gds").read_bytes(),
                "build_gds_identical": COMMITTED_BUILD_GDS.is_file() and top == COMMITTED_BUILD_GDS.read_bytes(),
                "pex_identical": COMMITTED_PEX.is_file() and pex.read_bytes() == COMMITTED_PEX.read_bytes()}
    hashes = {"rcosc_top.gds": sha256(out / "rcosc_top.gds"), "rcosc_trim_bank.gds": sha256(out / "rcosc_trim_bank.gds"),
              "pex/rcosc_top.pex.spice": sha256(pex), dut_name: sha256(dut),
              "design/rcosc_top.spice": sha256(out / "design/rcosc_top.spice"),
              "layout/build_cells.py (edited copy)": sha256(src / "layout/build_cells.py")}
    inputs = {f: sha256(REPO / f) for f in ("design/netlist/rcosc_top.spice", "layout/build_cells.py", "layout/gen_lib.py",
                                            "layout/netlist_parse.py", "layout/cells/rcosc_top.gds",
                                            "layout/cells/rcosc_trim_bank.gds", "layout/erc-supply-spec.json")}
    drc_all = {c: res["cells"][c]["drc"]["status"] for c in CELLS}
    lvs_all = {c: res["cells"][c]["lvs"]["status"] for c in CELLS}
    rec = {"kind": "row4-p3-drawn-build", "mode": "control" if a.control else "p3-drawn", "scale": str(scale),
           "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "git_head": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=REPO).stdout.strip(),
           "toolchain": tool | {"erc": "klayout-tools==0.8.0 (layout/run_checks.sh ERC_KLT)"},
           "method": "layout/build_cells.py on an edited copy of design/netlist/rcosc_top.spice (nine ladder r_length x scale); the "
                     "layout/run_checks.sh DRC / extract / LVS loop and supply ERC; klt extract --parasitics (sim/cmph-fix/gen_dut.py) "
                     "with the gen_dut.py recipe at r_scale 1.0",
           "inputs_sha256": inputs, "lengths": table, "drc": drc_all, "lvs": lvs_all, "erc": res["erc"], "checks": res,
           "control": ctrl, "hashes": hashes, "dut": dut_name}
    (out / "build.json").write_text(json.dumps(rec, indent=2) + "\n")
    lines = [f"# Ladder lengths, `{rec['mode']}` (um)", "",
             "| resistor | schematic (`r_length`) | drawn (generator request) | explicit override | Resistor 62/0 box (1 nm grid) | "
             "extracted (`klt extract`) |", "|---|---|---|---|---|---|"]
    lines += [f"| {r['name'][1:]} | {r['schematic_um']} | {r['drawn_um']} | {r['override_um'] or '-'} | {r['marker_um']} | "
              f"{r['extracted_um']} |" for r in table]
    lines += ["", "DRC: " + ", ".join(f"{c} {drc_all[c]}" for c in CELLS) + ".", "",
              "LVS: " + ", ".join(f"{c} {lvs_all[c]}" for c in CELLS) + ".", "",
              f"ERC: status {res['erc']['status']}, supply findings {res['erc']['supply_findings']}, floating-gate findings "
              f"{res['erc']['floating_gate_findings']} (the disclosed Contact-omission artifact, graded absent by item 11).", ""]
    (out / "lengths.md").write_text("\n".join(lines))
    if not a.scratch:
        shutil.rmtree(scratch, ignore_errors=True)
    print(json.dumps({"mode": rec["mode"], "drc": drc_all, "lvs": lvs_all, "erc": res["erc"], "control": ctrl}, indent=1))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
