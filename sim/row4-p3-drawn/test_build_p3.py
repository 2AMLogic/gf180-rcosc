"""Offline tests for sim/row4-p3-drawn (issue #633): the builder's pure transforms on the committed netlist text, and read-only
replays of the committed results. No klt, no klayout, no solver; nothing here writes into sim/ results."""
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
import build_p3 as B  # noqa: E402
import drc080_compare as D  # noqa: E402
import tables_p3 as T  # noqa: E402

NET = (REPO / "design/netlist/rcosc_top.spice").read_text()
BC = (REPO / "layout/build_cells.py").read_text()
RESULTS = HERE / "results"
DR0023_R0_R7 = {"XR0": "0.5237", "XR1": "1.0476", "XR2": "2.0951", "XR3": "4.1901", "XR4": "8.3803",
                "XR5": "16.7607", "XR6": "33.5213", "XR7": "67.0426"}


def one(tag: str) -> Path:
    found = sorted(RESULTS.glob(f"*-{tag}"))
    assert len(found) == 1, found
    return found[0]


def test_scale_length_is_dr0023_table_on_the_landed_lengths():
    _, p3 = B.edit_netlist(NET, Decimal("0.70"))
    assert {k: v for k, v in p3.items() if k != "XRFIX"} == DR0023_R0_R7
    assert p3["XRFIX"] == "2.4077"  # DR-0056's P3 model reads 2.408 um as extracted


def test_scale_length_rounds_half_up_on_the_schematic_grid():
    assert B.scale_length("1.4965", Decimal("0.70")) == "1.0476"
    assert B.scale_length("0.7482", Decimal("0.70")) == "0.5237"
    assert B.scale_length("3.4396", Decimal("1.0")) == "3.4396"
    assert B.scale_length("17.198", Decimal("0.70")) == "12.0386"


def test_half_nm_tie_and_override_follow_the_klt_1551_rule():
    assert B.half_nm_tie("1.4965") and B.half_nm_tie("12.8985")
    assert not B.half_nm_tie("3.4396") and not B.half_nm_tie("1.0476") and not B.half_nm_tie("2.4077")
    assert B.override_value("1.4965") == "1.4966"  # the committed R1 nudge
    assert B.override_value("1.0476") == "1.0476"  # the candidate's R1 needs none


def test_edit_netlist_touches_exactly_the_nine_ladder_cards():
    out, lengths = B.edit_netlist(NET, Decimal("0.70"))
    changed = [(a, b) for a, b in zip(NET.splitlines(), out.splitlines()) if a != b]
    assert len(changed) == 9 and len(lengths) == 9
    for a, b in changed:
        assert re.match(r"^XR(FIX|[0-7]) ", a) and a.split()[0] == b.split()[0]
        assert a.split()[:4] == b.split()[:4] and b.endswith(f"r_length={lengths[a.split()[0]]}u m=1")
    assert out.count("ppolyf_u_1k") == NET.count("ppolyf_u_1k")


def test_edit_netlist_at_scale_one_is_the_identity():
    out, lengths = B.edit_netlist(NET, Decimal("1.0"))
    assert out == NET
    assert lengths["XRFIX"] == "3.4396" and lengths["XR1"] == "1.4965"


def test_override_constants_read_the_committed_nudges_and_the_candidate_drops_them():
    assert B.override_constants(BC) == {"XR1": "1.4966", "XRFIX": "3.4397"}
    _, lengths = B.edit_netlist(NET, Decimal("0.70"))
    bc, drawn = B.edit_build_cells(BC, lengths)
    assert drawn == {"XR1": "1.0476", "XRFIX": "2.4077"}
    assert B.override_constants(bc) == drawn
    changed = [(a, b) for a, b in zip(BC.splitlines(), bc.splitlines()) if a != b]
    assert changed == [("_R1_LENGTH_NUDGE_UM = 1.4966", "_R1_LENGTH_NUDGE_UM = 1.0476"),
                       ("_RFIX_LENGTH_NUDGE_UM = 3.4397", "_RFIX_LENGTH_NUDGE_UM = 2.4077")]
    assert len(bc.splitlines()) == len(BC.splitlines())


def test_match_extracted_pairs_by_nearest_length_and_refuses_a_far_card():
    lengths = dict(zip(B.LADDER, ["2.4077", "0.5237", "1.0476", "2.0951", "4.1901", "8.3803", "16.7607", "33.5213", "67.0426"]))
    ext = [("91", "2.408"), ("92", "0.524"), ("93", "1.048"), ("94", "2.095"), ("95", "4.19"),
           ("96", "8.38"), ("97", "16.761"), ("98", "33.521"), ("99", "67.043")]
    m = B.match_extracted(lengths, ext)
    assert m["XRFIX"] == ["91", "2.408"] and m["XR0"] == ["92", "0.524"] and m["XR7"] == ["99", "67.043"]
    with pytest.raises(AssertionError):
        B.match_extracted(lengths, ext[:-1] + [("99", "67.05")])
    with pytest.raises(AssertionError):
        B.match_extracted(lengths, ext[:-1])


