"""Offline tests and defined-once guards for sim/harness/bench.py (issues #531, #573, #578, #698, #727).

``STAT_PARAMS``, ``trim_pin_sources(code, vdd)`` and ``probe_taps(text, probes,
note)`` consolidate the verbatim SPICE bench header, 8-bit DC trim-pin driver
cards, and flat-extracted-DUT 1 mOhm probe-tap insertion across ``sim/`` request
generators.  ``INTEG_LINES`` and ``iq_run_measurements(vdd)`` consolidate the
DR-0009 running-Iq supply-current integrator bench and its ``q_a`` / ``q_b`` /
``iq_run`` entries.  ``fosc_meas(vdd)`` consolidates the rising-edge / frequency
measurement triple, under the caller's timestamp names and cycle window.
``trim_sweep_bench`` consolidates the ``.param code`` trim-sweep deck, its bit
decode (``bit_decode_params``) and ``VT<i>`` cards (``trim_pin_param_sources``).
Simulator- and PDK-free.
"""

from __future__ import annotations

import os
import re
import subprocess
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
INLINE_INTEGRATOR = re.compile(r"Bint 0 qint I=-i\(VDD\)")
INLINE_IQ_RUN_ENTRIES = re.compile(r"q_a FIND v\(qint\)|iq_run PARAM='\(q_b-q_a\)")
INLINE_FOSC = re.compile(r"fosc PARAM='(?:\d+|\{[^}]*\})/\(\w+-\w+\)'")
INLINE_VDD_TAG = re.compile(r"int\(round\(vdd\s*\*\s*10\)\)")
INLINE_BIT_DECODE = re.compile(r"floor\(code/")
INLINE_TRIM_PARAM_LOOP = re.compile(r"VT\{i\} t\{i\} 0 DC \{\{\{")
INLINE_TRIM_SWEEP_DECK = re.compile(r"\.param code=0")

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


@pytest.mark.parametrize(
    ("vdd", "expected"),
    [
        (3.0, "v30"),
        (3.3, "v33"),
        (3.6, "v36"),
        (0.5, "v05"),
        (3.25, "v32"),
        (3.75, "v38"),
    ],
)
def test_vdd_tag(vdd, expected):
    assert bench.vdd_tag(vdd) == expected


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


def test_bit_decode_params_exact_cards_and_fresh_list():
    cards = bench.bit_decode_params()
    assert cards == [
        ".param b0=code-2*floor(code/2)",
        ".param b1=floor(code/2)-2*floor(code/4)",
        ".param b2=floor(code/4)-2*floor(code/8)",
        ".param b3=floor(code/8)-2*floor(code/16)",
        ".param b4=floor(code/16)-2*floor(code/32)",
        ".param b5=floor(code/32)-2*floor(code/64)",
        ".param b6=floor(code/64)-2*floor(code/128)",
        ".param b7=floor(code/128)-2*floor(code/256)",
    ]
    cards.append("mutated")
    assert len(bench.bit_decode_params()) == 8


def test_trim_pin_param_sources_read_the_decoded_bits():
    assert bench.trim_pin_param_sources(3.3) == [f"VT{i} t{i} 0 DC {{3.3*b{i}}}" for i in range(8)]
    assert bench.trim_pin_param_sources(3.0)[7] == "VT7 t7 0 DC {3*b7}"
    a = bench.trim_pin_param_sources(3.6)
    a.append("mutated")
    assert len(bench.trim_pin_param_sources(3.6)) == 8


def test_trim_sweep_bench_emits_the_substrate_return_only_when_asked():
    bare = bench.trim_sweep_bench(3.3, dut="dut.spice", header="* sweep header", substrate_return=False)
    assert bare == "\n".join([
        "* sweep header",
        bench.STAT_PARAMS,
        ".param code=0",
        *bench.bit_decode_params(),
        '.include "dut.spice"',
        "XXDUT vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7 rcosc_top",
        "VDD vdd 0 DC 3.3",
        *bench.trim_pin_param_sources(3.3),
    ]) + "\n"
    assert "vsubs" not in bare
    tied = bench.trim_sweep_bench(3.3, dut="dut.spice", header="* sweep header", substrate_return=True)
    assert tied.count(bench.PVT_SUBSTRATE_RETURN) == 1 and tied.count("Vsubstrate_return") == 1
    # the return sits between the DUT instance and the supply; no other card moves
    assert tied.replace(bench.PVT_SUBSTRATE_RETURN + "\n", "") == bare
    assert tied.index("XXDUT ") < tied.index(bench.PVT_SUBSTRATE_RETURN) < tied.index("VDD vdd 0 DC")


def test_trim_sweep_bench_has_no_default_substrate_choice():
    with pytest.raises(TypeError, match="substrate_return"):
        bench.trim_sweep_bench(3.3, dut="dut.spice", header="* sweep header")  # type: ignore[call-arg]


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


def test_fosc_meas_returns_fresh_entries():
    first = bench.fosc_meas(3.3)
    second = bench.fosc_meas(3.3)
    assert second == [
        {"name": "f_ta", "spice": ".meas tran f_ta WHEN v(clk)=1.6500 RISE=5", "unit": "s"},
        {"name": "f_tb", "spice": ".meas tran f_tb WHEN v(clk)=1.6500 RISE=25", "unit": "s"},
        {"name": "fosc", "spice": ".meas tran fosc PARAM='20/(f_tb-f_ta)'", "unit": "Hz"},
    ]
    assert first == second and first is not second
    assert all(a is not b for a, b in zip(first, second))


