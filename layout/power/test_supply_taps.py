"""Offline tests for layout/power/supply_taps.py (issues #658 and #662).

Each test builds a small supply net in memory with the ``klayout`` module (a
Metal3 rail, two risers under one Via2 each, a Via1, a pad and a contact per
riser, and a device instance per pad), pairs it with a hand-written flat deck,
and asserts what the trace resolves or which inconsistency it refuses. The
last test runs the trace against the committed GDS, deck and tap map. Nothing
here needs the PDK, ``klt`` or a simulator; nothing under layout/ is written.

Run (CI: .github/workflows/offline-suites.yml, supply-taps-offline):

    python3 -I -m pytest -p no:cacheprovider layout/power/test_supply_taps.py
"""
import importlib.util
import json
from pathlib import Path

import klayout.db as kdb
import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
_spec = importlib.util.spec_from_file_location("supply_taps", HERE / "supply_taps.py")
st = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(st)

GDS = REPO / "layout" / "cells" / "rcosc_top.gds"
DECK = REPO / "sim" / "pvt-postlayout" / "results" / "20261226T031609Z-extract" / "rcosc_top.pex.spice"
MAP = HERE / "rcosc_top.supply-taps.json"

DECK_TEXT = """* cell rcosc_top
.SUBCKT rcosc_top vdd vss
* device instance $1 r0 *1 0.92,1.41 nfet
X$1 a__t0 g__t0 vdd__t0 vsubs nfet_03v3 L=0.5U W=2U
* device instance $2 r0 *1 8.92,1.41 nfet
X$2 vdd__t1 g__t1 b__t0 vsubs nfet_03v3 L=0.5U W=2U
Rvdd_t0 vdd__t0 vdd 5.0
Rvdd_t1 vdd__t1 vdd 5.0
Ra_t0 a__t0 a 1.0
.ENDS rcosc_top
"""


def _box(cell, layer, x0, y0, x1, y1):
    cell.shapes(cell.layout().layer(*st.LAYERS[layer])).insert(kdb.Box(x0, y0, x1, y1))


def _layout(shared_metal=False, third_device=False, stacked=()):
    """The synthetic net. Coordinates are nm. ``shared_metal`` puts both
    risers on one Metal1 pad; ``stacked`` names the risers (0, 1) widened to
    carry two Via2 cuts."""
    ly = kdb.Layout()
    ly.dbu = 0.001
    array = ly.create_cell("mos_array")
    _box(array, "contact", 0, 0, 1840, 2820)                  # any shape gives the leaf its box
    top = ly.create_cell("rcosc_top")
    for k, dx in enumerate((0, 8000, 20000)):
        if k == 2 and not third_device:
            break
        wrap = ly.create_cell(f"dev_{k}")
        wrap.insert(kdb.CellInstArray(array.cell_index(), kdb.Trans()))
        top.insert(kdb.CellInstArray(wrap.cell_index(), kdb.Trans(dx, 0)))
    if shared_metal:
        _box(top, "metal1", 0, 0, 9000, 1000)
    else:
        _box(top, "metal1", 0, 0, 1000, 1000)
        _box(top, "metal1", 8000, 0, 9000, 1000)
    _box(top, "contact", 200, 200, 420, 420)
    _box(top, "contact", 8200, 200, 8420, 420)
    _box(top, "via1", 80, 580, 340, 840)
    _box(top, "via1", 8080, 580, 8340, 840)
    for k, dx in enumerate((0, 8000)):
        _box(top, "metal2", dx, 0, dx + (940 if k in stacked else 420), 20420)
        _box(top, "via2", dx + 80, 20140, dx + 340, 20400)
        if k in stacked:
            _box(top, "via2", dx + 600, 20140, dx + 860, 20400)
    _box(top, "metal3", 0, 20000, 10000, 20420)
    top.shapes(ly.layer(*st.LABEL_LAYER)).insert(kdb.Text("vdd", kdb.Trans(210, 15000)))
    return ly


