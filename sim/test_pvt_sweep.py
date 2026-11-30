"""Shared `klt sim` request-envelope helpers in sim/pvt/pvt_sweep.py (#526) and
the shared schematic-DUT slicer ``schematic_dut_lines`` (#529).

``PDK_MODELS`` and ``process_sections(name)`` are the one definition every
sim/ request generator uses for the envelope's PDK / model selection and the
per-corner model-library section list.  ``schematic_dut_lines(src)`` is the one
copy of the xschem ``rcosc_top`` DUT slicer six generators used to inline
against design/netlist/pvt_tb.spice.  These tests pin the contracts and guard
against the pre-#526 / pre-#529 state, where each generator re-typed the
literals / the four-line slicer.
"""
import os
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "pvt"))
import pvt_sweep  # noqa: E402

SIM = Path(__file__).resolve().parent   # this file lives in sim/
# the two literals the issue enumerated, as source text
INLINE_MODELS = re.compile(r'"models":\s*\{\s*"pdk"')
INLINE_SECTIONS = re.compile(r'\*\s*PROCESS_CORNERS\[')
# the xschem sentinels the former inline DUT slicers hardcoded (#529), as quoted source text
INLINE_DUT_SENTINELS = re.compile(r'"(rcosc_top\.sym|\*\* (?:sym|sch)_path:)"')
# the host-path comment lines xschem writes above every embedded subckt
HOST_PATH_PREFIXES = ("** sym_path:", "** sch_path:")

FAKE_NETLIST = """\
** sch_path: /host/design/pvt_tb.sch
.include pvt_corner.spice
* expanding   symbol:  rcosc_top.sym # of pins=11
** sym_path: /host/design/rcosc_top.sym
** sch_path: /host/design/rcosc_top.sch
.subckt rcosc_top vdd vss clk t0 t1 t2 t3 t4 t5 t6 t7
XR0 c1 c2 vss ppolyf_u_1k r_width=2u r_length=0.7482u m=1
.ends
* expanding   symbol:  rcosc_bias.sym # of pins=6
** sym_path: /host/design/rcosc_bias.sym
** sch_path: /host/design/rcosc_bias.sch
.subckt rcosc_bias vdd vss vh vl ibias pb
.ends
.end
"""


def test_pdk_models_value():
    assert pvt_sweep.PDK_MODELS == {"pdk": "gf180mcuC", "lib": "libs.tech/ngspice/sm141064.ngspice"}


def test_process_sections_appends_cap_mim_to_every_corner():
    for name, triple in pvt_sweep.PROCESS_CORNERS.items():
        assert pvt_sweep.process_sections(name) == [*triple, "cap_mim"], name
    assert pvt_sweep.process_sections("tt") == ["typical", "res_typical", "mimcap_typical", "cap_mim"]


def test_process_sections_rejects_unknown_corner():
    try:
        pvt_sweep.process_sections("no_such_corner")
    except KeyError:
        pass
    else:
        raise AssertionError("unknown corner must raise KeyError, not silently produce a section list")


def test_helpers_return_fresh_objects_per_call():
    """No two requests may alias one another (issue #526, "Fresh dicts per call")."""
    a, b = pvt_sweep.process_sections("ff"), pvt_sweep.process_sections("ff")
    assert a == b and a is not b
    a.append("mutated")
    assert b == ["ff", "res_ff", "mimcap_ff", "cap_mim"]
    assert pvt_sweep.process_sections("ff") == b
    # the documented copy idiom at the request sites
    assert dict(pvt_sweep.PDK_MODELS) is not pvt_sweep.PDK_MODELS
    assert dict(pvt_sweep.PDK_MODELS) == pvt_sweep.PDK_MODELS


def _generators():
    """Every non-test sim/ .py outside committed results/ and the defining module."""
    for dirpath, dirnames, filenames in os.walk(SIM):
        dirnames[:] = sorted(d for d in dirnames if d != "results" and not d.startswith("."))
        for name in sorted(filenames):
            if not name.endswith(".py") or name.startswith("test_"):
                continue
            p = Path(dirpath) / name
            if p == SIM / "pvt" / "pvt_sweep.py":
                continue
            yield p


def test_request_envelope_pdk_literals_are_defined_once():
    """No generator re-types the envelope's PDK dict or the `cap_mim` section suffix.

    The two patterns are the issue's own evidence greps (13 and 11 hits on
    main).  A new generator must ``dict(PDK_MODELS)`` / ``process_sections()``
    from sim/pvt/pvt_sweep.py instead, so a PDK or lib-path change stays a
    one-line edit.
    """
    offenders = []
    for p in _generators():
        text = p.read_text()
        if INLINE_MODELS.search(text) or INLINE_SECTIONS.search(text):
            offenders.append(p.relative_to(SIM.parent).as_posix())
    assert offenders == [], (
        f"inline PDK models / section-suffix literal(s) in {offenders}; use "
        f"pvt_sweep.PDK_MODELS and pvt_sweep.process_sections(name) (#526)")


