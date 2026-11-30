"""Offline tests and defined-once guards for sim/harness/bench.py (issue #531).

``STAT_PARAMS``, ``trim_pin_sources(code, vdd)`` and ``probe_taps(text, probes,
note)`` consolidate the verbatim SPICE bench header, 8-bit DC trim-pin driver
cards, and flat-extracted-DUT 1 mOhm probe-tap insertion across ``sim/`` request
generators.  Simulator- and PDK-free.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SIM))

from harness import bench  # noqa: E402

DEFINING_MODULE = SIM / "harness" / "bench.py"

INLINE_STAT_PARAMS = re.compile(
    r"\.param sw_stat_global=0 sw_stat_mismatch=0 mc_skew=3 res_mc_skew=3 cap_mc_skew=3 fnoicor=0"
)
INLINE_TRIM_DC_LOOP = re.compile(
    r"VT\{i\} t\{i\} 0 DC \{vdd \* \(\([A-Za-z_][A-Za-z0-9_]* >> i\) & 1\):g\}"
)
INLINE_PROBE_TAPS = re.compile(
    r"\* probe taps \(analysis only;|R\{p\} \{p\} \{net\} 1m\\n"
)

FAKE_EXTRACTED_DUT = """\
* flat extracted DUT fixture
.SUBCKT rcosc_top vdd vss clk t0 t1 t2 t3 t4 t5 t6 t7
X$1 vdd vss rcosc_cell
.ENDS
"""


def _sim_sources():
    """Every non-test .py file under sim/ outside results/ and bench.py itself."""
    for dirpath, dirnames, filenames in os.walk(SIM):
        dirnames[:] = sorted(
            d for d in dirnames if d != "results" and not d.startswith(".")
        )
        for name in sorted(filenames):
            if not name.endswith(".py") or name.startswith("test_"):
                continue
            p = Path(dirpath) / name
            if p == DEFINING_MODULE:
                continue
            yield p


def test_stat_params_exact_value():
    assert bench.STAT_PARAMS == (
        ".param sw_stat_global=0 sw_stat_mismatch=0 mc_skew=3 res_mc_skew=3 cap_mc_skew=3 fnoicor=0"
    )


def test_trim_pin_sources_endpoints_and_bit_pattern():
    assert bench.trim_pin_sources(0x00, 3.3) == [f"VT{i} t{i} 0 DC 0" for i in range(8)]
    assert bench.trim_pin_sources(0xFF, 3.3) == [
        f"VT{i} t{i} 0 DC 3.3" for i in range(8)
    ]
    assert bench.trim_pin_sources(0xFF, 3.0) == [f"VT{i} t{i} 0 DC 3" for i in range(8)]
    # 0xA4 = 0b1010_0100 -> bits 2, 5, 7 high
    assert bench.trim_pin_sources(0xA4, 3.6) == [
        "VT0 t0 0 DC 0",
        "VT1 t1 0 DC 0",
        "VT2 t2 0 DC 3.6",
        "VT3 t3 0 DC 0",
        "VT4 t4 0 DC 0",
        "VT5 t5 0 DC 3.6",
        "VT6 t6 0 DC 0",
        "VT7 t7 0 DC 3.6",
    ]


def test_trim_pin_sources_returns_fresh_list_and_validates_code():
    a = bench.trim_pin_sources(0x55, 3.3)
    b = bench.trim_pin_sources(0x55, 3.3)
    assert a == b and a is not b
    a.append("mutated")
    assert len(b) == 8

    for bad in (-1, 256, 0x100, True, False, "0xA4"):
        with pytest.raises(ValueError, match="trim code"):
            bench.trim_pin_sources(bad, 3.3)  # type: ignore[arg-type]


def test_probe_taps_appends_pins_and_inserts_resistors_before_ends():
    # Pass a one-shot generator to verify single-pass iterables work too.
    probes = (pair for pair in [("pvc", r"\$26"), ("pvh", r"\$7"), ("pcmph", r"\$32")])
    out = bench.probe_taps(
        FAKE_EXTRACTED_DUT, probes, "row-8 t_cmp_h bench, issue #458"
    )
    assert out == (
        "* flat extracted DUT fixture\n"
        ".SUBCKT rcosc_top vdd vss clk t0 t1 t2 t3 t4 t5 t6 t7 pvc pvh pcmph\n"
        "X$1 vdd vss rcosc_cell\n"
        "* probe taps (analysis only; row-8 t_cmp_h bench, issue #458)\n"
        "Rpvc pvc \\$26 1m\n"
        "Rpvh pvh \\$7 1m\n"
        "Rpcmph pcmph \\$32 1m\n"
        ".ENDS\n"
    )


def test_probe_taps_rejects_missing_or_ambiguous_subckt_bounds():
    with pytest.raises(ValueError, match="rcosc_top"):
        bench.probe_taps("* no subckt\n.ENDS\n", [("p", "n")], "test")
    with pytest.raises(ValueError, match="\\.ENDS"):
        bench.probe_taps(
            FAKE_EXTRACTED_DUT.replace(".ENDS\n", ""), [("p", "n")], "test"
        )
    doubled_ends = FAKE_EXTRACTED_DUT + ".SUBCKT extra a\n.ENDS\n"
    with pytest.raises(ValueError, match="\\.ENDS"):
        bench.probe_taps(doubled_ends, [("p", "n")], "test")


def test_bench_boilerplate_and_probe_taps_are_defined_once():
    """No sim/ generator re-types STAT_PARAMS, the 8-bit DC trim loop, or probe_taps (#531)."""
    checks = (
        ("STAT_PARAMS", INLINE_STAT_PARAMS),
        ("trim_pin_sources", INLINE_TRIM_DC_LOOP),
        ("probe_taps", INLINE_PROBE_TAPS),
    )
    offenders = []
    for p in _sim_sources():
        text = p.read_text()
        hits = [label for label, pat in checks if pat.search(text)]
        if hits:
            offenders.append(
                f"{p.relative_to(SIM.parent).as_posix()} ({', '.join(hits)})"
            )
    assert offenders == [], (
        f"duplicated bench boilerplate in {offenders}; import STAT_PARAMS, "
        f"trim_pin_sources, probe_taps from harness.bench (#531)"
    )
