"""Offline tests for sim/_request_builder.py, the one `klt sim` request skeleton (#542).

``build_request`` replaces the request dict ~20 generators under sim/ each
typed by hand around their own corners / analysis / measurements.  These tests
pin the contract the committed ``request_*.json`` files depend on -- the key
order is their byte order, since every generator writes
``json.dumps(request, indent=2)`` -- and guard against the pre-#542 state,
where each generator re-typed ``engine`` / ``netlist_source`` / ``models`` /
``batch.capacity_wait_s`` / the ``options`` block.

Run:  python3 -I -m pytest -p no:cacheprovider sim/test_request_builder.py
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parent   # this file lives in sim/
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "pvt"))
import _request_builder as rb  # noqa: E402
import pvt_sweep  # noqa: E402

CORNERS = {"process": [{"name": "tt", "sections": pvt_sweep.process_sections("tt")}], "temperature_c": [27.0]}
ANALYSIS = {"kind": "tran", "args": "200p 1200n"}
MEAS = [{"name": "fosc", "spice": ".meas tran fosc PARAM='20/(tb-ta)'", "unit": "Hz"}]

# The re-typed skeleton, as source text: the issue's own evidence greps
# (`"ngspice_init"` in 19 files, `"netlist_source"` in every generator) plus
# the capacity-wait block.  Nothing but the builder may spell one of these.
LITERALS = (
    ("netlist_source key", re.compile(r'"netlist_source"\s*:')),
    ("ngspice_init", re.compile(r'"ngspice_init"')),
    ("batch capacity wait", re.compile(r'"batch"\s*:\s*\{\s*"capacity_wait_s"')),
)


def _canonical(**over):
    kw = dict(netlist_source="extracted", corners=CORNERS, analysis=ANALYSIS, measurements=MEAS,
              capacity_wait_s=600, timeout_s=1800)
    return rb.build_request("tb_x.spice", **(kw | over))


def test_canonical_shape_is_the_former_inline_skeleton():
    """Key for key, in order, the dict the generators used to type by hand."""
    req = _canonical()
    reference = {
        "netlist": "tb_x.spice",
        "engine": "ngspice",
        "netlist_source": "extracted",
        "models": {"pdk": "gf180mcuC", "lib": "libs.tech/ngspice/sm141064.ngspice"},
        "corners": CORNERS,
        "analysis": ANALYSIS,
        "measurements": MEAS,
        "batch": {"capacity_wait_s": 600},
        "options": {"timeout_s": 1800, "keep_artifacts": True, "ngspice_init": ["set measureprec=8"]},
    }
    assert req == reference
    assert list(req) == list(reference)
    assert list(req["options"]) == ["timeout_s", "keep_artifacts", "ngspice_init"]
    # the bytes a generator writes: the committed request files' shape
    assert json.dumps(req, indent=2) == json.dumps(reference, indent=2)


def test_models_come_from_pvt_sweep():
    """The PDK / model selection has one definition (#526); the builder copies it."""
    req = _canonical()
    assert req["models"] == pvt_sweep.PDK_MODELS == {"pdk": "gf180mcuC", "lib": "libs.tech/ngspice/sm141064.ngspice"}


def test_none_arguments_leave_their_key_out():
    """A generator that computes analysis / measurements later attaches them in
    its own key position; a single-corner local request carries no batch block."""
    req = _canonical(analysis=None, measurements=None, capacity_wait_s=None)
    assert list(req) == ["netlist", "engine", "netlist_source", "models", "corners", "options"]
    req["measurements"] = MEAS
    req["analysis"] = ANALYSIS
    assert list(req)[-2:] == ["measurements", "analysis"]
    # sim/row2-trimsize/gen_pricing.py: analysis in, measurements appended after options
    req = _canonical(measurements=None)
    req["measurements"] = MEAS
    assert list(req) == ["netlist", "engine", "netlist_source", "models", "corners", "analysis", "batch", "options",
                         "measurements"]


def test_waveforms_adds_the_pair_before_ngspice_init():
    req = _canonical(waveforms=True)
    assert req["options"] == {"timeout_s": 1800, "keep_artifacts": True, "waveforms": True,
                              "save_mode": "netlist", "ngspice_init": ["set measureprec=8"]}
    assert list(req["options"]) == ["timeout_s", "keep_artifacts", "waveforms", "save_mode", "ngspice_init"]


def test_monte_carlo_shape_no_ngspice_init():
    """sim/mc/gen_campaign.py: keep_artifacts off and no ngspice_init line."""
    req = _canonical(keep_artifacts=False, measureprec=False, timeout_s=120, capacity_wait_s=1200)
    assert req["options"] == {"timeout_s": 120, "keep_artifacts": False}
    assert req["batch"] == {"capacity_wait_s": 1200}


def test_backend_pin_sits_between_measurements_and_batch():
    """sim/trim-dense/prepare.py's request-level `backend` pin."""
    req = _canonical(backend="batch")
    assert list(req) == ["netlist", "engine", "netlist_source", "models", "corners", "analysis", "measurements",
                         "backend", "batch", "options"]
    assert req["backend"] == "batch"


def test_per_call_objects_are_fresh():
    """No two requests may alias one another (#526, "Fresh dicts per call")."""
    a, b = _canonical(), _canonical()
    assert a == b
    assert a["models"] is not b["models"] and a["batch"] is not b["batch"] and a["options"] is not b["options"]
    a["models"]["pdk_root"] = "/host/pdk"        # sim/recentre/gen_requests.py --pdk-root
    a["options"]["ngspice_init"].append("mutated")
    a["batch"]["capacity_wait_s"] = 0
    assert b["models"] == pvt_sweep.PDK_MODELS
    assert b["options"]["ngspice_init"] == ["set measureprec=8"]
    assert b["batch"] == {"capacity_wait_s": 600}
    assert pvt_sweep.PDK_MODELS == {"pdk": "gf180mcuC", "lib": "libs.tech/ngspice/sm141064.ngspice"}


def test_per_generator_values_have_no_default():
    """netlist_source, corners, timeout_s and capacity_wait_s must be stated at
    every call site, so no request value changes silently (issue #542, step 1)."""
    with pytest.raises(TypeError):
        rb.build_request("tb_x.spice")
    with pytest.raises(TypeError):
        rb.build_request("tb_x.spice", netlist_source="extracted", corners=CORNERS, capacity_wait_s=600)
    with pytest.raises(TypeError):
        rb.build_request("tb_x.spice", netlist_source="extracted", corners=CORNERS, timeout_s=1800)
    with pytest.raises(TypeError):
        rb.build_request("tb_x.spice", corners=CORNERS, capacity_wait_s=600, timeout_s=1800)


def test_import_executes_no_pvt_sweep():
    """Like sim/trim-dense/prepare.py (#527), importing the builder runs no
    campaign driver; pvt_sweep is loaded on the first build_request() call."""
    probe = subprocess.run(
        [sys.executable, "-I", "-c",
         f"import sys; sys.path.insert(0, {str(SIM)!r}); import _request_builder; "
         "assert 'pvt_sweep' not in sys.modules; "
         "r = _request_builder.build_request('tb.spice', netlist_source='extracted', corners={}, "
         "capacity_wait_s=600, timeout_s=1800); "
         "assert 'pvt_sweep' in sys.modules and r['models'] == sys.modules['pvt_sweep'].PDK_MODELS"],
        capture_output=True, text=True)
    assert probe.returncode == 0, probe.stderr


def _generators():
    """Every non-test sim/ .py outside committed results/ and the defining module."""
    for dirpath, dirnames, filenames in os.walk(SIM):
        dirnames[:] = sorted(d for d in dirnames if d != "results" and not d.startswith("."))
        for name in sorted(filenames):
            if not name.endswith(".py") or name.startswith("test_"):
                continue
            p = Path(dirpath) / name
            if p == SIM / "_request_builder.py":
                continue
            yield p


def test_request_skeleton_is_defined_once():
    """No generator re-types the envelope: engine / netlist_source / models /
    batch.capacity_wait_s / options come from build_request, so a request-schema
    change (e.g. the capacity-wait default the host rules mandate) is a one-line
    edit.  The patterns are the issue's own evidence greps; nothing is
    allow-listed except the builder itself.
    """
    offenders = []
    for p in _generators():
        text = p.read_text()
        hits = [what for what, pattern in LITERALS if pattern.search(text)]
        if hits:
            offenders.append(f"{p.relative_to(SIM.parent).as_posix()} ({', '.join(hits)})")
    assert offenders == [], (
        f"inline request-skeleton literal(s) in {offenders}; use _request_builder.build_request (#542)")
