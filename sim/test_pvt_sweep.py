"""Shared `klt sim` request-envelope helpers in sim/pvt/pvt_sweep.py (#526).

``PDK_MODELS`` and ``process_sections(name)`` are the one definition every
sim/ request generator uses for the envelope's PDK / model selection and the
per-corner model-library section list.  These tests pin the contract and guard
against the pre-#526 state, where each generator re-typed both literals.
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "pvt"))
import pvt_sweep  # noqa: E402

SIM = Path(__file__).resolve().parent   # this file lives in sim/
# the two literals the issue enumerated, as source text
INLINE_MODELS = re.compile(r'"models":\s*\{\s*"pdk"')
INLINE_SECTIONS = re.compile(r'\*\s*PROCESS_CORNERS\[')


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
