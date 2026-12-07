#!/usr/bin/env python3
"""Tests for signoff/verify-work-plan-region.py (the plan-region guard).

Stdlib ``unittest`` only, so the CI job that runs the guard needs no pip
install. Fixtures are throwaway directories holding a ``WORK_PLAN.md``;
nothing under the real repository is written.

The two principal fixtures are built from the shapes of the two commits the
issue names: ``9f03c31d`` (PR #445, renderer output with no stamp — must
pass) and ``97c84f9c`` (PR #446, a ``_Generated:`` stamp as the region's
first line plus six ``*(held)*`` suffixes inside the markers — must also
pass). Since Loom's #13909 stamp-on-write the Guide's splice step writes
exactly that stamp line and ``strip_plan_stamp()`` drops it before the body
comparison, so it is the one ``_Generated:`` line the guard carves out
(issue #597), and the suffixes are what the resynced renderer emits itself
since ``a39aa0d3b``, issue #536). A stamp of any other shape, anywhere but
the first line, or repeated must still fail on the offending line, as must
every other ``_Generated:`` line (issue #448).

Run (CI: ``.github/workflows/doc-citations.yml``)::

    python3 -I signoff/test_verify_work_plan_region.py

``pytest`` collects it too.
"""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location(
    "verify_work_plan_region", HERE / "verify-work-plan-region.py"
)
vwpr = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(vwpr)

# Shape of 9f03c31d (PR #445): what render_plan_body() actually emits — no
# _Generated line, suffixes only from the allowed set.
CLEAN_PLAN = """\
# Work Plan

This roadmap is generated from the current GitHub label state by the Loom Guide role.

<!-- guide:plan-body:start -->
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — only a human merge decision is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#337**: Measure running Iq at per-die calibrated codes for w3r65 and w2.5r75 before row 4 adoption

## Important

`loom:important`; taken before unlabelled work.

- **#70**: Item 7: produce a grader-readable klt pex report for the current rcosc_top layout
- **#202**: T1 item 6 (Monte Carlo): klt yield campaigns for DR-0019 statistical rows 2, 4 and 5
- **#317**: Rows 4/5: trim-bank switch supply dependence (ss) and comparator-H hot/low-V delay collapse (ff)

## Ready

Human-approved issues ready for implementation (`loom:issue`).

_None._

## Proposed

Issues carrying `loom:curated`.

- **#202**: T1 item 6 (Monte Carlo): klt yield campaigns for DR-0019 statistical rows 2, 4 and 5 *(curated)*
- **#337**: Measure running Iq at per-die calibrated codes for w3r65 and w2.5r75 before row 4 adoption *(curated)*

## Epics

- **#5**: Track the gap to T1 sim-validated / bronze (klayout-tools design-evidence tiers)

## Backlog Balance

| Bucket | Count |
|------|-------|
| Very important | 1 |
| Important | 3 |
| Curated | 2 |
| Active epics | 1 |
<!-- guide:plan-body:end -->

(Region ends above; hand-maintained notes live below.)
"""

# Shape of 97c84f9c (PR #446): same plan plus the Guide's snapshot stamp
# directly inside the start marker and *(held)* suffixes — bare on the
# Important and Epics bullets, stacked after *(curated)* on the Proposed
# bullets. Both halves are Guide-written, so the shape passes: the stamp is
# the fixed-shape first line splice_plan_body emits (issue #597), and the
# suffixes are exactly what held_sfx in .loom/roles/guide.md (a39aa0d3b)
# emits on a held bullet (issue #536).
ANNOTATED_PLAN = CLEAN_PLAN.replace(
    "<!-- guide:plan-body:start -->\n## Operator Attention",
    "<!-- guide:plan-body:start -->\n"
    "_Generated: 2026-11-20T06:21:08Z (snapshot; compare against live labels)_\n"
    "## Operator Attention",
).replace(
    "- **#70**: Item 7: produce a grader-readable klt pex report "
    "for the current rcosc_top layout\n",
    "- **#70**: Item 7: produce a grader-readable klt pex report "
    "for the current rcosc_top layout *(held)*\n",
).replace(
    "- **#202**: T1 item 6 (Monte Carlo): klt yield campaigns "
    "for DR-0019 statistical rows 2, 4 and 5\n",
    "- **#202**: T1 item 6 (Monte Carlo): klt yield campaigns "
    "for DR-0019 statistical rows 2, 4 and 5 *(held)*\n",
).replace(
    "- **#317**: Rows 4/5: trim-bank switch supply dependence (ss) "
    "and comparator-H hot/low-V delay collapse (ff)\n",
    "- **#317**: Rows 4/5: trim-bank switch supply dependence (ss) "
    "and comparator-H hot/low-V delay collapse (ff) *(held)*\n",
).replace(
    "rows 2, 4 and 5 *(curated)*\n",
    "rows 2, 4 and 5 *(curated)* *(held)*\n",
).replace(
    "w3r65 and w2.5r75 before row 4 adoption *(curated)*\n",
    "w3r65 and w2.5r75 before row 4 adoption *(curated)* *(held)*\n",
).replace(
    "- **#5**: Track the gap to T1 sim-validated / bronze "
    "(klayout-tools design-evidence tiers)\n",
    "- **#5**: Track the gap to T1 sim-validated / bronze "
    "(klayout-tools design-evidence tiers) *(held)*\n",
)

