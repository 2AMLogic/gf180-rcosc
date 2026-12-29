"""Offline tests for layout/views/check_lef.py (issue #656).

Each test runs the checker on the committed LEF, GDS, socket descriptor,
report and README, or on a copy with one deliberate defect, and asserts the
defect is named. Nothing here needs the PDK, `klt` or a simulator: the GDS is
read with the `klayout` module and every mutation is made in pytest's
temporary directory. Nothing under layout/ is written.

Run (CI: .github/workflows/offline-suites.yml, lef-abstract-offline):

    python3 -I -m pytest -p no:cacheprovider layout/views/test_check_lef.py
"""
import importlib.util
import json
import re
import shutil
from pathlib import Path

import klayout.db as kdb
import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
_spec = importlib.util.spec_from_file_location("check_lef", HERE / "check_lef.py")
check_lef = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_lef)

GDS = REPO / check_lef.GDS


def _run(**overrides):
    paths = {"lef": HERE / "rcosc_top.lef", "gds": GDS, "socket": HERE / "rcosc_top.socket.json",
             "report": HERE / "rcosc_top.lef-abstract.json", "readme": REPO / check_lef.README}
    paths.update(overrides)
    return check_lef.validate(*(paths[key] for key in ("lef", "gds", "socket", "report", "readme")))


def _replace_once(text: str, old: str, new: str) -> str:
    assert text.count(old) >= 1, old
    return text.replace(old, new, 1)


def test_committed_view_passes():
    errors, summary = _run()
    assert errors == []
    assert summary.startswith("PASS: MACRO rcosc_top, CLASS BLOCK, SIZE 1056.8750 BY 112.6900 um")


def test_drawn_metal_outside_the_abstract_fails(tmp_path):
    gds = tmp_path / "extra.gds"
    shutil.copyfile(GDS, gds)
    layout = kdb.Layout()
    layout.read(str(gds))
    layout.cell(check_lef.TOP).shapes(layout.find_layer(34, 0)).insert(kdb.Box(200000, 95000, 201000, 95060))
    layout.write(str(gds))
    errors, summary = _run(gds=gds)
    assert summary is None
    assert any(e.startswith("Metal1: PIN + OBS differ from the drawn metal on GDS layer 34: ")
               and "of metal in neither PIN nor OBS" in e for e in errors)


def test_metal_removed_from_the_gds_fails(tmp_path):
    gds = tmp_path / "missing.gds"
    shutil.copyfile(GDS, gds)
    layout = kdb.Layout()
    layout.read(str(gds))
    layout.cell(check_lef.TOP).shapes(layout.find_layer(81, 0)).clear()
    layout.write(str(gds))
    errors, _ = _run(gds=gds)
    assert any(e.startswith("Metal5: PIN + OBS differ") and "of PIN/OBS over no metal" in e for e in errors)


@pytest.mark.parametrize("old, new, named", [
    ("SIZE 1056.8750 BY 112.6900 ;", "SIZE 1056.8750 BY 113.6900 ;", "SIZE (1056.875, 113.69)"),
    ("FOREIGN rcosc_top 0.0000 -1.9000 ;", "FOREIGN rcosc_top 0.0000 0.0000 ;", "FOREIGN point (0, 0) um"),
    ("SYMMETRY X Y ;", "SYMMETRY X Y R90 ;", "SYMMETRY ['X', 'Y', 'R90']: layout/README.md declares"),
    ("CLASS BLOCK ;", "CLASS CORE ;", "CLASS CORE: expected BLOCK"),
    ("ORIGIN 0 0 ;", "ORIGIN 0 1 ;", "ORIGIN (0, 1): expected 0 0"),
])
def test_header_drift_fails(tmp_path, old, new, named):
    lef = tmp_path / "drift.lef"
    lef.write_text(_replace_once((HERE / "rcosc_top.lef").read_text(), old, new))
    errors, _ = _run(lef=lef)
    assert any(e.startswith(named) for e in errors), errors


def test_pin_moved_off_its_metal_fails(tmp_path):
    lef = tmp_path / "moved.lef"
    lef.write_text((HERE / "rcosc_top.lef").read_text().replace("976.8550", "981.8550").replace("977.2750", "982.2750"))
    errors, _ = _run(lef=lef)
    assert any(e.startswith("clk: the socket entry at (977.065, 110.58) um on 36/10 lies in no PORT rectangle")
               for e in errors)
    assert any(e.startswith("clk: a PORT rectangle on Metal2 at (981.855, 101.98, 982.275, 112.48) um holds no socket")
               for e in errors)
    assert any(e.startswith("Metal2: PIN + OBS differ") for e in errors)


