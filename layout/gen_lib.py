"""Composition helpers for building gf180-rcosc layout cells out of `klt gen`
primitives (issue #13).

This module is deliberately small and general: it wraps
`klayout_tools.gen.generate()` (the same in-process entry point `klt gen`'s
CLI calls) to produce one GDS per device/device-array, imports each into a
single composing `klayout.db.Layout`, places it at a caller-chosen offset,
and provides simple Manhattan-wire and pin-label helpers so a build script
can wire the placed devices together into a real subcircuit.

The pinned `mos_array` generator supplies the unit devices and ports.
We extend the gate geometry before placement (issue #675). The high-sheet
resistors and MiM capacitor use base layers directly.

Issue #27 adds three things `rcosc_comparator`/`rcosc_top` need and the two
single-row, metal1-only cells of #13 did not:

* a **two-layer channel router** (:class:`Channel`) -- one horizontal track
  per net in a channel above a row of blocks, reached by one vertical column
  per terminal on the layer below. Two layers is what makes an arbitrary
  (non-planar) netlist routable at all: #13's cells happened to be planar in
  metal1 alone, a five-transistor differential pair is not.
* an **n-well group** helper (:meth:`Composer.draw_nwell` /
  `klt gen well_island`) so a group of PMOS devices shares one well tied to a
  real supply rail, instead of extracting with a floating body.
* a hand-drawn **MiM capacitor** (:meth:`Composer.add_mim_cap`) -- `klt gen
  cap_array` has no gf180mcu plate layers (see `layout/README.md`), so this
  uses base layers directly.
"""

from __future__ import annotations

import math
import os
import tempfile
from dataclasses import dataclass, field

import klayout.db as kdb
import klayout_tools.gen as ktgen

DBU_UM = 0.001

#: gf180mcu's manufacturing grid (issue #677): every vertex of every shape this
#: module draws or places is a multiple of this, i.e. of 5 database units. The
#: database unit (1 nm) is only the file's resolution -- the PDK deck reports
#: any vertex off this grid (`*_OFFGRID`; `*.ongrid.*` on a current curated
#: deck), and layout/check_grid.py guards it. `_um_to_dbu` is the one place
#: the snap happens, so a caller may pass any float coordinate.
MANUFACTURING_GRID_UM = 0.005
_GRID_DBU = int(round(MANUFACTURING_GRID_UM / DBU_UM))

# gf180mcu layer roles used directly by this module (mirrors
# klayout_tools.gen._PDK_ROLE_LAYERS["gf180mcu"] / decks/gf180mcu.py).
METAL1 = (34, 0)
METAL1_LABEL = (34, 10)
RES_MK = (110, 5)
RESISTOR_HI = (62, 0)  # high-sheet-rho marker (the PDK's `Resistor` layer)
POLY2 = (30, 0)
CONTACT = (33, 0)
PPLUS = (31, 0)
SAB = (49, 0)
NWELL = (21, 0)
COMP = (22, 0)
NPLUS = (32, 0)
PPLUS = (31, 0)
CONTACT = (33, 0)

# BEOL stack (EXTRACTION_DECK.metals / .vias / .metal_labels, decks/gf180mcu.py).
VIA1 = (35, 0)
METAL2 = (36, 0)
METAL2_LABEL = (36, 10)
VIA2 = (38, 0)
METAL3 = (42, 0)
METAL3_LABEL = (42, 10)
VIA3 = (40, 0)
METAL4 = (46, 0)
VIA4 = (41, 0)
METAL5 = (81, 0)

# MiM capacitor recognition layers (EXTRACTION_DECK.capacitors, decks/gf180mcu.py):
# a FuseTop top plate covered by both CAP_MK and MIM_L_MK, over a Metal4 bottom
# plate, with Via4 taking the top plate up to Metal5.
FUSETOP = (75, 0)
CAP_MK = (117, 5)
MIM_L_MK = (117, 10)

#: Minimum DRC dimensions this module's own hand-drawn geometry has to clear
#: (klayout_tools/decks/gf180mcu.py `DRC_DECK`, transcribed here only as the
#: sizes the helpers below draw at -- `klt drc` remains the authority).
# High-sheet-rho (`ppolyf_u_1k`) resistor geometry, issue #676. The values are
# those of the PDK's own `draw_ppolyf_u_high_Rs_res` PCell (libs.tech/klayout/
# tech/pymacros/cells/draw_res.py), except the contact cut and metal1 pad,
# which keep the size and position `klt gen res_array` drew before.
#: Poly beyond RES_MK at each end (the P+ doped, salicided contact head).
HRES_HEAD_UM = 0.64
#: SAB beyond RES_MK: along the body (= the exact HRES.10 Pplus/SAB overlap)
#: and across it (HRES.9 minimum 0.28).
HRES_SAB_EXT_LEN_UM = 0.10
HRES_SAB_EXT_WID_UM = 0.28
#: Pplus beyond the head's poly, on the three sides away from the body.
HRES_PPLUS_ENC_UM = 0.18
#: `Resistor` (62/0) beyond the poly, all round (HRES.4 minimum 0.4).
HRES_RESISTOR_ENC_UM = 0.40
HRES_CONTACT_UM = 0.22
HRES_PAD_UM = 0.42  # metal1 head pad, along the body
#: SB.13 minimum SAB area; a short body gets a wider SAB to reach it.
SAB_MIN_AREA_UM2 = 2.0

