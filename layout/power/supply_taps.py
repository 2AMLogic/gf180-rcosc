#!/usr/bin/env python3
"""Resolve, from the committed GDS, which riser and via feeds which device
terminal of a supply net (issue #658).

The supplies of ``rcosc_top`` are Metal3 rails, and every connection from a
rail down to the cells is one Metal2 riser under one or more Via2 cuts. This
tool traces each supply net from its pin label and splits it into its
**taps**: the rail, and per riser under the rail (the Metal2 polygon that the
Via2 cuts on the rail land on) the riser and everything reachable from it
without passing through the rail again. A tap's ``via2_cuts`` is the number
of Via2 polygons on the rail above it: two cuts on one riser are one tap of
two cuts, and two risers are two taps however many cuts each has. A cut is
one Via2 polygon, so cuts that touch are one polygon and count as one cut,
which can only under-count. It then says which device terminals of a flat
extraction each tap feeds, so a per-terminal current
measurement can be summed per riser and per via by Kirchhoff's current law
where the path is unique.

Nothing is guessed. The build fails unless

* every tap's downstream metal is exclusive to it (two taps sharing metal
  would make the split a resistance question this trace cannot answer);
* the taps and the rail together are the whole net, and every riser is a
  vertical run whose narrowest cross-section is what gets rated;
* every device is inside exactly one device instance, and a finger of a
  multi-finger instance gets the region its own terminals can lie in;
* every source, drain or resistor terminal the deck puts on the supply net
  is fed by exactly one tap, through a contact under that tap's metal;
* each PMOS well has one feeding riser through a Contact cut to N+ Comp;
* the substrate has a feed through a Contact cut to P+ Comp outside Nwell.
  Where several risers reach it, the NMOS and resistor bulks belong to a
  single shared substrate return with those risers as possible paths.

A terminal fed through contacts is one the deck connects to the net's
parasitic star (``vdd__tK``); the star hub itself (``vdd``) has no geometry
here. A hand-drawn device (the MiM timing capacitor) has no instance: its
supply terminal is fed by the one tap whose metal rises above the rail layer.

Needs the ``klayout`` module and nothing else (no PDK, no ``klt``).

    python3 -I layout/power/supply_taps.py --gds layout/cells/rcosc_top.gds \\
        --deck <flat extraction> --out taps.json [--check]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import klayout.db as kdb

# gf180mcu as the committed GDS draws it (layout/gen_lib.py): Contact, Metal1,
# Via1, Metal2, Via2, Metal3, Via3, Metal4.
LAYERS = {
    "contact": (33, 0), "metal1": (34, 0), "via1": (35, 0), "metal2": (36, 0),
    "via2": (38, 0), "metal3": (42, 0), "via3": (40, 0), "metal4": (46, 0),
    "comp": (22, 0), "nplus": (32, 0), "pplus": (31, 0), "nwell": (21, 0),
}
# (via, lower metal, upper metal), bottom of the stack first
BRIDGES = [("via1", "metal1", "metal2"), ("via2", "metal2", "metal3"),
           ("via3", "metal3", "metal4")]
RAIL_LAYER = "metal3"
ABOVE_RAIL = "metal4"
LABEL_LAYER = (36, 10)
DEV_COMMENT = re.compile(r"\* device instance (\S+) (r\d+) \*1 (-?[\d.]+),(-?[\d.]+) (\S+)")
PARASITIC_R = re.compile(r"^R\S*\s+(\S+)\s+(\S+)\s+[\d.eE+-]+\s*$")
DEVICE_LINE = re.compile(r"^[XMRC]\S+\s")
MODEL = re.compile(r"^(?:nfet|pfet|nmos|pmos|ppolyf|cap_mim)\w*$")
DEVICE_PREFIXES = ("mos_array", "res_array")
FET = ("nfet", "pfet", "nmos", "pmos")


class TapError(Exception):
    """The layout or the deck does not have the shape this trace asserts."""


# --------------------------------------------------------------------------- #
# the deck
# --------------------------------------------------------------------------- #


def parse_deck(text: str) -> list[dict]:
    """Devices of a flat extraction: the device lines that follow a
    ``* device instance $N r0 *1 X,Y class`` comment."""
    devs, coord = [], None
    for raw in text.splitlines():
        m = DEV_COMMENT.match(raw)
        if m:
            coord = (float(m.group(3)), float(m.group(4)), m.group(5)) if m.group(1).startswith("$") else None
            continue
        if coord and DEVICE_LINE.match(raw):
            toks = raw.split()
            model = next(i for i, t in enumerate(toks[1:], 1) if MODEL.match(t))
            devs.append({"name": toks[0], "x": coord[0], "y": coord[1], "cclass": coord[2],
                         "nodes": toks[1:model], "line": raw.strip()})
            coord = None
    return devs


def star_finder(text: str):
    """Union-find over the deck's parasitic star resistors, returned as a
    ``find(net) -> root`` function."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for raw in text.splitlines():
        m = PARASITIC_R.match(raw)
        if m:
            a, b = find(m.group(1)), find(m.group(2))
            if a != b:
                parent[a] = b
    return find


