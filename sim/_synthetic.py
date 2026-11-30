"""Shared synthetic report and waveform fixture builders for the offline
sim/ pytest suites (issue #538).

One definition of the schema_version 3 ``klt sim`` report, of one report
corner entry and of the ``time / v(clk) / v(vdd)`` waveform file, in place of
the copies each suite carried in its test_harness.py.  Standard library only;
nothing here is a pytest fixture, so a suite imports what it needs by name.
Every report is flagged ``synthetic``: these files are parser inputs for the
offline tests, never measured evidence.
"""
import json


def write_report(tmp, corners, status="pass", **extra):
    """Write ``tmp/report.json`` over ``corners`` and return its Path.

    ``extra`` keys are merged last, so a test can override any field
    (``corner_count=9`` builds a report whose count disagrees with its
    corners, for instance)."""
    rep = {"schema_version": 3, "status": status, "corner_count": len(corners),
           "synthetic": True, "corners": corners, **extra}
    p = tmp / "report.json"
    p.write_text(json.dumps(rep))
    return p


def corner(proc, temp=27.0, wf=None, status="pass"):
    """One report corner entry: process, temperature in degC, klt corner
    status and, when ``wf`` is given, the waveform artifact path."""
    return {"process": proc, "temperature_c": temp, "status": status,
            "artifacts": {"waveform": wf} if wf else {}}


def write_wf(tmp, name, tcv, drop=None):
    """Write the ``time / v(clk) / v(vdd)`` waveform ``tcv = (t, clk, vdd)``
    to ``tmp/name/waveform.raw.json`` and return its path as str.  Only the
    first three columns of ``tcv`` are used.  ``drop`` leaves the named
    variable out of the header and writes two-column points, which is how a
    suite builds a waveform lacking a required signal (``drop="v(vdd)"``)."""
    t, c, v = tcv[:3]
    d = tmp / name
    d.mkdir()
    variables = [{"name": "time"}, {"name": "v(clk)"}, {"name": "v(vdd)"}]
    if drop:
        variables = [x for x in variables if x["name"] != drop]
    pts = [[a, b, e] if not drop else [a, b] for a, b, e in zip(t, c, v)]
    (d / "waveform.raw.json").write_text(json.dumps({"variables": variables, "points": pts}))
    return str(d / "waveform.raw.json")
