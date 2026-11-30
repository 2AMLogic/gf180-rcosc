"""Shared `klt sim` request-envelope helpers in sim/pvt/pvt_sweep.py (#526, #527).

``PDK_MODELS``, ``process_sections(name)`` and ``process_library_mapping(name)``
are the one definition every sim/ request generator uses for the envelope's
PDK / model selection, the per-corner model-library section list, and the
provenance manifest's record of that list.  These tests pin the contracts and
guard against the pre-#526 state, where each generator re-typed the literals.
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "pvt"))
import pvt_sweep  # noqa: E402

SIM = Path(__file__).resolve().parent   # this file lives in sim/
# The re-typed literals, as source text: #526's two evidence greps plus the
# spellings #527 found them missing (a module-level `MODELS = {…}` alias, the
# suffix appended to a *snapshot* of PROCESS_CORNERS, and the manifest's
# `extra` field).
LITERALS = (
    ("models dict", re.compile(r'"models":\s*\{\s*"pdk"|\bMODELS\s*=\s*\{\s*"pdk"')),
    ("section suffix", re.compile(r'\*\s*(?:PROCESS_CORNERS|grid\[\s*"process_corners"\s*])\[')),
    ("manifest extra", re.compile(r'"extra"\s*:\s*"')),
)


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


def test_process_library_mapping_records_the_corner_triple_and_the_extra_section():
    for name, triple in pvt_sweep.PROCESS_CORNERS.items():
        assert pvt_sweep.process_library_mapping(name) == {
            "fets": triple[0], "res": triple[1], "mimcap": triple[2], "extra": "cap_mim"}, name


def test_process_library_mapping_is_the_frozen_manifest_shape():
    """Committed provenance.json files carry the record verbatim (#527 byte-identity),
    so the key order is part of the provenance schema; and records are fresh per call."""
    assert list(pvt_sweep.process_library_mapping("tt")) == ["fets", "res", "mimcap", "extra"]
    a, b = pvt_sweep.process_library_mapping("ff"), pvt_sweep.process_library_mapping("ff")
    assert a == b and a is not b
    a["extra"] = "mutated"
    assert pvt_sweep.process_library_mapping("ff") == b


def test_process_library_mapping_agrees_with_process_sections():
    """The manifest's `extra` is exactly the section `process_sections` appends."""
    for name in pvt_sweep.PROCESS_CORNERS:
        m = pvt_sweep.process_library_mapping(name)
        assert pvt_sweep.process_sections(name) == [m["fets"], m["res"], m["mimcap"], m["extra"]], name


def test_process_library_mapping_rejects_unknown_corner():
    try:
        pvt_sweep.process_library_mapping("no_such_corner")
    except KeyError:
        pass
    else:
        raise AssertionError("unknown corner must raise KeyError, not silently produce a manifest record")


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
    """No generator re-types the models dict, the `cap_mim` section suffix or the manifest's `extra`.

    The patterns are the two issues' own evidence greps.  A new generator must
    ``dict(PDK_MODELS)`` / ``process_sections()`` / ``process_library_mapping()``
    from sim/pvt/pvt_sweep.py instead, so a PDK or lib-path change stays a
    one-line edit.  Nothing is allow-listed except the defining module itself.
    """
    offenders = []
    for p in _generators():
        text = p.read_text()
        hits = [what for what, pattern in LITERALS if pattern.search(text)]
        if hits:
            offenders.append(f"{p.relative_to(SIM.parent).as_posix()} ({', '.join(hits)})")
    assert offenders == [], (
        f"inline PDK literal(s) in {offenders}; use pvt_sweep.PDK_MODELS, "
        f"pvt_sweep.process_sections(name) and pvt_sweep.process_library_mapping(name) (#526, #527)")