def test_ladder_cards_skip_the_bias_divider(tmp_path: Path):
    cards = ["* device instance $87 r0 *1 52.03,1 ppolyf_u_1k", "X$87 a b vsubs ppolyf_u_1k r_length=100U r_width=2U",
             "X$91 p c1 vsubs ppolyf_u_1k r_length=2.408U r_width=2U", "X$90 x y vsubs ppolyf_u_1k r_length=32U r_width=2U"]
    p = tmp_path / "p.spice"
    p.write_text("\n".join(cards) + "\n")
    assert B.ladder_cards(p) == [("91", "2.408")]


def test_control_build_reproduces_the_committed_gds_and_extraction():
    b = json.loads((one("build-control") / "build.json").read_text())
    assert b["mode"] == "control" and b["control"]["gds_identical"] and b["control"]["build_gds_identical"]
    assert b["control"]["pex_identical"]
    assert b["hashes"]["rcosc_top.gds"] == b["inputs_sha256"]["layout/cells/rcosc_top.gds"]
    assert set(b["drc"].values()) == {"clean"} and set(b["lvs"].values()) == {"match"}
    assert b["erc"]["supply_findings"] == 0 and b["erc"]["floating_gate_findings"] == 62


def test_candidate_build_lengths_checks_and_hashes():
    b = json.loads((one("build-p3drawn") / "build.json").read_text())
    by = {r["name"]: r for r in b["lengths"]}
    assert [by[n]["schematic_um"] for n in B.LADDER] == ["2.4077", "0.5237", "1.0476", "2.0951", "4.1901", "8.3803",
                                                           "16.7607", "33.5213", "67.0426"]
    assert all(r["drawn_um"] == r["schematic_um"] for r in b["lengths"])  # no nudge needed at the new lengths
    assert [by[n]["extracted_um"] for n in B.LADDER] == ["2.408", "0.524", "1.048", "2.095", "4.19", "8.38", "16.761",
                                                          "33.521", "67.043"]
    assert set(b["drc"].values()) == {"clean"} and set(b["lvs"].values()) == {"match"}
    assert b["erc"]["supply_findings"] == 0 and b["erc"]["floating_gate_findings"] == 62
    assert b["erc"]["input_content_hash"] == "sha256:" + b["hashes"]["rcosc_top.gds"]
    assert b["checks"]["cells"]["rcosc_trim_bank"]["lvs"]["category_counts"] == {"device.parameter_tolerated": 9}
    dut = one("build-p3drawn") / b["dut"]
    import hashlib
    assert hashlib.sha256(dut.read_bytes()).hexdigest() == b["hashes"][b["dut"]]
    text = dut.read_text()
    assert "r_length=2.408U" in text and "r_length=0.524U" in text and "r_length=3.44U" not in text


def test_drc080_compare_summary_shape():
    c = json.loads((one("drc080-compare") / "compare.json").read_text())
    assert c["verdict"]["rules_added_by_candidate"] == [] and c["verdict"]["non_ongrid_identical"]
    assert not [r for r in c["control"]["resistor_layer_rules_checked"] if r.startswith(("resistor.width", "resistor.length"))]
    assert sum(c["control"]["non_ongrid_by_instance"]["sab.separation.contact.1"].values()) == 18
    assert c["candidate"]["non_ongrid_by_instance"]["sab.separation.contact.1"] == \
        c["control"]["non_ongrid_by_instance"]["sab.separation.contact.1"]


def test_row4_replay_from_the_committed_reports():
    r = T.analyse(one("build-p3drawn"), one("calib-p3drawn"), one("stage-p3drawn"))
    committed = json.loads((one("row4-p3drawn") / "row4.json").read_text())
    assert r["dies"] == committed["dies"] and r["engine_versions"] == ["47"] and r["one_engine"]
    d = r["dies"]
    assert {p: d[p]["code_hex"] for p in T.PROCS} == {"tt": "0xA3", "ff": "0x4D", "ss": "0xBC"}
    assert d["ss"]["span_pt"] == pytest.approx(4.48, abs=0.005) and d["ss"]["span_fits"]
    assert d["ss"]["endpoint_fits"] == {"3.0": True, "3.6": False}
    assert d["ss"]["error_vs_48mhz_pct"]["3.6"] == pytest.approx(2.15, abs=0.005)
    assert d["tt"]["endpoint_fits"] == {"3.0": True, "3.6": True} and d["ff"]["endpoint_fits"] == {"3.0": True, "3.6": True}
    assert r["dut"]["in_every_stage_closure"] and len(r["stage_receipts"]) == 9
    assert all(v["state"] == "done" and v["unit_count"] == 3 for v in r["stage_receipts"].values())


