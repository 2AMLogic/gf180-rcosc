#!/usr/bin/env python3
"""Second DRC opinion on the pinned-toolchain ladder geometry, from the newer klt gf180mcu deck (issue #633).

Why: the pinned geometry deck (layout/run_checks.sh's pair) has no rule on the poly-resistor layers (its own coverage lists
Resistor 62/0 and SAB 49/0 under `layers_in_stream_without_rules`), so `klt drc` under it cannot answer whether the 0.524 um `R0`
breaks a resistor rule. The newer deck does carry them (`resistor.*`, `res_mk.*`, `sab.*`, `poly2.*`, `pplus.*`). It cannot be the
judge of this geometry: it also reports the `*.ongrid.1` class the pinned-toolchain drawing trips everywhere (#204). So it is
used as a DIFFERENCE: the same deck on the committed bank (the control build) and on the candidate, every rule counted, and the
resistor-layer rules counted per ladder instance. A rule the candidate adds is the resize's; a rule both carry is not.

Usage: python3 -I drc080_compare.py CONTROL_TRIMBANK.gds CANDIDATE_TRIMBANK.gds OUTDIR [--klt-version 0.8.0]
    runs `klt drc` twice through uvx and writes OUTDIR/compare.json and OUTDIR/summary.md (the full reports are not kept).
"""
import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

LADDER_PREFIXES = ("rfix_", "r0_", "r1_", "r2_", "r3_", "r4_", "r5_", "r6_", "r7_")


def drc(gds: Path, klt_version: str) -> dict:
    r = subprocess.run(["uvx", "--from", f"klayout-tools=={klt_version}", "klt", "drc", str(gds), "--deck", "gf180mcu",
                        "--top", "rcosc_trim_bank", "--format", "json"], capture_output=True, text=True, timeout=1800)
    if r.returncode not in (0, 3):  # klt drc exits 3 on any violation
        sys.stderr.write(r.stderr)
        raise SystemExit(r.returncode or 1)
    return json.loads(r.stdout)


def instance(v: dict) -> str:
    return "/".join(v.get("source_path") or [v.get("source_cell") or "?"])


def summarize(d: dict) -> dict:
    viol = d.get("violations") or []
    resistor_rules = sorted(r for r in d["coverage"]["rules_checked"]
                            if r.split(".")[0] in ("resistor", "res_mk", "sab", "poly2", "pplus"))
    return {"status": d["status"], "violation_count": d["violation_count"],
            "provenance_klt_version": (d.get("provenance") or {}).get("klt_version"),
            "rules_checked": d["coverage"]["rules_checked"], "layers_in_stream_without_rules": d["coverage"].get("layers_in_stream_without_rules"),
            "rule_counts": dict(sorted(Counter(v["rule"] for v in viol).items())),
            "resistor_layer_rules_checked": resistor_rules,
            "resistor_rules_with_length_or_width": [r for r in resistor_rules if r.split(".")[1] in ("width", "length", "min_length")],
            "non_ongrid_by_instance": {rule: dict(sorted(Counter(instance(v) for v in viol if v["rule"] == rule).items()))
                                       for rule in sorted({v["rule"] for v in viol if not v["rule"].endswith("ongrid.1")})},
            "ladder_instances_ongrid": dict(sorted(Counter(v["rule"] for v in viol if v["rule"].endswith("ongrid.1")
                                                           and instance(v).split("/")[0].startswith(LADDER_PREFIXES)).items()))}


def instance_lines(c: dict, p: dict) -> list[str]:
    """Per-instance breakdown of the non-`ongrid` findings; both columns whenever they differ."""
    cb, pb = c["non_ongrid_by_instance"], p["non_ongrid_by_instance"]
    same = cb == pb
    L = ["Non-`ongrid` findings per instance " + ("(control; the candidate column is identical):" if same
                                                  else "(control and candidate DIFFER):"), ""]
    for rule in sorted(set(cb) | set(pb)):
        columns = [("", cb)] if same else [("control: ", cb), ("candidate: ", pb)]
        for label, by_rule in columns:
            by = by_rule.get(rule, {})
            L.append(f"- `{rule}`: {label}{sum(by.values())} finding(s) over {len(by)} instance(s)")
            # a difference is listed wherever it lands; identical columns list ladder-only rules
            if by and (not same or all(k.split("/")[0].startswith(LADDER_PREFIXES) for k in by)):
                L.append("  - " + ", ".join(f"{k if not same else k.split('/')[0]} {v}" for k, v in by.items()))
    return L


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("control", type=Path)
    ap.add_argument("candidate", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--klt-version", default="0.8.0")
    a = ap.parse_args()
    if a.out.exists():
        sys.exit(f"{a.out} exists (append-only)")
    a.out.mkdir(parents=True)
    rec = {"kind": "row4-p3-drawn-drc080-compare", "deck": "gf180mcu", "klt_version": a.klt_version, "top": "rcosc_trim_bank",
           "inputs": {"control": a.control.name, "candidate": a.candidate.name},
           "control": summarize(drc(a.control, a.klt_version)), "candidate": summarize(drc(a.candidate, a.klt_version))}
    c, p = rec["control"], rec["candidate"]
    rec["verdict"] = {"rules_added_by_candidate": sorted(set(p["rule_counts"]) - set(c["rule_counts"])),
                      "rules_removed_by_candidate": sorted(set(c["rule_counts"]) - set(p["rule_counts"])),
                      "non_ongrid_identical": c["non_ongrid_by_instance"] == p["non_ongrid_by_instance"],
                      "resistor_length_or_width_rules_in_deck": c["resistor_rules_with_length_or_width"]}
    (a.out / "compare.json").write_text(json.dumps(rec, indent=2) + "\n")
    L = [f"# Newer-deck DRC difference: committed bank vs the 0.70x-drawn ladder (klt {a.klt_version} deck, `rcosc_trim_bank`)", "",
         f"Not a pass / fail of either layout: this deck also reports the `*.ongrid.1` class the pinned-toolchain drawing trips "
         "everywhere (#204), so it is read as a difference. The pinned deck's own verdict is in the build's `lengths.md`.", "",
         "| | committed (control) | candidate |", "|---|---|---|",
         f"| violations under this deck | {c['violation_count']} | {p['violation_count']} |",
         f"| `*.ongrid.1` of them | {sum(v for k, v in c['rule_counts'].items() if k.endswith('ongrid.1'))} | "
         f"{sum(v for k, v in p['rule_counts'].items() if k.endswith('ongrid.1'))} |",
         f"| rules the candidate adds | - | {rec['verdict']['rules_added_by_candidate'] or 'none'} |",
         f"| rules the candidate drops | - | {rec['verdict']['rules_removed_by_candidate'] or 'none'} |",
         f"| non-`ongrid` findings, per instance, identical | {'yes' if rec['verdict']['non_ongrid_identical'] else 'NO'} | |",
         f"| resistor-layer rules checked | {len(c['resistor_layer_rules_checked'])} | same |",
         f"| resistor length / width rules in the deck | {c['resistor_rules_with_length_or_width'] or 'none'} | |", ""]
    L += instance_lines(c, p)
    L += ["", f"`*.ongrid.1` findings on the nine ladder resistor instances: control {sum(c['ladder_instances_ongrid'].values())}, "
          f"candidate {sum(p['ladder_instances_ongrid'].values())} (they scale with the row's shape count; present on the committed "
          "bank too).", ""]
    (a.out / "summary.md").write_text("\n".join(L))
    print(json.dumps(rec["verdict"], indent=1))


if __name__ == "__main__":
    main()
