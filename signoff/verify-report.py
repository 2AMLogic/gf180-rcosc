#!/usr/bin/env python3
"""Verify this block's committed ``klt signoff`` records against the live tree.

Five independent checks, all PDK-free (``klt signoff --manifest`` grades
committed JSON envelopes; it never runs DRC/LVS/sim gates, so this needs no
PDK, xschem, or ngspice):

1.  Re-run ``klt signoff --manifest signoff/block-manifest.json --format
    json``. Exit 0 = block graded T1; exit 3 = graded below T1 (data, not
    failure -- this block has unmet items by design until it matures); any
    other exit is a real error and fails here.
2.  Compare the fresh per-item grades (id, title, status, reason) plus the
    block-level fields (including the grading build's git commit) against
    the committed verdict of record, ``signoff/signoff-report.json``. Any
    drift fails: a manifest or evidence envelope that changed without
    re-grading and re-committing the report rots loudly instead of passing
    -- this is the anti-rot gate for the part the grader itself does not
    check. Item row order is ignored; repeated (tier, id) keys in either
    report are rejected (tested in signoff/test_verify_report_drift.py).
3.  Re-hash the committed artifacts each citation pins and compare against
    the hashes recorded in the cited envelope AND in the manifest, so a
    citation whose artifact has since changed fails rather than rotting --
    the equivalent of upstream klayout-tools #2212, kept repo-side as a
    second, grader-independent check. For the artifact-bound generic
    envelopes (items 1, 2, 9, 10 -- klayout-tools #2718/#2843) it also
    checks the envelope declares the item it is cited for (``t1_item``)
    and names the artifact this table expects (``provenance.input.path``),
    and that the fresh grade reports ``input_verified: true`` for it.
4.  Every path the two committed inventories list in the first column of
    their tables exists in the tree. The grader hashes an inventory, it
    does not open what the inventory lists; this keeps a listed path from
    silently disappearing.
5.  T1 item 7's cited ``klt pex`` report really is the campaign
    ``signoff/README.md`` claims: the grader passes the item on the report's
    ``status == "pass"`` alone, so this re-reads the report and holds it to
    the committed inputs, the full corner subset on both legs, clean batch
    jobs, a biased extracted netlist and a fresh grade whose re-hashed
    inputs are all ``verified`` (``verify_post_layout_citation``). While the
    citation is withdrawn (``ITEM7_WITHDRAWN``), this instead requires that
    the manifest does not cite item 7 and that it does not grade met.

Run from anywhere inside the repository:

    python3 signoff/verify-report.py

CI runs exactly this command (``.github/workflows/signoff.yml``). Before
committing a refreshed report locally, run it too -- if the freshly graded
report is not what got committed, or an artifact drifted, it fails.

Environment note: the grader pin documented in ``signoff/README.md`` is
load-bearing for check 2. Two klt builds that bundle different
``design-evidence-tiers.md`` rulebooks legitimately grade different item
tables, and only builds at or after klayout-tools 3a75c3ae grade items 1,
2, 9 and 10 from an artifact-bound envelope at all, so this script does not
try to paper over a ``source_doc_content_hash``/item-table/build mismatch:
it reports the drift and exits nonzero. Install the pinned grader from
signoff/README.md first (or use the ``uv run --with`` form documented
there, which puts the pinned klt beside the interpreter running this).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST = REPO_ROOT / "signoff" / "block-manifest.json"
COMMITTED_REPORT = REPO_ROOT / "signoff" / "signoff-report.json"

# Per-citation pin re-verification (check 3). Keyed by T1 item id:
#   (evidence envelope a manifest entry cites, committed artifact whose
#    sha256 must equal the manifest pin and the envelope's recorded
#    provenance.input.content_hash for that citation).
#
# The artifact mapping lives here -- not in the envelopes -- because the
# committed layout envelopes record the absolute path of the worktree they
# were generated in (`klt` echoes the path it was given), which does not
# resolve from any other checkout. That is also why these are exactly the
# citations block-manifest.json makes: adding a citation means adding a row
# here, and signoff/README.md's refresh contract says so.
#
# Items 1, 2, 9 and 10 cite hand-written generic envelopes bound to an
# audited artifact (klayout-tools #2718, graded since klayout-tools
# 3a75c3ae). Those envelopes name their artifact repo-relatively, so for
# them the table's path is also checked against the envelope's own
# provenance.input.path, and the envelope's t1_item against the row's key.
PINNED_ARTIFACTS = {
    "1": (
        REPO_ROOT / "signoff" / "design-sources-envelope.json",
        REPO_ROOT / "signoff" / "design-sources-inventory.md",
    ),
    "2": (
        REPO_ROOT / "signoff" / "layout-envelope.json",
        REPO_ROOT / "layout" / "cells" / "rcosc_top.gds",
    ),
    "3": (
        REPO_ROOT / "layout" / "reports" / "rcosc_top.drc-pdk.json",
        REPO_ROOT / "layout" / "cells" / "rcosc_top.gds",
    ),
    "7": (
        REPO_ROOT / "sim" / "pvt-postlayout" / "results"
        / "20261219T162816Z-klt-pex" / "rcosc_top.klt-pex.json",
        REPO_ROOT / "layout" / "cells" / "rcosc_top.gds",
    ),
    "8": (
        REPO_ROOT / "signoff" / "characterization-envelope.json",
        REPO_ROOT / "docs" / "chipalooza" / "challenge-5-proposal.md",
    ),
    "9": (
        REPO_ROOT / "signoff" / "testbench-envelope.json",
        REPO_ROOT / "signoff" / "testbench-inventory.md",
    ),
    "10": (
        REPO_ROOT / "signoff" / "repo-hygiene-envelope.json",
        REPO_ROOT / ".github" / "workflows" / "signoff.yml",
    ),
}
ARTIFACT_BOUND_ITEMS = ("1", "2", "9", "10")

# Check 4: the committed inventories whose table rows name repo paths.
INVENTORIES = (
    REPO_ROOT / "signoff" / "design-sources-inventory.md",
    REPO_ROOT / "signoff" / "testbench-inventory.md",
)
# A table row whose first cell is a single backticked repo path.
INVENTORY_ROW = re.compile(r"^\| `([^`\s]+)` \|")

# The unpinned LVS citation's own freshness statement: the committed envelope
# records the sha256 of each netlist it compared, so the committed files can
# be re-hashed and compared against the record directly.
LVS_ENVELOPE = REPO_ROOT / "layout" / "reports" / "rcosc_top.lvs.json"
LVS_INPUTS = (
    (
        REPO_ROOT / "layout" / "reports" / "rcosc_top.extracted.spice",
        "layout_sha256",
    ),
    (
        REPO_ROOT / "layout" / "lvs_ref" / "rcosc_top.spice",
        "reference_sha256",
    ),
)

# T1 item 11's compound citation (klayout-tools issue #2025) -- the one
# manifest entry that is a *list* of evidence parts graded together. The
# ERC part is pinned exactly like items 2, 3 and 8 (manifest pin == the
# envelope's recorded provenance.input.content_hash == the current bytes
# of the GDS it ran against) and, because `klt signoff` reads the spec the
# envelope names to grade the item's supply-style/tie conditions, the
# spec hash the envelope records is checked against the spec's current
# bytes too: a spec edit without an erc re-run rots here the same way a
# GDS edit rots items 2/3. The LVS part is the same unpinned
# klt-0.4.0-era envelope item 4 cites -- the grader accepts it via its
# net_correspondence rows (VDD/VSS paired as pins), and its two netlists
# are already re-hashed against its own recorded digests by
# LVS_ENVELOPE/LVS_INPUTS above, so it needs no second row here.
ITEM11_ERC_ENVELOPE = REPO_ROOT / "layout" / "reports" / "rcosc_top.erc.json"
ITEM11_ERC_ARTIFACT = REPO_ROOT / "layout" / "cells" / "rcosc_top.gds"
ITEM11_ERC_SPEC = REPO_ROOT / "layout" / "erc-supply-spec.json"
ITEM11_LVS_FILE = "layout/reports/rcosc_top.lvs.json"

# T1 item 7's citation: the `klt pex` report. `klt signoff` grades it on
# ``status == "pass"`` alone (the requests declare no ``limits``, so a finite
# value on both legs passes) and re-hashes its layout pin through
# PINNED_ARTIFACTS like items 2 and 3. What the grader does not check --
# that the report compared the whole intended grid on both legs, on the
# batch fleet, against the inputs this repo commits, with a biased
# extracted netlist -- is what ``verify_post_layout_citation`` holds this
# repo's item-7 claim to.
#
# Withdrawn since issue #677: the layout was rebuilt on the manufacturing
# grid and the campaign has not been rerun on it, so the last report pins the
# previous GDS. While True the manifest must not cite item 7 and the item
# must not grade met. To re-cite: add the manifest entry, set this False and
# re-point PINNED_ARTIFACTS["7"] at the new report.
ITEM7_WITHDRAWN = True
ITEM7_REPORT = PINNED_ARTIFACTS["7"][0]
ITEM7_EXTRACTED = ITEM7_REPORT.with_name("rcosc_top.pex.spice")
ITEM7_KLT_PEX = REPO_ROOT / "sim" / "pvt-postlayout" / "klt-pex"
ITEM7_REQUESTS = {
    ITEM7_KLT_PEX / f"request_{tag}.json": Decimal(vdd)
    for tag, vdd in (("v30", "3.0"), ("v33", "3.3"), ("v36", "3.6"))
}
ITEM7_DUT = ITEM7_KLT_PEX / "rcosc_top_schematic.spice"
ITEM7_LAYOUT = "layout/cells/rcosc_top.gds"
ITEM7_PDK = "gf180mcuC"
# The corner-endpoint subset every post-layout campaign of this block covers
# (sim/pvt-postlayout/README.md): one request per VDD, each the whole
# process x temperature grid.
ITEM7_PROCESS = ("tt", "ff", "ss")
ITEM7_TEMPERATURES = (-40, 27, 85)
ITEM7_MEASUREMENTS = ("ta", "tb", "fosc")
ITEM7_SIDES = ("schematic", "extracted")

BLOCK_LEVEL_FIELDS = (
    "schema_version",
    "block",
    "kind",
    "tier",
    "t1_item_count",
    "build_t1_item_count",
    "t1_met_count",
    "source_doc",
    "source_doc_content_hash",
)
ITEM_FIELDS = ("tier", "id", "title", "status", "reason")


def find_klt() -> str:
    """Prefer the klt installed alongside this script's interpreter (CI's
    venv layout), then any klt on PATH. Absent both, there is nothing to
    verify with -- fail with the install command from signoff/README.md."""
    beside_interpreter = Path(sys.executable).parent / "klt"
    if beside_interpreter.is_file():
        return str(beside_interpreter)
    on_path = shutil.which("klt")
    if on_path:
        return on_path
    sys.exit(
        "no klt binary found (looked next to "
        f"{sys.executable} and on PATH) -- install the pinned grader per "
        "signoff/README.md, e.g.\n"
        "  python -m pip install "
        "'klayout-tools==0.8.0'\n"
        "or, without installing anything, run this script inside a throwaway "
        "uv environment that carries it:\n"
        "  uv run --no-project --with 'klayout-tools==0.8.0' "
        "python3 signoff/verify-report.py"
    )


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(problems: list[str]) -> None:
    for line in problems:
        print(f"FAIL: {line}", file=sys.stderr)
    sys.exit(f"{len(problems)} signoff verification problem(s) -- see above")


def fresh_signoff(manifest: Path) -> dict:
    """Run the grader and return its report. Exit 0 (T1) and exit 3 (below
    T1, unmet items exist) are both valid outcomes; anything else -- or a
    non-JSON payload -- is an error."""
    completed = subprocess.run(
        [
            find_klt(),
            "signoff",
            "--manifest",
            str(manifest),
            "--format",
            "json",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=300,
    )
    if completed.returncode not in (0, 3):
        print(completed.stdout[-2000:], file=sys.stderr)
        print(completed.stderr[-2000:], file=sys.stderr)
        sys.exit(f"klt signoff exited {completed.returncode} (expected 0 or 3)")
    try:
        return json.loads(completed.stdout)
    except ValueError:
        sys.exit("klt signoff stdout did not parse as JSON")


def grade_drift(fresh: dict, committed: dict) -> list[str]:
    """Block-level + per-item comparison of the fresh grade against the
    committed verdict of record. Returns a list of drift descriptions."""
    problems = []
    for field in BLOCK_LEVEL_FIELDS:
        if fresh.get(field) != committed.get(field):
            problems.append(
                f"block-level field {field!r} drifted: committed report has "
                f"{committed.get(field)!r}, fresh grade has {fresh.get(field)!r} "
                "(re-grade and commit a fresh signoff/signoff-report.json -- "
                "see signoff/README.md -- or restore the evidence/manifest)"
            )
    fresh_commit = (fresh.get("build") or {}).get("git_commit")
    committed_commit = (committed.get("build") or {}).get("git_commit")
    if fresh_commit != committed_commit:
        problems.append(
            f"grading build drifted: committed report was graded by klt commit "
            f"{committed_commit!r}, this run used {fresh_commit!r} (install the "
            "pinned grader per signoff/README.md; moving the pin means "
            "re-grading and re-committing the report)"
        )
    fresh_rows = [
        tuple(item.get(field) for field in ITEM_FIELDS) for item in fresh.get("items", [])
    ]
    committed_rows = [
        tuple(item.get(field) for field in ITEM_FIELDS)
        for item in committed.get("items", [])
    ]
    # Row order is NOT meaningful: items are compared as a mapping keyed by
    # (tier, id), so reordering unique rows is not drift. Repeated keys are
    # rejected outright (a dict would let the last row win, or let an extra
    # identical row pass), and then the unique tables are compared.
    dup_problems = []
    for label, rows in (("fresh grade", fresh_rows), ("committed report", committed_rows)):
        seen: set = set()
        reported: set = set()
        for row in rows:
            key = (row[0], row[1])
            if key in seen and key not in reported:
                reported.add(key)
                count = sum(1 for r in rows if (r[0], r[1]) == key)
                dup_problems.append(
                    f"{label} has duplicate item key {key} ({count} rows); "
                    "item (tier, id) keys must be unique"
                )
            seen.add(key)
    problems += dup_problems
    if not dup_problems:
        fresh_by_key = {(t[0], t[1]): t for t in fresh_rows}
        committed_by_key = {(t[0], t[1]): t for t in committed_rows}
        for key in sorted(
            set(fresh_by_key) | set(committed_by_key),
            key=lambda k: (str(k[0]), -1 if k[1] is None else k[1]),
        ):
            if fresh_by_key.get(key) != committed_by_key.get(key):
                problems.append(
                    f"item {key} drifted: committed report has "
                    f"{committed_by_key.get(key)}, fresh grade has "
                    f"{fresh_by_key.get(key)}"
                )
    return problems


def verify_pins(manifest: dict) -> list[str]:
    """Check every pinned citation: manifest pin == the cited envelope's
    recorded input hash == the sha256 of the artifact's current bytes. Also
    re-verify the unpinned LVS citation via the digests its own envelope
    records. Returns a list of rot/consistency problems."""
    problems = []
    evidence = manifest.get("evidence", {})
    for item, (envelope_path, artifact_path) in PINNED_ARTIFACTS.items():
        if item == "7" and ITEM7_WITHDRAWN:
            continue
        label = f"item {item} citation"
        entry = evidence.get(item)
        if not isinstance(entry, dict) or "content_hash" not in entry:
            problems.append(
                f"{label} is expected to carry a content_hash pin "
                "(see signoff/README.md's refresh contract)"
            )
            continue
        expected_file = str(envelope_path.relative_to(REPO_ROOT))
        if entry.get("file") != expected_file:
            problems.append(
                f"{label} cites {entry.get('file')!r}, but this verifier's "
                f"table expects {expected_file!r} (update PINNED_ARTIFACTS "
                "together with the manifest)"
            )
            continue
        manifest_pin = entry["content_hash"].removeprefix("sha256:")
        envelope = json.loads(envelope_path.read_text())
        provenance_input = (envelope.get("provenance") or {}).get("input") or {}
        recorded = (provenance_input.get("content_hash") or "").removeprefix(
            "sha256:"
        )
        if item in ARTIFACT_BOUND_ITEMS:
            problems += _binding_shape_problems(
                label, item, envelope, envelope_path, artifact_path
            )
        if not artifact_path.is_file():
            problems.append(
                f"{label}: bound artifact "
                f"{artifact_path.relative_to(REPO_ROOT)} does not exist"
            )
            continue
        actual = sha256_of(artifact_path)
        if manifest_pin != recorded:
            problems.append(
                f"{label}: manifest pin {manifest_pin[:16]}... does not match "
                f"the hash recorded in {envelope_path.name} "
                f"({recorded[:16] if recorded else 'absent'}...)"
            )
        if recorded != actual:
            problems.append(
                f"{label}: envelope {envelope_path.name} pins "
                f"{(recorded or 'no hash')[:16] if recorded else 'no hash'}... but "
                f"{artifact_path.name} currently hashes to {actual[:16]}... "
                f"({artifact_path.name} changed since the evidence was "
                "generated -- refresh the evidence, then re-pin and re-grade "
                "per signoff/README.md's refresh contract)"
            )
    lvs = json.loads(LVS_ENVELOPE.read_text())
    environment = lvs.get("environment") or {}
    for artifact_path, digest_field in LVS_INPUTS:
        recorded = environment.get(digest_field) or ""
        actual = sha256_of(artifact_path)
        if recorded != actual:
            problems.append(
                f"unpinned LVS citation: {LVS_ENVELOPE.name} records "
                f"{digest_field}={recorded[:16] if recorded else 'absent'}... but "
                f"{artifact_path.name} currently hashes to {actual[:16]}... "
                "(a netlist the committed LVS match compared has changed -- "
                "regenerate the layout evidence per layout/run_checks.sh and "
                "re-grade per signoff/README.md)"
            )
    problems += verify_power_delivery_citation(evidence)
    return problems


def _binding_shape_problems(
    label: str,
    item: str,
    envelope: dict[str, Any],
    envelope_path: Path,
    artifact_path: Path,
) -> list[str]:
    """For an artifact-bound generic envelope: it must declare the item it
    is cited for and name, repo-relatively, the artifact the table pins."""
    problems: list[str] = []
    if envelope.get("kind") != "generic":
        problems.append(
            f"{label}: {envelope_path.name} is expected to be a generic "
            f"envelope, has kind {envelope.get('kind')!r}"
        )
    t1_item = envelope.get("t1_item")
    if type(t1_item) is not int or str(t1_item) != item:
        problems.append(
            f"{label}: {envelope_path.name} declares t1_item {t1_item!r}, "
            f"expected the integer {item}"
        )
    named = ((envelope.get("provenance") or {}).get("input") or {}).get("path")
    if isinstance(named, dict):
        named_path, scope = named.get("path"), named.get("scope")
    else:
        named_path, scope = named, None
    expected = str(artifact_path.relative_to(REPO_ROOT))
    if scope != "repo" or named_path != expected:
        problems.append(
            f"{label}: {envelope_path.name} names provenance.input.path "
            f"{named!r}, expected {{'path': {expected!r}, 'scope': 'repo'}}"
        )
    return problems


def verify_bindings(fresh: dict) -> list[str]:
    """Every artifact-bound item that grades met must carry the grader's
    own artifact_binding with input_verified true and the right t1_item --
    i.e. it was met *because of* the binding, not through some other path
    (a borrowed native envelope renders met with no binding at all)."""
    problems: list[str] = []
    by_id = {str(it.get("id")): it for it in fresh.get("items", [])}
    for item in ARTIFACT_BOUND_ITEMS:
        row = by_id.get(item)
        if not row or row.get("status") != "met":
            continue
        binding = (row.get("citation") or {}).get("artifact_binding")
        if not isinstance(binding, dict):
            problems.append(
                f"item {item} is met without an artifact_binding (an unbound "
                "citation proves nothing about the item -- cite the bound "
                "envelope, see signoff/README.md)"
            )
            continue
        if binding.get("t1_item") != int(item) or binding.get("input_verified") is not True:
            problems.append(
                f"item {item}: artifact_binding is {{t1_item: "
                f"{binding.get('t1_item')!r}, input_verified: "
                f"{binding.get('input_verified')!r}}}, expected "
                f"{{t1_item: {item}, input_verified: true}}"
            )
    return problems


def verify_inventories() -> list[str]:
    """Check 4: every path the committed inventories list in the first
    column of a table row exists in the tree."""
    problems: list[str] = []
    for inventory in INVENTORIES:
        rel = inventory.relative_to(REPO_ROOT)
        if not inventory.is_file():
            problems.append(f"inventory {rel} is missing")
            continue
        listed = 0
        for line in inventory.read_text().splitlines():
            match = INVENTORY_ROW.match(line)
            if not match:
                continue
            listed += 1
            if not (REPO_ROOT / match.group(1)).exists():
                problems.append(
                    f"inventory {rel} lists {match.group(1)}, which does not "
                    "exist (update the inventory, then refresh its envelope, "
                    "manifest pin and report per signoff/README.md)"
                )
        if listed == 0:
            problems.append(
                f"inventory {rel} lists no paths in the expected "
                "'| `path` | ...' table form"
            )
    return problems


def _evidence_file(entry: Any) -> str | None:
    """The repo-relative path a manifest evidence entry (or list part)
    cites -- its ``file`` key as a dict, or the entry itself as a bare
    string; ``None`` for any other shape."""
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict) and isinstance(entry.get("file"), str):
        return entry["file"]
    return None


def verify_power_delivery_citation(evidence: dict[str, Any]) -> list[str]:
    """Verify T1 item 11's compound citation (a list of evidence parts),
    whose ERC half is hash-pinned and whose LVS half is the same envelope
    item 4's own LVS_ENVELOPE/LVS_INPUTS block already re-verifies.

    Checks, all against current bytes:
    - the manifest entry is the compound list shape, with one part citing
      the ERC report and one part citing the LVS report;
    - the ERC part's manifest pin == the ERC envelope's recorded
      ``provenance.input.content_hash`` == the GDS's sha256 (mirroring
      the items 2/3 loop above for the pinned part of the compound);
    - the ERC envelope's recorded ``provenance.spec.content_hash`` == the
      supply spec's sha256, so a spec edit without an erc re-run fails
      here instead of silently grading against stale declarations.
    """
    label = "item 11 citation"
    problems: list[str] = []
    entry = evidence.get("11")
    if not isinstance(entry, list) or not entry:
        problems.append(
            f"{label} is expected to be the compound list entry "
            "(erc + lvs, see signoff/README.md and "
            "klayout-tools docs/cli/signoff.md)"
        )
        return problems
    by_file = {_evidence_file(part): part for part in entry}
    erc_part = by_file.get(str(ITEM11_ERC_ENVELOPE.relative_to(REPO_ROOT)))
    if not isinstance(erc_part, dict) or "content_hash" not in erc_part:
        problems.append(
            f"{label}: no ERC part carrying a content_hash pin for "
            f"{ITEM11_ERC_ENVELOPE.relative_to(REPO_ROOT)} "
            "(it is the pinned half of the compound entry)"
        )
        return problems
    if not any(_evidence_file(part) == ITEM11_LVS_FILE for part in entry):
        problems.append(
            f"{label}: no part cites {ITEM11_LVS_FILE} (the LVS half of "
            "the compound entry)"
        )
    manifest_pin = erc_part["content_hash"].removeprefix("sha256:")
    envelope = json.loads(ITEM11_ERC_ENVELOPE.read_text())
    provenance = envelope.get("provenance") or {}
    recorded_input = (
        (provenance.get("input") or {}).get("content_hash", "")
    ).removeprefix("sha256:")
    actual = sha256_of(ITEM11_ERC_ARTIFACT)
    if manifest_pin != recorded_input:
        problems.append(
            f"{label}: manifest pin {manifest_pin[:16]}... does not match "
            f"the hash recorded in {ITEM11_ERC_ENVELOPE.name} "
            f"({recorded_input[:16] if recorded_input else 'absent'}...)"
        )
    if recorded_input != actual:
        problems.append(
            f"{label}: envelope {ITEM11_ERC_ENVELOPE.name} pins "
            f"{(recorded_input or 'no hash')[:16] if recorded_input else 'no hash'}... but "
            f"{ITEM11_ERC_ARTIFACT.name} currently hashes to {actual[:16]}... "
            f"({ITEM11_ERC_ARTIFACT.name} changed since the evidence was "
            "generated -- refresh the evidence, then re-pin and re-grade "
            "per signoff/README.md's refresh contract)"
        )
    recorded_spec = (
        (provenance.get("spec") or {}).get("content_hash", "")
    ).removeprefix("sha256:")
    actual_spec = sha256_of(ITEM11_ERC_SPEC)
    if recorded_spec != actual_spec:
        problems.append(
            f"{label}: envelope {ITEM11_ERC_ENVELOPE.name} records "
            f"spec hash {recorded_spec[:16] if recorded_spec else 'absent'}... but "
            f"{ITEM11_ERC_SPEC.name} currently hashes to "
            f"{actual_spec[:16]}... ({ITEM11_ERC_SPEC.name} changed since the "
            "erc evidence was generated -- re-run the erc evidence per the "
            "command in its own _comment, then re-grade per "
            "signoff/README.md's refresh contract)"
        )
    return problems


def _repo_path(value: Any) -> str | None:
    """The repo-relative path of a ``{path, scope: "repo"}`` reference a
    report records; ``None`` for any other shape (an absolute or external
    path does not resolve from another checkout)."""
    if (
        isinstance(value, dict)
        and value.get("scope") == "repo"
        and isinstance(value.get("path"), str)
        and value["path"]
        and not os.path.isabs(value["path"])
    ):
        return value["path"]
    return None


def _finite(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _vdd_of(netlist: Path) -> Decimal | None:
    """The DC supply a generated testbench drives ``vdd`` with."""
    if not netlist.is_file():
        return None
    match = re.search(r"^VDD vdd 0 DC ([0-9.eE+-]+)(?=\s|$)", netlist.read_text(), re.M)
    if not match:
        return None
    try:
        return Decimal(match.group(1))
    except InvalidOperation:
        return None



def verify_post_layout_citation(
    manifest: dict[str, Any], fresh: dict[str, Any]
) -> list[str]:
    """Verify T1 item 7's citation against the cited ``klt pex`` report's own
    bytes and the fresh grade.

    ``klt signoff`` passes item 7 on the report's ``status == "pass"``, and
    the requests declare no ``limits`` -- so that token only says both legs
    returned a number. This holds the report to what signoff/README.md
    claims for the item, all against current bytes:

    - the manifest cites the expected report with a ``content_hash`` pin
      (the layout's sha256, re-verified through :data:`PINNED_ARTIFACTS`);
    - it is a testbench-mode ``klt pex`` report of the committed layout,
      requests, testbenches and schematic DUT, and its extracted netlist is
      committed beside it, hashing to the digest the report records;
    - the three requests are the corner-endpoint subset (the whole process x
      temperature grid, one VDD each), so together they cover every point;
    - every (point, measurement) delta row passed with finite values on both
      legs, nothing was skipped, and no static diagnostic (pin mismatch,
      backend failure, unfinished shard) fired;
    - both legs of every request ended in a clean batch job with a
      compatible runner, on the PDK variant the request names;
    - ``body_bias`` says every device body had a DC bias path, which the
      README's item-7 claim states;
    - the fresh grade agrees: met, kind ``pex``, every schematic-side input
      the grader re-hashed ``verified``.
    """
    label = "item 7 citation"
    problems: list[str] = []
    if ITEM7_WITHDRAWN:
        if "7" in (manifest.get("evidence") or {}):
            problems.append(
                f"{label} is withdrawn (ITEM7_WITHDRAWN) but the manifest "
                "cites it -- to re-cite, set ITEM7_WITHDRAWN = False so the "
                "report is verified"
            )
        if any(
            str(it.get("id")) == "7" and it.get("status") == "met"
            for it in fresh.get("items", [])
        ):
            problems.append(f"{label} is withdrawn but item 7 grades met")
        return problems
    entry = (manifest.get("evidence") or {}).get("7")
    expected_report = ITEM7_REPORT.relative_to(REPO_ROOT).as_posix()
    if not isinstance(entry, dict) or "content_hash" not in entry:
        problems.append(
            f"{label} is expected to be one `klt pex` report citation "
            "carrying a content_hash pin (the layout's sha256 -- see "
            "signoff/README.md's refresh contract)"
        )
        return problems
    if entry.get("file") != expected_report:
        problems.append(
            f"{label} cites {entry.get('file')!r}, but this verifier's table "
            f"expects {expected_report!r} (update the ITEM7_* paths together "
            "with the manifest)"
        )
        return problems
    if not ITEM7_REPORT.is_file():
        problems.append(f"{label}: {expected_report} does not exist")
        return problems
    report = json.loads(ITEM7_REPORT.read_text())
    if not (isinstance(report.get("delta"), list) and "reference_netlist" in report):
        problems.append(
            f"{label}: {expected_report} is not a `klt pex` report (no "
            "`delta` list with a `reference_netlist`)"
        )
        return problems
    if report.get("status") != "pass":
        problems.append(
            f"{label}: report status is {report.get('status')!r}, expected 'pass'"
        )
    if (report.get("measurement") or {}).get("mode") != "testbench":
        problems.append(
            f"{label}: report measured {report.get('measurement')!r}, expected "
            "testbench mode"
        )

    dut = ITEM7_DUT.relative_to(REPO_ROOT).as_posix()
    extracted = ITEM7_EXTRACTED.relative_to(REPO_ROOT).as_posix()
    if _repo_path(report.get("layout")) != ITEM7_LAYOUT:
        problems.append(
            f"{label}: report ran on layout {report.get('layout')!r}, expected "
            f"{{'path': {ITEM7_LAYOUT!r}, 'scope': 'repo'}}"
        )
    if _repo_path(report.get("reference_netlist")) != dut:
        problems.append(
            f"{label}: report compares against reference netlist "
            f"{report.get('reference_netlist')!r}, expected the committed "
            f"schematic DUT {dut!r}"
        )
    if _repo_path(report.get("netlist")) != extracted:
        problems.append(
            f"{label}: report names extracted netlist {report.get('netlist')!r}, "
            f"expected {{'path': {extracted!r}, 'scope': 'repo'}}"
        )
    elif not ITEM7_EXTRACTED.is_file():
        problems.append(f"{label}: extracted netlist {extracted} does not exist")
    else:
        recorded = str(
            (report.get("extraction") or {}).get("netlist_sha256") or ""
        ).removeprefix("sha256:")
        actual = sha256_of(ITEM7_EXTRACTED)
        if recorded != actual:
            problems.append(
                f"{label}: report records extracted netlist sha256 "
                f"{recorded[:16] if recorded else 'none'}... but "
                f"{ITEM7_EXTRACTED.name} currently hashes to {actual[:16]}... "
                "(the committed extraction changed since the report was "
                "written -- re-run the campaign; evidence is never edited)"
            )

    testbenches = report.get("testbenches")
    if not isinstance(testbenches, list) or len(testbenches) != len(ITEM7_REQUESTS):
        problems.append(
            f"{label}: report carries "
            f"{len(testbenches) if isinstance(testbenches, list) else 'no'} "
            f"testbench entries, expected {len(ITEM7_REQUESTS)}"
        )
        return problems
    expected_corners = Counter(
        f"{process}/novdd/{temperature}C"
        for process in ITEM7_PROCESS
        for temperature in ITEM7_TEMPERATURES
    )
    corners_per_request = len(expected_corners)
    expected_inputs = {"reference_netlist": dut}
    for index, (request_path, expected_vdd) in enumerate(ITEM7_REQUESTS.items()):
        bench = testbenches[index]
        where = f"{label}: testbenches[{index}]"
        if not isinstance(bench, dict):
            problems.append(f"{where} is not an object")
            return problems
        request_rel = request_path.relative_to(REPO_ROOT).as_posix()
        expected_inputs[f"testbenches[{index}].request"] = request_rel
        expected_inputs[f"testbenches[{index}].schematic_netlist"] = dut
        if _repo_path(bench.get("request")) != request_rel or not request_path.is_file():
            problems.append(
                f"{where} cites request {bench.get('request')!r}, expected "
                f"{{'path': {request_rel!r}, 'scope': 'repo'}}"
            )
        else:
            request = json.loads(request_path.read_text())
            body_rel = None
            body = request.get("netlist")
            if isinstance(body, str) and body:
                try:
                    body_path = request_path.parent / os.path.normpath(body)
                    body_rel = body_path.relative_to(REPO_ROOT).as_posix()
                except ValueError:
                    body_rel = None
            if body_rel is None or _repo_path(bench.get("netlist")) != body_rel:
                problems.append(
                    f"{where} cites testbench body {bench.get('netlist')!r}, "
                    f"expected the one {request_path.name} names"
                )
            else:
                vdd = _vdd_of(REPO_ROOT / body_rel)
                expected_inputs[f"testbenches[{index}].netlist"] = body_rel
                if vdd != expected_vdd:
                    problems.append(
                        f"{where}: {request_path.name} drives VDD {vdd}, "
                        f"expected {expected_vdd} V in {body_rel}"
                    )
            corners = request.get("corners") or {}
            if corners.get("supply_v") or corners.get("params") or request.get("exclude"):
                problems.append(
                    f"{where}: {request_path.name} must request the full fixed-VDD grid "
                    "without a supply sweep, parameter sweep or excluded corners"
                )
            names = [p.get("name") for p in corners.get("process") or []]
            temperatures = corners.get("temperature_c")
            measurements = [m.get("name") for m in request.get("measurements") or []]
            if (
                tuple(names) != ITEM7_PROCESS
                or tuple(temperatures or ()) != ITEM7_TEMPERATURES
                or tuple(measurements) != ITEM7_MEASUREMENTS
            ):
                problems.append(
                    f"{where}: {request_path.name} covers process {names}, "
                    f"temperatures {temperatures}, measurements {measurements}; "
                    "expected the process x temperature grid with measurements "
                    f"{list(ITEM7_MEASUREMENTS)}"
                )
            if (request.get("models") or {}).get("pdk") != ITEM7_PDK:
                problems.append(
                    f"{where}: {request_path.name} names PDK "
                    f"{(request.get('models') or {}).get('pdk')!r}, expected "
                    f"{ITEM7_PDK!r}"
                )
        if bench.get("corner_count") != corners_per_request:
            problems.append(
                f"{where} reports corner_count {bench.get('corner_count')!r}, "
                f"expected {corners_per_request}"
            )
        if bench.get("measurement_names") != list(ITEM7_MEASUREMENTS):
            problems.append(
                f"{where} reports measurements {bench.get('measurement_names')!r}, "
                f"expected {list(ITEM7_MEASUREMENTS)}"
            )
        if _repo_path(bench.get("schematic_netlist")) != dut:
            problems.append(
                f"{where} compares schematic netlist "
                f"{bench.get('schematic_netlist')!r}, expected the committed "
                f"schematic DUT {dut!r}"
            )
        sides = bench.get("sides") or {}
        if (
            not isinstance(sides, dict)
            or sorted(sides) != sorted(ITEM7_SIDES)
            or bench.get("nothing_simulated_corners")
        ):
            problems.append(
                f"{where}: both legs must have simulated every corner (sides "
                f"{sorted(sides) if isinstance(sides, dict) else sides!r}, "
                f"nothing_simulated_corners "
                f"{bench.get('nothing_simulated_corners')!r})"
            )
            continue
        for side in ITEM7_SIDES:
            leg = sides[side] or {}
            remote = (leg.get("environment") or {}).get("remote") or {}
            pdk = ((remote.get("worker_environment") or {}).get("pdk") or {}).get(
                "variant"
            )
            if (
                not remote.get("job_id")
                or remote.get("state") != "done"
                or str(remote.get("exit_code")) != "0"
                or remote.get("runner_compatibility") != "match"
            ):
                problems.append(
                    f"{where}: {side} leg is not a clean batch job (job "
                    f"{remote.get('job_id')!r}, state {remote.get('state')!r}, "
                    f"exit {remote.get('exit_code')!r}, runner_compatibility "
                    f"{remote.get('runner_compatibility')!r})"
                )
            if pdk != ITEM7_PDK:
                problems.append(
                    f"{where}: {side} leg ran on PDK variant {pdk!r}, expected "
                    f"{ITEM7_PDK!r}"
                )
            leg_corners = leg.get("corners") or []
            unpassed = sorted(
                str(c.get("corner_id"))
                for c in leg_corners
                if c.get("status") != "pass"
            )
            actual_corners = Counter(c.get("corner_id") for c in leg_corners)
            if unpassed or actual_corners != expected_corners:
                problems.append(
                    f"{where}: {side} leg returned {len(leg_corners)} corners, "
                    f"{len(unpassed)} not passing {unpassed}; expected "
                    f"{corners_per_request} passing, "
                    f"missing {list((expected_corners - actual_corners).elements())}, "
                    f"unexpected {list((actual_corners - expected_corners).elements())}"
                )

    expected_comparisons = Counter(
        (request_path.stem, corner, measurement)
        for request_path in ITEM7_REQUESTS
        for corner in expected_corners
        for measurement in ITEM7_MEASUREMENTS
    )
    expected_rows = len(expected_comparisons)
    rows = report["delta"]
    actual_comparisons = Counter()
    for row in rows:
        key = (row.get("testbench"), row.get("corner_id"), row.get("measurement"))
        actual_comparisons[key] += 1
        if row.get("status") != "pass" or "error" in row or not (
            _finite(row.get("schematic_value"))
            and _finite(row.get("extracted_value"))
            and _finite(row.get("delta_pct"))
        ):
            problems.append(
                f"{label}: delta row {key} is not a "
                f"finite comparison on both legs (status "
                f"{row.get('status')!r}, schematic "
                f"{row.get('schematic_value')!r}, extracted "
                f"{row.get('extracted_value')!r})"
            )
    if actual_comparisons != expected_comparisons:
        points = {(bench, corner) for bench, corner, _ in actual_comparisons}
        problems.append(
            f"{label}: report compares {len(rows)} delta rows over "
            f"{len(points)} points; expected {expected_rows} rows, "
            f"each point carrying every measurement once; "
            f"missing {list((expected_comparisons - actual_comparisons).elements())}, "
            f"unexpected {list((actual_comparisons - expected_comparisons).elements())}"
        )
    coverage = report.get("coverage") or {}
    checked = coverage.get("checked") or []
    skipped = coverage.get("skipped") or []
    inapplicable = coverage.get("inapplicable") or []
    if (
        coverage.get("nothing_checked") is not False
        or skipped
        or inapplicable
        or len(checked) != expected_rows
    ):
        problems.append(
            f"{label}: coverage says the comparison was partial (checked "
            f"{len(checked)}, skipped {len(skipped)}, inapplicable "
            f"{len(inapplicable)}, nothing_checked "
            f"{coverage.get('nothing_checked')!r}); expected all "
            f"{expected_rows} rows checked"
        )
    for field in (
        "pin_count_mismatch",
        "pin_order_mismatch",
        "flat_dut_mismatch",
        "backend_failure",
        "unfinished",
    ):
        if report.get(field):
            problems.append(
                f"{label}: report carries the {field} diagnostic, so the two "
                f"legs did not bind or a leg did not finish: "
                f"{json.dumps(report.get(field))[:200]}"
            )
    if (
        report.get("passed") != expected_rows
        or report.get("failed")
        or report.get("errored")
        or report.get("schematic_failed")
    ):
        problems.append(
            f"{label}: report counts passed {report.get('passed')!r}, failed "
            f"{report.get('failed')!r}, errored {report.get('errored')!r}, "
            f"schematic_failed {report.get('schematic_failed')!r}; expected "
            f"{expected_rows} passed and nothing else"
        )
    bias = report.get("body_bias") or {}
    if bias.get("status") != "biased" or bias.get("unbiased_device_count") != 0:
        problems.append(
            f"{label}: body_bias is {{status: {bias.get('status')!r}, "
            f"unbiased_device_count: {bias.get('unbiased_device_count')!r}}}; "
            "signoff/README.md's item-7 claim states the post-layout numbers "
            "were measured on a biased netlist -- re-read the block and "
            "re-state the claim, or re-run with the bodies tied"
        )

    row = next(
        (it for it in fresh.get("items", []) if str(it.get("id")) == "7"), None
    )
    citation = (row or {}).get("citation") or {}
    if not row or row.get("status") != "met" or citation.get("kind") != "pex":
        problems.append(
            "item 7 does not grade met on a `pex` citation (re-grade per "
            "signoff/README.md's refresh contract)"
        )
        return problems
    expected_records = Counter((role, path, "verified") for role, path in expected_inputs.items())
    actual_records = Counter(
        (entry.get("role"), entry.get("path"), entry.get("status"))
        for entry in citation.get("pex_inputs") or []
    )
    if citation.get("input_verified") is not True or actual_records != expected_records:
        problems.append(
            f"{label}: the grader could not verify every input of the cited report "
            f"(input_verified {citation.get('input_verified')!r}, "
            f"missing {list((expected_records - actual_records).elements())}, "
            f"unexpected {list((actual_records - expected_records).elements())})"
        )
    if (citation.get("body_bias") or {}).get("status") != bias.get("status"):
        problems.append(
            "item 7 citation: the grade's body_bias disagrees with the report"
        )
    return problems


REQUIRED_CHECK_WORKFLOWS = (
    "artifact-manifests",
    "cell-generator",
    "doc-citations",
    "netlist-consistency",
    "offline-suites",
    "signoff",
    "sim-append-only",
)

NON_REQUIRED_WORKFLOWS: tuple[str, ...] = ()


def _stripped_text_and_on_body(path: Path) -> tuple[str, str] | None:
    """(comment-stripped text, ``on:``-block body) of a workflow file, or
    None when the file is missing. Comment stripping must run before any
    match so a trigger named only in a comment never counts."""
    if not path.is_file():
        return None
    lines = [
        re.sub(r"(^|\s)#.*$", "", ln).rstrip()
        for ln in path.read_text().splitlines()
    ]
    lines = [ln for ln in lines if ln.strip()]
    text = "\n".join(lines)
    on = re.search(r"^on:\n((?:[ ]+.*\n|\n)*)", text + "\n", re.M)
    return text, (on.group(1) if on else "")


def verify_workflow_concurrency() -> list[str]:
    """Configuration check on the workflows feeding the required-check
    ruleset (issues #153, #429): all seven keep the pull_request and
    merge_group triggers -- merge_group is what makes each required
    context report on the merge queue's trial-merge commit, so dropping
    it leaves PRs green while queued PRs wait forever on a context that
    never reports. The signoff workflow additionally keeps the
    push-to-main trigger, its ref-specific concurrency group, and
    cancel-in-progress unconditionally false (no started run is
    cancelled). Text-based on purpose: CI runs this with python3 only, no
    YAML parser. The tuple set is completeness-checked too (issues
    #431, #434): any .github/workflows/*.yml or *.yaml basename in
    neither tuple is a problem -- an 8th workflow promoted to a required
    context would otherwise inherit no merge_group assertion -- a
    basename present as both foo.yml and foo.yaml is its own problem
    (GitHub Actions honours both extensions, so both files would run),
    and a NON_REQUIRED_WORKFLOWS entry whose file is gone is a stale
    exempt entry."""
    problems: list[str] = []
    parsed_by_rel: dict[str, tuple[str, str]] = {}
    for name in REQUIRED_CHECK_WORKFLOWS:
        rel = f".github/workflows/{name}.yml"
        parsed = _stripped_text_and_on_body(REPO_ROOT / rel)
        if parsed is None:
            problems.append(f"{rel} is missing")
            continue
        parsed_by_rel[rel] = parsed
        _, on_body = parsed
        if not re.search(r"^  pull_request:", on_body, re.M):
            problems.append(f"{rel}: missing the pull_request trigger")
        if not re.search(r"^  merge_group:", on_body, re.M):
            problems.append(
                f"{rel}: missing the merge_group trigger (without it the "
                "required context never reports on the merge queue's "
                "trial-merge commit and queued PRs wait indefinitely)"
            )
    wf_dir = REPO_ROOT / ".github/workflows"
    present = sorted(
        p
        for p in list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml"))
        if p.is_file()
    )
    by_stem: dict[str, list[Path]] = {}
    for path in present:
        by_stem.setdefault(path.stem, []).append(path)
    for paths in sorted(by_stem.values()):
        if len(paths) < 2:
            continue
        rels = [str(p.relative_to(REPO_ROOT)) for p in paths]
        problems.append(
            f"{' and '.join(rels)} share one basename -- GitHub Actions "
            "honours both extensions, so both workflows would run; keep "
            "the workflow in a single file"
        )
    for path in present:
        if (
            path.stem in REQUIRED_CHECK_WORKFLOWS
            or path.stem in NON_REQUIRED_WORKFLOWS
        ):
            continue
        rel = path.relative_to(REPO_ROOT)
        problems.append(
            f"{rel} is in neither "
            "REQUIRED_CHECK_WORKFLOWS nor NON_REQUIRED_WORKFLOWS -- if it "
            "feeds the required-check ruleset add it to "
            "REQUIRED_CHECK_WORKFLOWS, if it is deliberately out of the "
            "ruleset add it to NON_REQUIRED_WORKFLOWS"
        )
    for name in NON_REQUIRED_WORKFLOWS:
        if name not in by_stem:
            problems.append(
                f"NON_REQUIRED_WORKFLOWS lists {name} but "
                f".github/workflows/{name}.yml (or .yaml) does not exist "
                "-- remove the stale exempt entry"
            )
    rel = ".github/workflows/signoff.yml"
    parsed = parsed_by_rel.get(rel)
    if parsed is None:
        return problems
    text, on_body = parsed
    if not (
        re.search(r"^  push:", on_body, re.M)
        and re.search(r"^    branches: \[main\]\s*$", on_body, re.M)
    ):
        problems.append(f"{rel}: missing the push-to-main trigger")
    conc = re.search(r"^concurrency:\n((?:[ ]+.*\n)+)", text + "\n", re.M)
    body = conc.group(1) if conc else ""
    if not re.search(
        r"^  group: signoff-\$\{\{ github\.ref \}\}\s*$", body, re.M
    ):
        problems.append(
            f"{rel}: concurrency group must stay 'signoff-${{{{ github.ref }}}}'"
        )
    cancels = re.findall(r"^  cancel-in-progress:\s*(\S+)\s*$", body, re.M)
    if cancels != ["false"]:
        problems.append(
            f"{rel}: concurrency.cancel-in-progress must be the literal "
            f"false (found {cancels or 'none'}); a started signoff run must "
            "never be cancelled"
        )
    return problems


def main() -> None:
    if not MANIFEST.is_file():
        sys.exit(f"missing {MANIFEST.relative_to(REPO_ROOT)}")
    if not COMMITTED_REPORT.is_file():
        sys.exit(
            "missing signoff/signoff-report.json (the committed verdict of "
            "record) -- generate it with the command in signoff/README.md and "
            "commit it alongside the manifest"
        )
    manifest = json.loads(MANIFEST.read_text())
    committed = json.loads(COMMITTED_REPORT.read_text())

    fresh = fresh_signoff(MANIFEST)

    problems = []
    problems += grade_drift(fresh, committed)
    problems += verify_pins(manifest)
    problems += verify_post_layout_citation(manifest, fresh)
    problems += verify_bindings(fresh)
    problems += verify_inventories()
    problems += verify_workflow_concurrency()
    if problems:
        fail(problems)

    t1_met = fresh["t1_met_count"]
    t1_total = fresh["t1_item_count"]
    tier = fresh["tier"] or f"below T1 ({t1_met}/{t1_total} T1 items met)"
    print(f"OK: fresh klt signoff grade == committed signoff/signoff-report.json")
    print(f"OK: every pinned citation's content_hash matches the current artifact bytes")
    if ITEM7_WITHDRAWN:
        print("OK: item 7's citation is withdrawn and the item does not grade met")
    else:
        print(
            "OK: item 7's cited klt pex report compares the full corner subset "
            "on both legs, on a biased extraction, from verified inputs"
        )
    print(f"OK: items {', '.join(ARTIFACT_BOUND_ITEMS)} that grade met are bound to their audited artifact (input_verified)")
    print(f"OK: every path the committed inventories list exists")
    print(f"OK: signoff workflow keeps both triggers, its ref group, and cancel-in-progress: false")
    print(f"OK: klt pin {fresh['source_doc_content_hash']} rulebook, {t1_total} T1 items -> {tier}")


if __name__ == "__main__":
    main()
