#!/usr/bin/env python3
"""Synthetic negative tests for the artifact-provenance and binding guards in
signoff/verify-report.py (issue #165).

Covers ``verify_pins``, ``_binding_shape_problems``, ``verify_bindings``,
``verify_inventories``, ``verify_power_delivery_citation`` and, for T1 item
7's ``klt pex`` citation, ``verify_post_layout_citation`` (issue #70).
Grade-row comparison (``grade_drift``) is owned by
test_verify_report_drift.py (#163).

Stdlib ``unittest`` only. Each test builds a valid synthetic repository tree in
a temporary directory with REAL sha256 digests computed from the fixture
bytes, repoints the module's REPO_ROOT / artifact tables at it, then breaks
exactly one condition. No klt, PDK, simulator, network, or committed evidence
is read or written.

Run (CI: ``.github/workflows/offline-suites.yml``)::

    python3 -I signoff/test_verify_report_artifacts.py
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location("verify_report", HERE / "verify-report.py")
vr = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(vr)

# Module attributes the fixture repoints; restored after every test.
_PATCHED = (
    "REPO_ROOT",
    "PINNED_ARTIFACTS",
    "INVENTORIES",
    "LVS_ENVELOPE",
    "LVS_INPUTS",
    "ITEM11_ERC_ENVELOPE",
    "ITEM11_ERC_ARTIFACT",
    "ITEM11_ERC_SPEC",
    "ITEM7_WITHDRAWN",
    "ITEM7_REPORT",
    "ITEM7_EXTRACTED",
    "ITEM7_REQUESTS",
    "ITEM7_DUT",
)

GDS = "layout/cells/rcosc_top.gds"
SPEC = "layout/erc-supply-spec.json"
ERC = "layout/reports/rcosc_top.erc.json"
LVS = "layout/reports/rcosc_top.lvs.json"
DRC = "layout/reports/rcosc_top.drc-pdk.json"
EXTRACTED = "layout/reports/rcosc_top.extracted.spice"
REFSPICE = "layout/lvs_ref/rcosc_top.spice"
DESIGN_INV = "signoff/design-sources-inventory.md"
TB_INV = "signoff/testbench-inventory.md"
PROPOSAL = "docs/chipalooza/challenge-5-proposal.md"
WORKFLOW = ".github/workflows/signoff.yml"
KLT_PEX = "sim/pvt-postlayout/klt-pex"
PEXDIR = "sim/pvt-postlayout/results/20261219T162816Z-klt-pex"
PEX = PEXDIR + "/rcosc_top.klt-pex.json"
PEXNET = PEXDIR + "/rcosc_top.pex.spice"
PEXDUT = KLT_PEX + "/rcosc_top_schematic.spice"
# (request, body, VDD): one request per VDD, the shape gen_requests.py writes.
PEXREQUESTS = tuple(
    (f"{KLT_PEX}/request_{tag}.json", f"{KLT_PEX}/tb_{tag}.spice", vdd)
    for tag, vdd in zip(("v30", "v33", "v36"), ("3.0", "3.3", "3.6"))
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inventory_text(paths):
    rows = "".join(f"| `{p}` | purpose |\n" for p in paths)
    return "# inventory\n\n| Path | Purpose |\n|---|---|\n" + rows


def repo_ref(rel):
    return {"path": rel, "scope": "repo"}


class Fixture:
    """A valid synthetic tree plus the manifest/fresh-report that match it."""

    def __init__(self, root: Path):
        self.root = root
        self.write(GDS, b"gds-bytes-v1")
        self.write(SPEC, b'{"supply": "VDD"}')
        self.write(PROPOSAL, b"proposal")
        self.write(WORKFLOW, b"name: signoff\n")
        self.write(EXTRACTED, b"extracted netlist")
        self.write(REFSPICE, b"reference netlist")
        self.write("signoff/listed-a.txt", b"a")
        self.write("signoff/listed-b.txt", b"b")
        self.write(DESIGN_INV, inventory_text(["signoff/listed-a.txt"]).encode())
        self.write(TB_INV, inventory_text(["signoff/listed-b.txt"]).encode())

        gds = sha(self.read(GDS))
        # item -> (envelope rel path, artifact rel path, bound?)
        self.table = {
            "1": ("signoff/design-sources-envelope.json", DESIGN_INV, True),
            "2": ("signoff/layout-envelope.json", GDS, True),
            "3": (DRC, GDS, False),
            "8": ("signoff/characterization-envelope.json", PROPOSAL, False),
            "9": ("signoff/testbench-envelope.json", TB_INV, True),
            "10": ("signoff/repo-hygiene-envelope.json", WORKFLOW, True),
        }
        self.manifest = {"evidence": {}}
        for item, (env, art, bound) in self.table.items():
            digest = sha(self.read(art))
            envelope = {"provenance": {"input": {"content_hash": "sha256:" + digest}}}
            if bound:
                envelope["kind"] = "generic"
                envelope["t1_item"] = int(item)
                envelope["provenance"]["input"]["path"] = {"path": art, "scope": "repo"}
            self.write_json(env, envelope)
            self.manifest["evidence"][item] = {"file": env, "content_hash": "sha256:" + digest}

        self.write_json(
            LVS,
            {
                "environment": {
                    "layout_sha256": sha(self.read(EXTRACTED)),
                    "reference_sha256": sha(self.read(REFSPICE)),
                }
            },
        )
        self.write_json(
            ERC,
            {
                "provenance": {
                    "input": {"content_hash": "sha256:" + gds},
                    "spec": {"content_hash": "sha256:" + sha(self.read(SPEC))},
                }
            },
        )
        self.manifest["evidence"]["11"] = [
            {"file": ERC, "content_hash": "sha256:" + gds},
            {"file": LVS},
        ]
        self.write_pex(gds)
        pex_inputs = [{"role": "reference_netlist", "path": PEXDUT, "status": "verified"}]
        for index, (request, body, _) in enumerate(PEXREQUESTS):
            for field, path in (("request", request), ("netlist", body), ("schematic_netlist", PEXDUT)):
                pex_inputs.append(
                    {"role": f"testbenches[{index}].{field}", "path": path, "status": "verified"}
                )
        self.fresh = {
            "items": [
                {
                    "id": int(i),
                    "status": "met",
                    "citation": {"artifact_binding": {"t1_item": int(i), "input_verified": True}},
                }
                for i in vr_bound_items()
            ]
            + [
                {
                    "id": 7,
                    "status": "met",
                    "citation": {
                        "kind": "pex",
                        "input_verified": True,
                        "pex_inputs": pex_inputs,
                        "body_bias": {"status": "biased"},
                    },
                }
            ]
        }

    def write_pex(self, gds):
        """Item 7's committed inputs and a passing `klt pex` report over them."""
        self.write(PEXDUT, b"* schematic DUT\n.subckt rcosc_top vdd vss clk\n.ends\n")
        self.write(PEXNET, b"extracted netlist")
        corners = [
            f"{proc}/novdd/{temp}C"
            for proc in vr.ITEM7_PROCESS
            for temp in vr.ITEM7_TEMPERATURES
        ]
        testbenches, delta = [], []
        for request, body, vdd in PEXREQUESTS:
            self.write(body, f"VDD vdd 0 DC {vdd}\n".encode())
            self.write_json(
                request,
                {
                    "netlist": body.rsplit("/", 1)[1],
                    "models": {"pdk": vr.ITEM7_PDK},
                    "corners": {
                        "process": [{"name": n} for n in vr.ITEM7_PROCESS],
                        "temperature_c": list(vr.ITEM7_TEMPERATURES),
                    },
                    "measurements": [{"name": n} for n in vr.ITEM7_MEASUREMENTS],
                },
            )
            leg = {
                "corners": [{"corner_id": c, "status": "pass"} for c in corners],
                "environment": {
                    "remote": {
                        "job_id": "klt-sim-fixture",
                        "state": "done",
                        "exit_code": "0",
                        "runner_compatibility": "match",
                        "worker_environment": {"pdk": {"variant": vr.ITEM7_PDK}},
                    }
                },
            }
            stem = request.rsplit("/", 1)[1].removesuffix(".json")
            testbenches.append(
                {
                    "request": repo_ref(request),
                    "netlist": repo_ref(body),
                    "schematic_netlist": repo_ref(PEXDUT),
                    "corner_count": len(corners),
                    "measurement_names": list(vr.ITEM7_MEASUREMENTS),
                    "nothing_simulated_corners": [],
                    "sides": {
                        "schematic": copy.deepcopy(leg),
                        "extracted": copy.deepcopy(leg),
                    },
                }
            )
            delta += [
                {
                    "testbench": stem,
                    "measurement": m,
                    "corner_id": c,
                    "schematic_value": 1.0,
                    "extracted_value": 0.7,
                    "delta_pct": -30.0,
                    "status": "pass",
                }
                for c in corners
                for m in vr.ITEM7_MEASUREMENTS
            ]
        self.write_json(
            PEX,
            {
                "status": "pass",
                "measurement": {"mode": "testbench"},
                "layout": repo_ref(GDS),
                "netlist": repo_ref(PEXNET),
                "reference_netlist": repo_ref(PEXDUT),
                "extraction": {"netlist_sha256": sha(self.read(PEXNET))},
                "testbenches": testbenches,
                "delta": delta,
                "coverage": {
                    "checked": [f"comparison:{i}" for i in range(len(delta))],
                    "skipped": [],
                    "inapplicable": [],
                    "nothing_checked": False,
                },
                "passed": len(delta),
                "failed": 0,
                "errored": 0,
                "schematic_failed": 0,
                "pin_count_mismatch": None,
                "pin_order_mismatch": None,
                "flat_dut_mismatch": None,
                "backend_failure": None,
                "unfinished": [],
                "body_bias": {"status": "biased", "unbiased_device_count": 0},
                "provenance": {"input": {"content_hash": "sha256:" + gds}},
            },
        )
        self.manifest["evidence"]["7"] = {"file": PEX, "content_hash": "sha256:" + gds}

    def write(self, rel, data):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def read(self, rel):
        return (self.root / rel).read_bytes()

    def write_json(self, rel, obj):
        self.write(rel, json.dumps(obj).encode())

    def load_json(self, rel):
        return json.loads(self.read(rel))

    def patch_module(self):
        r = self.root
        vr.REPO_ROOT = r
        vr.PINNED_ARTIFACTS = {
            **{i: (r / e, r / a) for i, (e, a, _) in self.table.items()},
            "7": (r / PEX, r / GDS),
        }
        vr.INVENTORIES = (r / DESIGN_INV, r / TB_INV)
        vr.LVS_ENVELOPE = r / LVS
        vr.LVS_INPUTS = ((r / EXTRACTED, "layout_sha256"), (r / REFSPICE, "reference_sha256"))
        vr.ITEM11_ERC_ENVELOPE = r / ERC
        vr.ITEM11_ERC_ARTIFACT = r / GDS
        vr.ITEM11_ERC_SPEC = r / SPEC
        vr.ITEM7_WITHDRAWN = False
        vr.ITEM7_REPORT = r / PEX
        vr.ITEM7_EXTRACTED = r / PEXNET
        vr.ITEM7_REQUESTS = {r / req: Decimal(vdd) for req, _, vdd in PEXREQUESTS}
        vr.ITEM7_DUT = r / PEXDUT