def _build(tmp_path, ly, text=DECK_TEXT):
    gds, deck = tmp_path / "t.gds", tmp_path / "t.spice"
    ly.write(str(gds))
    deck.write_text(text)
    return st.build(gds, deck, ["vdd"])


def test_two_taps_resolve_their_terminals(tmp_path):
    out = _build(tmp_path, _layout())
    net = out["nets"]["vdd"]
    assert [t["id"] for t in net["taps"]] == ["vdd_t00", "vdd_t01"]
    pin, far = net["taps"]
    assert pin["pin_riser"] and not far["pin_riser"]
    assert pin["fed_terminals"] == [["X$1", 2, "vdd__t0", "sd"]]
    assert far["fed_terminals"] == [["X$2", 0, "vdd__t1", "sd"]]
    assert pin["riser_width_um"] == far["riser_width_um"] == 0.42
    assert (pin["via2_cuts"], pin["via1_cuts"], pin["contact_cuts"], far["via2_cuts"], far["via1_cuts"]) == (1, 1, 1, 1, 1)
    assert pin["cells"] == ["rcosc_top"] and far["x"] == 8.21
    assert net["rail_width_um"] == 0.42 and net["rail_box"] == [0.0, 20.0, 10.0, 20.42]
    assert out["device_count"] == 2 and len(out["gds_sha256"]) == len(out["deck_sha256"]) == 64


def test_two_via2_cuts_on_one_riser_are_one_tap_of_two_cuts(tmp_path):
    out = _build(tmp_path, _layout(stacked=(0, 1)))
    net = out["nets"]["vdd"]
    assert [t["id"] for t in net["taps"]] == ["vdd_t00", "vdd_t01"]
    pin, far = net["taps"]
    assert pin["pin_riser"] and not far["pin_riser"]
    assert pin["via2_cuts"] == far["via2_cuts"] == 2
    assert (pin["x"], pin["y"]) == (0.47, 20.27), "a tap sits at the centre of the box around all its cuts"
    assert pin["riser_width_um"] == far["riser_width_um"] == 0.94
    assert (pin["via1_cuts"], pin["contact_cuts"], far["via1_cuts"], far["contact_cuts"]) == (1, 1, 1, 1)
    assert pin["fed_terminals"] == [["X$1", 2, "vdd__t0", "sd"]]
    assert far["fed_terminals"] == [["X$2", 0, "vdd__t1", "sd"]]
    one = _build(tmp_path, _layout(stacked=(1,)))["nets"]["vdd"]["taps"]
    assert [t["via2_cuts"] for t in one] == [1, 2] and one[0]["x"] == 0.21


def test_taps_sharing_metal_are_refused(tmp_path):
    for stacked in ((), (0,), (0, 1)):
        with pytest.raises(st.TapError, match=r"two taps share metal \[\('metal1', 0\)"):
            _build(tmp_path, _layout(shared_metal=True, stacked=stacked))


def test_an_unfed_supply_terminal_is_refused(tmp_path):
    text = DECK_TEXT.replace(".ENDS", "* device instance $3 r0 *1 20.92,1.41 nfet\n"
                             "X$3 c__t0 g__t0 vdd__t2 vsubs nfet_03v3 L=0.5U W=2U\n"
                             "Rvdd_t2 vdd__t2 vdd 5.0\n.ENDS")
    with pytest.raises(st.TapError, match="X\\$3\\[2\\] is fed by 0 taps"):
        _build(tmp_path, _layout(third_device=True), text)


def test_metal_over_a_device_the_deck_does_not_connect_is_refused(tmp_path):
    with pytest.raises(st.TapError, match="no source or drain terminal"):
        _build(tmp_path, _layout(), DECK_TEXT.replace("X$1 a__t0 g__t0 vdd__t0", "X$1 a__t0 g__t0 b__t0"))


