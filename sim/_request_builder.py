"""Shared `klt sim` request builder for the offline request generators (#542).

Every generator under sim/ hand-typed the same request skeleton around its own
``corners`` / ``analysis`` / ``measurements``: ``engine``, ``netlist_source``,
the PDK model dict (``pvt_sweep.PDK_MODELS``, #526), ``batch.capacity_wait_s``
and the ``options`` block.  ``build_request`` is the one definition of that
skeleton.  The per-generator values -- netlist source, corners, analysis,
measurements, timeout, capacity wait -- stay explicit arguments at every call
site, so no request value changes silently.

Key order is part of the contract: every generator writes
``json.dumps(request, indent=2)``, so the order here is the committed
``request_*.json`` files' byte order and regenerating must reproduce it.  An
argument left as ``None`` leaves its key out, so a generator that computes
``analysis`` / ``measurements`` later attaches them in its own key position.

Standard library only.  ``pvt_sweep`` is loaded on first use through the shared
path-based loader, never at import, and the model dict / ``ngspice_init`` list
are fresh objects per call so no two requests alias one another.
"""
from __future__ import annotations

from pathlib import Path

from _module_loader import load_module

_PVT_SWEEP = Path(__file__).resolve().parent / "pvt" / "pvt_sweep.py"
ENGINE = "ngspice"
MEASUREPREC_INIT = "set measureprec=8"


def _models() -> dict:
    """Fresh copy of ``pvt_sweep.PDK_MODELS``, the one PDK / model selection (#526)."""
    return dict(load_module("pvt_sweep", _PVT_SWEEP, reuse=True).PDK_MODELS)


def build_request(netlist: str, *, netlist_source: str, corners: dict, capacity_wait_s, timeout_s,
                  analysis=None, measurements=None, keep_artifacts: bool = True,
                  waveforms: bool = False, measureprec: bool = True, backend: str | None = None) -> dict:
    """One `klt sim` request envelope in the committed key order.

    ``netlist_source``: ``"schematic"`` or ``"extracted"``.  ``corners``: the
    caller's axis dict, passed through.  ``capacity_wait_s``:
    ``batch.capacity_wait_s``; ``None`` leaves the whole ``batch`` block out (a
    single-corner request `klt sim` keeps local).  ``timeout_s``:
    ``options.timeout_s``.  ``analysis`` / ``measurements``: ``None`` omits the
    key.  ``waveforms`` adds the ``waveforms: True`` / ``save_mode: "netlist"``
    pair; ``measureprec`` the ``ngspice_init: ["set measureprec=8"]`` line;
    ``backend`` is the request-level backend pin, placed before ``batch``.
    """
    req = {
        "netlist": netlist,
        "engine": ENGINE,
        "netlist_source": netlist_source,
        "models": _models(),
        "corners": corners,
    }
    if analysis is not None:
        req["analysis"] = analysis
    if measurements is not None:
        req["measurements"] = measurements
    if backend is not None:
        req["backend"] = backend
    if capacity_wait_s is not None:
        req["batch"] = {"capacity_wait_s": capacity_wait_s}
    options = {"timeout_s": timeout_s, "keep_artifacts": keep_artifacts}
    if waveforms:
        options["waveforms"] = True
        options["save_mode"] = "netlist"
    if measureprec:
        options["ngspice_init"] = [MEASUREPREC_INIT]
    req["options"] = options
    return req