def vr_bound_items():
    return vr.ARTIFACT_BOUND_ITEMS


class Base(unittest.TestCase):
    def setUp(self):
        self._saved = {n: getattr(vr, n) for n in _PATCHED}
        self.addCleanup(self._restore)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.fx = Fixture(Path(tmp.name).resolve())
        self.fx.patch_module()

    def _restore(self):
        for n, v in self._saved.items():
            setattr(vr, n, v)

    def assertOneProblem(self, problems, *needles):
        self.assertEqual(len(problems), 1, problems)
        for n in needles:
            self.assertIn(n, problems[0])

    def assertProblem(self, problems, *needles):
        """One problem mentions every needle (a break may legitimately ring
        more than one bell)."""
        self.assertTrue(problems, "expected a problem")
        self.assertTrue(
            any(all(n in p for n in needles) for p in problems), problems
        )


class PinTests(Base):
    def pins(self):
        return vr.verify_pins(self.fx.manifest)

    def test_valid_fixture_has_no_problems(self):
        self.assertEqual(self.pins(), [])
        self.assertEqual(vr.verify_bindings(self.fx.fresh), [])
        self.assertEqual(vr.verify_inventories(), [])
        self.assertEqual(vr.verify_power_delivery_citation(self.fx.manifest["evidence"]), [])
        self.assertEqual(vr.verify_post_layout_citation(self.fx.manifest, self.fx.fresh), [])

    def test_gds_change_flags_item7_too(self):
        self.fx.write(GDS, b"gds-bytes-v2")
        self.assertOneProblem(
            [p for p in self.pins() if p.startswith("item 7 citation")],
            "item 7 citation",
            "changed since the evidence",
        )

    def test_artifact_bytes_changed_without_refreshing_digest(self):
        self.fx.write(WORKFLOW, b"name: signoff\n# edited\n")
        problems = self.pins()
        self.assertOneProblem(problems, "item 10 citation", "changed since the evidence")

    def test_gds_change_flags_every_citation_pinning_it(self):
        self.fx.write(GDS, b"gds-bytes-v2")
        joined = "\n".join(self.pins())
        self.assertIn("item 2 citation", joined)
        self.assertIn("item 3 citation", joined)
        self.assertIn("item 11 citation", joined)

    def test_manifest_pin_differs_from_envelope_hash(self):
        # Envelope still matches the artifact; only the manifest pin is wrong.
        self.fx.manifest["evidence"]["8"]["content_hash"] = "sha256:" + sha(b"other")
        self.assertOneProblem(self.pins(), "item 8 citation", "manifest pin", "does not match")

    def test_envelope_hash_differs_from_artifact_independently(self):
        # Manifest pin and envelope agree with each other but not the artifact.
        stale = "sha256:" + sha(b"stale")
        env = self.fx.load_json(DRC)
        env["provenance"]["input"]["content_hash"] = stale
        self.fx.write_json(DRC, env)
        self.fx.manifest["evidence"]["3"]["content_hash"] = stale
        problems = self.pins()
        self.assertOneProblem(problems, "item 3 citation", "currently hashes to")
        self.assertNotIn("manifest pin", problems[0])

    def test_missing_content_hash_pin_rejected(self):
        del self.fx.manifest["evidence"]["8"]["content_hash"]
        self.assertOneProblem(self.pins(), "item 8 citation", "content_hash pin")

    def test_manifest_cites_unexpected_file_rejected(self):
        self.fx.manifest["evidence"]["3"]["file"] = "layout/reports/other.json"
        self.assertOneProblem(self.pins(), "item 3 citation", "expects")

    def test_missing_bound_artifact_rejected(self):
        (self.fx.root / PROPOSAL).unlink()
        self.assertOneProblem(self.pins(), "item 8 citation", "does not exist")

    def test_lvs_netlist_changed_without_envelope_refresh(self):
        self.fx.write(EXTRACTED, b"extracted netlist edited")
        self.assertOneProblem(self.pins(), "unpinned LVS citation", "layout_sha256")