def terminal_kind(dev: dict, index: int) -> str:
    """``bulk`` for a body terminal (fourth node of a FET, third of a
    resistor), ``sd`` for any other."""
    if dev["cclass"].startswith(FET) and len(dev["nodes"]) == 4 and index == 3:
        return "bulk"
    if dev["cclass"].startswith("ppolyf") and len(dev["nodes"]) == 3 and index == 2:
        return "bulk"
    return "sd"


def supply_terminals(devs: list[dict], find, net: str) -> dict:
    """``{device name: [[terminal index, arm net, kind], ...]}`` for the
    terminals on ``net``'s star component."""
    return {d["name"]: [[i, n, terminal_kind(d, i)] for i, n in enumerate(d["nodes"]) if find(n) == find(net)]
            for d in devs if any(find(n) == find(net) for n in d["nodes"])}


# --------------------------------------------------------------------------- #
# finger boxes
# --------------------------------------------------------------------------- #


def finger_boxes(boxes: list, points: list) -> dict:
    """The region of each device instance a device's own terminals can lie in.

    ``boxes``: ``(instance name, (x0, y0, x1, y1))``; ``points``: ``(device
    name, x, y)``. A one-finger instance is its own box. The extractor emits
    one device per finger of a multi-finger instance, at the finger's gate.
    A finger's source and drain are the diffusion on either side of its
    gate, as far as the next gate each way, so its box runs from the
    previous finger's centre to the next one's (the instance edges at the
    ends). A diffusion region between two gates is two fingers' terminal and
    lies in both their boxes. Returns ``{device name: (instance name, box)}``.
    """
    out = {}
    for bname, (x0, y0, x1, y1) in boxes:
        inside = sorted((p for p in points if x0 <= p[1] <= x1 and y0 <= p[2] <= y1), key=lambda p: p[1])
        xs = [x0] + [p[1] for p in inside] + [x1]
        for k, (dname, _, _) in enumerate(inside):
            if dname in out:
                raise TapError(f"{dname}: inside two device instances ({out[dname][0]} and {bname})")
            out[dname] = (bname, (xs[k], y0, xs[k + 2], y1))
    return out


# --------------------------------------------------------------------------- #
# geometry
# --------------------------------------------------------------------------- #


def overlaps(a, b) -> bool:
    """True when two polygons share area."""
    return a.bbox().overlaps(b.bbox()) and bool((kdb.Region(a) & kdb.Region(b)).count())


def touching(polys: kdb.Region, via) -> list:
    """Indices of ``polys`` sharing area with ``via``."""
    return [i for i, p in enumerate(polys) if overlaps(p, via)]


def um(box, dbu: float) -> list:
    return [round(box.left * dbu, 4), round(box.bottom * dbu, 4), round(box.right * dbu, 4), round(box.top * dbu, 4)]


def cuts_box(cuts: list):
    """The box around every Via2 cut of one tap."""
    b = cuts[0].bbox()
    for c in cuts[1:]:
        b += c.bbox()
    return b


