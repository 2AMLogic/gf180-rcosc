#!/usr/bin/env python3
"""Build the DR-0023 ladder DRAWN at 0.70x: the candidate's own layout, DRC / LVS / supply ERC and extraction, in a scratch tree (issue #633).

Scale the nine schematic lengths once in a scratch tree. The layout generator snaps them to the manufacturing grid.
Run the geometry checks and archive the DRC, LVS and supply ERC reports. Extract the top with the same toolchain as
the current control extraction and use the as-drawn DUT from sim/row4-hres/prepare_dut.py. The December 21 evidence
used the earlier generator and is replayed separately by tables_p3.py.

Use the geometry pins from layout/run_checks.sh on PATH. The control compares the rebuilt GDS and raw extraction
with the committed versions. DRC and LVS findings are recorded, while tool errors stop the build.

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
sys.path.insert(0, str(REPO / "sim" / "row4-hres"))
import pexlib as L  # noqa: E402
import prepare_dut  # noqa: E402

LADDER = ["XRFIX"] + [f"XR{i}" for i in range(8)]
COPIED = ("layout/build_cells.py", "layout/gen_lib.py", "layout/netlist_parse.py", "layout/erc-supply-spec.json",
          "design/netlist/rcosc_top.spice")
CELLS = ["rcosc_bias", "rcosc_trim_bank", "rcosc_comparator", "rcosc_comparator_p", "rcosc_top"]
PINS = {"rcosc_bias": "vdd,vh,vl,vss,ibias,pb", "rcosc_trim_bank": "p,m,vdd,vss,t0,t1,t2,t3,t4,t5,t6,t7",
        "rcosc_comparator": "vdd,vss,ibias,inp,inn,out", "rcosc_comparator_p": "vdd,vss,pb,inp,inn,out",
        "rcosc_top": "vdd,vss,clk,t0,t1,t2,t3,t4,t5,t6,t7"}
DECK_OPTIONS = {"rcosc_top": ["--deck-option", "poly_res=1k", "--deck-option", "mim_cap=cap_mim_1f0_m4m5_noshield"]}
LVS_OPTIONS = {"rcosc_bias": {"combine_devices": ["nfet"]}, "rcosc_trim_bank": {"parameter_tolerance": 0.003},
               "rcosc_comparator": {"combine_devices": ["nfet"]}, "rcosc_comparator_p": {"combine_devices": ["pfet"]},
               "rcosc_top": {"combine_devices": ["nfet", "pfet"], "flatten_reference": True, "parameter_tolerance": 0.003}}
#: layout/run_checks.sh's ERC build (its ERC_KLT line): the geometry pins above cannot write the provenance block item 11 pins.
ERC_KLT = ["uv", "run", "--quiet", "--with", "klayout-tools==0.8.0", "klt"]
ERC_SUPPLY_RULES = ("erc.unconnected_net", "erc.supply_short", "erc.multiply_driven_net", "erc.missing_tie")
# Match the extraction used by the redrawn high-sheet resistor benches.
PEX_KLT = ["uv", "run", "--no-project", "--with", "klayout-tools==0.10.0", "--with", "klayout==0.30.13", "klt"]
PEX_PINS = "vdd,vss,clk,t0,t1,t2,t3,t4,t5,t6,t7"
PEX_DECK = ["poly_res=1k", "mim_cap=cap_mim_1f0_m4m5_noshield"]
BODY_LAYER = (110, 5)  # RES_MK between the Pplus heads. Layer 62/0 also encloses the heads.
COMMITTED_PEX = prepare_dut.EXTRACTION / "rcosc_top.pex.spice"


def fmt(x: Decimal) -> str:
    """The schematic's own `r_length` text form: 4 decimals, trailing zeros stripped."""
    return f"{x:.4f}".rstrip("0").rstrip(".")