class BindingShapeTests(Base):
    def edit_env(self, rel, fn):
        env = self.fx.load_json(rel)
        fn(env)
        self.fx.write_json(rel, env)

    def test_wrong_artifact_path_in_bound_envelope(self):
        self.edit_env(
            "signoff/layout-envelope.json",
            lambda e: e["provenance"]["input"].update(path={"path": "layout/cells/other.gds", "scope": "repo"}),
        )
        self.assertOneProblem(
            vr.verify_pins(self.fx.manifest), "item 2 citation", "provenance.input.path", GDS
        )

    def test_wrong_path_scope_rejected(self):
        self.edit_env(
            "signoff/layout-envelope.json",
            lambda e: e["provenance"]["input"].update(path={"path": GDS, "scope": "absolute"}),
        )
        self.assertOneProblem(vr.verify_pins(self.fx.manifest), "provenance.input.path")

    def test_bare_string_path_rejected(self):
        # A bare string has no scope, so it is not the expected repo binding.
        self.edit_env(
            "signoff/layout-envelope.json", lambda e: e["provenance"]["input"].update(path=GDS)
        )
        self.assertOneProblem(vr.verify_pins(self.fx.manifest), "provenance.input.path")

    def test_wrong_t1_item_in_bound_envelope(self):
        self.edit_env("signoff/testbench-envelope.json", lambda e: e.update(t1_item=1))
        self.assertOneProblem(vr.verify_pins(self.fx.manifest), "item 9 citation", "t1_item 1")

    def test_string_t1_item_rejected(self):
        self.edit_env("signoff/testbench-envelope.json", lambda e: e.update(t1_item="9"))
        self.assertOneProblem(vr.verify_pins(self.fx.manifest), "item 9 citation", "integer 9")

    def test_non_generic_kind_rejected(self):
        self.edit_env("signoff/design-sources-envelope.json", lambda e: e.update(kind="native"))
        self.assertOneProblem(vr.verify_pins(self.fx.manifest), "item 1 citation", "generic")

    def test_shape_helper_directly(self):
        env = self.fx.load_json("signoff/layout-envelope.json")
        ok = vr._binding_shape_problems(
            "l", "2", env, vr.PINNED_ARTIFACTS["2"][0], vr.PINNED_ARTIFACTS["2"][1]
        )
        self.assertEqual(ok, [])
        env["t1_item"] = 3
        bad = vr._binding_shape_problems(
            "l", "2", env, vr.PINNED_ARTIFACTS["2"][0], vr.PINNED_ARTIFACTS["2"][1]
        )
        self.assertOneProblem(bad, "t1_item 3")


