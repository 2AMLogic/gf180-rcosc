"""Shared SPICE bench boilerplate and extracted-DUT probe-tap helper (issue #531).

Consolidates the verbatim nominal-statistics ``.param`` card (``STAT_PARAMS``),
the 8-bit static DC trim-pin voltage-source cards (``trim_pin_sources``), and
the flat-extracted-DUT 1 mOhm probe-tap insertion (``probe_taps``) shared across
``sim/`` request generators, plus the total supply-current integrator bench text
(``INTEG_LINES``) and its ``q_a`` / ``q_b`` / ``iq_run`` measurement entries
(``iq_run_measurements``, issue #573), plus the rising-edge / frequency
measurement triple (``fosc_meas``, issues #578, #698), the startup ramp
deck (``startup_bench``) with its duration ``STARTUP_RAMP_NS`` (issue #715),
and the trim-code sweep deck (``trim_sweep_bench``) with its ``.param code``
bit decode (``bit_decode_params``) and the ``VT<i>`` cards the decoded bits
drive (``trim_pin_param_sources``, issue #727).
Stdlib only; launches nothing.
"""

from __future__ import annotations

from collections.abc import Iterable

TRIM_BITS = 8
STARTUP_RAMP_NS = 1000  # 0 -> VDD supply ramp of the startup bench, also reported by its reporters
STAT_PARAMS = ".param sw_stat_global=0 sw_stat_mismatch=0 mc_skew=3 res_mc_skew=3 cap_mc_skew=3 fnoicor=0"
# Both post-layout PVT benches connect the DUT's VSS port to node 0.
PVT_SUBSTRATE_MODEL = "ideal-vsubs-to-vss"
PVT_SUBSTRATE_RETURN = (
    f"* Substrate model for the drawn P+ ties: {PVT_SUBSTRATE_MODEL} (VSS is node 0).\n"
    ".global vsubs\n"
    "Vsubstrate_return vsubs 0 0"
)
EXTRACTED_SUBCKT = ".SUBCKT rcosc_top vdd vss clk t0 t1 t2 t3 t4 t5 t6 t7"
INTEG_LINES = (
    "* supply-current integrator (analysis only): v(qint) = integral of -i(VDD) dt / 1 nF\n"
    "Bint 0 qint I=-i(VDD)\nCint qint 0 1n\nRint qint 0 1e15\n.ic v(qint)=0\n"
)


def vdd_tag(vdd: float) -> str:
    """Format a supply voltage in tenths of a volt for filenames (e.g. 3.3 V gives v33)."""
    return f"v{int(round(vdd * 10)):02d}"


def trim_pin_sources(code: int, vdd: float) -> list[str]:
    """Fresh ``VT0``..``VT7`` DC source cards driving ``t0``..``t7`` for 8-bit ``code`` at ``vdd`` V."""
    if (
        isinstance(code, bool)
        or not isinstance(code, int)
        or not 0 <= code < (1 << TRIM_BITS)
    ):
        raise ValueError(f"8-bit trim code out of range: {code!r}")
    return [f"VT{i} t{i} 0 DC {vdd * ((code >> i) & 1):g}" for i in range(TRIM_BITS)]


def bit_decode_params() -> list[str]:
    """Fresh ``.param b0``..``b7`` cards decoding the 8 trim bits from the top-level ``.param code``."""
    high = [f".param b{i}=floor(code/{1 << i})-2*floor(code/{1 << (i + 1)})" for i in range(1, TRIM_BITS)]
    return [".param b0=code-2*floor(code/2)", *high]


def trim_pin_param_sources(vdd: float) -> list[str]:
    """Fresh ``VT0``..``VT7`` cards driving ``t0``..``t7`` from the decoded bits ``b0``..``b7`` at ``vdd`` V."""
    return [f"VT{i} t{i} 0 DC {{{vdd:g}*b{i}}}" for i in range(TRIM_BITS)]


def trim_sweep_bench(vdd: float, *, dut: str, header: str, substrate_return: bool) -> str:
    """Trim-code sweep deck: the trim pins follow the top-level ``.param code`` at ``vdd`` V.

    A ``corners.params`` axis on ``code`` re-drives ``t0``..``t7`` as the static
    ``trim_pin_sources`` cards would.  ``dut`` is the ``.include`` path and
    ``header`` the caller's complete first comment line.  ``substrate_return``
    has no default: pass True when ``dut`` is a raw extraction, so the bench
    emits ``PVT_SUBSTRATE_RETURN``, and False when ``dut`` already carries it.
    """
    lines = [
        header,
        STAT_PARAMS,
        ".param code=0",
        *bit_decode_params(),
        f'.include "{dut}"',
        "XXDUT vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7 rcosc_top",
        *([PVT_SUBSTRATE_RETURN] if substrate_return else []),
        f"VDD vdd 0 DC {vdd:g}",
        *trim_pin_param_sources(vdd),
    ]
    return "\n".join(lines) + "\n"