def test_a_bulk_terminal_needs_a_fed_well_tap(tmp_path):
    text = DECK_TEXT.replace("X$1 a__t0 g__t0 vdd__t0 vsubs", "X$1 a__t0 g__t0 vdd__t0 vdd__t9") \
                    .replace(".ENDS", "Rvdd_t9 vdd__t9 vdd 1.0\n.ENDS")
    with pytest.raises(st.TapError, match="no fed body tap"):
        _build(tmp_path, _layout(), text)


@pytest.mark.parametrize("strapped, contact", [(True, True), (False, True), (True, False)],
                         ids=["connected", "floating-metal", "missing-contact"])
def test_a_substrate_tap_feeds_its_cells_bulk_terminals(tmp_path, strapped, contact):
    text = DECK_TEXT.replace("X$1 a__t0 g__t0 vdd__t0 vsubs", "X$1 a__t0 g__t0 vdd__t0 vdd__t9") \
                    .replace(".ENDS", "Rvdd_t9 vdd__t9 vdd 1.0\n.ENDS")
    ly = _layout()
    top = ly.cell("rcosc_top")
    # A P+ tap below the row, joined to the first riser's Metal1 or not.
    _box(top, "comp", 200, -1400, 800, -800)
    _box(top, "pplus", 40, -1560, 960, -640)
    _box(top, "metal1", 200, -1310, 800, 0 if strapped else -900)
    if contact:
        _box(top, "contact", 390, -1210, 610, -990)
    if not (strapped and contact):
        with pytest.raises(st.TapError, match="no fed body tap"):
            _build(tmp_path, ly, text)
        return
    fed = _build(tmp_path, ly, text)["nets"]["vdd"]["taps"][0]["fed_terminals"]
    assert [g[3] for g in fed if g[0] == "X$1"] == ["sd", "bulk"]


def test_finger_boxes_reach_to_the_neighbouring_fingers():
    boxes = [("a", (0.0, 0.0, 10.0, 2.0)), ("b", (20.0, 0.0, 22.0, 2.0))]
    points = [("d1", 2.0, 1.0), ("d2", 5.0, 1.0), ("d3", 8.0, 1.0), ("d4", 21.0, 1.0)]
    fb = st.finger_boxes(boxes, points)
    assert fb["d1"] == ("a", (0.0, 0.0, 5.0, 2.0))
    assert fb["d2"] == ("a", (2.0, 0.0, 8.0, 2.0))
    assert fb["d3"] == ("a", (5.0, 0.0, 10.0, 2.0))
    assert fb["d4"] == ("b", (20.0, 0.0, 22.0, 2.0))
    with pytest.raises(st.TapError, match="inside two device instances"):
        st.finger_boxes(boxes + [("c", (0.0, 0.0, 10.0, 2.0))], points)


def test_narrowest_width_ignores_a_wide_foot():
    t = kdb.Polygon([kdb.Point(0, 0), kdb.Point(0, 420), kdb.Point(2180, 420), kdb.Point(2180, 0)])
    column = kdb.Polygon([kdb.Point(0, 420), kdb.Point(0, 20000), kdb.Point(420, 20000), kdb.Point(420, 420)])
    assert st.narrowest_width(t, 0.001) == 2.18
    assert st.narrowest_width(column, 0.001) == 0.42


def test_deck_parsing_and_terminal_kinds():
    devs = st.parse_deck(DECK_TEXT)
    assert [d["name"] for d in devs] == ["X$1", "X$2"]
    find = st.star_finder(DECK_TEXT)
    terms = st.supply_terminals(devs, find, "vdd")
    assert terms == {"X$1": [[2, "vdd__t0", "sd"]], "X$2": [[0, "vdd__t1", "sd"]]}
    r = parse_resistor_deck()
    assert st.supply_terminals(r, st.star_finder(RESISTOR_DECK), "vdd") == {
        "X$7": [[0, "vdd__t0", "sd"], [2, "vdd__t9", "bulk"]], "X$8": [[3, "vdd__t1", "bulk"]]}