def scale_length(um: str, scale: Decimal) -> str:
    """One ladder length x `scale`, on the schematic's 0.0001 um grid (half-up)."""
    return fmt((Decimal(um) * scale).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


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


def match_extracted(markers: dict[str, str], ext: list[tuple[str, str]]) -> dict[str, list[str]]:
    """Match the unnamed extracted cards to the actual GDS markers, including the grid snap."""
    by_length = {Decimal(length): [instance, length] for instance, length in ext}
    if len(ext) != len(LADDER) or len(by_length) != len(ext) or set(markers) != set(LADDER):
        raise ValueError("expected nine distinct ladder lengths in the GDS and extraction")
    if set(by_length) != {Decimal(length) for length in markers.values()}:
        raise ValueError(f"extracted lengths differ from GDS markers: {ext} vs {markers}")
    return {name: by_length[Decimal(length)] for name, length in markers.items()}


def drawn_lengths(gds: Path, kdb) -> dict[str, str]:
    """Read the body length of each ladder resistor from its RES_MK shape."""
    ly = kdb.Layout()
    ly.read(str(gds))
    res = ly.find_layer(kdb.LayerInfo(*BODY_LAYER))
    if res is None:
        raise ValueError(f"{gds}: missing RES_MK layer {BODY_LAYER}")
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
    res: dict = {"cells": {}, "erc": {}, "geometry": {}}
    for name in ("check_implants", "check_hres", "check_gate_geometry", "check_grid"):
        cmd = [sys.executable, "-I", str(REPO / "layout" / f"{name}.py")]
        targets = [cells / "rcosc_top.gds"] if name == "check_hres" else sorted(cells.glob("*.gds"))
        cmd.extend(map(str, targets))
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        (reports / f"{name}.txt").write_text(result.stdout + result.stderr)
        if result.returncode not in (0, 1):
            raise SystemExit(result.returncode)
        res["geometry"][name] = "pass" if result.returncode == 0 else "fail"
        log.write(f"{name}: {res['geometry'][name]}\n")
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
    ap.add_argument("--control", action="store_true", help="scale 1.0: compare with the committed GDS and extraction")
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
    (out / "design").mkdir()
    shutil.copy(src / "design/netlist/rcosc_top.spice", out / "design/rcosc_top.spice")
    diff = list(difflib.unified_diff(net_in.splitlines(), net.splitlines(), "a/design/netlist/rcosc_top.spice",
                                     "b/design/netlist/rcosc_top.spice", lineterm="", n=0))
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
    r = run([*PEX_KLT, "extract", str(cells / "rcosc_top.gds"), "--deck", "gf180mcu", "--top", "rcosc_top", "--pdk", "gf180mcuC",
             *[x for o in PEX_DECK for x in ("--deck-option", o)], "--pins", PEX_PINS, "--parasitics", "-o", str(pex),
             "--format", "json"], timeout=1800)
    (pexdir / "rcosc_top.pex.extract.json").write_text(r)
    dut = out / dut_name
    prepare_dut.prepare(pexdir, cells / "rcosc_top.gds", dut)
    gds = drawn_lengths(cells / "rcosc_trim_bank.gds", kdb)
    ext = match_extracted(gds, ladder_cards(pex))
    table = [{"name": n, "schematic_um": lengths[n], "drawn_um": gds[n], "marker_um": gds[n],
              "extracted_um": ext[n][1], "pex_instance": f"${ext[n][0]}"} for n in LADDER]
    ctrl = None
    if a.control:
        top = (cells / "rcosc_top.gds").read_bytes()
        ctrl = {"gds_sha256": sha256(cells / "rcosc_top.gds"), "committed_gds_sha256": sha256(REPO / "layout/cells/rcosc_top.gds"),
                "gds_identical": top == (REPO / "layout/cells/rcosc_top.gds").read_bytes(),
                "pex_identical": COMMITTED_PEX.is_file() and pex.read_bytes() == COMMITTED_PEX.read_bytes()}
    hashes = {"rcosc_top.gds": sha256(out / "rcosc_top.gds"), "rcosc_trim_bank.gds": sha256(out / "rcosc_trim_bank.gds"),
              "pex/rcosc_top.pex.spice": sha256(pex), dut_name: sha256(dut),
              "design/rcosc_top.spice": sha256(out / "design/rcosc_top.spice"),
              "layout/build_cells.py": sha256(src / "layout/build_cells.py")}
    inputs = {f: sha256(REPO / f) for f in ("design/netlist/rcosc_top.spice", "layout/build_cells.py", "layout/gen_lib.py",
                                            "layout/netlist_parse.py", "layout/cells/rcosc_top.gds",
                                            "layout/cells/rcosc_trim_bank.gds", "layout/erc-supply-spec.json")}
    drc_all = {c: res["cells"][c]["drc"]["status"] for c in CELLS}
    lvs_all = {c: res["cells"][c]["lvs"]["status"] for c in CELLS}
    rec = {"kind": "row4-p3-drawn-build", "mode": "control" if a.control else "p3-drawn", "scale": str(scale),
           "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "git_head": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=REPO).stdout.strip(),
           "toolchain": tool | {"erc": "klayout-tools==0.8.0 (layout/run_checks.sh ERC_KLT)"},
           "method": "Scale the schematic once, draw on the 5 nm grid, run layout checks, then extract with "
                     "klayout-tools 0.10.0 and prepare the as-drawn DUT with sim/row4-hres/prepare_dut.py",
           "inputs_sha256": inputs, "lengths": table, "drc": drc_all, "lvs": lvs_all, "erc": res["erc"], "checks": res,
           "control": ctrl, "hashes": hashes, "dut": dut_name}
    (out / "build.json").write_text(json.dumps(rec, indent=2) + "\n")
    lines = [f"# Ladder lengths, `{rec['mode']}` (um)", "",
             "| resistor | schematic (`r_length`) | drawn (RES_MK 110/5) | "
             "extracted (`klt extract`) |", "|---|---|---|---|"]
    lines += [f"| {r['name'][1:]} | {r['schematic_um']} | {r['drawn_um']} | "
              f"{r['extracted_um']} |" for r in table]
    lines += ["", "Geometry checks: " + ", ".join(f"{name} {status}" for name, status in res["geometry"].items()) + ".",
              "", "DRC: " + ", ".join(f"{c} {drc_all[c]}" for c in CELLS) + ".", "",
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