def test_a_pin_dropped_from_the_lef_fails(tmp_path):
    lef = tmp_path / "dropped.lef"
    text = (HERE / "rcosc_top.lef").read_text()
    lef.write_text(re.sub(r"  PIN t7\n.*?\n  END t7\n", "", text, count=1, flags=re.S))
    errors, _ = _run(lef=lef)
    assert "missing pins: ['t7']" in errors
    assert any(e.startswith("Metal2: PIN + OBS differ") for e in errors)   # t7's riser is in the abstract no longer


def test_a_signal_entry_needs_its_label(tmp_path):
    socket = tmp_path / "moved.json"
    descriptor = json.loads((HERE / "rcosc_top.socket.json").read_text())
    entry = next(p for p in descriptor["pins"] if p["name"] == "t0")
    assert entry["y"] == 110.58
    entry["y"] = 110.45        # still inside t0's PORT, but not on its label
    socket.write_text(json.dumps(descriptor))
    errors, _ = _run(socket=socket)
    assert ("t0: an entry at (438.28, 110.45) um with no GDS label 't0' on 36/10 there, on a pin "
            "that is not a supply") in errors


def test_a_supply_loses_its_strap_entry(tmp_path):
    socket = tmp_path / "nostrap.json"
    descriptor = json.loads((HERE / "rcosc_top.socket.json").read_text())
    descriptor["pins"] = [p for p in descriptor["pins"] if not (p["name"] == "vdd" and p["layer"] == [42, 0])]
    socket.write_text(json.dumps(descriptor))
    errors, _ = _run(socket=socket)
    assert "vdd: no strap entry (an entry without a label, on the pin's rail)" in errors
    assert any(e.startswith("vdd: a PORT rectangle on Metal3 at (0, 102.67, 1027.785, 103.09) um holds no socket")
               for e in errors)   # the LEF still offers the rail


def test_a_strap_entry_sits_under_its_own_label_riser(tmp_path):
    socket = tmp_path / "adrift.json"
    descriptor = json.loads((HERE / "rcosc_top.socket.json").read_text())
    entry = next(p for p in descriptor["pins"] if p["name"] == "vdd" and p["layer"] == [42, 0])
    assert entry == {"name": "vdd", "layer": [42, 0], "x": 0.21, "y": 100.98, "direction": "INOUT", "use": "POWER"}
    entry["x"] = 500.0         # still on vdd's rail, far from the pin's riser
    socket.write_text(json.dumps(descriptor))
    errors, _ = _run(socket=socket)
    assert "vdd: its strap entry at x 500 um is not under the pin's label riser (x 0 to 0.42 um)" in errors


def test_the_report_must_pin_the_gds_and_pass(tmp_path):
    good = json.loads((HERE / "rcosc_top.lef-abstract.json").read_text())
    stale = tmp_path / "stale.json"
    stale.write_text(json.dumps({**good, "provenance": {"input": {"content_hash": "sha256:0" * 32}}}))
    errors, _ = _run(report=stale)
    assert any(e.startswith("the report pins sha256:0") for e in errors)

    undrawn = tmp_path / "undrawn.json"
    report = json.loads(json.dumps(good))
    report["pins"][0]["geometry_source"] = "synthesized"
    undrawn.write_text(json.dumps(report))
    errors, _ = _run(report=undrawn)
    assert "the report lists pin entries that are not drawn: ['clk']" in errors

    failed = tmp_path / "failed.json"
    for defect, named in (
            ({"self_check": {"status": "fail"}}, "the report's self_check is not pass: {'status': 'fail'}"),
            ({"self_check": {"findings": []}}, "the report's self_check is not pass: {'findings': []}"),
            ({"power_pins": {"status": "fail", "findings": ["vdd"]}},
             "the report's power_pins is not pass: {'status': 'fail', 'findings': ['vdd']}"),
            ({"unroutable_pins": ["clk"]}, "the report lists unroutable pins: ['clk']"),
            ({"warnings": ["a stub"]}, "the report carries warnings: ['a stub']"),
            ({"symmetry": ["X"]}, "the report's symmetry ['X'] differs from the LEF's"),
    ):
        failed.write_text(json.dumps({**good, **defect}))
        errors, _ = _run(report=failed)
        assert named in errors, defect


@pytest.mark.parametrize("key", sorted(check_lef.REPORT_FIELDS))
def test_every_verdict_field_must_be_present(tmp_path, key):
    """A missing field is a defect, not a verdict that happens to pass: here,
    not in views/lef-abstract.sh, is the report's contract read (issue #707)."""
    good = json.loads((HERE / "rcosc_top.lef-abstract.json").read_text())
    report = tmp_path / "report.json"
    report.write_text(json.dumps({k: v for k, v in good.items() if k != key}))
    errors, summary = _run(report=report)
    assert summary is None
    assert f"the report has no '{key}' field" in errors

    report.write_text(json.dumps({**good, key: None}))
    assert f"the report's {key} is None, expected {check_lef.REPORT_FIELDS[key].__name__}" in _run(report=report)[0]