RESISTOR_DECK = """* device instance $7 r0 *1 1,1 ppolyf_u_1k
X$7 vdd__t0 n__t0 vdd__t9 ppolyf_u_1k L=1U W=1U
* device instance $8 r0 *1 1,1 pfet
X$8 d__t0 g__t0 s__t0 vdd__t1 pfet_03v3 L=1U W=1U
Rvdd_t0 vdd__t0 vdd 1.0
Rvdd_t9 vdd__t9 vdd 1.0
Rvdd_t1 vdd__t1 vdd 1.0
"""


def parse_resistor_deck():
    return st.parse_deck(RESISTOR_DECK)


def test_check_mode_compares_the_committed_map(tmp_path, capsys):
    out = tmp_path / "m.json"
    assert st.main(["--deck", str(DECK), "--out", str(out)]) == 0
    data = json.loads(out.read_text())
    assert data == json.loads(MAP.read_text()), "the committed tap map is not what the committed GDS resolves to"
    assert st.main(["--deck", str(DECK), "--out", str(out), "--check"]) == 0
    out.write_text(out.read_text().replace('"via2_cuts": 1', '"via2_cuts": 2', 1))
    assert st.main(["--deck", str(DECK), "--out", str(out), "--check"]) == 1
    assert "FAIL" in capsys.readouterr().out


def test_substrate_return_is_invariant_to_tap_hierarchy(tmp_path):
    ly = kdb.Layout()
    ly.read(str(GDS))
    top = ly.top_cell()
    comparator = next(i for i in top.each_inst() if i.cell.name == "rcosc_comparator_p")
    comp = ly.layer(*st.LAYERS["comp"])
    pplus = kdb.Region(top.begin_shapes_rec(ly.layer(*st.LAYERS["pplus"]))).merged()
    before = {li: kdb.Region(top.begin_shapes_rec(li)).merged() for li in ly.layer_indices()}

    # Swap just the P+ COMP rectangles between the top and comparator-L,
    # keeping the mask coordinates fixed in the top cell's frame.
    def take_taps(cell, placement):
        boxes = []
        for shape in list(cell.shapes(comp).each()):
            box = placement * shape.bbox()
            if (kdb.Region(box) - pplus).is_empty():
                boxes.append(box)
                shape.delete()
        return boxes

    top_taps = take_taps(top, kdb.Trans())
    cmp_taps = take_taps(comparator.cell, comparator.trans)
    assert (len(top_taps), len(cmp_taps)) == (5, 4)
    for box in top_taps:
        comparator.cell.shapes(comp).insert(comparator.trans.inverted() * box)
    for box in cmp_taps:
        top.shapes(comp).insert(box)
    for li, original in before.items():
        assert (original ^ kdb.Region(top.begin_shapes_rec(li)).merged()).is_empty()

    gds = tmp_path / "swapped.gds"
    ly.write(str(gds))
    original = st.build(GDS, DECK, ["vdd", "vss"])
    swapped = st.build(gds, DECK, ["vdd", "vss"])
    assert swapped["nets"] == original["nets"]


def test_an_uncontacted_substrate_tap_fails_even_with_other_feeds(tmp_path):
    ly = kdb.Layout()
    ly.read(str(GDS))
    top = ly.top_cell()
    contacts = top.shapes(ly.layer(*st.LAYERS["contact"]))
    # Remove the contacts on the discharge switch's P+ tap only.
    taps = top.shapes(ly.layer(*st.LAYERS["comp"]))
    discharge_tap = min((shape.bbox() for shape in taps.each()), key=lambda box: box.left)
    cuts = list(contacts.each_overlapping(discharge_tap))
    assert cuts
    for cut in cuts:
        cut.delete()
    gds = tmp_path / "missing-contact.gds"
    ly.write(str(gds))
    with pytest.raises(st.TapError, match="substrate tap has no contact"):
        st.build(gds, DECK, ["vss"])