# ---------------------------------------------------------------------------
# schematic_dut_lines (#529)
# ---------------------------------------------------------------------------

def test_schematic_dut_lines_bounds_and_host_path_strip(tmp_path):
    """Starts at the `rcosc_top.sym` expansion marker, stops before `.end`, and
    drops the `** sym_path:` / `** sch_path:` host-path comments (the
    pre-marker one is outside the block; the in-block ones are stripped)."""
    src = tmp_path / "pvt_tb.spice"
    src.write_text(FAKE_NETLIST)
    assert pvt_sweep.schematic_dut_lines(src) == [
        "* expanding   symbol:  rcosc_top.sym # of pins=11",
        ".subckt rcosc_top vdd vss clk t0 t1 t2 t3 t4 t5 t6 t7",
        "XR0 c1 c2 vss ppolyf_u_1k r_width=2u r_length=0.7482u m=1",
        ".ends",
        "* expanding   symbol:  rcosc_bias.sym # of pins=6",
        ".subckt rcosc_bias vdd vss vh vl ibias pb",
        ".ends",
    ]


def test_schematic_dut_lines_matches_the_former_inline_slicer_on_the_real_netlist():
    """The verbatim four-line slicer the six generators used to inline (issue
    #529, "Why It's Bloat"), kept here as the reference: the shared helper
    must return exactly the bytes every committed bench was generated from."""
    text = pvt_sweep.NETLIST.read_text().splitlines()
    start = next(i for i, l in enumerate(text) if "expanding" in l and "rcosc_top.sym" in l)
    end = next(i for i, l in enumerate(text) if l.strip() == ".end")
    reference = [l for l in text[start:end] if not l.startswith(HOST_PATH_PREFIXES)]
    assert reference, "design/netlist/pvt_tb.spice no longer embeds the rcosc_top DUT"
    assert pvt_sweep.schematic_dut_lines() == reference
    assert pvt_sweep.schematic_dut_lines(pvt_sweep.NETLIST) == reference
    assert reference[0].startswith("* expanding") and "rcosc_top.sym" in reference[0]
    assert any(l.lower().startswith(".subckt rcosc_top ") for l in reference)
    assert reference[-1] == ""  # xschem's blank separator before `.end` is kept
    assert [l for l in reference if l.strip()][-1] == ".ends"
    assert not [l for l in reference if l.startswith(HOST_PATH_PREFIXES)]


def test_schematic_dut_lines_returns_a_fresh_list_per_call():
    """The klt-pex pin-order wrapper and the row-5 probe taps patch their copy
    in place; no two callers may alias one another (issue #529, step 2)."""
    a, b = pvt_sweep.schematic_dut_lines(), pvt_sweep.schematic_dut_lines()
    assert a == b and a is not b
    a[0] = "mutated"
    a.append("mutated")
    assert b[0] != "mutated" and "mutated" not in b
    assert pvt_sweep.schematic_dut_lines() == b


def test_schematic_dut_lines_missing_markers_raise_value_error(tmp_path):
    src = tmp_path / "pvt_tb.spice"
    src.write_text(FAKE_NETLIST.replace("rcosc_top.sym", "other_top.sym"))
    with pytest.raises(ValueError, match="expanding.*rcosc_top\\.sym"):
        pvt_sweep.schematic_dut_lines(src)
    src.write_text(FAKE_NETLIST.replace("\n.end\n", "\n"))
    with pytest.raises(ValueError, match="\\.end"):
        pvt_sweep.schematic_dut_lines(src)


def test_schematic_dut_slicer_is_defined_once():
    """No generator re-types the xschem DUT slicer's sentinels (issue #529).

    The pattern is the start marker and the host-path strip rule the six
    former inline copies hardcoded.  A new generator must call
    ``pvt_sweep.schematic_dut_lines(src)`` instead, so an xschem netlist-format
    change stays a one-line edit.
    """
    offenders = []
    for p in _generators():
        if INLINE_DUT_SENTINELS.search(p.read_text()):
            offenders.append(p.relative_to(SIM.parent).as_posix())
    assert offenders == [], (
        f"inline rcosc_top.sym / sym_path slicer literal(s) in {offenders}; use "
        f"pvt_sweep.schematic_dut_lines(src) (#529)")