def startup_bench(vdd: float, code: int, *, dut: str, title: str, generator: str) -> str:
    """Startup deck: VDD and the set trim pins ramp 0 -> ``vdd`` in ``STARTUP_RAMP_NS``.

    Clear trim pins are held at DC 0.  ``dut`` is the included netlist's name;
    ``title`` and ``generator`` are the caller's parts of the header comment.
    """
    r = STARTUP_RAMP_NS
    ramp = f"PWL(0 0 {r}n {vdd:g})"
    lines = [
        f"* {title}, VDD ramp 0->{vdd:g} V in {r} ns, trim 0x{code:02X} ({generator})",
        STAT_PARAMS,
        f'.include "{dut}"',
        "XXDUT vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7 rcosc_top",
        f"VDD vdd 0 {ramp}",
        *(f"VT{i} t{i} 0 {ramp if (code >> i) & 1 else 'DC 0'}" for i in range(TRIM_BITS)),
        ".save v(clk) v(vdd)",
    ]
    return "\n".join(lines) + "\n"


def probe_taps(text: str, probes: Iterable[tuple[str, str]], note: str) -> str:
    """Append analysis-only 1 mOhm probe taps ``(pin, net)`` to a flat extracted ``rcosc_top`` subcircuit."""
    pairs = [(pin, net) for pin, net in probes]
    if text.count(EXTRACTED_SUBCKT) != 1 or text.count(".ENDS") != 1:
        raise ValueError(
            "probe_taps requires exactly one extracted rcosc_top .SUBCKT header and one .ENDS"
        )
    suffix = " " + " ".join(pin for pin, _ in pairs) if pairs else ""
    text = text.replace(EXTRACTED_SUBCKT, EXTRACTED_SUBCKT + suffix)
    taps = "".join(f"R{pin} {pin} {net} 1m\n" for pin, net in pairs)
    head, tail = text.split(".ENDS", 1)
    return f"{head}* probe taps (analysis only; {note})\n{taps}.ENDS{tail}"


def fosc_meas(vdd: float, *, ta: str = "f_ta", tb: str = "f_tb",
              skip_edges: int = 5, periods: int = 20) -> list[dict]:
    """Return fresh entries: the times of rising clk edges ``skip_edges`` and
    ``skip_edges + periods`` at half VDD, named ``ta`` / ``tb``, then ``fosc``
    over the ``periods`` cycles between them."""
    if len({ta.lower(), tb.lower(), "fosc"}) != 3:
        raise ValueError(f"ngspice measurement names must be distinct ignoring case: {ta!r}, {tb!r}, 'fosc'")
    mid = vdd / 2
    first, last = skip_edges, skip_edges + periods
    return [
        {"name": ta, "spice": f".meas tran {ta} WHEN v(clk)={mid:.4f} RISE={first}", "unit": "s"},
        {"name": tb, "spice": f".meas tran {tb} WHEN v(clk)={mid:.4f} RISE={last}", "unit": "s"},
        {"name": "fosc", "spice": f".meas tran fosc PARAM='{periods}/({tb}-{ta})'", "unit": "Hz"},
    ]


def iq_run_measurements(vdd: float) -> list[dict]:
    """Fresh ``q_a`` / ``q_b`` / ``iq_run`` entries of the DR-0009 running-Iq
    window at ``vdd`` V.

    ``q_a`` / ``q_b`` read ``v(qint)`` -- the charge drawn from VDD, in nC, on
    the 1 nF capacitor of ``INTEG_LINES`` -- at clk rising edges 5 and 25;
    ``iq_run`` is the charge gained between them over their time difference
    (positive = current drawn from VDD).  klt sim emits every .meas at deck
    level, so neither ``FROM='f_ta'`` nor an AVG with TRIG/TARG works: the
    request needs the ``f_ta`` / ``f_tb`` edge times ahead of these, and the
    ``*1n`` here is that same capacitor.
    """
    m = vdd / 2
    return [
        {"name": "q_a",
         "spice": f".meas tran q_a FIND v(qint) WHEN v(clk)={m:.4f} RISE=5",
         "unit": "V"},
        {"name": "q_b",
         "spice": f".meas tran q_b FIND v(qint) WHEN v(clk)={m:.4f} RISE=25",
         "unit": "V"},
        {"name": "iq_run",
         "spice": ".meas tran iq_run PARAM='(q_b-q_a)*1n/(f_tb-f_ta)'",
         "unit": "A"},
    ]