class BindingVerificationTests(Base):
    def row(self, item):
        return next(r for r in self.fx.fresh["items"] if r["id"] == int(item))

    def test_met_without_artifact_binding_rejected(self):
        del self.row("2")["citation"]["artifact_binding"]
        self.assertOneProblem(vr.verify_bindings(self.fx.fresh), "item 2", "without an artifact_binding")

    def test_met_without_citation_rejected(self):
        del self.row("1")["citation"]
        self.assertOneProblem(vr.verify_bindings(self.fx.fresh), "item 1", "without an artifact_binding")

    def test_input_not_verified_rejected(self):
        self.row("9")["citation"]["artifact_binding"]["input_verified"] = False
        self.assertOneProblem(vr.verify_bindings(self.fx.fresh), "item 9", "input_verified")

    def test_binding_for_wrong_item_rejected(self):
        self.row("10")["citation"]["artifact_binding"]["t1_item"] = 9
        self.assertOneProblem(vr.verify_bindings(self.fx.fresh), "item 10", "t1_item")

    def test_unmet_item_is_not_required_to_be_bound(self):
        row = self.row("2")
        row["status"] = "unmet"
        del row["citation"]
        self.assertEqual(vr.verify_bindings(self.fx.fresh), [])


class InventoryTests(Base):
    def test_missing_listed_path_rejected(self):
        (self.fx.root / "signoff/listed-a.txt").unlink()
        self.assertOneProblem(
            vr.verify_inventories(), "design-sources-inventory.md", "signoff/listed-a.txt", "does not exist"
        )

    def test_inventory_without_recognized_rows_rejected(self):
        self.fx.write(TB_INV, b"# inventory\n\n- signoff/listed-b.txt\n| path | purpose |\n")
        self.assertOneProblem(vr.verify_inventories(), "testbench-inventory.md", "lists no paths")

    def test_missing_inventory_file_rejected(self):
        (self.fx.root / DESIGN_INV).unlink()
        self.assertOneProblem(vr.verify_inventories(), "design-sources-inventory.md", "missing")

    def test_directory_listed_path_is_accepted(self):
        (self.fx.root / "somedir").mkdir()
        self.fx.write(DESIGN_INV, inventory_text(["somedir"]).encode())
        self.assertEqual(vr.verify_inventories(), [])