MINIMAL_PLAN = """\
# Work Plan

<!-- guide:plan-body:start -->
## Ready

- **#1**: A title *(curated)*
<!-- guide:plan-body:end -->
"""

START_MARKER_LINE = "<!-- guide:plan-body:start -->\n"
# The Guide's stamp, in the exact fixed shape plan_stamp_line() prints
# (issue #597) — here the literal line PR #596's head 3db505de carried.
STAMP = "_Generated: 2026-12-07T06:01:46Z (snapshot; compare against live labels)_"
# Shape of PR #596's head 3db505de: 9f03c31d's renderer output with the
# Guide's splice-written stamp as the region's first line — must pass.
STAMPED_PLAN = CLEAN_PLAN.replace(
    START_MARKER_LINE + "## Operator Attention",
    START_MARKER_LINE + STAMP + "\n## Operator Attention",
)


class PlanDir:
    def __init__(self, plan_text: str | None):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        if plan_text is not None:
            (self.root / "WORK_PLAN.md").write_text(plan_text, encoding="utf-8")

    def close(self):
        self._tmp.cleanup()


def line_of(text: str, needle: str, occurrence: int = 1) -> int:
    """1-based line of the ``occurrence``-th (1-based) copy of ``needle``."""
    at = -1
    for _ in range(occurrence):
        at = text.index(needle, at + 1)
    return text[:at].count("\n") + 1


def stamped(after_marker: str) -> str:
    """MINIMAL_PLAN with ``after_marker`` directly after the start marker."""
    return MINIMAL_PLAN.replace(START_MARKER_LINE, START_MARKER_LINE + after_marker)


