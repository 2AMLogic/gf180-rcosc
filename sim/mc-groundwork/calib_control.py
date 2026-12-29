#!/usr/bin/env python3
"""Shared per-die trim-calibration `.control` builder (issue #548).

The DR-0019 section 2 calibration both Monte Carlo generators run inside ONE
ngspice session per sample, so every probe sees the same mismatch draw: a
bisection over the 8-bit trim code for the frequency nearest TARGET_HZ, then
the chosen code held and re-measured.  sim/mc-groundwork/gen_bench.py (issue
#77) and sim/mc/gen_campaign.py (issue #202) both build their body `.control`
from these functions.  Pure text: no simulator, no PDK, nothing written; the
generated benches are pinned byte for byte by the two test_gen_*.py files.

sim/row4-calibrated-iq/gen.py (issue #652) builds the same search around its
own probe, which also reads the supply-charge integrator: the code a die's
running current is graded at is found by the search the campaign runs.  Its
benches are pinned by sim/row4-calibrated-iq/test_gen.py.
"""
TARGET_HZ = 48.0e6  # the ratified 48.000 MHz
TSTEP = "200p"  # transient step; 1200 ns covers the 20 edges (5..25) the probe times


def set_code(var: str, vexpr: str) -> list[str]:
    """control lines that drive VT0..VT7 from the integer vector `var`, bit i at `vexpr` V."""
    out = []
    for i in range(8):
        out.append(f"  let vb = {vexpr} * (floor({var} / {1 << i}) - 2 * floor({var} / {1 << (i + 1)}))")
        out.append(f"  alter vt{i} = $&vb")
    return out


def probe(var: str, dest: str, temp: float | None, vdd: float, tstep: str = TSTEP) -> list[str]:
    """one transient with the trim word `var`; its frequency (edges 5..25) into `dest`.

    `temp` given: the solve runs at (`temp` C, `vdd` V) -- `option temp` and
    `alter vdd` come first (the campaign's held conditions).  None: the bench's
    own bias stands (the groundwork bench's single calibration point, set by the
    request corner and the VDD source).
    """
    mid = vdd / 2
    head = [] if temp is None else [f"  option temp = {temp:g}", f"  alter vdd = {vdd:g}"]
    return head + set_code(var, f"{vdd:g}") + [
        f"  tran {tstep} 1200n",
        f"  meas tran ta when v(clk)={mid:.4f} rise=5",
        f"  meas tran tb when v(clk)={mid:.4f} rise=25",
        "  let fq = 20 / (tb - ta)",
        "  set fq_s = $&fq",
        "  setplot $sp",
        f"  let {dest} = $fq_s",
    ]


def calibration_search(temp: float | None, vdd: float, tstep: str = TSTEP,
                       head_line: str | None = None, trial: list[str] | None = None) -> list[str]:
    """open the body `.control` and bisect the 8-bit code for the frequency nearest TARGET_HZ.

    Leaves `csel` (the chosen code; the virtual -1 / 256 when the search ran off a
    rail) and `fsel` (its search frequency) in the search plot for the caller's
    held-code re-run and harvested variables; the caller closes the block.
    `head_line`, if given, is one more line inside the block, before the search
    plot is created: a netlist comment, or a further `set`.
    `trial`, if given, is the caller's own probe of the trial code, run in place
    of `probe`: control lines that solve at the code in `mid` and leave its
    frequency in `fm` in the search plot.  `temp`, `vdd` and `tstep` describe
    the default probe only and are not read when `trial` is given.
    """
    head = [".control", "set noaskquit", "set measureprec=8"]
    if head_line is not None:
        head.append(head_line)
    return head + [
        "setplot new",
        "set sp = $curplot",
        f"let tgt = {TARGET_HZ:g}",
        "let lo = -1",
        "let hi = 256",
        "let flo = -1e12",
        "let fhi = 1e12",
        "while hi - lo > 1",
        "  let mid = floor((lo + hi) / 2)",
    ] + (probe("mid", "fm", temp, vdd, tstep) if trial is None else trial) + [
        "  if fm < tgt",
        "    let lo = mid",
        "    let flo = fm",
        "  else",
        "    let hi = mid",
        "    let fhi = fm",
        "  end",
        "end",
        "if abs(flo - tgt) <= abs(fhi - tgt)",
        "  let csel = lo",
        "  let fsel = flo",
        "else",
        "  let csel = hi",
        "  let fsel = fhi",
        "end",
    ]