class PowerDeliveryTests(Base):
    def check(self):
        return vr.verify_power_delivery_citation(self.fx.manifest["evidence"])

    def test_missing_lvs_half_rejected(self):
        ev = self.fx.manifest["evidence"]
        ev["11"] = [p for p in ev["11"] if p["file"] != LVS]
        self.assertOneProblem(self.check(), "item 11 citation", LVS)

    def test_missing_erc_half_rejected(self):
        ev = self.fx.manifest["evidence"]
        ev["11"] = [p for p in ev["11"] if p["file"] != ERC]
        self.assertOneProblem(self.check(), "item 11 citation", "no ERC part")

    def test_erc_part_without_pin_rejected(self):
        del self.fx.manifest["evidence"]["11"][0]["content_hash"]
        self.assertOneProblem(self.check(), "no ERC part carrying a content_hash")

    def test_non_list_entry_rejected(self):
        self.fx.manifest["evidence"]["11"] = {"file": ERC}
        self.assertOneProblem(self.check(), "compound list entry")

    def test_missing_entry_rejected(self):
        del self.fx.manifest["evidence"]["11"]
        self.assertOneProblem(self.check(), "compound list entry")

    def test_spec_bytes_changed_without_updating_erc_digest(self):
        self.fx.write(SPEC, b'{"supply": "VDD", "extra": 1}')
        self.assertOneProblem(self.check(), "item 11 citation", "spec hash", "erc-supply-spec.json")

    def test_manifest_pin_differs_from_erc_envelope(self):
        self.fx.manifest["evidence"]["11"][0]["content_hash"] = "sha256:" + sha(b"other")
        problems = self.check()
        self.assertOneProblem(problems, "manifest pin", "does not match")

    def test_gds_changed_without_erc_rerun(self):
        self.fx.write(GDS, b"gds-bytes-v2")
        self.assertOneProblem(self.check(), "currently hashes to")


