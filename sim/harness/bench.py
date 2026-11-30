"""Shared SPICE bench boilerplate and extracted-DUT probe-tap helper (issue #531).

Consolidates the verbatim nominal-statistics ``.param`` card (``STAT_PARAMS``),
the 8-bit static DC trim-pin voltage-source cards (``trim_pin_sources``), and
the flat-extracted-DUT 1 mOhm probe-tap insertion (``probe_taps``) shared across
``sim/`` request generators.  Stdlib only; launches nothing.
"""

from __future__ import annotations

from collections.abc import Iterable

TRIM_BITS = 8
STAT_PARAMS = ".param sw_stat_global=0 sw_stat_mismatch=0 mc_skew=3 res_mc_skew=3 cap_mc_skew=3 fnoicor=0"
EXTRACTED_SUBCKT = ".SUBCKT rcosc_top vdd vss clk t0 t1 t2 t3 t4 t5 t6 t7"


def trim_pin_sources(code: int, vdd: float) -> list[str]:
    """Fresh ``VT0``..``VT7`` DC source cards driving ``t0``..``t7`` for 8-bit ``code`` at ``vdd`` V."""
    if (
        isinstance(code, bool)
        or not isinstance(code, int)
        or not 0 <= code < (1 << TRIM_BITS)
    ):
        raise ValueError(f"8-bit trim code out of range: {code!r}")
    return [f"VT{i} t{i} 0 DC {vdd * ((code >> i) & 1):g}" for i in range(TRIM_BITS)]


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