def test_the_report_counts_what_it_lists(tmp_path):
    good = json.loads((HERE / "rcosc_top.lef-abstract.json").read_text())
    assert (good["pin_count"], good["obs_shape_count"]) == (13, 357)
    report = tmp_path / "report.json"
    report.write_text(json.dumps({**good, "pin_count": 12}))
    assert _run(report=report)[0] == ["the report's pin_count is 12, but it lists 13 pin entries"]
    report.write_text(json.dumps({**good, "obs_shape_count": 356}))
    assert _run(report=report)[0] == ["the report's obs_shape_count is 356, the LEF draws 357 OBS shapes"]


def test_the_readme_must_restate_the_view(tmp_path):
    readme = tmp_path / "README.md"
    text = (REPO / check_lef.README).read_text()
    for old, stale in (("(977.065, 110.58)", "(977.060, 110.58)"), ("x 976.855 to 977.275", "x 976.850 to 977.275")):
        readme.write_text(_replace_once(text, old, stale))
        assert "layout/README.md: pin table for clk differs from its GDS label or LEF PORT" in _run(readme=readme)[0]

    readme.write_text(_replace_once(text, "| Metal4 | 1846 |", "| Metal4 | 1847 |"))
    assert any("free tracks" in error for error in _run(readme=readme)[0])

    readme.write_text(_replace_once(text, "`Metal3 RECT 0.0000 102.6700 1027.7850 103.0900`",
                                    "`Metal3 RECT 0.0000 102.6700 1028.7850 103.0900`"))
    assert any(e.startswith("layout/README.md: documents the vdd strap PORT as") for e in _run(readme=readme)[0])

    readme.write_text(_replace_once(text, "| N-well (21/0) | 401.69 | 27.73 | 0.00 | 21.21 |",
                                    "| N-well (21/0) | 401.69 | 27.73 | 1.00 | 21.21 |"))
    assert any(e == "layout/README.md: restates the N-well (21/0) inset on the south as 1.00 um, "
               "the GDS measures 0.000 um" for e in _run(readme=readme)[0])

    readme.write_text(_replace_once(text, "| `FOREIGN` | `rcosc_top 0.0000 -1.9000` |", "| `FOREIGN` | `x` |"))
    assert any(e == "layout/README.md: restates `FOREIGN` as 'x', the LEF says 'rcosc_top 0.0000 -1.9000'"
               for e in _run(readme=readme)[0])


@pytest.mark.parametrize("label, rule", [("Pplus (31/0)", "PP.2"), ("Nplus (32/0)", "NP.2")])
def test_implant_placement_guidance(tmp_path, label, rule):
    readme = tmp_path / "README.md"
    text = (REPO / check_lef.README).read_text()
    implant = label.split()[0]
    pair = f"{implant} and {implant}"
    row = next(line for line in text.splitlines() if line.startswith(f"| {label} |"))
    for good, bad, message in (
        (row, row.replace("0.340", "0.345"), f"{label} inset on the south"),
        (f"| {pair} | {rule} | 0.400 |", f"| {pair} | {rule} | 0.340 |", f"requires 0.400 um ({rule})"),
        (f"| {pair} | 0 | 0.060 |", f"| {pair} | 0 | 0 |", f"boundary gaps for {pair}"),
    ):
        readme.write_text(_replace_once(text, good, bad))
        assert any(message in error for error in _run(readme=readme)[0])


def test_parser_reads_the_writer_s_dialect_and_nothing_loose():
    lef = "VERSION 5.7 ;\n# comment\nMACRO m\n  SIZE 1.5000 BY 2.0000 ;\n  PIN a\n    PORT\n      LAYER Metal1 ;\n" \
          "        RECT 0 0 1 1 ;\n        POLYGON 0 0 1 0 1 1;\n    END\n  END a\n  OBS\n    LAYER Metal2 ;\n" \
          "      RECT 0 0 1 2 ;\n  END\nEND m\nEND LIBRARY\n"
    macro = check_lef.parse_lef(lef)
    assert macro["size"] == (1.5, 2.0)
    assert macro["pins"][0]["ports"] == [{"Metal1": [("RECT", (0.0, 0.0, 1.0, 1.0)),
                                                     ("POLYGON", ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0)))]}]
    assert macro["obs"] == [{"Metal2": [("RECT", (0.0, 0.0, 1.0, 2.0))]}]
    with pytest.raises(check_lef.LefError):
        check_lef.parse_lef(lef.replace("END LIBRARY", ""))
    with pytest.raises(check_lef.LefError):
        check_lef.parse_lef(lef.replace("  END a\n", ""))