class PostLayoutTests(Base):
    """T1 item 7: `klt signoff` passes the item on the report's
    ``status == "pass"`` alone; these are the claims the verifier adds."""

    def check(self):
        return vr.verify_post_layout_citation(self.fx.manifest, self.fx.fresh)

    def edit_report(self, fn):
        report = self.fx.load_json(PEX)
        fn(report)
        self.fx.write_json(PEX, report)

    def extracted_leg(self, report):
        return report["testbenches"][1]["sides"]["extracted"]

    def test_not_a_pex_report_rejected(self):
        self.fx.write_json(PEX, {"status": "pass"})
        self.assertOneProblem(self.check(), "is not a `klt pex` report")

    def test_status_not_pass_rejected(self):
        self.edit_report(lambda r: r.update(status="error"))
        self.assertOneProblem(self.check(), "status is 'error'")

    def test_errored_delta_row_rejected(self):
        self.edit_report(
            lambda r: r["delta"][4].update(status="error", extracted_value=None, error={})
        )
        self.assertOneProblem(self.check(), "not a finite comparison on both legs")

    def test_non_finite_delta_row_rejected(self):
        self.edit_report(lambda r: r["delta"][4].update(schematic_value=float("nan")))
        self.assertOneProblem(self.check(), "not a finite comparison on both legs")

    def test_missing_point_rejected(self):
        # Drop every row of one point and adjust the reported counts to match.
        def drop(report):
            first = report["delta"][0]
            gone = (first["testbench"], first["corner_id"])
            report["delta"] = [
                d
                for d in report["delta"]
                if (d["testbench"], d["corner_id"]) != gone
            ]
            report["coverage"]["checked"] = report["coverage"]["checked"][: len(report["delta"])]
            report["passed"] = len(report["delta"])

        self.edit_report(drop)
        self.assertProblem(self.check(), "over 26 points", "expected 81 rows")

    def test_point_missing_one_measurement_rejected(self):
        self.edit_report(
            lambda r: (
                r["delta"].pop(1),
                r["coverage"]["checked"].pop(1),
                r.update(passed=len(r["delta"])),
            )
        )
        self.assertProblem(self.check(), "each point carrying every measurement")

    def test_delta_with_unrequested_corner_rejected(self):
        def relabel(report):
            for row in report["delta"]:
                if row["testbench"] == "request_v30" and row["corner_id"] == "tt/novdd/-40C":
                    row["corner_id"] = "tt/novdd/125C"

        self.edit_report(relabel)
        self.assertOneProblem(self.check(), "delta", "tt/novdd/-40C", "tt/novdd/125C")

    def test_delta_with_duplicate_measurement_rejected(self):
        self.edit_report(lambda r: r["delta"][0].update(measurement=r["delta"][1]["measurement"]))
        self.assertOneProblem(self.check(), "each point carrying every measurement")

    def test_skipped_comparison_rejected(self):
        self.edit_report(lambda r: r["coverage"]["skipped"].append({"id": "x"}))
        self.assertOneProblem(self.check(), "comparison was partial")

    def test_unbiased_body_rejected(self):
        # The grade quotes the report, so both say the same wrong thing.
        self.edit_report(lambda r: r["body_bias"].update(status="unbiased", unbiased_device_count=3))
        self.fx.fresh["items"][-1]["citation"]["body_bias"] = {"status": "unbiased"}
        self.assertOneProblem(self.check(), "body_bias is", "unbiased")

    def test_pin_order_mismatch_block_rejected(self):
        self.edit_report(lambda r: r.update(pin_order_mismatch={"subcircuit": "rcosc_top"}))
        self.assertOneProblem(self.check(), "pin_order_mismatch diagnostic")

    def test_unfinished_shard_rejected(self):
        self.edit_report(lambda r: r["unfinished"].append({"testbench": "t", "side": "extracted"}))
        self.assertOneProblem(self.check(), "unfinished diagnostic")

    def test_runner_mismatch_rejected(self):
        self.edit_report(
            lambda r: self.extracted_leg(r)["environment"]["remote"].update(
                runner_compatibility="mismatch"
            )
        )
        self.assertOneProblem(self.check(), "not a clean batch job", "mismatch")

    def test_failed_batch_job_rejected(self):
        self.edit_report(
            lambda r: self.extracted_leg(r)["environment"]["remote"].update(
                state="failed", exit_code="4"
            )
        )
        self.assertOneProblem(self.check(), "not a clean batch job", "'failed'")

    def test_other_pdk_variant_rejected(self):
        self.edit_report(
            lambda r: self.extracted_leg(r)["environment"]["remote"]["worker_environment"][
                "pdk"
            ].update(variant="gf180mcuD")
        )
        self.assertOneProblem(self.check(), "ran on PDK variant 'gf180mcuD'")

    def test_leg_corner_not_passing_rejected(self):
        self.edit_report(lambda r: self.extracted_leg(r)["corners"][0].update(status="error"))
        self.assertOneProblem(self.check(), "1 not passing")

    def test_duplicate_corner_rejected_on_each_leg(self):
        original = self.fx.load_json(PEX)
        for side in ("schematic", "extracted"):
            with self.subTest(side=side):
                report = copy.deepcopy(original)
                corners = report["testbenches"][0]["sides"][side]["corners"]
                corners[0]["corner_id"] = corners[1]["corner_id"]
                self.fx.write_json(PEX, report)
                self.assertOneProblem(self.check(), side, "tt/novdd/-40C", "tt/novdd/27C")

    def test_missing_extracted_leg_rejected(self):
        self.edit_report(lambda r: r["testbenches"][0]["sides"].pop("extracted"))
        self.assertOneProblem(self.check(), "both legs must have simulated every corner")

    def test_extracted_netlist_edited_rejected(self):
        self.fx.write(PEXNET, b"extracted netlist, hand-edited")
        self.assertOneProblem(self.check(), "currently hashes to")

    def test_missing_extracted_netlist_rejected(self):
        (self.fx.root / PEXNET).unlink()
        self.assertOneProblem(self.check(), "extracted netlist", "does not exist")

    def test_request_no_longer_the_grid_rejected(self):
        request, _, _ = PEXREQUESTS[1]
        req = self.fx.load_json(request)
        req["corners"]["process"] = req["corners"]["process"][:1]
        self.fx.write_json(request, req)
        self.assertOneProblem(self.check(), "covers process ['tt']")

    def test_request_with_additional_axes_or_exclusions_rejected(self):
        path, _, _ = PEXREQUESTS[0]
        original = self.fx.load_json(path)
        for field, value in (
            ("supply_v", {"VDD": [3.0, 3.3]}),
            ("params", {"trim": [1, 2]}),
            ("exclude", [{"process": "tt"}]),
        ):
            with self.subTest(field=field):
                request = copy.deepcopy(original)
                container = request if field == "exclude" else request["corners"]
                container[field] = value
                self.fx.write_json(path, request)
                self.assertOneProblem(self.check(), "full fixed-VDD grid")

    def test_wrong_numeric_vdd_rejected(self):
        _, body, _ = PEXREQUESTS[0]
        for value in ("3.30", "3.1", "nonsense", "nan", "3._0"):
            with self.subTest(value=value):
                self.fx.write(body, f"VDD vdd 0 DC {value}\n".encode())
                self.assertOneProblem(self.check(), "request_v30", "VDD", "3.0")

    def test_equivalent_numeric_vdd_accepted(self):
        _, body, _ = PEXREQUESTS[1]
        self.fx.write(body, b"VDD vdd 0 DC 3.30\n")
        self.assertEqual(self.check(), [])

    def test_report_cites_another_request_rejected(self):
        self.edit_report(
            lambda r: r["testbenches"][1]["request"].update(path=PEXREQUESTS[0][0])
        )
        self.assertProblem(self.check(), "cites request")

    def test_reference_netlist_not_the_committed_dut_rejected(self):
        self.edit_report(lambda r: r["reference_netlist"].update(path="sim/other.spice"))
        self.assertOneProblem(self.check(), "expected the committed schematic DUT")

    def test_grade_not_met_rejected(self):
        self.fx.fresh["items"][-1]["status"] = "unmet"
        self.assertOneProblem(self.check(), "does not grade met")

    def test_grade_on_another_kind_rejected(self):
        self.fx.fresh["items"][-1]["citation"]["kind"] = "drc"
        self.assertOneProblem(self.check(), "does not grade met on a `pex` citation")

    def test_stale_schematic_side_input_rejected(self):
        self.fx.fresh["items"][-1]["citation"]["pex_inputs"][0]["status"] = "stale"
        self.assertOneProblem(self.check(), "could not verify every input", "'stale'")

    def test_only_reference_input_verified_rejected(self):
        citation = self.fx.fresh["items"][-1]["citation"]
        citation["pex_inputs"] = [i for i in citation["pex_inputs"] if i["role"] == "reference_netlist"]
        self.assertOneProblem(self.check(), "could not verify every input", "testbenches[0].request")

    def test_verified_inputs_with_wrong_paths_rejected(self):
        inputs = self.fx.fresh["items"][-1]["citation"]["pex_inputs"]
        inputs[1]["path"], inputs[2]["path"] = inputs[2]["path"], inputs[1]["path"]
        self.assertOneProblem(self.check(), "testbenches[0].request", "request_v30.json")

    def test_duplicate_verified_role_rejected(self):
        inputs = self.fx.fresh["items"][-1]["citation"]["pex_inputs"]
        inputs[-1] = inputs[0].copy()
        self.assertOneProblem(self.check(), "testbenches[2].schematic_netlist")

    def test_unverified_layout_rejected(self):
        self.fx.fresh["items"][-1]["citation"]["input_verified"] = None
        self.assertOneProblem(self.check(), "could not verify every input")

    def test_manifest_cites_older_report_rejected(self):
        self.fx.manifest["evidence"]["7"]["file"] = PEX.replace("20261219T162816Z", "20261014T1000Z")
        self.assertOneProblem(self.check(), "expects")

    def test_manifest_without_item7_rejected(self):
        del self.fx.manifest["evidence"]["7"]
        self.assertOneProblem(self.check(), "expected to be one `klt pex` report citation")


class WithdrawnPostLayoutTests(Base):
    """Item 7 withdrawn: no citation, no `met`, and no pin to go stale."""

    def setUp(self):
        super().setUp()
        vr.ITEM7_WITHDRAWN = True
        del self.fx.manifest["evidence"]["7"]
        self.fx.fresh["items"][-1] = {"id": 7, "status": "unmet"}

    def check(self):
        return vr.verify_post_layout_citation(self.fx.manifest, self.fx.fresh)

    def test_withdrawn_state_has_no_problems(self):
        self.assertEqual(self.check(), [])
        self.assertEqual(vr.verify_pins(self.fx.manifest), [])

    def test_citation_while_withdrawn_rejected(self):
        self.fx.manifest["evidence"]["7"] = {"file": PEX}
        self.assertOneProblem(self.check(), "withdrawn", "manifest cites it")

    def test_met_while_withdrawn_rejected(self):
        self.fx.fresh["items"][-1]["status"] = "met"
        self.assertOneProblem(self.check(), "withdrawn", "grades met")


if __name__ == "__main__":
    unittest.main()