VIA_SIZE_UM = 0.26  # via{1,2,3,4}.width.1
WIRE_WIDTH_UM = 0.42  # >= metal1.width.1 (0.23) and metal{2..4}.width.1 (0.28)
#: Width of the Metal5 jumper off a MiM top plate (`Composer.add_mim_cap`).
#: `WIRE_WIDTH_UM`'s check does not cover it: in this 5LM stack Metal5 is the
#: top metal, whose rules are the PDK deck's own `rule_decks/metaltop.rb` --
#: `rule_decks/metal.rb` runs `metal5.width.1` only when a metal level is not
#: the top one -- and its minimum width (`MT.1`) is 0.44 um for
#: `metal_top=9K`. Drawn with margin, like the other hand-drawn dimensions.
TOP_METAL_WIDTH_UM = 0.46
#: Bottom-plate (Metal4) overlap of the MiM top plate: mim.enclosing.fusetop.1
#: ("MIMTM.3", 0.6 um). Drawn with margin.
MIM_PLATE_MARGIN_UM = 1.0
#: Minimum spacing from the MiM virtual bottom plate to any other Metal4:
#: mim.space.1 ("MIMTM.1", 1.2 um). Drawn with margin.
MIM_KEEPOUT_UM = 2.0

# -- source/drain implant and body taps (issue #674) ------------------------
# `klt gen` at the geometry pin draws no Nplus/Pplus, so both are drawn here.

#: Implant extension beyond a transistor's COMP. >= 0.16um (NP.5b/PP.5b) and,
#: >= 0.23um around the channel (NP.5a/PP.5a).
MOS_IMPLANT_MARGIN_UM = 0.23
#: Implant extension beyond a body tap's COMP (NP.5di/PP.5dii: 0.16um).
TAP_IMPLANT_MARGIN_UM = 0.16
#: y of every body tap's COMP, below the device row (rows sit on y = 0). The top
#: keeps the tap's implant >= 0.32um from any channel (NP.12/PP.12).
TAP_COMP_Y0_UM = -1.40
TAP_COMP_Y1_UM = -0.80
TAP_Y_UM = (TAP_COMP_Y0_UM + TAP_COMP_Y1_UM) / 2.0  # contact row and strap
#: Bottom edge of a PMOS group's n-well, clear of its n+ taps (DF.4d: 0.12um).
NWELL_Y0_UM = -1.90
CONTACT_SIZE_UM = 0.22  # contact.width.1
CONTACT_PITCH_UM = 0.50  # CO.2: space >= 0.25um
CONTACT_INSET_UM = 0.10  # >= comp enclosure of contact, 0.07um


# -- MOS gate geometry under the 0.4.0 pin (issue #675) ------------------------
#
# The pinned generator ends the gate poly flush with COMP (PL.4: >= 0.22um),
# leaves 0.10um from a source/drain contact to the gate (CO.7: >= 0.15um) and
# rests the gate landing pad on the COMP edge, so a gate shorter than the pad
# leaves pad shoulders there (PL.5a/b: >= 0.1um). It has no parameter for any of
# the three, so its two layout helpers are wrapped here, at the source: the
# drawn boxes, the reported ports and the bbox then all move together and the
# routing in `build_cells.py` follows. Editing shapes after generation would
# not (ports would stay put). `layout/check_gate_geometry.py` guards the result.
# This requires klayout-tools==0.4.0 internals (`ktgen._sd_pad_gate_offset_um`,
# `_mos_unit_layout`, `_mos_finger_positions`); revisit it when the pin moves (#204).
GATE_END_CAP_UM = 0.25
#: Added between each gate and its source/drain segments: the generator's own
#: 0.10um contact enclosure plus this is the contact-to-gate space.
GATE_SD_OFFSET_UM = 0.05
GATE_PAD_ACTIVE_CLEARANCE_UM = 0.1

_klt_sd_offset = ktgen._sd_pad_gate_offset_um
_klt_mos_unit_layout = ktgen._mos_unit_layout


def _sd_offset(l_um: float) -> float:
    return max(_klt_sd_offset(l_um), GATE_SD_OFFSET_UM)


def _mos_unit_layout(
    w_um, l_um, fingers, gate_contact=False, finger_topology="series",
    gate_pad_clearance_um=0.0,
):
    unit = _klt_mos_unit_layout(
        w_um, l_um, fingers, gate_contact, finger_topology,
        max(gate_pad_clearance_um, GATE_PAD_ACTIVE_CLEARANCE_UM),
    )
    # End caps. The bottom end has none at all; the top end of a series device
    # runs into its gate pad, which is narrower than a long (> 0.42um) gate, so
    # the stripe is carried up at full width too. A strapped device's stripes
    # already run far past COMP into the gate comb.
    _, diff_y0, _, diff_y1 = unit["boxes_um"]["active"][0]
    _, stripes, _ = ktgen._mos_finger_positions(l_um, fingers)
    for x0, x1 in stripes:
        unit["boxes_um"]["poly"].append((x0, diff_y0 - GATE_END_CAP_UM, x1, diff_y0))
        if unit["finger_topology"] == "series":
            unit["boxes_um"]["poly"].append((x0, diff_y1, x1, diff_y1 + GATE_END_CAP_UM))
    return unit


