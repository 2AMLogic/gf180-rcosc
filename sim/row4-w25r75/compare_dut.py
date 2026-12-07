#!/usr/bin/env python3
"""Offline comparison of the settled DUT on the REBUILT layout against the sim-only `w2.5r75` variant (issue #337).

The variant search (DR-0045 / DR-0047 / DR-0052) measured `w2.5r75` as netlist text on the extraction of the OLD layout
(`sim/row45-rerun/results/20261112T200335Z-extract-l07/rcosc_top_p3_cmphfix.spice`, 16 bank pass devices at 2.5 x W and the
base resistor X$91 at 75 % length, `sim/row4-nonron/variant.py`), parasitics unchanged. This script checks that the DUT extracted
from the rebuilt `layout/cells/rcosc_top.gds` is the same circuit at the device level:

  1. every `X$` device card has the same model and the same parameters (L/W/AS/AD/PS/PD, r_length/r_width), node names aside;
  2. the connectivity is the same: nets are formed through the extractor's star-resistance cards and compared as sets of
     (device, terminal) plus block pins, so the extraction's renumbered net names do not matter;
  3. the parasitic cards are counted and summed on both sides -- they are NOT expected to match: the rebuilt cell has different
     wiring, and that difference is what the re-extraction is for.

Nothing here runs a simulator. Usage (repo root):

  python3 -I sim/row4-w25r75/compare_dut.py EXTRACT_RUNDIR      # writes EXTRACT_RUNDIR/compare_vs_variant.md
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim"))
from _module_loader import load_module  # noqa: E402

variant = load_module("variant_row4", REPO / "sim" / "row4-nonron" / "variant.py", reuse=False)
OLD_DUT = REPO / "sim" / "row45-rerun" / "results" / "20261112T200335Z-extract-l07" / "rcosc_top_p3_cmphfix.spice"
NAME = "w2.5r75"
#: relative tolerance on a device parameter: the extractor writes lengths on a 1 nm grid, so
#: 12.0386 x 0.75 = 9.02895 um (variant) reads 9.02930 um on the rebuilt layout (RFIX drawn
#: at 12.8986 um, extracted as 12.899 um, x 0.70).
RTOL = 1e-4


_NUM = re.compile(r"^[-+0-9.eE]+")


def _float(tok: str) -> float:
    """Numeric prefix of a SPICE literal (`0.28U`, `25.2P`, `20u`, `1`)."""
    return float(_NUM.match(tok).group())


def devices(text: str) -> dict:
    """`{name: (model, nodes, {param: value})}` for every `X$` device card."""
    out = {}
    for line in text.split("\n"):
        if line.startswith("X$"):
            t = line.split()
            params = {k: _float(v) for k, v in (p.split("=") for p in t[1:] if "=" in p)}
            rest = [p for p in t[1:] if "=" not in p]
            out[t[0]] = (rest[-1], rest[:-1], params)
    return out


def nets(text: str) -> list:
    """Canonical net signatures: nets are joined through the parasitic star-resistance cards."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            x = parent[x]
        return x

    for line in text.split("\n"):
        if line.startswith("R") and not line.startswith("Rvsubs"):
            t = line.split()
            if len(t) >= 3:
                a, b = find(t[1]), find(t[2])
                if a != b:
                    parent[a] = b
    members: dict[str, list] = {}
    for name, (_model, nodes, _p) in devices(text).items():
        for i, node in enumerate(nodes):
            members.setdefault(find(node), []).append((name, i))
    pins = [l.split()[1] for l in text.split("\n") if l.startswith("* pin ")]
    for p in pins:
        members.setdefault(find(p), []).append(("PIN", p))
    return sorted(tuple(sorted(m)) for m in members.values())


def parasitics(text: str) -> dict:
    n_c = n_r = 0
    sum_c = sum_r = 0.0
    for line in text.split("\n"):
        t = line.split()
        if not t:
            continue
        if t[0].startswith("C") and len(t) >= 4:
            n_c += 1
            sum_c += float(t[3])
        elif t[0].startswith("R") and not t[0].startswith("Rvsubs") and len(t) >= 4:
            n_r += 1
            sum_r += float(t[3])
    return {"caps": n_c, "cap_f": sum_c, "res": n_r, "res_ohm": sum_r}


