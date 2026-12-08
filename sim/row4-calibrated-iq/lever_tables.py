#!/usr/bin/env python3
"""Lever tables for issue #594: a comparator-H tail W lever on the adopted `w2.5r75` bank, measured on the
DR-0032 population at per-die calibrated codes, against the `w2.5r75` baseline (DR-0052) and the L=1 um
control. Offline; reads committed run dirs, writes markdown + JSON summaries. Launches nothing.

  lever_tables.py lever CANDDIR OUTDIR [CTLDIR_NEW]   per-process tables for one lever run dir
  lever_tables.py cross OUTDIR SUMMARY_JSON [...]       one table across the lever summaries (DR table)

CANDDIR      a gen.py cand run dir for variant w2.5r75t<T> (art_<proc>/report.json).
CTLDIR_NEW   optional gen.py ctl run dir for the same lever (control at the lever's codes for the dice
             whose code moved); without it a die whose (seed, code) is not in the committed control run
             has no matched control and is counted as unmatched.
Baseline and control are fixed: sim/row4-calibrated-iq/results/20261119T220503Z-cand-w25r75 (DR-0052
`w2.5r75`) and ...-ctl-w25r75 (L=1 um control at that run's draws and codes). A control deck is fully
determined by (proc, sample, seed, code), so a lever die whose (seed, code) equals the committed control
run's is matched by that run's unit; every other die needs CTLDIR_NEW.

Frequency rows use the DR-0032 grader's basis (sim/mc/gen_campaign.py): e = (f - 48 MHz) / 48 MHz * 100;
row 4 (S2) = the three 27 C points inside (-2.9, +2.0) %, its span max(e) - min(e) against the 4.9 pt
window; row 5 (S3) = all nine points inside (-10.8, +8.8) %; S1 = |e at 27 C / 3.3 V|.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tables as T  # noqa: E402  the DR-0052 helpers (report readers, ctl_samples, dist)

RESULTS = HERE / "results"
BASE = RESULTS / "20261119T220503Z-cand-w25r75"
CTL = RESULTS / "20261119T220503Z-ctl-w25r75"
PROCS, LABS = T.PROCS, T.LABS
TGT = 48.0e6
ROW4, ROW5 = (-2.9, 2.0), (-10.8, 8.8)
S27 = ("27_30", "27_33", "27_36")
HOT, HV = "85", "36"


def cand_dies(canddir: Path, proc: str) -> dict[int, dict]:
    out = {}
    for c in T.cand_corners(canddir, proc):
        d = {m["name"]: m["value"] for m in c["measurements"]}
        k = c["monte_carlo"]["sample_index"]
        out[k] = {"code": int(d["code_clamped"]), "code_sel": int(d["code_sel"]), "seed": int(c["monte_carlo"]["seed"]),
                  "fcal": d["f_cal_hz"],
                  "f": {lab: d[f"f_{lab}_hz"] for lab in LABS}, "iq": {lab: d[f"iq_{lab}_a"] * 1e6 for lab in LABS}}
    return out


def ctl_dies(ctldir: Path | None, proc: str) -> dict[int, dict]:
    if ctldir is None or not any((ctldir / n).exists() for n in (f"art_decks_{proc}/report.json", f"report_decks_{proc}.json")):
        return {}  # no control leg run for this process (e.g. ff-only code-matched control)
    out = {}
    for k, v in T.ctl_samples(ctldir, proc).items():
        out[k] = {"iq": {lab: v[f"iq_{lab}"] * 1e6 for lab in LABS}, "f": {lab: v[f"f_{lab}"] for lab in LABS}}
    return out


def ctl_codes(ctldir: Path, proc: str) -> dict[int, tuple[int, int]]:
    return {e["sample_index"]: (e["seed"], e["code"]) for e in json.loads((ctldir / "codes.json").read_text()).get(proc, [])}


def e_pct(f: float) -> float:
    return (f / TGT - 1.0) * 100.0


def s2(f: dict) -> dict:
    e = [e_pct(f[lab]) for lab in S27]
    return {"e": e, "span": max(e) - min(e), "margin": min(ROW4[1] - max(e), min(e) - ROW4[0])}


def s3(f: dict) -> dict:
    e = {lab: e_pct(f[lab]) for lab in LABS}
    hi = max(e, key=e.get)
    lo = min(e, key=e.get)
    return {"e": e, "margin": min(ROW5[1] - e[hi], e[lo] - ROW5[0]), "hi_lab": hi, "lo_lab": lo}


def q(xs, f):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(f * (len(xs) - 1)))] if xs else float("nan")


def rng(xs, nd=2):
    xs = list(xs)
    return f"min {min(xs):.{nd}f} / p50 {q(xs, 0.5):.{nd}f} / max {max(xs):.{nd}f}" if xs else "n/a"


def worst(dies, key=lambda d: d):
    best = None
    for k, d in dies.items():
        for lab in LABS:
            v = key(d)[lab]
            if best is None or v > best[0]:
                best = (v, k, lab)
    return best


def lab_tv(lab: str) -> tuple[float, float]:
    return T.TEMPV[lab]


def lever(canddir: Path, outdir: Path, ctlnew: Path | None) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    variant = json.loads((canddir / "mismatch-manifest.json").read_text())["variant"]
    summary = {"variant": variant, "candidate_run": canddir.name, "baseline_run": BASE.name, "control_run": CTL.name,
               "control_new_run": ctlnew.name if ctlnew else None, "limit_ua": T.LIMIT_UA,
               "row4_window_pct": ROW4, "row4_span_window_pt": 4.9, "row5_window_pct": ROW5, "procs": {}}
    L = [f"# Lever `{variant}` vs `w2.5r75` and the L=1 um control at per-die calibrated codes (issue #594)", "",
         f"Lever run `{canddir.name}`, baseline `w2.5r75` run `{BASE.name}` (DR-0052), control run `{CTL.name}`"
         + (f" + `{ctlnew.name}` (control at the lever's codes for the dice whose code moved)" if ctlnew else "")
         + ". Same population on every DUT: DR-0032 draws (500 per process, seed 20261008), each die calibrated at "
         "27 C / 3.3 V on its own DUT; the control runs the same draw. Iq in uA over the 9-point grid "
         "(3.0/3.3/3.6 V x -40/27/85 C). Deltas are matched on die and grid point: vs `w2.5r75` each DUT at its "
         "own calibrated code; vs control only where the lever die's code equals the control deck's code. "
         "Frequency rows on the DR-0032 grader basis (e vs 48 MHz): row 4 = 27 C points within (-2.9, +2.0) %, "
         "span window 4.9 pt; row 5 = all nine points within (-10.8, +8.8) %.", ""]
    for proc in PROCS:
        Ld, Bd = cand_dies(canddir, proc), cand_dies(BASE, proc)
        Cc, Nc = ctl_dies(CTL, proc), ctl_dies(ctlnew, proc) if ctlnew else {}
        Ccodes, Ncodes = ctl_codes(CTL, proc), ctl_codes(ctlnew, proc) if ctlnew else {}
        ctl, ctl_src = {}, {}
        for k, d in Ld.items():
            if Ccodes.get(k) == (d["seed"], d["code"]) and k in Cc:
                ctl[k], ctl_src[k] = Cc[k], "committed"
            elif ctlnew and Ncodes.get(k) == (d["seed"], d["code"]) and k in Nc:
                ctl[k], ctl_src[k] = Nc[k], "new"
        unmatched = sorted(set(Ld) - set(ctl))
        shifts = {k: Ld[k]["code"] - Bd[k]["code"] for k in Ld}
        moved = {k: s for k, s in shifts.items() if s}
        sh_hist = {}
        for s in shifts.values():
            sh_hist[s] = sh_hist.get(s, 0) + 1
        codes = [d["code"] for d in Ld.values()]
        occ = {}
        for c in codes:
            occ[c] = occ.get(c, 0) + 1
        ge = {"lever": [], "base": [], "ctl": [], "ctl_committed": []}
        for k, d in Ld.items():
            for lab in LABS:
                t, v = lab_tv(lab)
                if d["iq"][lab] >= T.LIMIT_UA:
                    ge["lever"].append((k, lab))
                if Bd[k]["iq"][lab] >= T.LIMIT_UA:
                    ge["base"].append((k, lab))
                if k in ctl and ctl[k]["iq"][lab] >= T.LIMIT_UA:
                    ge["ctl"].append((k, lab))
                if k in Cc and Cc[k]["iq"][lab] >= T.LIMIT_UA:
                    ge["ctl_committed"].append((k, lab))

        def hot(cells, t_want=None, v_want=None):
            return sum(1 for _, lab in cells if (t_want is None or lab_tv(lab)[0] == t_want) and (v_want is None or lab_tv(lab)[1] == v_want))

        per_lab = {lab: {"lever": sum(1 for _, l in ge["lever"] if l == lab), "base": sum(1 for _, l in ge["base"] if l == lab)} for lab in LABS}
        wl, wb = worst(Ld, lambda d: d["iq"]), worst(Bd, lambda d: d["iq"])
        wc = worst({k: v for k, v in ctl.items()}, lambda d: d["iq"])
        wcc = worst(Cc, lambda d: d["iq"])
        CTL_CODES = ctl_codes(CTL, proc)
        dl, dc = [], []
        for k, d in Ld.items():
            for lab in LABS:
                dl.append(((d["iq"][lab] / Bd[k]["iq"][lab] - 1) * 100, k, lab, d["iq"][lab] - Bd[k]["iq"][lab]))
                if k in ctl:
                    dc.append(((d["iq"][lab] / ctl[k]["iq"][lab] - 1) * 100, k, lab, d["iq"][lab] - ctl[k]["iq"][lab]))
        dua = [x[3] for x in dl]
        duc = [x[3] for x in dc]
        dc2 = [((Ld[k]["iq"][lab] / Cc[k]["iq"][lab] - 1) * 100, k, lab) for k in Ld if k in Cc for lab in LABS]
        s2L, s2B, s2C = ({k: s2(d["f"]) for k, d in D.items()} for D in (Ld, Bd, ctl))
        s3L, s3B, s3C = ({k: s3(d["f"]) for k, d in D.items()} for D in (Ld, Bd, ctl))
        e8530 = {name: [s["e"]["85_30"] for s in S.values()] for name, S in (("lever", s3L), ("w25r75", s3B))}
        residL = [abs(e_pct(d["fcal"])) for d in Ld.values()]
        head = [min(d["code"], 255 - d["code"]) for d in Ld.values()]
        p = {
            "dice": len(Ld), "matched_control_dice": len(ctl), "control_from_committed": sum(1 for s in ctl_src.values() if s == "committed"),
            "control_from_new": sum(1 for s in ctl_src.values() if s == "new"), "unmatched_control_dice": unmatched,
            "code_occupancy": {f"0x{c:02X}": n for c, n in sorted(occ.items())}, "code_min": min(codes), "code_max": max(codes),
            "codes_at_0xFF": occ.get(255, 0), "code_headroom_min": min(head),
            "code_shift_vs_w25r75_hist": {str(s): n for s, n in sorted(sh_hist.items())}, "dice_code_moved": len(moved),
            "cells_ge_limit": {"lever": len(ge["lever"]), "w25r75": len(ge["base"]), "control_same_code": len(ge["ctl"]) if ctl else None,
                               "control_at_w25r75_code": len(ge["ctl_committed"]) if Cc else None},
            "cells_ge_limit_of": len(Ld) * len(LABS),
            "cells_ge_limit_hot_85C": {"lever": hot(ge["lever"], 85.0), "w25r75": hot(ge["base"], 85.0), "control": hot(ge["ctl"], 85.0)},
            "cells_ge_limit_hot_high_v": {"lever": hot(ge["lever"], 85.0, 3.6), "w25r75": hot(ge["base"], 85.0, 3.6), "control": hot(ge["ctl"], 85.0, 3.6)},
            "cells_ge_limit_per_grid_point": per_lab,
            "worst_abs_ua": {
                "lever": {"iq": wl[0], "die": wl[1], "code": Ld[wl[1]]["code"], "lab": wl[2], "w25r75_same_point": Bd[wl[1]]["iq"][wl[2]],
                          "ctl_same_point": ctl[wl[1]]["iq"][wl[2]] if wl[1] in ctl else None},
                "w25r75": {"iq": wb[0], "die": wb[1], "code": Bd[wb[1]]["code"], "lab": wb[2], "lever_same_point": Ld[wb[1]]["iq"][wb[2]],
                           "ctl_same_point": ctl[wb[1]]["iq"][wb[2]] if wb[1] in ctl else None},
                "control_same_code": {"iq": wc[0], "die": wc[1], "lab": wc[2], "lever_same_point": Ld[wc[1]]["iq"][wc[2]]} if wc else None,
                "control_at_w25r75_code": {"iq": wcc[0], "die": wcc[1], "lab": wcc[2], "code": CTL_CODES.get(wcc[1], (None, None))[1],
                                           "lever_same_point": Ld[wcc[1]]["iq"][wcc[2]], "w25r75_same_point": Bd[wcc[1]]["iq"][wcc[2]]} if wcc else None},
            "max_ua": {"lever": max(d["iq"][l] for d in Ld.values() for l in LABS), "w25r75": max(d["iq"][l] for d in Bd.values() for l in LABS),
                       "control_same_code": max((d["iq"][l] for d in ctl.values() for l in LABS), default=None),
                       "control_at_w25r75_code": max((d["iq"][l] for d in Cc.values() for l in LABS), default=None)},
            "delta_vs_w25r75_pct": {"min": min(x[0] for x in dl), "p50": q([x[0] for x in dl], 0.5), "max": max(x[0] for x in dl)},
            "delta_vs_w25r75_ua": {"min": min(dua), "p50": q(dua, 0.5), "max": max(dua)},
            "delta_vs_control_pct": {"n": len(dc), "min": min(x[0] for x in dc), "p50": q([x[0] for x in dc], 0.5), "max": max(x[0] for x in dc)} if dc else None,
            "delta_vs_control_ua": {"min": min(duc), "p50": q(duc, 0.5), "max": max(duc)} if duc else None,
            "delta_vs_committed_control_other_code_pct": {"n": len(dc2), "min": min(x[0] for x in dc2), "p50": q([x[0] for x in dc2], 0.5), "max": max(x[0] for x in dc2)} if dc2 else None,
            "row4_span_pt": {"lever": [min(s["span"] for s in s2L.values()), q([s["span"] for s in s2L.values()], 0.5), max(s["span"] for s in s2L.values())],
                             "w25r75": [min(s["span"] for s in s2B.values()), q([s["span"] for s in s2B.values()], 0.5), max(s["span"] for s in s2B.values())],
                             "control": [min(s["span"] for s in s2C.values()), q([s["span"] for s in s2C.values()], 0.5), max(s["span"] for s in s2C.values())] if ctl else None},
            "row4_within_window_dice": {"lever": sum(1 for s in s2L.values() if s["margin"] >= 0), "w25r75": sum(1 for s in s2B.values() if s["margin"] >= 0),
                                        "control": sum(1 for s in s2C.values() if s["margin"] >= 0) if ctl else None},
            "row4_e36_max_pct": {"lever": max(s["e"][2] for s in s2L.values()), "w25r75": max(s["e"][2] for s in s2B.values())},
            "row4_e30_min_pct": {"lever": min(s["e"][0] for s in s2L.values()), "w25r75": min(s["e"][0] for s in s2B.values())},
            "row5_within_window_dice": {"lever": sum(1 for s in s3L.values() if s["margin"] >= 0), "w25r75": sum(1 for s in s3B.values() if s["margin"] >= 0),
                                        "control": sum(1 for s in s3C.values() if s["margin"] >= 0) if ctl else None},
            "row5_e_85C_30V_pct": {"lever": [q(e8530["lever"], 0.5), max(e8530["lever"])], "w25r75": [q(e8530["w25r75"], 0.5), max(e8530["w25r75"])]},
            "row5_worst_margin_pct": {"lever": min(s["margin"] for s in s3L.values()), "w25r75": min(s["margin"] for s in s3B.values())},
            "s1_resid_abs_pct_max": {"lever": max(residL), "w25r75": max(abs(e_pct(d["fcal"])) for d in Bd.values())},
        }
        summary["procs"][proc] = p
        sp = p["row4_span_pt"]
        L += [
            f"## {proc}", "",
            f"- dice: {p['dice']}; matched control dice: {p['matched_control_dice']} "
            f"({p['control_from_committed']} from the committed control run, {p['control_from_new']} from the lever's control run"
            + (f"; UNMATCHED (code moved, no control at that code): {len(unmatched)}" if unmatched else "") + ")",
            f"- calibrated-code occupancy: " + ", ".join(f"0x{c:02X}x{n}" for c, n in sorted(occ.items()))
            + f"; range 0x{min(codes):02X}..0x{max(codes):02X}; headroom to a rail {min(head)} codes; dice at 0xFF: {occ.get(255, 0)}",
            f"- code shift vs `w2.5r75` (lever - baseline, per die): {len(moved)} of {len(Ld)} dice moved; histogram "
            + ", ".join(f"{s:+d}: {n}" for s, n in sorted(sh_hist.items())),
            f"- Iq uA max (over 4 500 cells): lever {p['max_ua']['lever']:.1f}, `w2.5r75` {p['max_ua']['w25r75']:.1f}, control at the `w2.5r75` code {p['max_ua']['control_at_w25r75_code']:.1f}"
            + (f", control at the lever's code {p['max_ua']['control_same_code']:.1f}" if ctl else ""),
            f"- cells >= {T.LIMIT_UA:.0f} uA (of {p['cells_ge_limit_of']}): lever {len(ge['lever'])}, `w2.5r75` {len(ge['base'])}, control at the `w2.5r75` code {len(ge['ctl_committed'])}"
            + (f", control at the lever's code {len(ge['ctl'])}" if ctl else "")
            + f"; at 85 C: lever {hot(ge['lever'], 85.0)}, `w2.5r75` {hot(ge['base'], 85.0)}, control {hot(ge['ctl_committed'], 85.0)}; at 85 C / 3.6 V: "
            f"lever {hot(ge['lever'], 85.0, 3.6)}, `w2.5r75` {hot(ge['base'], 85.0, 3.6)}, control {hot(ge['ctl_committed'], 85.0, 3.6)}",
            "- cells >= 500 uA per grid point (lever / `w2.5r75`): " + "; ".join(
                f"{lab} {per_lab[lab]['lever']}/{per_lab[lab]['base']}" for lab in LABS if per_lab[lab]["lever"] or per_lab[lab]["base"]) or "- no cell >= 500 uA on either DUT",
            f"- worst absolute: lever {wl[0]:.1f} uA (die {wl[1]}, code 0x{Ld[wl[1]]['code']:02X}, {T.TEMPV[wl[2]][1]:.1f} V, {T.TEMPV[wl[2]][0]:.0f} C; "
            f"`w2.5r75` same point {Bd[wl[1]]['iq'][wl[2]]:.1f}" + (f", control same point (its code) {ctl[wl[1]]['iq'][wl[2]]:.1f}" if wl[1] in ctl else "")
            + (f", committed control same point {Cc[wl[1]]['iq'][wl[2]]:.1f}" if wl[1] in Cc else "") + "); "
            f"`w2.5r75` worst {wb[0]:.1f} uA (die {wb[1]}, code 0x{Bd[wb[1]]['code']:02X}, {T.TEMPV[wb[2]][1]:.1f} V, {T.TEMPV[wb[2]][0]:.0f} C; lever same point {Ld[wb[1]]['iq'][wb[2]]:.1f})",
            f"- matched-die delta vs `w2.5r75` (each at its own code): % {rng(x[0] for x in dl)}; uA {rng(dua, 1)}",
            (f"- matched-die delta vs control at the SAME code ({len(dc)} points): % {rng(x[0] for x in dc)}; uA {rng(duc, 1)}" if dc else "- no code-matched control point (the committed control decks sit at the `w2.5r75` codes)"),
            (f"- matched-die delta vs the committed control at the `w2.5r75` code (NOT code-matched; {len(dc2)} points): % {rng(x[0] for x in dc2)}" if dc2 else "- no committed control point"),
            f"- row 4 supply span at 27 C (pt; window 4.9): lever {rng(s['span'] for s in s2L.values())}, `w2.5r75` {rng(s['span'] for s in s2B.values())}"
            + (f", control {rng(s['span'] for s in s2C.values())}" if ctl else ""),
            f"- row 4 dice inside (-2.9, +2.0) % at all three 27 C points: lever {p['row4_within_window_dice']['lever']}, `w2.5r75` {p['row4_within_window_dice']['w25r75']}"
            + (f", control {p['row4_within_window_dice']['control']}" if ctl else "") + f"; worst 3.6 V e: {p['row4_e36_max_pct']['lever']:+.2f} % (lever) / {p['row4_e36_max_pct']['w25r75']:+.2f} % (`w2.5r75`); "
            f"worst 3.0 V e: {p['row4_e30_min_pct']['lever']:+.2f} % / {p['row4_e30_min_pct']['w25r75']:+.2f} %",
            f"- row 5 dice inside (-10.8, +8.8) % at all nine points: lever {p['row5_within_window_dice']['lever']}, `w2.5r75` {p['row5_within_window_dice']['w25r75']}"
            + (f", control {p['row5_within_window_dice']['control']}" if ctl else "") + f"; worst margin {p['row5_worst_margin_pct']['lever']:+.2f} % (lever) / {p['row5_worst_margin_pct']['w25r75']:+.2f} % (`w2.5r75`); "
            f"85 C / 3.0 V e: p50 {q(e8530['lever'], 0.5):+.2f} %, max {max(e8530['lever']):+.2f} % (lever) / p50 {q(e8530['w25r75'], 0.5):+.2f} %, max {max(e8530['w25r75']):+.2f} % (`w2.5r75`)",
            f"- S1 calibration residual |e| max: {max(residL):.3f} % (lever) / {max(abs(e_pct(d['fcal'])) for d in Bd.values()):.3f} % (`w2.5r75`)",
            "",
        ]
    (outdir / "table_vs_w25r75.md").write_text("\n".join(L) + "\n")
    summary_path = outdir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"wrote {outdir}/table_vs_w25r75.md and summary.json")
    return summary


def cross(outdir: Path, summaries: list[Path]) -> None:
    ss = [json.loads(p.read_text()) for p in summaries]
    L = ["# Lever cross-table (issue #594): every lever on the `w2.5r75` bank, DR-0032 population, per-die calibrated codes", "",
         "| lever | proc | cells >= 500 uA (of 4 500) lever / `w2.5r75` / control at the `w2.5r75` code | hot 85 C/3.6 V cells lever / `w2.5r75` | worst uA lever / `w2.5r75` / control | delta vs `w2.5r75` % (min..max) | code moved | row 4 span pt p50 (max) lever / `w2.5r75` | row 4 in-window dice lever / `w2.5r75` | row 5 in-window dice lever / `w2.5r75` |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for s in ss:
        for proc in PROCS:
            p = s["procs"][proc]
            g, m, d, sp = p["cells_ge_limit"], p["max_ua"], p["delta_vs_w25r75_pct"], p["row4_span_pt"]
            ctl_txt = f" / {g['control_at_w25r75_code']}" if g["control_at_w25r75_code"] is not None else ""
            ctl_max = f" / {m['control_at_w25r75_code']:.1f}" if m["control_at_w25r75_code"] is not None else ""
            L.append(f"| `{s['variant']}` | {proc} | {g['lever']} / {g['w25r75']}{ctl_txt} | {p['cells_ge_limit_hot_high_v']['lever']} / {p['cells_ge_limit_hot_high_v']['w25r75']} | "
                     f"{m['lever']:.1f} / {m['w25r75']:.1f}{ctl_max} | {d['min']:+.2f}..{d['max']:+.2f} | {p['dice_code_moved']} | "
                     f"{sp['lever'][1]:.2f} ({sp['lever'][2]:.2f}) / {sp['w25r75'][1]:.2f} ({sp['w25r75'][2]:.2f}) | "
                     f"{p['row4_within_window_dice']['lever']} / {p['row4_within_window_dice']['w25r75']} | {p['row5_within_window_dice']['lever']} / {p['row5_within_window_dice']['w25r75']} |")
    (outdir / "cross_table.md").write_text("\n".join(L) + "\n")
    print(f"wrote {outdir}/cross_table.md")


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "lever":
        lever(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]) if len(sys.argv) > 4 else None)
    elif len(sys.argv) >= 3 and sys.argv[1] == "cross":
        cross(Path(sys.argv[2]), [Path(p) for p in sys.argv[3:]])
    else:
        sys.exit(__doc__)