ktgen._sd_pad_gate_offset_um = _sd_offset
ktgen._mos_unit_layout = _mos_unit_layout


def _read_keeping_cells_apart(layout: kdb.Layout, path: str) -> None:
    """`Layout.read`, renaming on a cell-name clash. Separate builds reuse
    generator cell names ("mos_array$1"), and a plain read would merge their
    shapes into one cell."""
    load = kdb.LoadLayoutOptions()
    load.cell_conflict_resolution = (
        kdb.LoadLayoutOptions.CellConflictResolution.RenameCell
    )
    layout.read(path, load)


def _um_to_dbu(value_um: float) -> int:
    """Micrometres to database units, snapped to the manufacturing grid.

    Every hand-drawn shape, pin label and instance placement goes through
    here (issue #677), so the row cursor, the channel tracks and the device
    ports may be any float: what reaches the GDS is on `MANUFACTURING_GRID_UM`.
    The sizes this module draws with (`WIRE_WIDTH_UM`, `TOP_METAL_WIDTH_UM`,
    `VIA_SIZE_UM`, the MiM margins and the channel pitch) are whole multiples
    of the grid, so a snapped centre keeps every shape's own width."""
    return int(round(value_um / MANUFACTURING_GRID_UM)) * _GRID_DBU


def snap_um(value_um: float) -> float:
    """`value_um` rounded to the nearest multiple of `MANUFACTURING_GRID_UM`."""
    return _um_to_dbu(value_um) * DBU_UM


def _hres_length_dbu(length_um: float) -> int:
    """A high-sheet resistor's body length in database units. Half-nm ties
    round up. Callers pass lengths already snapped to the manufacturing grid
    (`snap_um`, issue #677)."""
    return math.floor(length_um / DBU_UM + 0.5 + 1e-6)


@dataclass
class Port:
    x_um: float
    y_um: float
    width_um: float


@dataclass
class Placed:
    """A `klt gen` cell instantiated into a composing layout at (x0, y0)."""

    x0_um: float
    y0_um: float
    ports: dict[str, Port] = field(default_factory=dict)
    #: Bounding box of the cell's drawn COMP in the composing layout's frame
    #: (`None` for a resistor, which has none).
    comp_um: tuple[float, float, float, float] | None = None

    def port_abs(self, port_name: str) -> tuple[float, float, float]:
        """(x_um, y_um, width_um) of `port_name` in the composing layout's
        coordinate frame."""
        p = self.ports[port_name]
        return (self.x0_um + p.x_um, self.y0_um + p.y_um, p.width_um)


