"""Offline tests for layout/check_grid.py, the manufacturing-grid guard (issue #677).

The guard's own tests build synthetic GDS files in pytest's temporary
directory with the `klayout` module: an on-grid layout passes, and an
off-grid vertex, an off-grid sub-cell placement and a shape a merge would
swallow each fail. Nothing under layout/ is written.

The last three tests read the committed repository instead of a fixture,
because they are the guard CI runs: the committed cells are on grid, the
checker's grid constant is `gen_lib`'s, and the resistor disclosure table
`build_cells.py --resistor-deltas` prints is pinned to the committed schematic
and to the LVS tolerance `layout/run_checks.sh` compares it under. Those need
the geometry pin's `klayout_tools` as well as `klayout`.

Run (CI: .github/workflows/offline-suites.yml, manufacturing-grid-offline):

    python3 -I -m pytest -p no:cacheprovider layout/test_check_grid.py
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

import klayout.db as kdb
import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


check_grid = _load("check_grid", HERE / "check_grid.py")
METAL1 = (34, 0)


def _write(tmp_path: Path, name: str, draw) -> Path:
    """Write `name`.gds into `tmp_path` after `draw(layout, top)` fills it."""
    layout = kdb.Layout()
    layout.dbu = 0.001
    top = layout.create_cell("top")
    draw(layout, top)
    path = tmp_path / f"{name}.gds"
    layout.write(str(path))
    return path


def _box(top, layer, left, bottom, right, top_):
    top.shapes(top.layout().layer(*layer)).insert(kdb.Box(left, bottom, right, top_))


def _on_grid(tmp_path: Path) -> Path:
    # A wire and a via on grid: 0.42 wide centred on x = 10.000, a 0.26 via.
    return _write(tmp_path, "on_grid", lambda ly, top: (
        _box(top, METAL1, 9790, 0, 10210, 5000),
        _box(top, (35, 0), 9870, 2400, 10130, 2660),
    ))


def test_grid_constant_is_gen_lib_s():
    gen_lib = _load("gen_lib", HERE / "gen_lib.py")
    assert check_grid.GRID_UM == gen_lib.MANUFACTURING_GRID_UM == 0.005


def test_snap_keeps_a_shape_round_its_own_centre_on_grid():
    """`gen_lib._um_to_dbu` is the one snap every drawn shape goes through: a
    wire or via centred anywhere keeps its width, because the sizes
    `gen_lib` draws with are whole multiples of the grid."""
    gen_lib = _load("gen_lib", HERE / "gen_lib.py")
    grid = round(gen_lib.MANUFACTURING_GRID_UM / gen_lib.DBU_UM)
    for centre_um in (10.0, 10.001, 10.002, 10.0025, 10.003, 10.004, 10.007, 123.4567):
        for half_um in (gen_lib.WIRE_WIDTH_UM / 2, gen_lib.TOP_METAL_WIDTH_UM / 2, gen_lib.VIA_SIZE_UM / 2):
            lo, hi = gen_lib._um_to_dbu(centre_um - half_um), gen_lib._um_to_dbu(centre_um + half_um)
            assert lo % grid == 0 and hi % grid == 0
            assert hi - lo == round(2 * half_um / gen_lib.DBU_UM)
        snapped = gen_lib.snap_um(centre_um)
        assert abs(snapped - centre_um) <= gen_lib.MANUFACTURING_GRID_UM / 2 + 1e-12


def test_on_grid_layout_passes(tmp_path):
    assert check_grid.offgrid_by_layer(_read(_on_grid(tmp_path))) == {}


def _read(path: Path) -> kdb.Layout:
    layout = kdb.Layout()
    layout.read(str(path))
    return layout


def test_off_grid_vertex_fails(tmp_path):
    path = _write(tmp_path, "off_vertex", lambda ly, top: _box(top, METAL1, 3, 0, 5000, 420))
    layers = check_grid.offgrid_by_layer(_read(path))
    assert set(layers) == {METAL1}
    assert sorted((p.x, p.y) for p in layers[METAL1]) == [(3, 0), (3, 420)]  # the left edge's two corners
    report = check_grid.check_file(path)
    assert report["offgrid_vertices"] == 2 and report["layers"] == {"34/0": 2}
    assert report["example_um"] == [0.003, 0.0]


def test_off_grid_hole_vertex_fails(tmp_path):
    def ring(layout, top):
        polygon = kdb.Polygon(kdb.Box(0, 0, 1000, 1000))
        polygon.insert_hole(kdb.Box(201, 200, 800, 800))
        top.shapes(layout.layer(34, 0)).insert(polygon)

    report = check_grid.check_file(_write(tmp_path, "ring.gds", ring))
    assert report["offgrid_vertices"] > 0


def test_off_grid_sub_cell_placement_fails(tmp_path):
    """A sub-cell on grid in its own frame, placed 1 nm off: on grid in no
    frame a deck checks."""
    def draw(ly, top):
        child = ly.create_cell("child")
        _box(child, METAL1, 0, 0, 420, 420)
        top.insert(kdb.CellInstArray(child.cell_index(), kdb.Trans(1001, 0)))
        _box(top, METAL1, 5000, 0, 5420, 420)
    path = _write(tmp_path, "off_placement", draw)
    report = check_grid.check_file(path)
    assert report["offgrid_vertices"] == 4  # the placed box's four corners
    assert report["layers"] == {"34/0": 4}


def test_shape_a_merge_would_swallow_is_still_found(tmp_path):
    """The check is not merged: an off-grid shape inside an on-grid one on the
    same layer has no off-grid vertex after a merge (KLayout's own
    `Region.grid_check` reports none), and must still fail."""
    def draw(ly, top):
        _box(top, METAL1, 0, 0, 10000, 10000)
        _box(top, METAL1, 4001, 4000, 4006, 4010)
    report = check_grid.check_file(_write(tmp_path, "swallowed", draw))
    assert report["offgrid_vertices"] == 4


def test_cli_exit_codes_and_json(tmp_path, capsys):
    clean = _on_grid(tmp_path)
    (tmp_path / "sub").mkdir()
    bad = _write(tmp_path / "sub", "bad", lambda ly, top: _box(top, METAL1, 3, 0, 5000, 420))
    assert check_grid.main([str(clean)]) == 0
    assert "PASS on_grid.gds: 0 off-grid vertices" in capsys.readouterr().out

    assert check_grid.main([str(clean), str(bad)]) == 1
    out = capsys.readouterr().out
    assert out.startswith("PASS on_grid.gds") and "FAIL bad.gds: 2 off-grid vertices: 34/0 x2" in out

    assert check_grid.main([str(bad), "--json"]) == 1
    (report,) = json.loads(capsys.readouterr().out)
    assert report["file"] == str(bad) and report["offgrid_vertices"] == 2 and report["grid_um"] == 0.005
    assert len(report["sha256"]) == 64


def test_committed_cells_are_on_grid():
    """The guard itself, on the committed cells."""
    files = sorted(check_grid.CELLS_DIR.glob("*.gds"))
    assert [p.name for p in files] == [
        "rcosc_bias.gds", "rcosc_comparator.gds", "rcosc_comparator_p.gds",
        "rcosc_top.gds", "rcosc_trim_bank.gds",
    ]
    assert check_grid.main([str(p) for p in files]) == 0


def _resistor_deltas():
    build_cells = _load("build_cells", HERE / "build_cells.py")
    netlist_parse = _load("netlist_parse", HERE / "netlist_parse.py")
    text = build_cells.NETLIST_PATH.read_text()
    by_cell = {name: netlist_parse.parse_subckt(text, name) for name in build_cells.CELL_ORDER}
    return {row["resistor"]: row for row in build_cells.resistor_length_deltas(by_cell)}


def test_resistor_deltas_are_pinned_to_the_committed_schematic():
    """Every drawn length is on grid, the schematic column is the netlist's
    own `r_length`, and the disclosure table's extreme rows are the ones
    `layout/README.md` states."""
    rows = _resistor_deltas()
    assert sorted(rows) == sorted(["XRBA", "XRBB", "XRBC", "XRZ"] + [f"XR{i}" for i in range(8)] + ["XRFIX"])
    for row in rows.values():
        assert abs(row["drawn_length_um"] / check_grid.GRID_UM - round(row["drawn_length_um"] / check_grid.GRID_UM)) < 1e-9
        assert row["schematic_r_ohm"] == pytest.approx(1000.0 * row["schematic_length_um"] / 2.0)
        assert row["relative_delta"] == pytest.approx(row["drawn_r_ohm"] / row["schematic_r_ohm"] - 1.0)
    for name, schematic, drawn in (("XR0", 0.7482, 0.75), ("XR1", 1.4965, 1.495), ("XRFIX", 3.4396, 3.44)):
        assert rows[name]["schematic_length_um"] == pytest.approx(schematic)
        assert rows[name]["drawn_length_um"] == pytest.approx(drawn)
    # The bias ladder is on grid as sized: no delta, so its LVS run needs no tolerance.
    assert all(abs(rows[name]["relative_delta"]) < 1e-12 for name in ("XRBA", "XRBB", "XRBC", "XRZ"))
    worst = max(rows.values(), key=lambda row: abs(row["relative_delta"]))
    assert worst["resistor"] == "XR0" and worst["relative_delta"] == pytest.approx(0.0024055, abs=1e-6)


def test_every_resistor_delta_is_inside_the_lvs_tolerance_its_cell_declares():
    """`layout/run_checks.sh` writes the reference from the schematic value
    and compares it to the drawn one under `options.parameter_tolerance`.
    A delta past that tolerance is an LVS mismatch, so the tolerance has to
    cover the snap -- and must not be looser than the snap needs by a factor
    of two, which would start hiding real device errors."""
    script = (HERE / "run_checks.sh").read_text()
    tolerance = {}
    for cell in ("rcosc_trim_bank", "rcosc_top"):
        match = re.search(r'\[' + cell + r"\]='\{[^}]*\"parameter_tolerance\": ([0-9.]+)", script)
        assert match, cell
        tolerance[cell] = float(match.group(1))
    trim = [row for row in _resistor_deltas().values() if row["cell"] == "rcosc_trim_bank"]
    worst = max(abs(row["relative_delta"]) for row in trim)
    assert tolerance["rcosc_trim_bank"] == tolerance["rcosc_top"]
    assert worst < tolerance["rcosc_trim_bank"] < 2 * worst