def test_margin_sign_convention():
    r = json.loads((one("row4-p3drawn") / "row4.json").read_text())
    for p in T.PROCS:
        m, e = r["dies"][p]["margin_pt"], r["dies"][p]["error_vs_48mhz_pct"]
        assert m["3.0"] == pytest.approx(e["3"] - (-2.9)) and m["3.6"] == pytest.approx(2.0 - e["3.6"])
        assert r["dies"][p]["endpoint_fits"]["3.6"] == (m["3.6"] >= 0)


def test_drc080_summarize_on_a_synthetic_report():
    rep = {"status": "violations", "violation_count": 3, "provenance": {"klt_version": "0.0"},
           "coverage": {"rules_checked": ["sab.width.1", "poly2.ongrid.1"], "layers_in_stream_without_rules": []},
           "violations": [{"rule": "sab.width.1", "source_path": ["r0_4", "res_array$1"], "source_cell": "res_array$1"},
                          {"rule": "poly2.ongrid.1", "source_path": ["r0_4", "res_array$1"], "source_cell": "res_array$1"},
                          {"rule": "poly2.ongrid.1", "source_path": ["sw0_6", "mos_array"], "source_cell": "mos_array"}]}
    s = D.summarize(rep)
    assert s["rule_counts"] == {"poly2.ongrid.1": 2, "sab.width.1": 1}
    assert s["non_ongrid_by_instance"] == {"sab.width.1": {"r0_4/res_array$1": 1}}
    assert s["ladder_instances_ongrid"] == {"poly2.ongrid.1": 1}
    assert s["resistor_rules_with_length_or_width"] == ["sab.width.1"]


@pytest.mark.parametrize("report", [{"status": "violations", "violation_count": 1},
                                    {"status": "mismatch", "mismatch_count": 1}])
def test_check_report_keeps_exit_3_findings(tmp_path, report):
    path = tmp_path / "report.json"
    raw = json.dumps(report)
    cmd = [sys.executable, "-c", "import sys; print(sys.argv[1]); sys.exit(3)", raw]
    assert B.check_report(cmd, path) == report
    assert path.read_text() == raw + "\n"


def test_check_report_stops_on_tool_error_and_keeps_invalid_output(tmp_path):
    path = tmp_path / "fatal.json"
    with pytest.raises(SystemExit) as exc:
        B.check_report([sys.executable, "-c", "print('{}'); raise SystemExit(2)"], path)
    assert exc.value.code == 2
    with pytest.raises(json.JSONDecodeError):
        B.check_report([sys.executable, "-c", "print('truncated'); raise SystemExit(3)"], tmp_path / "bad.json")
    assert (tmp_path / "bad.json").read_text() == "truncated\n"


def test_scan_cannot_relabel_the_held_code(tmp_path):
    for path in one("calib-p3drawn").iterdir():
        if path.name != "request_ss_cBC.json":
            (tmp_path / path.name).symlink_to(path)
    with pytest.raises(SystemExit, match=r"request_ss_v30: expected trim 0xBB"):
        T.analyse(one("build-p3drawn"), tmp_path, one("stage-p3drawn"))


def test_trim_bits_must_come_from_reported_bench(tmp_path):
    run = one("stage-p3drawn")
    req = tmp_path / "request_ss_v33.json"
    req.write_bytes((run / req.name).read_bytes())
    bench = tmp_path / "tb_ss_v33.spice"
    bench.write_text((run / bench.name).read_text().replace("VT0 t0 0 DC 0", "VT0 t0 0 DC 3.3"))
    report = json.loads(T._report(run, req.stem).read_text())
    dut_hash = json.loads((one("build-p3drawn") / "build.json").read_text())["hashes"]["rcosc_top_p3drawn.spice"]
    with pytest.raises(SystemExit, match="provenance"):
        T.verify_bench(req, report, 0xBC, 3.3, dut_hash)
    digest = B.sha256(bench)
    report["environment"]["netlist_sha256"] = digest
    report["environment"]["netlist_closure"][0]["sha256"] = digest
    with pytest.raises(SystemExit, match="expected trim 0xBC"):
        T.verify_bench(req, report, 0xBC, 3.3, dut_hash)


def test_bisection_visits_measured_bracket_and_requires_every_probe():
    # A later crossing outside the bisection path is even closer to target.
    path = [127, 191, 159, 175, 183, 187, 189, 188]
    scan = {("ss", c): T.TARGET_HZ + (c - 187.5) * 1e5 for c in path}
    scan["ss", 203] = T.TARGET_HZ
    assert T.bisect_code(scan, "ss") == (187, path)  # lower bracket wins the tie
    del scan["ss", 159]
    with pytest.raises(SystemExit, match="needs a probe at 0x9F"):
        T.bisect_code(scan, "ss")