class Composer:
    """Builds one composing `klayout.db.Layout` out of `klt gen` cells."""

    def __init__(self, top_cell_name: str, pdk_variant: str = "gf180mcuC"):
        self.pdk_variant = pdk_variant
        self.layout = kdb.Layout()
        self.layout.dbu = DBU_UM
        self.top = self.layout.create_cell(top_cell_name)
        self.li_metal1 = self.layout.layer(*METAL1)
        self.li_label = self.layout.layer(*METAL1_LABEL)
        self._tmpdir = tempfile.mkdtemp(prefix="rcosc_gen_")
        self._unique = 0
        self._imported: dict[str, str] = {}  # cell name -> source GDS (place_gds)

    # -- device generation + placement ------------------------------------

    def gen_and_place(
        self, generator: str, params: dict, x0_um: float, y0_um: float, label: str
    ) -> Placed:
        """Run `klt gen <generator>` with `params`, import the result, and
        place it at (x0_um, y0_um) in this composer's top cell (no
        rotation -- every cell this build script places is used
        right-side-up)."""
        self._unique += 1
        # Prefixed with the composing cell so the name cannot collide with one
        # arriving inside an imported sub-cell.
        cell_name = f"{self.top.name}_{label}_{self._unique}"
        out_path = os.path.join(self._tmpdir, f"{cell_name}.gds")
        resp = ktgen.generate(
            {
                "generator": generator,
                "params": params,
                "pdk": {"variant": self.pdk_variant},
                "options": {"cell_name": cell_name, "output": out_path},
            }
        )
        _read_keeping_cells_apart(self.layout, out_path)
        placed_cell = self.layout.cell(cell_name)
        assert placed_cell is not None, f"{cell_name} did not import"
        inst = kdb.CellInstArray(
            placed_cell.cell_index(),
            kdb.Trans(_um_to_dbu(x0_um), _um_to_dbu(y0_um)),
        )
        self.top.insert(inst)

        ports = {
            p["name"]: Port(p["x_um"], p["y_um"], p["width_um"])
            for p in resp["ports"]
        }
        comp = placed_cell.bbox_per_layer(self.layout.layer(*COMP))
        comp_um = None
        if not comp.empty():
            comp_um = (
                x0_um + comp.left * DBU_UM, y0_um + comp.bottom * DBU_UM,
                x0_um + comp.right * DBU_UM, y0_um + comp.top * DBU_UM,
            )
        return Placed(x0_um, y0_um, ports, comp_um)

    def peek_bbox(self, generator: str, params: dict) -> tuple[float, float, float, float]:
        """Run `klt gen <generator>` with `params` and return its bbox
        (x0,y0,x1,y1) in um, WITHOUT importing/placing it into this
        composer's layout -- for a caller that needs a generated cell's
        footprint to compute a placement offset (e.g. centering a switch
        above the resistor it shunts) before committing to the real
        `gen_and_place()` call. Writes to a scratch path in this composer's
        own tmpdir; never touches `self.layout` or `self.top`."""
        self._unique += 1
        cell_name = f"peek_{self._unique}"
        out_path = os.path.join(self._tmpdir, f"{cell_name}.gds")
        resp = ktgen.generate(
            {
                "generator": generator,
                "params": params,
                "pdk": {"variant": self.pdk_variant},
                "options": {"cell_name": cell_name, "output": out_path},
            }
        )
        b = resp["bbox_um"]
        return (b["x0"], b["y0"], b["x1"], b["y1"])

    # -- gf180mcu high-sheet-rho resistor (hand-drawn, issue #676) ----------

    def peek_high_sheet_resistor(
        self, length_um: float, width_um: float
    ) -> tuple[float, float, float, float]:
        """The poly extent (x0,y0,x1,y1 in um) of the resistor
        `place_high_sheet_resistor()` draws, for row placement. The implant and
        marker layers overhang it by at most `HRES_RESISTOR_ENC_UM`."""
        total = _hres_length_dbu(length_um) + 2 * _um_to_dbu(HRES_HEAD_UM)
        return (0.0, 0.0, total * DBU_UM, width_um)

    def place_high_sheet_resistor(
        self,
        length_um: float,
        width_um: float,
        x0_um: float,
        y0_um: float,
        label: str,
    ) -> Placed:
        """Draw one `ppolyf_u_1k` resistor (1000 ohm/sq, DR-0003 sec 5.1/6.1)
        with its poly's lower-left corner at (x0_um, y0_um). `length_um` is the
        body length: the RES_MK length, i.e. the space between the two Pplus
        heads.

        Drawn from base layers because `klt gen res_array` at this script's
        geometry pin only has the P+ doped `ppolyf_u` shape (Pplus over the
        whole body), which is not this device and which LVS cannot tell apart
        (issue #676; `check_hres.py` is what guards it). The cell is plain
        geometry, not a PCell proxy, so it survives later `klt gen` calls."""
        self._unique += 1
        cell = self.layout.create_cell(f"{label}_{self._unique}")
        length = _hres_length_dbu(length_um)
        width = _um_to_dbu(width_um)
        head = _um_to_dbu(HRES_HEAD_UM)
        total = length + 2 * head

        def box(layer: tuple[int, int], x0: int, y0: int, x1: int, y1: int) -> None:
            cell.shapes(self.layout.layer(*layer)).insert(kdb.Box(x0, y0, x1, y1))

        box(POLY2, 0, 0, total, width)
        box(RES_MK, head, 0, head + length, width)

        sab_len = _um_to_dbu(HRES_SAB_EXT_LEN_UM)
        sab_x0, sab_x1 = head - sab_len, head + length + sab_len
        sab_h = width + 2 * _um_to_dbu(HRES_SAB_EXT_WID_UM)
        min_h = math.ceil(SAB_MIN_AREA_UM2 / DBU_UM**2 / (sab_x1 - sab_x0))
        sab_h = max(sab_h, min_h)
        sab_h += (width - sab_h) % (2 * _GRID_DBU)  # stay centred, on grid
        sab_y0 = (width - sab_h) // 2
        box(SAB, sab_x0, sab_y0, sab_x1, sab_y0 + sab_h)

        pp = _um_to_dbu(HRES_PPLUS_ENC_UM)
        box(PPLUS, -pp, -pp, head, width + pp)
        box(PPLUS, head + length, -pp, total + pp, width + pp)

        enc = _um_to_dbu(HRES_RESISTOR_ENC_UM)
        box(RESISTOR_HI, -enc, -enc, total + enc, width + enc)

        pad = _um_to_dbu(HRES_PAD_UM)
        half_cut = _um_to_dbu(HRES_CONTACT_UM) // 2
        for pad_x0 in (0, total - pad):
            box(METAL1, pad_x0, 0, pad_x0 + pad, width)
            cx, cy = pad_x0 + pad // 2, width // 2
            box(CONTACT, cx - half_cut, cy - half_cut, cx + half_cut, cy + half_cut)

        self.top.insert(
            kdb.CellInstArray(
                cell.cell_index(), kdb.Trans(_um_to_dbu(x0_um), _um_to_dbu(y0_um))
            )
        )
        mid_y = width_um / 2.0
        ports = {
            "R0_A": Port(HRES_PAD_UM / 2.0, mid_y, width_um),
            "R0_B": Port(total * DBU_UM - HRES_PAD_UM / 2.0, mid_y, width_um),
        }
        return Placed(x0_um, y0_um, ports)

    # -- wiring -------------------------------------------------------------

    def wire_segment(
        self,
        x0_um: float,
        y0_um: float,
        x1_um: float,
        y1_um: float,
        width_um: float,
        layer: tuple[int, int] = METAL1,
    ) -> None:
        """Draw one axis-aligned rectangle covering (x0,y0)-(x1,y1),
        `width_um` wide in the perpendicular direction, on `layer` (metal1 by
        default -- the only layer #13's two cells route on). Either exactly
        horizontal or exactly vertical."""
        half = width_um / 2.0
        if abs(y0_um - y1_um) < 1e-9:  # horizontal
            lo_x, hi_x = sorted((x0_um, x1_um))
            box = kdb.Box(
                _um_to_dbu(lo_x),
                _um_to_dbu(y0_um - half),
                _um_to_dbu(hi_x),
                _um_to_dbu(y0_um + half),
            )
        elif abs(x0_um - x1_um) < 1e-9:  # vertical
            lo_y, hi_y = sorted((y0_um, y1_um))
            box = kdb.Box(
                _um_to_dbu(x0_um - half),
                _um_to_dbu(lo_y),
                _um_to_dbu(x0_um + half),
                _um_to_dbu(hi_y),
            )
        else:
            raise ValueError(
                f"wire_segment: not axis-aligned ({x0_um},{y0_um})-({x1_um},{y1_um})"
            )
        self.top.shapes(self.layout.layer(*layer)).insert(box)

    def add_pin_label(
        self, x_um: float, y_um: float, text: str, layer: tuple[int, int] = METAL1_LABEL
    ) -> None:
        """Name the net covering (x_um, y_um) `text`, by dropping a text on
        the pin/label purpose of the routing layer it is drawn on (metal1's
        34/10 by default; `EXTRACTION_DECK.metal_labels` carries one per metal
        level). The point MUST be covered by a shape this composer drew in its
        own top cell -- a label over a *sub-cell's* metal is not reliably
        promoted to a pin by `klt extract` (observed on the well-tap ring
        during this cell's bring-up), so callers place labels on their own
        wires, never on a generated cell's pad."""
        self.top.shapes(self.layout.layer(*layer)).insert(
            kdb.Text(text, kdb.Trans(_um_to_dbu(x_um), _um_to_dbu(y_um)))
        )

    def draw_box(
        self, layer: tuple[int, int], x0_um: float, y0_um: float, x1_um: float, y1_um: float
    ) -> None:
        """Draw one plain rectangle on `layer` -- for marker/implant/well
        layers that carry no routing semantics."""
        self.top.shapes(self.layout.layer(*layer)).insert(
            kdb.Box(_um_to_dbu(x0_um), _um_to_dbu(y0_um), _um_to_dbu(x1_um), _um_to_dbu(y1_um))
        )

    def draw_nwell(self, x0_um: float, y0_um: float, x1_um: float, y1_um: float) -> None:
        """Draw one Nwell rectangle covering a whole group of PMOS devices (and
        their `well_island` tap), merging their individually generated wells
        into a single equipotential well.

        Why a group well rather than each generator's own 0.15um-margin well:
        gf180mcu's `nwell.space.1` ("NW.2a") is 0.6um even between
        equipotential wells, so two `mos_array --flavor pfet` devices placed
        for routing convenience are a DRC violation the moment they sit closer
        than that -- and, worse, three separately-walled PMOS bodies extract as
        three unrelated floating nets. One drawn well is both DRC-legal and the
        correct device model: these PMOS bodies really are one well at one
        potential. The caller is responsible for keeping every NMOS active
        outside this rectangle -- `klt extract`'s MOS split is "active inside
        the well is PMOS, outside is NMOS", so an NMOS swallowed by this box
        silently changes device class."""
        self.draw_box(NWELL, x0_um, y0_um, x1_um, y1_um)

    def via(self, layer: tuple[int, int], x_um: float, y_um: float) -> None:
        """Drop one minimum-size via cut centred at (x_um, y_um). Every via
        level in this PDK is the same 0.26um square (`via{1,2,3,4}.width.1`);
        the conductors above and below are the caller's own wires, which are
        at least `WIRE_WIDTH_UM` (0.42um) wide and so clear both enclosure
        rules (0.0um below Via1, 0.01um everywhere else) by at least 0.08um."""
        half = VIA_SIZE_UM / 2.0
        self.draw_box(layer, x_um - half, y_um - half, x_um + half, y_um + half)

    def via_stack(
        self,
        x_um: float,
        y_um: float,
        levels: tuple[tuple[tuple[int, int], tuple[int, int]], ...],
        pad_um: float = WIRE_WIDTH_UM,
    ) -> None:
        """Drop a column of vias plus their landing pads at (x_um, y_um).

        `levels` is an ordered tuple of `(via_layer, metal_below_layer)` pairs;
        the metal *above* the first via is assumed to already be drawn by the
        caller (it is the thing being brought down)."""
        half = pad_um / 2.0
        for via_layer, metal_layer in levels:
            self.via(via_layer, x_um, y_um)
            self.draw_box(
                metal_layer, x_um - half, y_um - half, x_um + half, y_um + half
            )

    # -- implant + body taps (hand-drawn, issue #674) -----------------------

    def add_implant(
        self,
        layer: tuple[int, int],
        comp_um: tuple[float, float, float, float],
        margin_um: float,
    ) -> None:
        """Cover `comp_um` with `layer` (Nplus or Pplus), extended `margin_um`
        on every side and snapped outward to the 5nm manufacturing grid.

        Drawn in this composer's own top cell, never into the imported
        generator cell, which KLayout may re-evaluate (see `place_gds`)."""
        x0, y0, x1, y1 = (_um_to_dbu(v) for v in comp_um)
        m = _um_to_dbu(margin_um)
        g = _um_to_dbu(MANUFACTURING_GRID_UM)
        self.top.shapes(self.layout.layer(*layer)).insert(
            kdb.Box(
                (x0 - m) // g * g, (y0 - m) // g * g,
                -((-x1 - m) // g) * g, -((-y1 - m) // g) * g,
            )
        )

    def add_body_tap(self, implant: tuple[int, int], x0_um: float, x1_um: float) -> None:
        """Draw one body tap below the device row, spanning `x0_um`..`x1_um`:
        COMP, its implant (`PPLUS` = substrate tap, `NPLUS` = n-well tap) and
        a row of contacts. `add_tap_strap` supplies the Metal1."""
        x0 = snap_um(x0_um)
        x1 = snap_um(x1_um)
        self.draw_box(COMP, x0, TAP_COMP_Y0_UM, x1, TAP_COMP_Y1_UM)
        self.add_implant(
            implant, (x0, TAP_COMP_Y0_UM, x1, TAP_COMP_Y1_UM), TAP_IMPLANT_MARGIN_UM
        )
        usable = x1 - x0 - 2 * CONTACT_INSET_UM - CONTACT_SIZE_UM
        assert usable >= 0, f"tap {x0}..{x1} is too narrow for a contact"
        count = int(usable / CONTACT_PITCH_UM + 1e-9) + 1
        half = CONTACT_SIZE_UM / 2.0
        first = x0 + CONTACT_INSET_UM
        for i in range(count):
            cx = first + i * CONTACT_PITCH_UM
            self.draw_box(
                CONTACT, cx, TAP_Y_UM - half, cx + CONTACT_SIZE_UM, TAP_Y_UM + half
            )

    def add_tap_strap(
        self, spans_um: list[tuple[float, float]], feed_x_um: float, feed_y_um: float
    ) -> None:
        """Join the taps at `spans_um` with one Metal1 strap and feed it from
        (feed_x_um, feed_y_um), a point on the supply's own Metal1, with a
        straight vertical drop."""
        half = WIRE_WIDTH_UM / 2.0
        x = snap_um(feed_x_um)
        lo = min([snap_um(a) for a, _ in spans_um] + [x - half])
        hi = max([snap_um(b) for _, b in spans_um] + [x + half])
        self.wire_segment(lo, TAP_Y_UM, hi, TAP_Y_UM, WIRE_WIDTH_UM)
        self.wire_segment(x, TAP_Y_UM - half, x, snap_um(feed_y_um), WIRE_WIDTH_UM)

    # -- MiM capacitor (hand-drawn: `klt gen cap_array` has no gf180mcu plates)

    def add_mim_cap(
        self,
        x0_um: float,
        y0_um: float,
        plate_w_um: float,
        plate_h_um: float,
    ) -> tuple[tuple[float, float], tuple[float, float]]:
        """Draw one MiM capacitor whose top plate is `plate_w_um` x
        `plate_h_um` with its lower-left corner at (x0_um, y0_um), and return
        `((bottom_x, bottom_y), (top_x, top_y))` -- the two Metal4 points a
        caller drops a `via_stack` on to reach each terminal.

        Recognition geometry (`EXTRACTION_DECK.capacitors`, decks/gf180mcu.py):
        a `FuseTop` top plate covered by both `CAP_MK` and `MIM_L_MK`, over a
        `Metal4` bottom plate. Drawn by hand because `klt gen cap_array`
        refuses gf180mcu outright ("PDK family 'gf180mcu' has no MiM capacitor
        plate layers configured -- supported families: sky130, sg13g2") even
        though the extraction deck models all three of the PDK's MiM densities
        -- see `layout/README.md`'s `klt` gap list.

        The *top* plate's return point is deliberately not on the plate: the
        deck routes a top plate up through `Via4` to `Metal5` only, and there
        is no via above Metal5, so the only way back down to metal1 is a
        Metal5 jumper out to a second Via4 landing on ordinary Metal4 --
        placed `MIM_KEEPOUT_UM` clear of the virtual bottom plate so
        `mim.space.1` (MIMTM.1, 1.2um) still holds. The jumper and its landing
        are `TOP_METAL_WIDTH_UM` wide: Metal5 is the top metal here, and its
        own minimum is wider than `WIRE_WIDTH_UM`."""
        x1_um = x0_um + plate_w_um
        y1_um = y0_um + plate_h_um
        mid_y = (y0_um + y1_um) / 2.0
        m = MIM_PLATE_MARGIN_UM

        self.draw_box(FUSETOP, x0_um, y0_um, x1_um, y1_um)
        # CAP_MK / MIM_L_MK must cover the top plate for it to be recognised.
        self.draw_box(CAP_MK, x0_um - 0.5, y0_um - 0.5, x1_um + 0.5, y1_um + 0.5)
        self.draw_box(MIM_L_MK, x0_um - 0.5, y0_um - 0.5, x1_um + 0.5, y1_um + 0.5)
        # Bottom plate: Metal4, overlapping the top plate by >= 0.6um
        # (mim.enclosing.fusetop.1 / MIMTM.3).
        self.draw_box(METAL4, x0_um - m, y0_um - m, x1_um + m, y1_um + m)

        # Top plate -> Via4 -> Metal5 jumper -> Via4 -> ordinary Metal4 pad.
        top_via_x = (x0_um + x1_um) / 2.0
        jumper_x = x1_um + m + MIM_KEEPOUT_UM
        half = WIRE_WIDTH_UM / 2.0
        top_half = TOP_METAL_WIDTH_UM / 2.0
        self.via(VIA4, top_via_x, mid_y)
        # Overhang both ends by half the jumper's width: a Metal5 run ending
        # exactly on its via's centre leaves the cut hanging over the edge
        # (`metal5.enclosing.via4.1`, 0.01um).
        self.wire_segment(
            top_via_x - top_half, mid_y, jumper_x + top_half, mid_y, TOP_METAL_WIDTH_UM, METAL5
        )
        self.via(VIA4, jumper_x, mid_y)
        self.draw_box(
            METAL4, jumper_x - top_half, mid_y - top_half, jumper_x + top_half, mid_y + top_half
        )

        bottom_x = x0_um - m + half
        return ((bottom_x, mid_y), (jumper_x, mid_y))

    # -- sub-cell instantiation (hierarchical composition) --------------------

    @staticmethod
    def peek_gds_bbox(gds_path: str, cell_name: str) -> tuple[float, float, float, float]:
        """Read an already-built cell's bbox (x0,y0,x1,y1 in um) without
        importing it into this composer's layout -- the sub-cell analogue of
        `peek_bbox`, for a caller computing a placement offset."""
        scratch = kdb.Layout()
        scratch.read(gds_path)
        cell = scratch.cell(cell_name)
        assert cell is not None, f"{cell_name} not found in {gds_path}"
        b = cell.bbox()
        dbu = scratch.dbu
        return (b.left * dbu, b.bottom * dbu, b.right * dbu, b.top * dbu)

    def place_gds(
        self, gds_path: str, cell_name: str, x0_um: float, y0_um: float
    ) -> tuple[float, float, float, float]:
        """Instantiate an already-built cell (e.g. `layout/cells/
        rcosc_bias.gds`) as a sub-cell of this composer's top cell at
        (x0_um, y0_um), *without* redrawing its geometry.

        Every pin/label text inside the imported hierarchy is dropped. A
        sub-cell's own pin labels name *its* nets ("vdd", "out", ...); at the
        level above, the same text would name a different net -- and two
        instances of the same cell (this design's `XXCMPH`/`XXCMPL`) would
        label two distinct nets identically. The enclosing cell names its own
        nets with its own labels.

        A cell placed more than once is read exactly once and re-instantiated:
        `Layout.read` merges a same-named cell's shapes *into* the existing
        one, so a second read would both duplicate every shape and re-add the
        labels this method had just stripped.

        Sub-cell GDS written by :meth:`write` stores no PCell context.
        KLayout therefore preserves the gate extensions and the plain
        high-sheet resistor cells when importing the hierarchy."""
        if cell_name not in self._imported:
            before = {c.name for c in self.layout.each_cell()}
            _read_keeping_cells_apart(self.layout, gds_path)
            imported = [c for c in self.layout.each_cell() if c.name not in before]
            for label_layer in (METAL1_LABEL, METAL2_LABEL, METAL3_LABEL):
                li = self.layout.layer(*label_layer)
                for c in imported:
                    c.shapes(li).clear()
            self._imported[cell_name] = gds_path
        elif self._imported[cell_name] != gds_path:
            raise ValueError(
                f"cell {cell_name!r} already imported from "
                f"{self._imported[cell_name]!r}, not {gds_path!r}"
            )
        cell = self.layout.cell(cell_name)
        assert cell is not None, f"{cell_name} not found in {gds_path}"
        self.top.insert(
            kdb.CellInstArray(
                cell.cell_index(), kdb.Trans(_um_to_dbu(x0_um), _um_to_dbu(y0_um))
            )
        )
        b = cell.bbox()
        return (
            b.left * DBU_UM,
            b.bottom * DBU_UM,
            b.right * DBU_UM,
            b.top * DBU_UM,
        )

    # -- output ---------------------------------------------------------------

    def write(self, path: str) -> None:
        opts = kdb.SaveLayoutOptions()
        opts.gds2_write_timestamps = False
        # No PCell context: with it, a reader that has klt's PCell library
        # loaded re-draws every generated cell from its parameters with *its
        # own* generator, discarding the gate extensions (issue #675).
        opts.write_context_info = False
        self.layout.write(path, opts)


@dataclass
class _Terminal:
    net: str
    x_um: float  # the port's own x
    y_um: float  # the port's own y
    column_x_um: float  # x of this terminal's vertical column


class Channel:
    """A two-layer channel router for one row of blocks (issue #27).

    #13's two cells were routed in metal1 alone, which works only because
    each of them is planar: every net's terminals could be reached without
    two nets' wires having to cross. A five-transistor differential pair is
    not planar (`dn` has to reach both load gates *across* `dp`'s run to the
    output buffer), and neither is `rcosc_top`. Two layers, used with a strict
    direction discipline, make an arbitrary netlist routable without a
    general-purpose maze router:

    * one **horizontal track per net**, on `track_layer`, in a channel above
      the row -- tracks never cross each other because each net owns a
      distinct y;
    * one **vertical column per terminal**, on `column_layer`, from the
      terminal up to its net's track -- columns never cross each other
      because each owns a distinct x, and they cross *tracks* only on the
      other layer, where a crossing is not a short;
    * one via per (column, track) intersection that is actually a connection.

    Two modes, selected by `port_via`:

    * `port_via=None` -- terminals are already on `column_layer` (a
      `mos_array` pad is metal1 and columns are metal1). A short horizontal
      stub on `column_layer` walks the port out to its column, so the column
      itself never runs over the device it belongs to.
    * `port_via=VIA1` -- terminals are on the layer *below* `column_layer` (a
      sub-cell's metal1 pin pad, with metal2 columns above it). The column
      starts with a via directly on the port, and `column_x_um` must be the
      port's own x.
    """

    def __init__(
        self,
        composer: Composer,
        *,
        column_layer: tuple[int, int],
        track_layer: tuple[int, int],
        track_via: tuple[int, int],
        y0_um: float,
        pitch_um: float,
        port_via: tuple[int, int] | None = None,
        width_um: float = WIRE_WIDTH_UM,
    ):
        self.c = composer
        self.column_layer = column_layer
        self.track_layer = track_layer
        self.track_via = track_via
        self.port_via = port_via
        self.y0_um = y0_um
        self.pitch_um = pitch_um
        self.width_um = width_um
        self._terminals: list[_Terminal] = []
        self.track_y_um: dict[str, float] = {}

    def add(self, net: str, x_um: float, y_um: float, column_x_um: float) -> None:
        """Register one terminal of `net` at (x_um, y_um), rising to its
        net's track in the column at `column_x_um`.

        `column_x_um == x_um` runs the column straight up out of the port,
        which is what a sub-cell pin pad wants. A different `column_x_um`
        walks the port sideways first, on `column_layer`, into the gap beside
        its block -- what a MOS device wants, since its three terminals sit
        only ~0.46um apart (narrower than one column pitch) and its own body
        is in the way of a straight-up run."""
        self._terminals.append(_Terminal(net, x_um, y_um, column_x_um))

    def route(self, net_order: list[str]) -> dict[str, float]:
        """Assign one track per net in `net_order` (bottom-up, `pitch_um`
        apart), draw every track/column/via, and return `{net: track_y_um}`.
        Raises if a net has terminals but no track, or if two columns of
        different nets would land on the same x."""
        for i, net in enumerate(net_order):
            self.track_y_um[net] = self.y0_um + i * self.pitch_um

        for t in self._terminals:
            if t.net not in self.track_y_um:
                raise ValueError(f"net {t.net!r} has a terminal but no track")

        # Two columns of *different* nets closer than one wire width plus the
        # layer's minimum spacing are a short, not a DRC nit -- catch it here,
        # at the floorplan, rather than as an unreadable `klt lvs` net.merged
        # cascade later. (0.30um covers metal1's 0.23 and metal{2..5}'s 0.28.)
        min_sep = self.width_um + 0.30
        ordered = sorted(self._terminals, key=lambda t: t.column_x_um)
        for a, b in zip(ordered[:-1], ordered[1:]):
            if a.net != b.net and (b.column_x_um - a.column_x_um) < min_sep - 1e-9:
                raise ValueError(
                    f"columns {a.net!r}@{a.column_x_um:.3f} and "
                    f"{b.net!r}@{b.column_x_um:.3f} are closer than {min_sep}um"
                )

        half = self.width_um / 2.0
        for t in self._terminals:
            track_y = self.track_y_um[t.net]
            if self.port_via is not None:
                self.c.via(self.port_via, t.x_um, t.y_um)
                self.c.draw_box(
                    self.column_layer,
                    t.x_um - half, t.y_um - half, t.x_um + half, t.y_um + half,
                )
            if abs(t.column_x_um - t.x_um) > 1e-9:
                self.c.wire_segment(
                    t.x_um, t.y_um, t.column_x_um, t.y_um, self.width_um,
                    self.column_layer,
                )
            self.c.wire_segment(
                t.column_x_um, t.y_um, t.column_x_um, track_y + half,
                self.width_um, self.column_layer,
            )
            self.c.via(self.track_via, t.column_x_um, track_y)

        by_net: dict[str, list[float]] = {}
        for t in self._terminals:
            by_net.setdefault(t.net, []).append(t.column_x_um)
        for net, xs in by_net.items():
            self.c.wire_segment(
                min(xs) - half, self.track_y_um[net], max(xs) + half,
                self.track_y_um[net], self.width_um, self.track_layer,
            )
        return self.track_y_um

    def top_y_um(self, net_order: list[str]) -> float:
        return self.y0_um + (len(net_order) - 1) * self.pitch_um

    def pin_pad(
        self,
        net: str,
        column_x_um: float,
        pad_y_um: float,
        label_layer: tuple[int, int],
    ) -> tuple[float, float]:
        """Extend `net`'s column at `column_x_um` up past every track to
        `pad_y_um`, finish it with a pad, and label it `net` there.

        Bringing every pin out to one row of pads above the channel is what
        lets the level above route to this cell without ever having to cross
        its internal tracks -- the pad row is, by construction, clear of
        them."""
        half = self.width_um / 2.0
        self.c.wire_segment(
            column_x_um, self.track_y_um[net], column_x_um, pad_y_um,
            self.width_um, self.column_layer,
        )
        self.c.draw_box(
            self.column_layer,
            column_x_um - half, pad_y_um - half, column_x_um + half, pad_y_um + half,
        )
        self.c.add_pin_label(column_x_um, pad_y_um, net, label_layer)
        return (column_x_um, pad_y_um)