def test_fosc_meas_takes_keyword_names_and_window():
    """``ta`` / ``tb`` name the two edge-time entries; ``skip_edges`` and ``periods``
    move both rising edges and the frequency numerator together (#698)."""
    assert bench.fosc_meas(3.3, ta="ta", tb="tb") == [
        {"name": "ta", "spice": ".meas tran ta WHEN v(clk)=1.6500 RISE=5", "unit": "s"},
        {"name": "tb", "spice": ".meas tran tb WHEN v(clk)=1.6500 RISE=25", "unit": "s"},
        {"name": "fosc", "spice": ".meas tran fosc PARAM='20/(tb-ta)'", "unit": "Hz"},
    ]
    assert bench.fosc_meas(3.0, ta="ta", tb="tb", skip_edges=7, periods=13) == [
        {"name": "ta", "spice": ".meas tran ta WHEN v(clk)=1.5000 RISE=7", "unit": "s"},
        {"name": "tb", "spice": ".meas tran tb WHEN v(clk)=1.5000 RISE=20", "unit": "s"},
        {"name": "fosc", "spice": ".meas tran fosc PARAM='13/(tb-ta)'", "unit": "Hz"},
    ]
    assert [list(e) for e in bench.fosc_meas(3.3, ta="ta", tb="tb")] == [["name", "spice", "unit"]] * 3
    with pytest.raises(TypeError):
        bench.fosc_meas(3.3, "ta", "tb")


@pytest.mark.parametrize(("ta", "tb"), [
    ("ta", "ta"), ("fosc", "tb"), ("ta", "fosc"),
    ("TA", "ta"), ("FOSC", "tb"), ("ta", "fOsC"),
])
def test_fosc_meas_rejects_colliding_measurement_names(ta, tb):
    with pytest.raises(ValueError, match="distinct"):
        bench.fosc_meas(3.3, ta=ta, tb=tb)


def test_integ_lines_exact_value():
    assert bench.INTEG_LINES == (
        "* supply-current integrator (analysis only): v(qint) = integral of -i(VDD) dt / 1 nF\n"
        "Bint 0 qint I=-i(VDD)\nCint qint 0 1n\nRint qint 0 1e15\n.ic v(qint)=0\n"
    )


def test_iq_run_measurements_at_the_campaign_supplies():
    """The committed request JSON (json.dumps keeps insertion order) carries name, spice, unit."""
    for vdd, m in ((3.0, "1.5000"), (3.3, "1.6500"), (3.6, "1.8000")):
        ms = bench.iq_run_measurements(vdd)
        assert ms == [
            {"name": "q_a",
             "spice": f".meas tran q_a FIND v(qint) WHEN v(clk)={m} RISE=5",
             "unit": "V"},
            {"name": "q_b",
             "spice": f".meas tran q_b FIND v(qint) WHEN v(clk)={m} RISE=25",
             "unit": "V"},
            {"name": "iq_run",
             "spice": ".meas tran iq_run PARAM='(q_b-q_a)*1n/(f_tb-f_ta)'",
             "unit": "A"},
        ]
        assert [list(e) for e in ms] == [["name", "spice", "unit"]] * 3


def test_iq_run_measurements_return_fresh_entries():
    a = bench.iq_run_measurements(3.3)
    b = bench.iq_run_measurements(3.3)
    assert a == b and a is not b and all(x is not y for x, y in zip(a, b))
    a[0]["unit"] = "mutated"
    a.append("mutated")
    assert bench.iq_run_measurements(3.3) == b


def test_integ_lines_and_iq_run_measurements_agree_on_the_integrator_capacitor():
    cap = re.search(r"^Cint qint 0 (\S+)$", bench.INTEG_LINES, re.M).group(1)
    assert f"(q_b-q_a)*{cap}/(f_tb-f_ta)" in bench.iq_run_measurements(3.3)[2]["spice"]


def test_bench_boilerplate_and_probe_taps_are_defined_once():
    """Shared SPICE bench definitions belong in harness.bench."""
    checks = (
        ("STAT_PARAMS", INLINE_STAT_PARAMS),
        ("trim_pin_sources", INLINE_TRIM_DC_LOOP),
        ("probe_taps", INLINE_PROBE_TAPS),
        ("INTEG_LINES", INLINE_INTEGRATOR),
        ("iq_run_measurements", INLINE_IQ_RUN_ENTRIES),
        ("fosc_meas", INLINE_FOSC),
        ("vdd_tag", INLINE_VDD_TAG),
        ("bit_decode_params", INLINE_BIT_DECODE),
        ("trim_pin_param_sources", INLINE_TRIM_PARAM_LOOP),
        ("trim_sweep_bench", INLINE_TRIM_SWEEP_DECK),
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
        f"duplicated bench boilerplate in {offenders}; import the listed helpers from harness.bench"
    )


def test_row5_iq_generator_keeps_integ_lines_for_the_screen():
    """gen_row8_screen.py appends ``gi.INTEG_LINES`` to its held-code benches (issue
    #458): the row-5 Iq generator must keep re-exporting the shared integrator
    under that name."""
    code = (
        "import sys\n"
        "sys.path.insert(0, sys.argv[1] + '/row45-rerun')\n"
        "import gen_row8_screen as gs\n"
        "import gen_row5_iq_schematic as gi\n"
        "import harness.bench as hb\n"
        "assert gs.gi is gi and gi.INTEG_LINES is hb.INTEG_LINES\n"
    )
    res = subprocess.run(
        [sys.executable, "-I", "-c", code, str(SIM)],
        capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stderr