class WorkPlanRegionGuardTest(unittest.TestCase):
    def make(self, plan_text: str | None) -> Path:
        d = PlanDir(plan_text)
        self.addCleanup(d.close)
        return d.root

    def test_clean_tree_shape_passes(self):
        # Blob shape of 9f03c31d (PR #445): no stamp at all — a region written
        # before #13909 — still passes when its contents are valid.
        root = self.make(CLEAN_PLAN)
        self.assertEqual(vwpr.find_findings(root), [])
        self.assertEqual(vwpr.main(root), 0)

    def test_stamp_first_line_passes(self):
        # Blob shape of PR #596's head 3db505de: the Guide's splice-written
        # stamp as the region's first line is the one _Generated: line the
        # guard accepts (issue #597) — on the real plan and on the minimal one.
        for name, plan in (
            ("PR #596", STAMPED_PLAN),
            ("minimal", stamped(STAMP + "\n")),
        ):
            with self.subTest(plan=name):
                self.assertEqual(plan.count(STAMP), 1)
                root = self.make(plan)
                self.assertEqual(vwpr.find_findings(root), [])
                self.assertEqual(vwpr.main(root), 0)

    def test_annotated_tree_shape_passes(self):
        # Blob shape of 97c84f9c (PR #446): the stamp line plus the six
        # *(held)* suffixes, exactly as that commit wrote them. Both halves
        # are Guide-written — the stamp is the carve-out (issue #597), the
        # suffixes renderer-emittable (issue #536) — so nothing is a finding.
        self.assertEqual(ANNOTATED_PLAN.count("_Generated:"), 1)
        root = self.make(ANNOTATED_PLAN)
        self.assertEqual(vwpr.find_findings(root), [])
        self.assertEqual(vwpr.main(root), 0)

    def assert_single_generated_finding(self, plan: str, line: str, occurrence: int = 1):
        root = self.make(plan)
        findings = vwpr.find_findings(root)
        self.assertEqual(vwpr.main(root), 1)
        self.assertEqual(len(findings), 1, findings)
        at = line_of(plan, line, occurrence)
        self.assertTrue(
            findings[0].startswith(f"WORK_PLAN.md:{at}:") and "'_Generated:'" in findings[0],
            findings,
        )

    def test_stamp_malformed_fails(self):
        # The exception is the fixed shape alone: on the first line, every
        # other _Generated: line is still a hand annotation and is flagged
        # where it sits (issue #448).
        for old, new in (
            ("T06", " 06"),
            ("46Z", "46+00:00"),
            ("46Z", "Z"),
            ("(snapshot; compare against live labels)", "(snapshot)"),
            (")_", ")"),
            ("labels)_", "labels)_ "),
            ("labels)_", "labels)_ note"),
            ("12-07", "12-7"),
            ("_Generated:", " _Generated:"),
        ):
            with self.subTest(change=f"{old!r} -> {new!r}"):
                line = STAMP.replace(old, new, 1)
                self.assertNotEqual(line, STAMP)
                self.assert_single_generated_finding(stamped(line + "\n"), line)

    def test_stamp_misplaced_fails(self):
        # The exception is the physical line directly after the start marker
        # only. A blank line before the stamp, a stamp below the first body
        # line, one on the marker's own line and one just above the end
        # marker are all outside it, each flagged on its own line.
        end_marker_line = "<!-- guide:plan-body:end -->\n"
        after_ready = "## Ready\n" + STAMP + "\n"
        for name, plan in (
            ("blank line before", stamped("\n" + STAMP + "\n")),
            ("below first body line", MINIMAL_PLAN.replace("## Ready\n", after_ready)),
            ("on the marker line", MINIMAL_PLAN.replace(
                START_MARKER_LINE,
                "<!-- guide:plan-body:start -->" + STAMP + "\n",
            )),
            ("above end marker", MINIMAL_PLAN.replace(end_marker_line, STAMP + "\n" + end_marker_line)),
        ):
            with self.subTest(case=name):
                self.assert_single_generated_finding(plan, STAMP)

    def test_stamp_repeated_fails_on_the_later_copy(self):
        # The first-line stamp is accepted; a second copy further down is a
        # hand annotation and is the only finding, on its own line.
        plan = stamped(STAMP + "\n").replace("## Ready\n", "## Ready\n" + STAMP + "\n")
        self.assert_single_generated_finding(plan, STAMP, occurrence=2)

    def test_mid_line_tag_in_title_passes(self):
        # The renderer interpolates an issue title verbatim after the bullet
        # number, so a *(tag)* inside the title is not an annotation. Only
        # the contiguous suffix run at end of line is checked (issue #452).
        # The tag must be one the renderer cannot emit, or the test proves
        # nothing now that *(held)* is allowed.
        body = (
            "- **#5**: Track *(blocked)* the gap *(curated)*\n"
            "- **#5**: Track *(blocked)* the gap\n"
        )
        plan = MINIMAL_PLAN.replace("- **#1**: A title *(curated)*\n", body)
        root = self.make(plan)
        self.assertEqual(vwpr.find_findings(root), [])

    def test_trailing_held_tag_passes_in_either_order(self):
        # The run is checked per suffix, wherever the suffix sits in it.
        rows = (
            "- **#5**: Track the gap *(curated)* *(held)*",
            "- **#5**: Track the gap *(held)* *(curated)*",
            "- **#5**: Track the gap *(held)*",
            "- **#5**: Track the gap *(held)*   ",
        )
        for row in rows:
            with self.subTest(row=row):
                plan = MINIMAL_PLAN.replace("- **#1**: A title *(curated)*", row)
                root = self.make(plan)
                self.assertEqual(vwpr.find_findings(root), [])

    def test_generated_line_flagged_with_line_number(self):
        plan = MINIMAL_PLAN.replace(
            "## Ready\n", "_Generated: 2026-11-20T06:21:08Z (snapshot)_\n## Ready\n"
        )
        root = self.make(plan)
        findings = vwpr.find_findings(root)
        self.assertEqual(len(findings), 1, findings)
        self.assertTrue(findings[0].startswith("WORK_PLAN.md:4:"), findings)

    def test_allowed_suffixes_pass(self):
        body = "".join(
            f"- **#1**: A title *({tag})*\n" for tag in ("curated", "architect", "hermit")
        )
        plan = MINIMAL_PLAN.replace("- **#1**: A title *(curated)*\n", body)
        root = self.make(plan)
        self.assertEqual(vwpr.find_findings(root), [])

    def test_held_suffixes_pass(self):
        # held_sfx appends *(held)* to any bucket bullet, after the section
        # tag when there is one; approved_hold_suffix() puts *(held)* or
        # *(held: <reason>)* on Approved / Operator Attention rows, whose
        # reason is sanitised PR-body free text capped at 160 characters
        # (issue #536).
        suffixes = (
            " *(held)*",
            " *(curated)* *(held)*",
            " *(architect)* *(held)*",
            " *(hermit)* *(held)*",
            " *(held: blocked by #12)*",
            " *(curated)* *(held: blocked by #12)*",
            " *(held: needs operator sign-off, per PR #12 review)*",
            " *(held: " + "x" * 159 + "…)*",
            " — closes #12, #34 *(held: blocked by #56)*",
        )
        body = "".join(f"- **#1**: A title{sfx}\n" for sfx in suffixes)
        plan = MINIMAL_PLAN.replace("- **#1**: A title *(curated)*\n", body)
        root = self.make(plan)
        self.assertEqual(vwpr.find_findings(root), [])

    def test_disallowed_suffixes_fail(self):
        # "held:" and "held: " are a hold marker with no reason; the renderer
        # degrades that to bare *(held)* and never writes either form.
        for tag in ("blocked", "wip", "held:", "held: ", ""):
            with self.subTest(tag=tag):
                plan = MINIMAL_PLAN.replace(
                    "*(curated)*", f"*({tag})*" if tag else "*()*"
                )
                root = self.make(plan)
                findings = vwpr.find_findings(root)
                self.assertEqual(len(findings), 1, findings)
                self.assertIn(f"'*({tag})*'", findings[0])

    def test_stacked_suffix_caught_per_suffix(self):
        plan = MINIMAL_PLAN.replace(
            "*(curated)*", "*(curated)* *(blocked)*"
        )
        root = self.make(plan)
        findings = vwpr.find_findings(root)
        self.assertEqual(len(findings), 1, findings)
        self.assertIn("'*(blocked)*'", findings[0])

    def test_finding_names_every_allowed_suffix(self):
        plan = MINIMAL_PLAN.replace("*(curated)*", "*(blocked)*")
        root = self.make(plan)
        findings = vwpr.find_findings(root)
        self.assertEqual(len(findings), 1, findings)
        for allowed in (
            "*(curated)*", "*(architect)*", "*(hermit)*",
            "*(held)*", "*(held: <reason>)*",
        ):
            self.assertIn(allowed, findings[0])

    def test_missing_markers_fail(self):
        for which, plan in (
            ("both", "# Work Plan\n\nNothing generated here.\n"),
            ("start", MINIMAL_PLAN.replace("<!-- guide:plan-body:start -->\n", "")),
            ("end", MINIMAL_PLAN.replace("<!-- guide:plan-body:end -->\n", "")),
        ):
            with self.subTest(which=which):
                root = self.make(plan)
                findings = vwpr.find_findings(root)
                self.assertEqual(vwpr.main(root), 1)
                self.assertTrue(
                    any("missing <!-- guide:plan-body:" in f for f in findings),
                    findings,
                )

    def test_duplicated_marker_fails(self):
        marker_line = "<!-- guide:plan-body:start -->\n"
        plan = MINIMAL_PLAN + MINIMAL_PLAN[MINIMAL_PLAN.index(marker_line):]
        root = self.make(plan)
        findings = vwpr.find_findings(root)
        self.assertEqual(vwpr.main(root), 1)
        self.assertTrue(
            any("duplicate <!-- guide:plan-body:start -->" in f for f in findings),
            findings,
        )

    def test_out_of_order_markers_fail(self):
        plan = (
            "# Work Plan\n\n"
            "<!-- guide:plan-body:end -->\n"
            "- **#1**: A title *(curated)*\n"
            "<!-- guide:plan-body:start -->\n"
        )
        root = self.make(plan)
        findings = vwpr.find_findings(root)
        self.assertEqual(vwpr.main(root), 1)
        self.assertTrue(
            any("out of order" in f for f in findings), findings
        )

    def test_annotations_outside_region_ignored(self):
        plan = MINIMAL_PLAN.replace(
            "<!-- guide:plan-body:end -->\n",
            "<!-- guide:plan-body:end -->\n\n"
            "_Generated: 2099-01-01T00:00:00Z (notes area)_\n"
            "- A hand note kept deliberately *(held)*\n",
        )
        root = self.make(plan)
        self.assertEqual(vwpr.find_findings(root), [])

    def test_empty_region_passes(self):
        plan = (
            "# Work Plan\n\n"
            "<!-- guide:plan-body:start --><!-- guide:plan-body:end -->\n"
        )
        root = self.make(plan)
        self.assertEqual(vwpr.find_findings(root), [])

    def test_missing_file_fails(self):
        root = self.make(None)
        findings = vwpr.find_findings(root)
        self.assertEqual(vwpr.main(root), 1)
        self.assertTrue(any("file not found" in f for f in findings), findings)


if __name__ == "__main__":
    unittest.main()
