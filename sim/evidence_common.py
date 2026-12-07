"""Shared evidence-integrity helpers for the simulation drivers (#260).

Standard library only.  One definition of the things every ``sim/``
driver that reads or writes a run directory used to spell out for itself:

* sha256 helpers (``sha256_bytes`` / ``sha256_text`` / ``sha256_file``);
* the evidence banners.  ``SYNTHETIC_BANNER`` is part of the repo's
  evidence-integrity contract and is asserted by tests and present in
  committed ``results/``; its value must never change;
* the append-only new-run guard (``require_absent`` / ``new_run_dir``);
* the run-writer boilerplate: the ``results.csv`` DictWriter block
  (``write_results_csv``), the dash-or-format summary formatter (``dash``),
  the ``new_run_dir`` / ``is_synthetic`` / ``banner`` prologue
  (``run_prologue``) and the common ``results.json`` header keys
  (``run_header``).  Float precision and ``extrasaction`` stay per-call-site
  parameters on purpose: collapsing them would silently reformat
  regenerated evidence.
* the ``klt sim`` report-reading boilerplate (#551): the JSON
  report-envelope reader (``load_klt_report``), the envelope metadata
  extraction (``klt_report_meta``) and the per-corner waveform-artifact
  lookup with ``--artifacts-root`` rebasing (``resolve_waveform_artifact``).
  What a report's ``status`` / ``corner_count`` / ``remote`` mean for the
  verdict stays in each analyzer: these helpers only read the envelope.

Same placement and import convention as ``git_provenance`` (#216).
"""
from __future__ import annotations

import csv
import datetime
import hashlib
import json
from pathlib import Path

SYNTHETIC_BANNER = "SYNTHETIC FIXTURE - NOT MEASURED EVIDENCE"
MEASURED_BANNER = ("Analysis of simulator output; evidence status is set by the "
                   "originating campaign record")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode())


def sha256_file(path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def banner(synthetic: bool) -> str:
    return SYNTHETIC_BANNER if synthetic else MEASURED_BANNER


def is_synthetic(synthetic: bool, metas) -> bool:
    """True when the caller says so or any input report is itself synthetic."""
    return bool(synthetic or any(m.get("synthetic") for m in metas))


def require_absent(out, exc=SystemExit) -> Path:
    """Refuse (raise ``exc``) when ``out`` already exists: results are append-only."""
    out = Path(out)
    if out.exists():
        raise exc(f"refusing to overwrite existing run {out}")
    return out


def new_run_dir(out, exc=SystemExit) -> Path:
    """``require_absent`` then create ``out`` (with parents) and return it."""
    out = require_absent(out, exc)
    out.mkdir(parents=True)
    return out


def run_prologue(out, synthetic, metas):
    """``new_run_dir`` + ``is_synthetic`` + ``banner`` in one step.

    Returns ``(out, synthetic, banner)`` in the shape every run-writer used
    to spell out line by line.
    """
    out = new_run_dir(out)
    synthetic = is_synthetic(synthetic, metas)
    return out, synthetic, banner(synthetic)


def dash(x, f="%.4g"):
    """Dash-or-format summary cell: ``"-"`` for a missing value, else ``f % x``."""
    return "-" if x is None else f % x


def write_results_csv(out, rows, fieldnames, *, flat=None, fmt=".6g", extrasaction="raise"):
    """One ``results.csv`` DictWriter block: header, then rows with floats via ``fmt``.

    ``flat`` maps each row to the dict actually written (flatten / derive);
    identity when omitted.  ``fmt`` and ``extrasaction`` are per-call-site on
    purpose -- ``.4g`` and ``.6g`` sites coexist and must not collapse.
    """
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction=extrasaction)
        w.writeheader()
        for r in rows:
            d = flat(r) if flat is not None else r
            w.writerow({k: (f"{v:{fmt}}" if isinstance(v, float) else v) for k, v in d.items()})


def run_header(label, synthetic, *, params=None, note=None, metas=None):
    """The common ``results.json`` header keys, in emission order.

    Callers merge their own keys on top (``{**run_header(...), ...}``), which
    keeps every key in its original position.  ``params`` / ``note`` /
    ``metas`` keys are emitted only when passed, so drivers whose doc omits
    them (e.g. loadsweep has no ``note``) stay byte-identical.
    """
    doc = {"label": label, "synthetic": synthetic,
           "utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    if params is not None:
        doc["params"] = params
    if note is not None:
        doc["note"] = note
    if metas is not None:
        doc["reports"] = metas
    return doc


# ------------------------------------------------- klt sim report reading (#551)

def load_klt_report(path) -> tuple[dict | None, str | None]:
    """Read a ``klt sim --format json`` report: ``(d, None)`` or ``(None, reason)``.

    ``reason`` is the bare message every analyzer prefixed with its own
    ``FAIL:`` (or recorded as the curve entry's error): ``report unreadable:
    ...`` (OSError), ``report is not valid JSON: ...`` (ValueError, which
    also covers undecodable bytes) or ``report is not a JSON object`` for a
    list / scalar document.  A non-object report used to raise ``AttributeError``
    in the analyzers that skipped the ``dict`` check; it is an explicit failure
    everywhere now.
    """
    try:
        d = json.loads(Path(path).read_text())
    except OSError as e:
        return None, f"report unreadable: {e}"
    except ValueError as e:
        return None, f"report is not valid JSON: {e}"
    if not isinstance(d, dict):
        return None, "report is not a JSON object"
    return d, None


def klt_report_meta(d: dict, *, include_klt: bool = True) -> dict:
    """The report-envelope metadata the analyzers record per input report.

    ``status``, ``corner_count``, ``remote`` (``environment.remote``), ``klt``
    (``provenance.klt_version``) and ``synthetic``, in that key order; pass
    ``include_klt=False`` for the analyzers whose meta never carried ``klt``
    (waveform), so their emitted key set stays byte-identical.  Verdict
    policy on these values (which ``status`` is bad, whether ``remote`` is
    required) is the caller's.
    """
    meta = {"status": d.get("status"), "corner_count": d.get("corner_count"),
            "remote": (d.get("environment") or {}).get("remote")}
    if include_klt:
        meta["klt"] = (d.get("provenance") or {}).get("klt_version")
    meta["synthetic"] = bool(d.get("synthetic"))
    return meta


def rebase_waveform_artifact(wf: Path, artifacts_root) -> Path:
    """Look up a collected waveform by its corner directory and file name."""
    return Path(artifacts_root) / wf.parent.name / wf.name


def resolve_waveform_artifact(corner: dict, artifacts_root=None) -> Path | None:
    """A corner's ``artifacts.waveform`` path, or ``None`` when absent/empty.

    With ``artifacts_root`` the waveform is looked up as
    ``<artifacts_root>/<corner dir name>/<waveform file name>``: a report
    collected elsewhere (or on the batch fleet) only carries the last two
    path components over.
    """
    wf = (corner.get("artifacts") or {}).get("waveform")
    if not wf:
        return None
    wf = Path(wf)
    if artifacts_root:
        wf = rebase_waveform_artifact(wf, artifacts_root)
    return wf
