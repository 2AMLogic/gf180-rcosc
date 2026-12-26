#!/usr/bin/env python3
"""Electromigration report: every supply rail segment, riser and via of
``rcosc_top`` against the gf180mcu limits (issue #658).

Input: the ``klt sim`` envelopes written for ``gen_tap_iq_requests.py`` and the
tap map they were built from (``layout/power/rcosc_top.supply-taps.json``).
Each tap's exclusive current is measured. The shared substrate return is
measured once for the net. Kirchhoff's current law determines the current
through a path that includes all or none of its possible risers. Paths that
include only some of them have unresolved currents and ratios.

- a tap's Via2 (``via2_cuts`` cuts), its riser and its Via1 cuts (``n`` in
  parallel) carry the tap's own current;
- the pin's Via2, with the whole block fed through the Metal2 pin alone,
  carries every tap's current but the pin tap's own (that one joins the pin
  riser below the Via2); the pin riser above the Via2 carries the block total;
- a rail segment between two neighbouring taps carries the current of every
  tap on its far side from the feed. A single feed at one end is the worst
  case for every segment, whatever a floorplan's straps do elsewhere.

Limits: the gf180mcu design manual, section 14.2, Table 14.3 (maximum line
current per drawn width, Metal1 to Top Metal) and Table 14.4 (maximum
contact/via current, via size 0.26 um), unidirectional column: at 85 deg C
2.09 mA/um and 0.58 mA per via, at 125 deg C 0.67 mA/um and 0.18 mA per via.
The block's ratified range ends at 85 deg C, so 85 deg C is the grade and the
125 deg C ratio is reported beside it. The limits buy a T0.1 life above
100 k hours; nothing here models lifetime.

A via of more than one cut is rated as its cuts sharing its current equally:
the per-via limit is multiplied by the cut count, the same for a tap's Via2,
the pin's Via2 and each Via1 cut. That is an assumption about the metal
around the cuts, not a statement of the tables; no derating of a via array is
applied, and whether the manual prescribes one is not checked here.

Checks asserted per cell: the taps and shared return of each net sum to the measured total
``iq_run`` within SUM_TOL_FRAC.

The cells may come from several results directories (``--also``), as when a
fleet's capacity refusal split one set of requests over two runs; a cell
reported under two directories is refused. A set request (one request whose
``corners.units`` each set the bench's eight trim sources) is read the same
way: a unit's code is the code its ``supply_v`` on ``VT0``..``VT7`` encodes.

Usage: python3 -I em_report.py RESULTS_DIR OUT_MD [--also DIR ...] [--map M] [--json OUT]
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tap_model import AS_EXTRACTED, probe_groups, substrate_model  # noqa: E402

REPO = HERE.parent.parent
MAP = REPO / "layout" / "power" / "rcosc_top.supply-taps.json"
SUM_TOL_FRAC = 0.02
GRADE_C = "85"
VDD = 3.6                       # the bench's supply and the high level of a trim source
TRIM_SOURCES = tuple(f"VT{i}" for i in range(8))   # the bench's trim-pin sources
LIMITS = {"85": {"metal_ma_per_um": 2.09, "via_ma": 0.58},
          "125": {"metal_ma_per_um": 0.67, "via_ma": 0.18}}
LIMIT_SOURCE = ("gf180mcu design manual section 14.2, Tables 14.3 and 14.4, unidirectional column "
                "(85 deg C: 2.09 mA/um, 0.58 mA per via; 125 deg C: 0.67 mA/um, 0.18 mA per via)")
WINDOW = ("DR-0009 / DR-0044 `iq_run` window: 20 whole oscillation periods (clk rising edges 5 -> 25), "
          "charge integrated on 1 nF")


def cell_key(corner: dict, request_dir: str) -> tuple:
    """``(code, process, T)`` of one reported corner. A corner that sets the
    bench's eight trim sources (a set request's unit, ``gen_tap_iq_requests.py
    --units``) is keyed by the code they encode and the process it echoes; any
    other, as the per-code requests' corners, by its request directory
    (``request_cFF_v36_ff``) and the process that names."""
    supply = corner.get("supply_v") or {}
    named = [s in supply for s in TRIM_SOURCES]
    if all(named):
        levels = [supply[s] for s in TRIM_SOURCES]
        assert all(abs(v) < 1e-9 or abs(v - VDD) < 1e-9 for v in levels), \
            f"{request_dir}: a trim source is neither 0 V nor {VDD:g} V: {supply}"
        return "0x%02X" % sum(int(v > VDD / 2) << i for i, v in enumerate(levels)), \
            corner["process"], f"{float(corner['temperature_c']):g}"
    assert not any(named), f"{request_dir}: a corner setting some but not all of {TRIM_SOURCES}: {supply}"
    _, code, _v, proc = request_dir.split("_")          # request_cFF_v36_ff
    return "0x" + code[1:], proc, f"{float(corner['temperature_c']):g}"


def load_envelopes(*results: Path) -> tuple:
    """``({(code, process, T): measurements}, {directory: cells read there})``
    from ``request_*/report.json`` under every results directory."""
    out, skipped, dup, per_dir = {}, [], [], {}
    for d in results:
        n0 = len(out)
        for rep in sorted(d.glob("request_*/report.json")):
            for c in json.loads(rep.read_text())["corners"]:
                m = {x["name"]: x["value"] for x in c["measurements"]}
                key = cell_key(c, rep.parent.name)
                if len(m) != len(c["measurements"]):
                    raise ValueError(f"{rep}: duplicate measurement name at {key}")
                if any(v is None for v in m.values()):
                    skipped.append(key)
                    continue
                if key in out:
                    dup.append((key, str(rep.parent)))
                    continue
                out[key] = m
        per_dir[str(d)] = len(out) - n0
    assert not dup, f"a cell is reported under two directories; pass one of each: {dup}"
    if skipped:
        print(f"load_envelopes: {len(skipped)} corner(s) with a failed measurement skipped: {skipped}")
    return out, per_dir


def verify_run_records(directories, m, map_sha256):
    """All contributing artifact directories must belong to the selected DUT and model."""
    expected = {"tap_map_sha256": map_sha256, "gds_sha256": m["gds_sha256"],
                "source_dut_sha256": m["deck_sha256"], "substrate_model": substrate_model(m)}
    for directory in directories:
        path = Path(directory).resolve().parent / "dut.txt"
        if not path.is_file():
            raise ValueError(f"{directory}: missing run record {path}")
        record = {}
        for line in path.read_text().splitlines():
            key, _, value = line.partition(": ")
            if key in record:
                raise ValueError(f"{path}: duplicate {key}")
            record[key] = value
        # Older generators used the extracted substrate shunt verbatim.
        record.setdefault("substrate_model", AS_EXTRACTED)
        for key, want in expected.items():
            if record.get(key) != want:
                raise ValueError(f"{path}: {key} is {record.get(key)!r}, expected {want!r}. "
                                 "Use --map with the run's original tap map and substrate model.")
    return expected


def element(name, kind, size, current_a, note=""):
    """One rated element: ``size`` is a width in um or, for a via, a cut count
    by which the per-via limit is multiplied (the cuts share the current)."""
    lim = LIMITS[GRADE_C]
    cap = lim["via_ma"] * size if kind == "via" else lim["metal_ma_per_um"] * size
    cap125 = LIMITS["125"]["via_ma"] * size if kind == "via" else LIMITS["125"]["metal_ma_per_um"] * size
    row = {"name": name, "kind": kind, "size": size, "note": note, "limit_ma": cap,
           "current_ua": None, "ratio": None, "ratio125": None}
    if current_a is not None:
        ma = current_a * 1e3
        row.update(current_ua=current_a * 1e6, ratio=ma / cap, ratio125=ma / cap125)
    return row


def net_elements(net, n, meas):
    """Element currents, exclusive tap measurements and the net total."""
    taps = n["taps"]
    cur = {t["id"]: 0.0 if t.get("fed_terminals") == [] else meas[f"i_{t['id']}"] for t in taps}
    shared = n.get("shared_substrate")
    risers = set(shared["risers"]) if shared else set()
    if shared and (len(risers) < 2 or not risers <= cur.keys()):
        raise ValueError(f"{net}: invalid shared substrate risers {sorted(risers)}")
    substrate = 0.0
    if shared:
        name = f"i_{shared['id']}"
        if name not in meas:
            raise ValueError(f"missing {name}: use the tap map that matches the measurements")
        substrate = meas[name]

    def current(ids):
        """A partial cut through the shared return needs a physical split."""
        included = risers.intersection(ids)
        if included and included != risers:
            return None
        return sum(cur[t] for t in ids) + (substrate if included else 0.0)

    total = current(cur)
    pin = next(t for t in taps if t["pin_riser"])
    i_pin = current([pin["id"]])
    w = n["rail_width_um"]
    els = [element(f"{net} pin Via2 (block fed through the pin)", "via", pin["via2_cuts"],
                   total - i_pin if i_pin is not None else None,
                   "the whole block less the pin tap's own current"),
           element(f"{net} pin riser, Via2 up to the pin", "metal", pin["riser_width_um"], total,
                   f"{pin['riser_width_um']:g} um wide"),
           element(f"{net} pin riser, below the Via2", "metal", pin["riser_width_um"], i_pin)]
    xs = sorted(taps, key=lambda t: t["x"])
    p = xs.index(pin)
    for k in range(1, len(xs)):
        far = xs[k:] if k > p else xs[:k]
        seg = current([t["id"] for t in far])
        els.append(element(f"{net} rail x {xs[k - 1]['x']:g} to {xs[k]['x']:g}", "metal", w, seg, f"{w:g} um wide"))
    for t in xs:
        role = ", ".join(c.rsplit("/", 1)[-1] for c in t["cells"])
        if not role:
            role = "substrate" if t["id"] in risers else "timing capacitor"
        lab = f"{t['id']} ({role}{'; pin riser' if t['pin_riser'] else ''})"
        tap_current = current([t["id"]])
        els.append(element(f"{lab}: Via2", "via", t["via2_cuts"], tap_current))
        els.append(element(f"{lab}: riser", "metal", t["riser_width_um"], tap_current,
                           f"{t['riser_width_um']:g} um at its narrowest"))
        if t["via1_cuts"]:
            per_cut = tap_current / t["via1_cuts"] if tap_current is not None else None
            els.append(element(f"{lab}: Via1 per cut", "via", 1, per_cut, f"{t['via1_cuts']} in parallel"))
    return els, cur, total


def _geometry(m: dict) -> str:
    taps = [t for n in m["nets"].values() for t in n["taps"]]
    widths = sorted({t["riser_width_um"] for t in taps})
    cuts = sorted({t["via2_cuts"] for t in taps})
    return (f"{len(taps)} taps; riser width at its narrowest {', '.join(f'{w:g} um' for w in widths)}; "
            f"Via2 cuts on a rail: {', '.join(str(c) for c in cuts)}; rail width "
            f"{', '.join(f'{n['rail_width_um']:g}' for n in m['nets'].values())} um.")


def _ua(a: float) -> str:
    v = a * 1e6
    return f"{0.0 if abs(v) < 0.05 else v:.1f}"


def report(env: dict, m: dict, sources: dict = None, provenance: dict = None) -> tuple:
    nets = m["nets"]
    keys = sorted(env, key=lambda k: (k[1], k[2], int(k[0], 16)))
    graded = [k for k in keys if k[1] == "ff" and k[2] == GRADE_C]
    L = [f"# Supply electromigration check, rcosc_top (issue #658)", "",
         f"Source: GDS extraction (`gds_sha256 {m['gds_sha256'][:12]}…`), probed per measurement group.",
         WINDOW + ".", "",
         f"Limits: {LIMIT_SOURCE}. Grade: {GRADE_C} deg C, the top of the block's ratified range. "
         "A ratio above 1 is over the limit.", ""]
    if sources:
        L += ["Cells by results directory: " + "; ".join(f"`{d}` ({n})" for d, n in sources.items()) + ".", ""]
    if provenance:
        L += [f"Substrate model `{provenance['substrate_model']}`. "
              f"Tap map SHA-256 `{provenance['tap_map_sha256']}`.", ""]
    L += [_geometry(m) + " A via of more than one cut is rated as its cuts sharing its current equally (the per-via "
          "limit times the cut count); no derating of a via array is applied. Table 14.4 rates a COMP contact as a via "
          "(0.58 mA at 85 deg C) and a POLY2 contact lower (0.43 mA); the tap map counts a tap's contacts but does "
          "not say which are POLY2, so contacts are not graded here. The Metal1 between a tap's Via1 cuts and its "
          "contacts lies inside the sub-cells; its width is not graded here either.", ""]
    shared = {net: n["shared_substrate"] for net, n in nets.items() if "shared_substrate" in n}
    for group in shared.values():
        L += [f"Shared substrate return `{group['id']}` reaches {', '.join(group['risers'])}. "
              "Tap measurements show exclusive currents. A path carrying only part of the return "
              "has unresolved current and ratios until the split is known.", ""]
    fails, worst, residue = [], {}, (0.0, None)
    elements, currents, unresolved = {}, {}, set()
    expected = {f"i_{g['id']}" for n in nets.values() for g in probe_groups(n) if g["fed_terminals"]}
    for k in keys:
        probes = {name for name in env[k] if name.startswith("i_")}
        if probes != expected:
            raise ValueError(f"{k}: incompatible current probes. Missing {sorted(expected - probes)}, "
                             f"unexpected {sorted(probes - expected)}")
        sums = {}
        elements[k], currents[k] = [], {}
        for net, n in nets.items():
            els, cur, total = net_elements(net, n, env[k])
            elements[k].extend(els)
            currents[k][net] = (cur, total)
            sums[net] = (total - env[k]["iq_run"]) / env[k]["iq_run"]
            if abs(sums[net]) > residue[0]:
                residue = (abs(sums[net]), f"{k[0]} / {k[1]} / {k[2]} C, {net}")
        if any(abs(v) > SUM_TOL_FRAC for v in sums.values()):
            fails.append((k, sums))
        for e in elements[k]:
            if e["ratio"] is None:
                unresolved.add(e["name"])
                continue
            prev = worst.get(e["name"])
            if prev is None or e["ratio"] > prev[0]:
                worst[e["name"]] = (e["ratio"], k)
    L += ["## Checks", "",
          f"Sum check: the taps and any shared return of each net reproduce the measured total `iq_run` within "
          f"{SUM_TOL_FRAC:.0%} at {len(keys) - len(fails)}/{len(keys)} cells"
          + (f"; FAILING: {fails}" if fails else f"; the largest residue is {residue[0]:.3%} ({residue[1]})"), "",
          "## The graded corner: ff, 3.6 V, 85 deg C, by trim code (uA)", ""]
    codes = [k[0] for k in graded]
    L += ["| element | size | " + " | ".join(codes) + " |", "|---|---|" + "---|" * len(codes)]
    per_code = {k: elements[k] for k in graded}
    names = [e["name"] for e in per_code[graded[0]]]
    for i, name in enumerate(names):
        e0 = per_code[graded[0]][i]
        size = f"{e0['size']:g} um" if e0["kind"] == "metal" else f"{e0['size']:g} cut(s)"
        values = ["unresolved" if name in unresolved else _ua(per_code[k][i]["current_ua"] * 1e-6) for k in graded]
        L.append(f"| {name} | {size} | " + " | ".join(values) + " |")
    L += ["", "## Ratio to the limit at the graded corner", "",
          f"`85` is the grade; `125` is reported, not graded. `max` is over the codes and the other "
          "corners (tt, 27 deg C) too, with the cell it occurred in.", "",
          "| element | " + " | ".join(f"{c} 85 / 125" for c in codes) + " | max 85 (cell) |", "|---|" + "---|" * (len(codes) + 1)]
    over = {}
    for i, name in enumerate(names):
        if name in unresolved:
            L.append(f"| {name} | " + " | ".join(["unresolved"] * (len(codes) + 1)) + " |")
            continue
        cells = " | ".join(f"{per_code[k][i]['ratio']:.2f} / {per_code[k][i]['ratio125']:.2f}" for k in graded)
        r, k = worst[name]
        L.append(f"| {name} | {cells} | {r:.2f} ({k[0]} {k[1]} {k[2]} C) |")
        for k in graded:
            if per_code[k][i]["ratio"] > 1:
                over.setdefault(name, []).append(k[0])
    L += ["", "## Verdict", ""]
    if over:
        for name, cs in over.items():
            L.append(f"- **Over the 85 deg C limit**: {name}: at {', '.join(cs)}.")
    else:
        L.append("- Every rated element is within the 85 deg C limit at every code measured.")
    if unresolved:
        L.append(f"- **Unresolved**: {len(unresolved)} elements depend on the shared substrate split. "
                 "The block has no complete per-element verdict.")
    top = max(worst.items(), key=lambda kv: kv[1][0])
    L += [f"- Worst 85 deg C ratio: {top[1][0]:.2f} on {top[0]} at {top[1][1][0]} / {top[1][1][1]} / {top[1][1][2]} C.",
          f"- Worst 125 deg C ratio at the graded corner: "
          f"{max(e['ratio125'] for k in graded for e in per_code[k] if e['ratio125'] is not None):.2f}."]
    pin_by_net = {net: {k[0]: next(e["ratio"] for e in per_code[k]
                                    if e["name"] == f"{net} pin Via2 (block fed through the pin)") for k in graded}
                  for net in nets}
    pin = {code: max(r[code] for r in pin_by_net.values()) if all(r[code] is not None for r in pin_by_net.values())
           else None for code in codes}
    if any(r is None for r in pin.values()):
        L += ["- Pin Via2, the block fed through the pin: the worst net is unresolved.", ""]
    else:
        L += [pin_summary(pin), ""]
    L += ["## Tap currents, every cell (uA)", ""]
    columns = ["code", "die", "T (C)"]
    for net, n in nets.items():
        columns.extend(t["id"] for t in n["taps"])
        if net in shared:
            columns.append(shared[net]["id"])
        columns.append(f"sum {net}")
    columns.append("total `iq_run`")
    L += ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    cells = {}
    for k in keys:
        row = [k[0], k[1], k[2]]
        cell = {"iq_run_ua": env[k]["iq_run"] * 1e6, "taps_ua": {}}
        for net, (cur, total) in currents[k].items():
            cell["taps_ua"][net] = {name: value * 1e6 for name, value in cur.items()}
            row += [_ua(value) for value in cur.values()]
            if net in shared:
                value = env[k][f"i_{shared[net]['id']}"]
                cell.setdefault("shared_substrate_ua", {})[net] = value * 1e6
                row.append(_ua(value))
            row.append(_ua(total))
        row.append(_ua(env[k]["iq_run"]))
        L.append("| " + " | ".join(row) + " |")
        cells["|".join(k)] = cell
    verdict = {"limits": LIMITS, "limit_source": LIMIT_SOURCE, "grade_c": GRADE_C,
               "sources": sources or {},
               "pin_via2_ratio85_by_code": pin,
               "pin_via2_ratio85_by_net": pin_by_net,
               "unresolved_elements": sorted(unresolved),
               "worst_ratio": {n: {"ratio85": r, "cell": list(k)} for n, (r, k) in worst.items()},
               "over_limit_at_graded_corner": over,
               "cells": cells,
               "sum_check_fails": [[list(k), v] for k, v in fails]}
    if provenance:
        verdict.update(provenance)
    return L, verdict, fails


def pin_summary(pin):
    codes_ = list(pin)
    inside = [c for c in codes_ if pin[c] <= 1]
    over_ = [c for c in codes_ if pin[c] > 1]
    return ("- Pin Via2, the block fed through the pin, at the graded corner by trim code (the larger of the two nets): "
          + ", ".join(f"{c} {pin[c]:.2f}" for c in codes_) + ". "
          + (f"Inside through {inside[-1]} among the codes measured; over from {over_[0]}." if over_
             else f"Inside at every code measured, through {inside[-1]}."
             if inside else "No code measured."))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("results")
    ap.add_argument("out_md")
    ap.add_argument("--also", action="append", default=[], metavar="DIR",
                    help="another results directory whose cells join the report (repeatable)")
    ap.add_argument("--map", default=str(MAP))
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)
    directories = [Path(d) for d in (a.results, *a.also)]
    try:
        map_bytes = Path(a.map).read_bytes()
        m = json.loads(map_bytes)
        provenance = verify_run_records(directories, m, hashlib.sha256(map_bytes).hexdigest())
    except (OSError, ValueError) as exc:
        ap.error(str(exc))
    env, sources = load_envelopes(*directories)
    assert env, f"no envelopes with report.json under {a.results}"
    L, verdict, fails = report(env, m, sources, provenance)
    Path(a.out_md).write_text("\n".join(L) + "\n")
    if a.json:
        Path(a.json).write_text(json.dumps(verdict, indent=1, sort_keys=True) + "\n")
    print("\n".join(L[:4]))
    assert not fails, f"sum check FAILED: {fails}"


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