def compare(old_text: str, new_text: str) -> tuple[dict, list, list, list, bool]:
    """(counts, model/terminal differences, parameter differences beyond RTOL, within RTOL, same connectivity)."""
    var = variant.build(old_text, NAME)
    dv, dn = devices(var), devices(new_text)
    param_diffs, within, model_diffs = [], [], []
    for name in sorted(set(dv) | set(dn), key=lambda s: int(s[2:])):
        if name not in dv or name not in dn:
            model_diffs.append((name, "missing on one side"))
            continue
        mv, nv, pv = dv[name]
        mn, nn, pn = dn[name]
        if mv != mn or len(nv) != len(nn):
            model_diffs.append((name, mv, mn))
            continue
        for k in sorted(set(pv) | set(pn)):
            a, b = pv.get(k), pn.get(k)
            rel = None if a is None or b is None else abs(a - b) / max(abs(a), abs(b), 1e-12)
            if rel is None or rel > RTOL:
                param_diffs.append((name, k, a, b))
            elif rel:
                within.append((name, k, a, b, f"{rel * 100:.4f} %"))
    return {"variant_devices": len(dv), "new_devices": len(dn)}, model_diffs, param_diffs, within, nets(var) == nets(new_text)


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    run = Path(sys.argv[1]).resolve()
    new_dut = run / "rcosc_top_p3_cmphfix.spice"
    counts, model_diffs, param_diffs, within, same_nets = compare(OLD_DUT.read_text(), new_dut.read_text())
    pv, pn = parasitics(variant.build(OLD_DUT.read_text(), NAME)), parasitics(new_dut.read_text())
    ok = not model_diffs and not param_diffs and same_nets
    lines = [
        f"# `{NAME}` as simulated vs the DUT extracted from the rebuilt layout",
        "",
        f"- variant: `{OLD_DUT.relative_to(REPO)}` + `sim/row4-nonron/variant.py` `{NAME}` (netlist text, old-layout parasitics)",
        f"- rebuilt: `{new_dut.relative_to(REPO)}` (`sim/cmph-fix/gen_dut.py` recipe: `klt extract --parasitics` of the rebuilt",
        "  `layout/cells/rcosc_top.gds`, then the DR-0023 P3 ladder x0.70 transform)",
        f"- device cards: {counts['variant_devices']} (variant) / {counts['new_devices']} (rebuilt); model or terminal-count differences: {len(model_diffs)}",
        f"- device parameters differing by more than {RTOL:g} relative: {len(param_diffs)}; within it (extractor's 1 nm length grid): {len(within)}",
        f"- connectivity (nets joined through the star-resistance cards, compared as terminal sets + block pins): "
        + ("identical" if same_nets else "DIFFERENT"),
        f"- parasitic cards, variant / rebuilt: capacitors {pv['caps']} / {pn['caps']} ({pv['cap_f'] * 1e15:.1f} / {pn['cap_f'] * 1e15:.1f} fF summed), "
        f"resistors {pv['res']} / {pn['res']} ({pv['res_ohm']:.1f} / {pn['res_ohm']:.1f} ohm summed) -- not expected to match: the rebuilt cell has different wiring",
        "",
        f"Verdict: {'same circuit at the device level' if ok else 'NOT the same circuit -- see the lists below'}",
        "",
    ]
    for title, rows in (("model / terminal differences", model_diffs),
                        ("parameter differences beyond tolerance (name, param, variant, rebuilt)", param_diffs),
                        ("parameter differences within tolerance (name, param, variant, rebuilt, relative)", within)):
        if rows:
            lines += [f"## {title}", ""] + [f"- {r}" for r in rows] + [""]
    (run / "compare_vs_variant.md").write_text("\n".join(lines))
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