def narrowest_width(poly, dbu: float) -> float:
    """The smallest horizontal cross-section of a vertical polygon, in um,
    sampled between consecutive vertex rows: a column with a wide foot is as
    narrow as its column."""
    b = poly.bbox()
    rows = sorted({b.bottom, b.top} | {q.y for q in poly.each_point_hull() if b.bottom < q.y < b.top})
    region = kdb.Region(poly)
    spans = [(region & kdb.Region(kdb.Box(b.left, (a + c) // 2, b.right, (a + c) // 2 + 1))).bbox().width()
             for a, c in zip(rows, rows[1:])]
    return round(min(spans) * dbu, 4)


def reach(adj: dict, start: set, skip: set | None = None) -> set:
    """Polygon ids reachable from ``start`` through ``adj`` without entering
    an id in ``skip``."""
    skip = skip or set()
    seen, stack = set(), list(start)
    while stack:
        x = stack.pop()
        if x in seen or x in skip:
            continue
        seen.add(x)
        stack += list(adj[x])
    return seen


def trace_net(regions: dict, dbu: float, label: tuple, name: str) -> dict:
    """The net's polygons from its label point, its rail and its taps."""
    point = kdb.Point(int(round(label[1] / dbu)), int(round(label[2] / dbu)))
    on_label = [i for i, p in enumerate(regions["metal2"]) if p.inside(point)]
    if len(on_label) != 1:
        raise TapError(f"{name}: its label lies in {len(on_label)} Metal2 polygons")
    adj = defaultdict(set)
    for via, lo, hi in BRIDGES:
        for v in regions[via]:
            for a in touching(regions[lo], v):
                for b in touching(regions[hi], v):
                    adj[(lo, a)].add((hi, b))
                    adj[(hi, b)].add((lo, a))
    net_polys = reach(adj, {("metal2", on_label[0])})
    rail_ids = [i for (l, i) in net_polys if l == RAIL_LAYER]
    if not rail_ids:
        raise TapError(f"{name}: no {RAIL_LAYER} on the net")
    rail = max(rail_ids, key=lambda i: regions[RAIL_LAYER][i].area())
    rail_poly = regions[RAIL_LAYER][rail]
    cuts = defaultdict(list)
    for v in regions["via2"]:
        if not overlaps(rail_poly, v):
            continue
        under = touching(regions["metal2"], v)
        if len(under) != 1:
            raise TapError(f"{name}: a Via2 on the rail lands on {len(under)} Metal2 polygons")
        if ("metal2", under[0]) not in net_polys:
            raise TapError(f"{name}: a Via2 on the rail lands on metal that is not on the net")
        cuts[under[0]].append(v)
    taps = [{"via2": vs, "riser": r, "down": reach(adj, {("metal2", r)}, {(RAIL_LAYER, rail)})} for r, vs in cuts.items()]
    if len(taps) < 2:
        raise TapError(f"{name}: {len(taps)} taps; a rail needs at least two to be a rail")
    for i, t in enumerate(taps):
        for u in taps[i + 1:]:
            shared = t["down"] & u["down"]
            if shared:
                raise TapError(f"{name}: two taps share metal {sorted(shared)}; the split is not decided by connectivity")
    covered = {(RAIL_LAYER, rail)} | set().union(*(t["down"] for t in taps))
    if covered != net_polys:
        raise TapError(f"{name}: {len(net_polys - covered)} polygon(s) on the net belong to neither the rail nor a tap")

    def at(t):
        c = cuts_box(t["via2"]).center()
        return (c.x, c.y)

    taps.sort(key=at)
    return {"label_riser": on_label[0], "rail": rail, "taps": taps}


# --------------------------------------------------------------------------- #
# the build
# --------------------------------------------------------------------------- #


def instances(top, dbu: float) -> list:
    """Device boxes in absolute placement. Body taps use flattened masks."""
    devices = []
    res_mark = top.layout().find_layer(110, 5)  # RES_MK on hand-drawn high-sheet resistors

    def walk(cell, tr, path):
        for inst in cell.each_inst():
            t, c = tr * inst.cplx_trans, inst.cell
            kids = [child.cell for child in c.each_inst()]
            resistor = not kids and res_mark is not None and not c.shapes(res_mark).is_empty()
            if resistor or (kids and all(k.name.startswith(DEVICE_PREFIXES) and not k.child_instances() for k in kids)):
                devices.append(("/".join(path + [c.name]), um(t * c.bbox(), dbu)))
            elif kids:
                walk(c, t, path + [c.name])

    walk(top, kdb.ICplxTrans(1), [top.name])
    return devices


def assign_bulks(net, devs, terms, regions, contacts, dbu, fed):
    """Trace body feeds through the flattened contact masks. An n-well is
    local to its polygon, but the substrate spans the entire block."""
    ntaps = regions["comp"] & regions["nplus"] & regions["nwell"]
    ptaps = (regions["comp"] & regions["pplus"]) - regions["nwell"]
    wells = []
    for well in regions["nwell"].each():
        diffusion = ntaps & kdb.Region(well)
        owners = [k for k, cuts in enumerate(contacts) if not (cuts & diffusion).is_empty()]
        wells.append((well, owners))
    substrate = []
    contacted = kdb.Region()
    for k, cuts in enumerate(contacts):
        hits = cuts & ptaps
        if not hits.is_empty():
            substrate.append(k)
            contacted += hits
    if substrate and not ptaps.not_interacting(contacted).is_empty():
        raise TapError(f"{net}: a substrate tap has no contact to a riser")
    shared = []
    for d in devs:
        for idx, arm, kind in terms.get(d["name"], []):
            if kind != "bulk":
                continue
            terminal = [d["name"], idx, arm, kind]
            in_well = d["cclass"].startswith(("pfet", "pmos"))
            if in_well:
                point = kdb.Point(round(d["x"] / dbu), round(d["y"] / dbu))
                owners = next((feeds for well, feeds in wells if well.inside(point)), None)
                if owners is None:
                    raise TapError(f"{net}: {d['name']} is outside every n-well")
            else:
                owners = substrate
            if not owners:
                raise TapError(f"{net}: no fed body tap for {d['name']}'s bulk terminal")
            if len(owners) == 1:
                fed[owners[0]].append(terminal)
            elif in_well:
                raise TapError(f"{net}: {d['name']}'s n-well has feeds on {len(owners)} risers")
            else:
                shared.append(terminal)
    if shared:
        return {"id": f"{net}_substrate", "risers": [f"{net}_t{k:02d}" for k in substrate],
                "fed_terminals": sorted(shared)}
    return None


def build(gds: Path, deck: Path, nets: list) -> dict:
    layout = kdb.Layout()
    layout.read(str(gds))
    top = layout.top_cell()
    dbu = layout.dbu
    layer_of = {k: layout.layer(*v) for k, v in LAYERS.items()}
    regions = {k: kdb.Region(top.begin_shapes_rec(li)).merged() for k, li in layer_of.items()}
    labels = []
    if layout.find_layer(*LABEL_LAYER) is not None:
        labels = [(t.string, t.x * dbu, t.y * dbu)
                  for t in kdb.Texts(top.begin_shapes_rec(layout.find_layer(*LABEL_LAYER))).each()]
    text = deck.read_text()
    devs = parse_deck(text)
    find = star_finder(text)
    fingers = finger_boxes(instances(top, dbu), [(d["name"], d["x"], d["y"]) for d in devs])
    missing = [d["name"] for d in devs if d["name"] not in fingers and not d["cclass"].startswith("cap_mim")]
    if missing:
        raise TapError(f"devices inside no device instance: {missing}")
    out = {"gds_sha256": hashlib.sha256(gds.read_bytes()).hexdigest(),
           "deck_sha256": hashlib.sha256(deck.read_bytes()).hexdigest(),
           "device_count": len(devs), "nets": {}}
    for net in nets:
        lab = [l for l in labels if l[0] == net]
        if len(lab) != 1:
            raise TapError(f"{net}: {len(lab)} labels on {LABEL_LAYER[0]}/{LABEL_LAYER[1]}")
        tr = trace_net(regions, dbu, lab[0], net)
        terms = supply_terminals(devs, find, net)
        fed, contact_regions = defaultdict(list), []
        for k, t in enumerate(tr["taps"]):
            down = defaultdict(list)
            for l, i in t["down"]:
                down[l].append(regions[l][i])
            contacts = [c for c in regions["contact"] if any(overlaps(c, m) for m in down["metal1"])]
            contact_regions.append(kdb.Region(contacts))
            if any(l == ABOVE_RAIL for l in down):
                for d in devs:
                    for h in terms.get(d["name"], []) if d["cclass"].startswith("cap_mim") else []:
                        fed[k].append([d["name"], h[0], h[1], "cap"])
            for dname, (_, box) in fingers.items():
                hits = [c for c in contacts if box[0] <= c.bbox().center().x * dbu <= box[2]
                        and box[1] <= c.bbox().center().y * dbu <= box[3]]
                if not hits:
                    continue
                sd = [h for h in terms.get(dname, []) if h[2] == "sd"]
                if not sd:
                    raise TapError(f"{net}: a tap contacts device {dname}, but the deck puts no source or drain "
                                   f"terminal of it on {net}")
                fed[k] += [[dname, h[0], h[1], "sd"] for h in sd]
        shared = assign_bulks(net, devs, terms, regions, contact_regions, dbu, fed)
        for dname, hits in terms.items():
            for h in hits:
                if h[2] == "bulk":
                    continue
                owners = [k for k, f in fed.items() if [dname, h[0], h[1]] in [g[:3] for g in f]]
                if len(owners) != 1:
                    raise TapError(f"{net}: terminal {dname}[{h[0]}] is fed by {len(owners)} taps, want 1")
        taps = []
        for k, t in enumerate(tr["taps"]):
            vb, riser = cuts_box(t["via2"]), regions["metal2"][t["riser"]]
            rb = riser.bbox()
            if rb.height() <= rb.width():
                raise TapError(f"{net}: the riser under tap {k} is not a vertical run")
            down_m2 = [regions["metal2"][i] for l, i in t["down"] if l == "metal2"]
            down_m1 = [regions["metal1"][i] for l, i in t["down"] if l == "metal1"]
            via1 = [v for v in regions["via1"] if any(overlaps(v, a) for a in down_m2) and any(overlaps(v, b) for b in down_m1)]
            f = sorted(fed.get(k, []))
            taps.append({
                "id": f"{net}_t{k:02d}", "x": round(vb.center().x * dbu, 4), "y": round(vb.center().y * dbu, 4),
                "riser_box": um(rb, dbu), "riser_width_um": narrowest_width(riser, dbu),
                "via2_cuts": len(t["via2"]), "via1_cuts": len(via1),
                "contact_cuts": contact_regions[k].count(),
                "pin_riser": t["riser"] == tr["label_riser"],
                "above_rail": any(l == ABOVE_RAIL for l, _ in t["down"]),
                "cells": sorted({fingers[g[0]][0].rsplit("/", 1)[0] for g in f if g[3] != "cap"}),
                "fed_terminals": f,
            })
        rail_box = regions[RAIL_LAYER][tr["rail"]].bbox()
        out["nets"][net] = {
            "label": [lab[0][1], lab[0][2]], "rail_box": um(rail_box, dbu),
            "pin_riser_box": next(t["riser_box"] for t in taps if t["pin_riser"]),
            "rail_width_um": round(min(rail_box.width(), rail_box.height()) * dbu, 4), "taps": taps}
        if shared:
            out["nets"][net]["shared_substrate"] = shared
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gds", default="layout/cells/rcosc_top.gds")
    ap.add_argument("--deck", required=True)
    ap.add_argument("--nets", default="vdd,vss")
    ap.add_argument("--out", required=True)
    ap.add_argument("--check", action="store_true", help="compare against --out instead of writing")
    a = ap.parse_args(argv)
    data = build(Path(a.gds), Path(a.deck), [n for n in a.nets.split(",") if n])
    text = json.dumps(data, indent=1, sort_keys=True) + "\n"
    out = Path(a.out)
    if a.check:
        if not out.exists() or out.read_text() != text:
            print(f"FAIL: {out} is not what {a.gds} and {a.deck} resolve to; rerun without --check")
            return 1
        print(f"PASS: {out} matches {a.gds} and {a.deck}")
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    for net, n in data["nets"].items():
        shared = len(n.get("shared_substrate", {}).get("fed_terminals", []))
        print(f"{net}: {len(n['taps'])} taps, {sum(len(t['fed_terminals']) for t in n['taps'])} "
              f"exclusive terminals, {shared} shared substrate terminals")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except TapError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        sys.exit(1)
