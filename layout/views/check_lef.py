#!/usr/bin/env python3
"""Check the committed LEF abstract of rcosc_top against what it abstracts.

``layout/views/rcosc_top.lef`` is ``klt lef-abstract``'s abstract of the
committed ``layout/cells/rcosc_top.gds``, written through
``layout/views/rcosc_top.socket.json`` by ``layout/views/lef-abstract.sh``
(issue #656). This checker needs neither the PDK nor ``klt`` -- only the
``klayout`` module -- so CI runs it. It fails on

* a ``MACRO`` that is not the GDS top cell ``rcosc_top``, is not ``CLASS
  BLOCK``, does not sit at ``ORIGIN 0 0``, whose ``FOREIGN`` point is not the
  GDS bounding box's lower-left corner or whose ``SIZE`` is not that box;
* a socket outline that is not that box, a ``PIN`` missing from either the
  LEF or the socket, a ``DIRECTION`` or ``USE`` that differs between them, or
  a ``SYMMETRY`` that is not the documented ``X Y``;
* a socket entry whose declared point lies in no ``PORT`` rectangle of its
  layer on its ``PIN``: a synthesized placeholder, a dropped ``PORT``, or a
  view generated from a different descriptor or GDS; a ``PORT`` rectangle no
  socket entry anchors; a supply's strap entry away from its label riser;
* ``PIN`` or ``OBS`` geometry that is not the drawn routing metal of its
  GDS layer once the bounding box's origin is subtracted -- metal in neither,
  and a shape over no metal, both fail;
* a pin name with no GDS label at its entry's point on its entry's layer, a
  signal pin carrying an entry without a label, or a supply pin without
  exactly one such entry (its strap landing);
* ``rcosc_top.lef-abstract.json`` not pinning the sha256 of the committed
  GDS; lacking a field its verdicts and counts are read from (a missing or
  null field is a defect, never a verdict that happens to pass) or carrying
  one that is not a pass: an unroutable pin, an entry not drawn, a warning,
  a ``self_check`` or ``power_pins`` that is not ``pass``, a ``symmetry``
  other than the LEF's, a ``pin_count`` or ``obs_shape_count`` that
  disagrees with the report's own pins or with the LEF's ``OBS`` shapes; or
  reporting ``PORT`` rectangles that differ from the LEF's.
  ``views/lef-abstract.sh`` reads these verdicts nowhere else (issue #707);
* a fact ``layout/README.md`` restates that differs: the LEF header
  statements, pin labels and metal extents, free tracks per routing layer,
  strap ``PORT`` rectangles, well, COMP and implant insets, or the
  same-implant spacing and resulting boundary gaps.

    python3 -I layout/views/check_lef.py [--lef P] [--gds P] [--socket P]
                                       [--report P] [--readme P]

Exit 0 is a PASS line; exit 1 lists every problem.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import klayout.db as kdb

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
TOP = "rcosc_top"
LEF = "layout/views/rcosc_top.lef"
SOCKET = "layout/views/rcosc_top.socket.json"
REPORT = "layout/views/rcosc_top.lef-abstract.json"
GDS = "layout/cells/rcosc_top.gds"
README = "layout/README.md"

# gf180mcu: the GDS layer number of each routing layer the abstract names
# (libs.tech/klayout/tech/gf180mcu.map: 34 Metal1, 36 Metal2, 42 Metal3,
# 46 Metal4, 81 Metal5; a layer's drawing and label datatypes share the
# number).
ROUTING = {"Metal1": 34, "Metal2": 36, "Metal3": 42, "Metal4": 46, "Metal5": 81}
SUPPLY_USE = ("POWER", "GROUND")
# Both mirrors are legal placements, a 90-degree turn is not declared:
# layout/README.md, "Orientations".
SYMMETRY = ["X", "Y"]
# Row labels and drawing layers of the placement guide's inset table.
KEEP_AWAY_ROWS = {
    "N-well (21/0)": (21, 0), "Diffusion, COMP (22/0)": (22, 0),
    "Pplus (31/0)": (31, 0), "Nplus (32/0)": (32, 0),
}
IMPLANT_SPACE_UM = 0.400  # PP.2, NP.2
HEADER_KEYS = ("CLASS", "ORIGIN", "FOREIGN", "SIZE", "SYMMETRY")
# The generation report's fields that its verdicts and counts are read from,
# and the type each must have. views/lef-abstract.sh reads them nowhere else
# (issue #707).
REPORT_FIELDS = {"symmetry": list, "pins": list, "pin_count": int, "unroutable_pins": list,
                 "obs_shape_count": int, "warnings": list, "self_check": dict, "power_pins": dict}


class LefError(ValueError):
    """The LEF text is not an abstract this checker can read."""


# --------------------------------------------------------------------------- #
# reading the LEF
# --------------------------------------------------------------------------- #


def _tokens(text: str):
    """Words, quoted strings and ``;`` (which may be glued to a word)."""
    for line in text.splitlines():
        for token in re.finditer(r'"[^"]*"|;|[^\s;]+', line.split("#", 1)[0]):
            yield token.group(0)


def _number(token: str) -> float:
    try:
        return float(token)
    except ValueError as exc:
        raise LefError(f"{token!r} is not a number") from exc


def parse_lef(text: str) -> dict:
    """The one ``MACRO`` of a LEF library as a dict: its header statements,
    ``pins`` (each with ``ports``, and each port a ``{layer: shapes}`` map of
    ``("RECT", (x0, y0, x1, y1))`` / ``("POLYGON", ((x, y), ...))`` tuples)
    and its ``OBS`` blocks in the same shape."""
    tokens = list(_tokens(text))
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def take():
        nonlocal pos
        token = peek()
        if token is None:
            raise LefError("unexpected end of file")
        pos += 1
        return token

    def statement():
        out = []
        while True:
            token = take()
            if token == ";":
                return out
            out.append(token)

    def shapes_block():
        """``LAYER``/``RECT``/``POLYGON`` statements up to an anonymous ``END``."""
        layers: dict[str, list] = {}
        while True:
            token = take()
            if token == "END":
                return layers
            if token == "LAYER":
                name = statement()[0]
                layers.setdefault(name, [])
            elif token == "RECT":
                x0, y0, x1, y1 = statement()[:4]
                target = layers[name]
                target.append(("RECT", tuple(_number(v) for v in (x0, y0, x1, y1))))
            elif token == "POLYGON":
                values = statement()
                points = tuple((_number(values[i]), _number(values[i + 1]))
                               for i in range(0, len(values) - 1, 2))
                layers[name].append(("POLYGON", points))
            else:
                statement()

    def pin():
        name = take()
        out = {"name": name, "direction": None, "use": None, "ports": []}
        while True:
            token = take()
            if token == "END":
                if take() != name:
                    raise LefError(f"PIN {name} is closed by an END naming another block")
                return out
            if token == "DIRECTION":
                out["direction"] = statement()[0]
            elif token == "USE":
                out["use"] = statement()[0]
            elif token == "PORT":
                out["ports"].append(shapes_block())
            else:
                statement()

    macro = None
    end_library = False
    while peek() is not None:
        token = take()
        if token == "MACRO":
            name = take()
            if macro is not None:
                raise LefError("more than one MACRO")
            macro = {"name": name, "class": None, "foreign": None, "origin": None,
                     "size": None, "symmetry": [], "pins": [], "obs": []}
            while True:
                token = take()
                if token == "END":
                    if take() != name:
                        raise LefError(f"MACRO {name} is closed by an END naming another block")
                    break
                if token == "CLASS":
                    macro["class"] = statement()[0]
                elif token == "FOREIGN":
                    values = statement()
                    macro["foreign"] = (values[0], _number(values[1]), _number(values[2]))
                elif token == "ORIGIN":
                    values = statement()
                    macro["origin"] = (_number(values[0]), _number(values[1]))
                elif token == "SIZE":
                    values = statement()
                    if values[1] != "BY":
                        raise LefError(f"SIZE without BY: {values}")
                    macro["size"] = (_number(values[0]), _number(values[2]))
                elif token == "SYMMETRY":
                    macro["symmetry"] = statement()
                elif token == "PIN":
                    macro["pins"].append(pin())
                elif token == "OBS":
                    macro["obs"].append(shapes_block())
                else:
                    statement()
        elif token == "END":
            end_library = take() == "LIBRARY"
        else:
            statement()
    if macro is None:
        raise LefError("no MACRO")
    if not end_library:
        raise LefError("no END LIBRARY")
    return macro


# --------------------------------------------------------------------------- #
# reading the GDS
# --------------------------------------------------------------------------- #


class Gds:
    """The top cell's bounding box, its merged routing metal per GDS layer
    number and its texts, all shifted so the bounding box's lower-left corner
    is the origin (the LEF's frame)."""

    def __init__(self, path: Path):
        layout = kdb.Layout()
        layout.read(str(path))
        cell = layout.cell(TOP)
        if cell is None:
            raise LefError(f"{path}: no top cell {TOP}")
        self.dbu = layout.dbu
        self.box = cell.bbox()
        self.origin_um = (self.box.left * self.dbu, self.box.bottom * self.dbu)
        self.metal: dict[int, kdb.Region] = {number: kdb.Region() for number in ROUTING.values()}
        self.layers: dict[tuple[int, int], kdb.Region] = {}
        self.texts: list[tuple[str, int, int, int, int]] = []
        for index in layout.layer_indexes():
            info = layout.get_info(index)
            key = (info.layer, info.datatype)
            self.layers[key] = kdb.Region(cell.begin_shapes_rec(index)).merged()
            if info.layer in self.metal:
                self.metal[info.layer] += self.layers[key]
            for text in kdb.Texts(cell.begin_shapes_rec(index)).each():
                self.texts.append((text.string, key[0], key[1], text.x, text.y))
        shift = kdb.Trans(-self.box.left, -self.box.bottom)
        for number in self.metal:
            self.metal[number] = self.metal[number].merged().transformed(shift)
        self.width, self.height = self.box.width(), self.box.height()

    def local(self, x_um: float, y_um: float) -> kdb.Point:
        """A GDS-frame point in micrometres, in the LEF frame."""
        return kdb.Point(round(x_um / self.dbu) - self.box.left, round(y_um / self.dbu) - self.box.bottom)

    def inset_um(self, layer: tuple[int, int]) -> tuple[float, float, float, float]:
        """How far inside the bounding box ``layer`` stays, west/east/south/north."""
        box = self.layers.get(layer, kdb.Region()).bbox()
        if box.empty():
            return (float("inf"),) * 4
        return (box.left * self.dbu - self.origin_um[0],
                self.box.right * self.dbu - box.right * self.dbu,
                box.bottom * self.dbu - self.origin_um[1],
                self.box.top * self.dbu - box.top * self.dbu)


def _region(shapes: list, dbu: float) -> kdb.Region:
    region = kdb.Region()
    for kind, value in shapes:
        if kind == "RECT":
            region.insert(kdb.Box(*(round(c / dbu) for c in value)))
        else:
            region.insert(kdb.SimplePolygon([kdb.Point(round(x / dbu), round(y / dbu)) for x, y in value]))
    return region


def _rects(block: dict, layer: str) -> list[tuple]:
    return [value for kind, value in block.get(layer, ()) if kind == "RECT"]


def _um(values) -> str:
    """Micrometres for a message: up to four decimals, trailing zeros cut."""
    return "(" + ", ".join(f"{v:.4f}".rstrip("0").rstrip(".") for v in values) + ")"


def documented_pin(readme, entry):
    """GDS label and LEF Metal2 extents in the integration guide's pin table."""
    number = r"(-?\d+(?:\.\d+)?)"
    row = re.search(rf"^\| `{re.escape(entry['name'])}` \| `{entry['direction']}` / `{entry['use']}` "
                    rf"\| \({number}, {number}\) \| x {number} to {number}, y {number} to {number} \|",
                    readme, re.M)
    return tuple(map(float, row.groups())) if row else None


# --------------------------------------------------------------------------- #
# the checks
# --------------------------------------------------------------------------- #


def validate(lef_path, gds_path, socket_path, report_path, readme_path):
    """Every way the LEF at ``lef_path`` disagrees with the GDS, the socket
    descriptor, the generation report and the README; and, when there is
    none, the PASS line the CLI prints. An unreadable input is one error on
    its own; beside any error the line is ``None``."""
    try:
        macro = parse_lef(Path(lef_path).read_text(encoding="utf-8"))
        gds = Gds(Path(gds_path))
        socket = json.loads(Path(socket_path).read_text(encoding="utf-8"))
        report = json.loads(Path(report_path).read_text(encoding="utf-8"))
        readme = Path(readme_path).read_text(encoding="utf-8")
    except (LefError, OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"cannot read the view: {exc}"], None

    errors: list[str] = []
    name = macro["name"]
    if name != TOP:
        errors.append(f"MACRO {name}: expected the GDS top cell {TOP}")
    if macro["class"] != "BLOCK":
        errors.append(f"CLASS {macro['class']}: expected BLOCK")
    if macro["origin"] != (0.0, 0.0):
        errors.append(f"ORIGIN {_um(macro['origin'])}: expected 0 0, every coordinate is read "
                      "from the bounding box's lower-left corner")
    if macro["foreign"] is None:
        errors.append("no FOREIGN cell and origin")
    else:
        foreign_name, x, y = macro["foreign"]
        if foreign_name != TOP:
            errors.append(f"FOREIGN names {foreign_name}: expected the GDS cell {TOP}")
        # In database units, as for SIZE: -1900 * 0.001 != -1.9 as floats.
        if tuple(round(v / gds.dbu) for v in (x, y)) != tuple(
                round(v / gds.dbu) for v in gds.origin_um):
            errors.append(f"FOREIGN point {_um((x, y))} um: expected the GDS lower-left "
                          f"{_um(gds.origin_um)} um")
    if macro["size"] is None:
        errors.append("no SIZE")
    elif tuple(round(v / gds.dbu) for v in macro["size"]) != (gds.width, gds.height):
        errors.append(f"SIZE {_um(macro['size'])}: differs from the GDS bounding box "
                      f"{_um((gds.width * gds.dbu, gds.height * gds.dbu))} um")
    if macro["symmetry"] != SYMMETRY:
        errors.append(f"SYMMETRY {macro['symmetry']}: layout/README.md declares {SYMMETRY}")

    # --- the socket -------------------------------------------------------- #
    outline = socket["outline"]
    outline_dbu = tuple(round(outline[k] / gds.dbu) for k in ("x0", "y0", "x1", "y1"))
    bbox_um = _um([gds.box.left * gds.dbu, gds.box.bottom * gds.dbu,
                   gds.box.right * gds.dbu, gds.box.top * gds.dbu])
    if outline_dbu != (gds.box.left, gds.box.bottom, gds.box.right, gds.box.top):
        errors.append(f"socket outline {outline}: expected the GDS bounding box "
                      f"(x0, y0, x1, y1) = {bbox_um} um")
    entries: dict[str, list[dict]] = {}
    for entry in socket["pins"]:
        entries.setdefault(entry["name"], []).append(entry)
    counts = {pin["name"]: 0 for pin in macro["pins"]}
    for pin in macro["pins"]:
        counts[pin["name"]] += 1
    duplicates = sorted(n for n, c in counts.items() if c > 1)
    if duplicates:
        errors.append(f"duplicate PIN blocks: {duplicates}")
    if missing := sorted(n for n in entries if n not in counts):
        errors.append(f"missing pins: {missing}")
    if unexpected := sorted(n for n in counts if n not in entries):
        errors.append(f"unexpected pins: {unexpected}")
    pins = {pin["name"]: pin for pin in macro["pins"]}

    by_name_lef_layer = {number: lef for lef, number in ROUTING.items()}
    strap_ports: dict[str, tuple[str, tuple]] = {}
    anchored: set[tuple] = set()
    riser_span: dict[str, tuple[float, float]] = {}
    strap_entries: dict[str, dict] = {}
    for pin_name in sorted(entries):
        pin = pins.get(pin_name)
        if pin is None:
            continue
        label_backed = 0
        for entry in entries[pin_name]:
            lef_layer = by_name_lef_layer.get(entry["layer"][0])
            point = gds.local(entry["x"], entry["y"])
            if pin["direction"] != entry["direction"]:
                errors.append(f"{pin_name}: DIRECTION {pin['direction']}, the socket declares {entry['direction']}")
            if pin["use"] != entry["use"]:
                errors.append(f"{pin_name}: USE {pin['use']}, the socket declares {entry['use']}")
            containing = []
            for port in pin["ports"]:
                for value in _rects(port, lef_layer) if lef_layer else []:
                    box = kdb.Box(*(round(c / gds.dbu) for c in value))
                    if box.contains(point):
                        containing.append(value)
                        anchored.add((pin_name, lef_layer, value))
            if not containing:
                where = ", ".join(f"{layer} ({len(shapes)} shape(s))"
                                  for port in pin["ports"] for layer, shapes in port.items()) or "no PORT"
                errors.append(f"{pin_name}: the socket entry at ({entry['x']:g}, {entry['y']:g}) um on "
                              f"{entry['layer'][0]}/{entry['layer'][1]} lies in no PORT rectangle of that "
                              f"layer on its PIN (found {where})")
                continue
            labelled = any(text == pin_name and (lx, ld) == tuple(entry["layer"])
                           and (tx - gds.box.left, ty - gds.box.bottom) == (point.x, point.y)
                           for text, lx, ld, tx, ty in gds.texts)
            if labelled:
                label_backed += 1
                span = riser_span.get(pin_name, (containing[0][0], containing[0][2]))
                riser_span[pin_name] = (min(span[0], *(r[0] for r in containing)),
                                        max(span[1], *(r[2] for r in containing)))
                extent = (entry["x"], entry["y"], *riser_span[pin_name],
                          min(r[1] for r in containing), max(r[3] for r in containing))
                if documented_pin(readme, entry) != extent:
                    errors.append(f"{README}: pin table for {pin_name} differs from its GDS label or LEF PORT")
            elif pin["use"] in SUPPLY_USE:
                if len(containing) == 1:
                    strap_ports[pin_name] = (lef_layer, containing[0])
                    strap_entries[pin_name] = entry
                else:
                    errors.append(f"{pin_name}: its strap entry lies in {len(containing)} PORT rectangles, "
                                   "expected one landing rectangle")
            else:
                errors.append(f"{pin_name}: an entry at ({entry['x']:g}, {entry['y']:g}) um with no GDS "
                               f"label {pin_name!r} on {entry['layer'][0]}/{entry['layer'][1]} there, on a pin "
                               f"that is not a supply")
        if label_backed != 1:
            errors.append(f"{pin_name}: {label_backed} socket entry(ies) on a GDS label, expected exactly one")
        if pin["use"] in SUPPLY_USE and pin_name not in strap_ports:
            errors.append(f"{pin_name}: no strap entry (an entry without a label, on the pin's rail)")
        if pin["use"] not in SUPPLY_USE and pin_name in strap_ports:
            errors.append(f"{pin_name}: a strap entry on a pin that is not a supply")

    for pin_name, entry in sorted(strap_entries.items()):
        span = riser_span.get(pin_name)
        x = entry["x"] - gds.origin_um[0]
        if span and not span[0] <= x <= span[1]:
            errors.append(f"{pin_name}: its strap entry at x {entry['x']:g} um is not under the pin's label "
                          f"riser (x {span[0]:g} to {span[1]:g} um)")
    for pin_name, pin in sorted(pins.items()):
        for port in pin["ports"]:
            for layer_name, shapes in port.items():
                for kind, value in shapes:
                    if kind == "RECT" and (pin_name, layer_name, value) not in anchored:
                        errors.append(f"{pin_name}: a PORT rectangle on {layer_name} at {_um(value)} um holds no "
                                      "socket entry of that layer")
    # --- PIN + OBS against the drawn metal ---------------------------------- #
    unmapped: set[str] = set()
    for layer_name in sorted(set(ROUTING) | {l for p in macro["pins"] for port in p["ports"] for l in port}
                             | {l for o in macro["obs"] for l in o}):
        number = ROUTING.get(layer_name)
        if number is None:
            unmapped.add(layer_name)
            continue
        abstract = kdb.Region()
        for block in [port for p in macro["pins"] for port in p["ports"]] + macro["obs"]:
            abstract += _region(block.get(layer_name, []), gds.dbu)
        abstract = abstract.merged()
        drawn = gds.metal[number]
        if drawn.is_empty() and abstract.is_empty():
            continue
        lost = (drawn - abstract).area() * gds.dbu ** 2
        spare = (abstract - drawn).area() * gds.dbu ** 2
        if lost or spare:
            errors.append(f"{layer_name}: PIN + OBS differ from the drawn metal on GDS layer {number}: "
                          f"{lost:g} um^2 of metal in neither PIN nor OBS, {spare:g} um^2 of PIN/OBS over no metal")
    if unmapped:
        errors.append(f"LEF layer(s) with no GDS layer mapped to them: {sorted(unmapped)}")

    # --- the generation report ---------------------------------------------- #
    # The verdicts `klt lef-abstract` passes or withholds, read here and
    # nowhere else: a field that is missing or null is a defect, never a
    # verdict that happens to pass. Only well-typed fields are read on.
    digest = hashlib.sha256(Path(gds_path).read_bytes()).hexdigest()
    pinned = ((report.get("provenance") or {}).get("input") or {}).get("content_hash")
    if pinned != "sha256:" + digest:
        errors.append(f"the report pins {pinned}, but {Path(gds_path).name} hashes to sha256:{digest}: "
                      "the GDS changed after the view was generated")
    fields = {key: report[key] for key, kind in REPORT_FIELDS.items() if isinstance(report.get(key), kind)}
    for key, kind in REPORT_FIELDS.items():
        if key not in fields:
            errors.append(f"the report has no {key!r} field" if key not in report
                          else f"the report's {key} is {report[key]!r}, expected {kind.__name__}")
    if fields.get("unroutable_pins"):
        errors.append(f"the report lists unroutable pins: {report['unroutable_pins']}")
    if undrawn := [p["name"] for p in fields.get("pins", []) if p.get("geometry_source") != "drawn"]:
        errors.append(f"the report lists pin entries that are not drawn: {undrawn}")
    if fields.get("warnings"):
        errors.append(f"the report carries warnings: {report['warnings'][:3]}")
    if fields.get("self_check", {}).get("status") != "pass":
        errors.append(f"the report's self_check is not pass: {report.get('self_check')}")
    if fields.get("power_pins", {}).get("status") != "pass":
        errors.append(f"the report's power_pins is not pass: {report.get('power_pins')}")
    if "symmetry" in fields and fields["symmetry"] != macro["symmetry"]:
        errors.append(f"the report's symmetry {report['symmetry']} differs from the LEF's")
    if "pins" in fields and "pin_count" in fields and fields["pin_count"] != len(fields["pins"]):
        errors.append(f"the report's pin_count is {fields['pin_count']}, but it lists {len(fields['pins'])} pin entries")
    obs_shapes = sum(len(shapes) for block in macro["obs"] for shapes in block.values())
    if "obs_shape_count" in fields and fields["obs_shape_count"] != obs_shapes:
        errors.append(f"the report's obs_shape_count is {fields['obs_shape_count']}, the LEF draws {obs_shapes} OBS shapes")
    lef_ports = [(p["name"], layer, tuple(value))
                 for p in macro["pins"] for port in p["ports"] for layer, shapes in port.items()
                 for kind, value in shapes if kind == "RECT"]
    report_ports = [(p["name"], p["layer"], tuple(value))
                    for p in fields.get("pins", []) for value in p.get("rects_um") or []]
    if sorted(lef_ports) != sorted(report_ports):
        errors.append("the report's PORT rectangles differ from the LEF's")

    # --- what layout/README.md restates ------------------------------------- #
    header = {"CLASS": macro["class"], "ORIGIN": " ".join(f"{v:g}" for v in macro["origin"] or ()),
              "FOREIGN": " ".join([macro["foreign"][0]] + [f"{v:.4f}" for v in macro["foreign"][1:]])
              if macro["foreign"] else None,
              "SIZE": f"{macro['size'][0]:.4f} BY {macro['size'][1]:.4f}" if macro["size"] else None,
              "SYMMETRY": " ".join(macro["symmetry"])}
    for key in HEADER_KEYS:
        found = re.search(rf"^\| `{key}` \| `([^`]+)` \|$", readme, re.M)
        if not found:
            errors.append(f"{README}: no table row restates the LEF `{key}` statement")
        elif header[key] is not None and found.group(1) != header[key]:
            errors.append(f"{README}: restates `{key}` as {found.group(1)!r}, the LEF says {header[key]!r}")
    free_tracks = sorted((layer["layer"], layer["free_tracks"]) for layer in report.get("routing_resource", []))
    documented_tracks = sorted((layer, int(count)) for layer, count in
                               re.findall(r"^\| (Metal[1-5]) \| (\d+) \|$", readme, re.M))
    if documented_tracks != free_tracks:
        errors.append(f"{README}: lists free tracks {documented_tracks}, the abstract report gives {free_tracks}")
    documented = {}
    for found in re.finditer(r"^\| `(?P<pin>\w+)` \| `(?P<layer>\w+) RECT (?P<x0>[\d.]+) (?P<y0>[\d.]+) "
                             r"(?P<x1>[\d.]+) (?P<y1>[\d.]+)` \|$", readme, re.M):
        documented[found.group("pin")] = (found.group("layer"), tuple(float(found.group(k)) for k in "x0 y0 x1 y1".split()))
    if documented.keys() != strap_ports.keys():
        errors.append(f"{README}: documents strap PORTs for {sorted(documented)}, the LEF has them for {sorted(strap_ports)}")
    for pin_name, port in sorted(strap_ports.items()):
        if pin_name in documented and documented[pin_name] != port:
            errors.append(f"{README}: documents the {pin_name} strap PORT as {documented[pin_name]}, the LEF's is {port}")

    for row, layer in KEEP_AWAY_ROWS.items():
        found = re.search(rf"^\| {re.escape(row)} \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \|$", readme, re.M)
        if not found:
            errors.append(f"{README}: no keep-away table row for {row}")
            continue
        measured = gds.inset_um(layer)
        sides = ("west", "east", "south", "north")
        for side, text_value, value in zip(sides, found.groups(), measured):
            if not math.isclose(float(text_value), value, rel_tol=0, abs_tol=gds.dbu / 2):
                errors.append(f"{README}: restates the {row} inset on the {side} as {text_value} um, "
                              f"the GDS measures {value:.3f} um")

    for implant, rule, row in (("Pplus", "PP.2", "Pplus (31/0)"), ("Nplus", "NP.2", "Nplus (32/0)")):
        pair = f"{implant} and {implant}"
        spacing = re.search(rf"^\| {pair} \| {re.escape(rule)} \| ([\d.]+) \|$", readme, re.M)
        if not spacing or float(spacing[1]) != IMPLANT_SPACE_UM:
            errors.append(f"{README}: {pair} requires {IMPLANT_SPACE_UM:.3f} um ({rule})")
        # Facing implant reaches the neighbour's boundary. The guide groups
        # west, east and north in one column and gives south separately.
        gap = re.search(rf"^\| {pair} \| ([\d.]+) \| ([\d.]+) \|$", readme, re.M)
        west, east, south, north = gds.inset_um(KEEP_AWAY_ROWS[row])
        required = [max(0.0, IMPLANT_SPACE_UM - inset) for inset in (west, east, north, south)]
        if not gap or [round(v / gds.dbu) for v in required] != [
            round(float(gap[i]) / gds.dbu) for i in (1, 1, 1, 2)
        ]:
            errors.append(f"{README}: boundary gaps for {pair} disagree with {rule} and the GDS insets")

    if errors:
        return errors, None
    strap = "; ".join(f"{pin_name} {layer} {_um(value)}" for pin_name, (layer, value) in sorted(strap_ports.items()))
    return [], (f"PASS: MACRO {name}, CLASS BLOCK, SIZE {header['SIZE']} um, the GDS bounding box, "
                f"FOREIGN {header['FOREIGN']}; SYMMETRY {header['SYMMETRY']}; {len(macro['pins'])} pins, exactly the "
                f"socket's names, every DIRECTION and USE the socket's, every entry on drawn metal and each name "
                f"on its GDS label; strap PORTs {strap}; PIN + OBS are exactly the drawn "
                f"{'/'.join(sorted(ROUTING, key=ROUTING.get))}; the report pins the committed GDS and passes "
                f"({fields['pin_count']} pin entries and {fields['obs_shape_count']} OBS shapes, none unroutable "
                f"or undrawn, no warning, self_check and power_pins pass); layout/README.md's restated facts agree")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for flag, default in (("--lef", LEF), ("--gds", GDS), ("--socket", SOCKET),
                          ("--report", REPORT), ("--readme", README)):
        ap.add_argument(flag, default=str(REPO / default), help="default: " + default)
    args = ap.parse_args(argv)
    errors, summary = validate(args.lef, args.gds, args.socket, args.report, args.readme)
    if errors:
        print(f"FAIL: {len(errors)} problem(s) in {Path(args.lef).name}")
        for error in errors:
            print("  " + error)
        return 1
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
