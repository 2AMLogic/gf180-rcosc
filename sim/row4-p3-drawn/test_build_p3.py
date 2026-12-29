"""Offline tests for sim/row4-p3-drawn (issue #633): the builder's pure transforms on the committed netlist text, and read-only
replays of the committed results. No klt, no klayout, no solver; nothing here writes into sim/ results."""
import hashlib
import json
import re
import shutil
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
RESULTS = HERE / "results"
DR0023_R0_R7 = {"XR0": "0.5237", "XR1": "1.0476", "XR2": "2.0951", "XR3": "4.1901", "XR4": "8.3803",
                "XR5": "16.7607", "XR6": "33.5213", "XR7": "67.0426"}


def one(tag: str) -> Path:
    found = sorted(RESULTS.glob(f"*-{tag}"))
    assert len(found) == 1, found
    return found[0]


def latest(tag: str) -> Path:
    """The newest of an append-only table's revisions."""
    return sorted(RESULTS.glob(f"*-{tag}"))[-1]


def test_scale_length_is_dr0023_table_on_the_landed_lengths():
    _, p3 = B.edit_netlist(NET, Decimal("0.70"))
    assert {k: v for k, v in p3.items() if k != "XRFIX"} == DR0023_R0_R7
    assert p3["XRFIX"] == "2.4077"  # DR-0056's P3 model reads 2.408 um as extracted


def test_scale_length_rounds_half_up_on_the_schematic_grid():
    assert B.scale_length("1.4965", Decimal("0.70")) == "1.0476"
    assert B.scale_length("0.7482", Decimal("0.70")) == "0.5237"
    assert B.scale_length("3.4396", Decimal("1.0")) == "3.4396"
    assert B.scale_length("17.198", Decimal("0.70")) == "12.0386"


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


def test_match_extracted_uses_grid_snapped_bodies():
    markers = dict(zip(B.LADDER, ["2.41", "0.525", "1.05", "2.095", "4.19", "8.38", "16.76", "33.52", "67.045"]))
    ext = [(str(i), length) for i, length in enumerate(markers.values(), 91)]
    matched = B.match_extracted(markers, ext[::-1])
    assert matched["XRFIX"] == ["91", "2.41"]
    assert matched["XR0"] == ["92", "0.525"]
    assert matched["XR7"] == ["99", "67.045"]
    with pytest.raises(ValueError, match="differ from GDS"):
        B.match_extracted(markers, ext[:-1] + [("99", "67.05")])
    with pytest.raises(ValueError, match="nine distinct"):
        B.match_extracted(markers, ext[:-1])


def test_current_control_extraction_matches_grid_snapped_lengths():
    markers = dict(zip(B.LADDER, ["3.44", "0.75", "1.495", "2.995", "5.985", "11.97", "23.945", "47.89", "95.775"]))
    matched = B.match_extracted(markers, B.ladder_cards(B.COMMITTED_PEX))
    assert matched["XR0"] == ["92", "0.75"]
    assert matched["XR1"] == ["93", "1.495"]


def test_ladder_cards_skip_the_bias_divider(tmp_path: Path):
    cards = ["* device instance $87 r0 *1 52.03,1 ppolyf_u_1k", "X$87 a b vsubs ppolyf_u_1k r_length=100U r_width=2U",
             "X$91 p c1 vsubs ppolyf_u_1k r_length=2.408U r_width=2U", "X$90 x y vsubs ppolyf_u_1k r_length=32U r_width=2U"]
    p = tmp_path / "p.spice"
    p.write_text("\n".join(cards) + "\n")
    assert B.ladder_cards(p) == [("91", "2.408")]


def test_december_control_reproduced_its_source_gds_and_extraction():
    b = json.loads((one("build-control") / "build.json").read_text())
    assert b["mode"] == "control" and b["control"]["gds_identical"] and b["control"]["build_gds_identical"]
    assert b["control"]["pex_identical"]
    assert b["hashes"]["rcosc_top.gds"] == b["inputs_sha256"]["layout/cells/rcosc_top.gds"]
    assert set(b["drc"].values()) == {"clean"} and set(b["lvs"].values()) == {"match"}
    assert b["erc"]["supply_findings"] == 0 and b["erc"]["floating_gate_findings"] == 62


def test_december_candidate_build_lengths_checks_and_hashes():
    b = json.loads((one("build-p3drawn") / "build.json").read_text())
    by = {r["name"]: r for r in b["lengths"]}
    assert [by[n]["schematic_um"] for n in B.LADDER] == ["2.4077", "0.5237", "1.0476", "2.0951", "4.1901", "8.3803",
                                                           "16.7607", "33.5213", "67.0426"]
    assert all(r["drawn_um"] == r["schematic_um"] for r in b["lengths"])
    assert {r["name"]: r["override_um"] for r in b["lengths"] if r["override_um"]} == {
        "XR1": "1.0476", "XRFIX": "2.4077",
    }
    assert [by[n]["extracted_um"] for n in B.LADDER] == ["2.408", "0.524", "1.048", "2.095", "4.19", "8.38", "16.761",
                                                          "33.521", "67.043"]
    assert set(b["drc"].values()) == {"clean"} and set(b["lvs"].values()) == {"match"}
    assert b["erc"]["supply_findings"] == 0 and b["erc"]["floating_gate_findings"] == 62
    assert b["erc"]["input_content_hash"] == "sha256:" + b["hashes"]["rcosc_top.gds"]
    assert b["checks"]["cells"]["rcosc_trim_bank"]["lvs"]["category_counts"] == {"device.parameter_tolerated": 9}
    dut = one("build-p3drawn") / b["dut"]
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
    committed = json.loads((latest("row4-p3drawn") / "row4.json").read_text())
    assert r["dies"] == committed["dies"] and r["engine_versions"] == ["47"] and r["one_engine"]
    d = r["dies"]
    assert {p: d[p]["code_hex"] for p in T.PROCS} == {"tt": "0xA3", "ff": "0x4D", "ss": "0xBC"}
    assert d["ss"]["span_pt"] == pytest.approx(4.48, abs=0.005) and d["ss"]["span_fits"]
    assert d["ss"]["window_fits"] == {"3.0": True, "3.3": True, "3.6": False}
    assert d["ss"]["error_vs_48mhz_pct"]["3.6"] == pytest.approx(2.15, abs=0.005)
    assert all(d["tt"]["window_fits"].values()) and all(d["ff"]["window_fits"].values())
    assert r["dut"]["in_every_stage_closure"] and len(r["stage_receipts"]) == 9
    assert all(v["state"] == "done" and v["unit_count"] == 3 for v in r["stage_receipts"].values())


def test_margin_sign_convention():
    r = json.loads((latest("row4-p3drawn") / "row4.json").read_text())
    for p in T.PROCS:
        m, e = r["dies"][p]["margin_pt"], r["dies"][p]["error_vs_48mhz_pct"]
        for v, key in (("3.0", "3"), ("3.3", "3.3"), ("3.6", "3.6")):
            assert m[v] == pytest.approx(min(e[key] + 2.9, 2.0 - e[key]))
            assert r["dies"][p]["window_fits"][v] == (m[v] >= 0)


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


def test_dr0032_replay_matches_both_archived_tables(tmp_path):
    result = T.analyse(one("build-p3drawn"), one("calib-p3drawn"), one("stage-p3drawn"), (one("bisect-run"),))
    assert result["selection"] == "DR-0032 bisection"
    assert result["bisection_trace"]["ss"] == [0x7F, 0xBF, 0x9F, 0xAF, 0xB7, 0xBB, 0xBD, 0xBC]
    assert {p: result["dies"][p]["code"] for p in T.PROCS} == {"tt": 0xA3, "ff": 0x4D, "ss": 0xBC}
    assert result["dies"]["ss"]["window_fits"] == {"3.0": True, "3.3": True, "3.6": False}
    out = tmp_path / "replay"
    T.write(out, result)
    for name in ("row4.json", "row4.md"):
        assert (out / name).read_bytes() == (latest("row4-bisected") / name).read_bytes()


def test_supplemental_probes_match_prepared_inputs_and_batch_receipts():
    run = one("bisect-run")
    prepared = one("bisect-probes")
    requests = sorted(prepared.glob("request_*.json"))
    assert len(requests) == 10
    assert [p.name for p in requests] == sorted(p.name for p in run.glob("request_*.json"))
    dut = one("build-p3drawn") / "rcosc_top_p3drawn.spice"
    assert (run / "rcosc_top_variant.spice").read_bytes() == dut.read_bytes()
    for req in requests:
        bench = json.loads(req.read_text())["netlist"]
        for name in (req.name, bench):
            assert (run / name).read_bytes() == (prepared / name).read_bytes()
        report = T._report(run, req.stem)
        env = json.loads(report.read_text())["environment"]
        receipt = json.loads(report.with_name("batch-receipt.json").read_text())
        assert receipt["state"] == env["remote"]["state"] == "done"
        assert receipt["job_id"] == env["remote"]["job_id"]
        assert receipt["unit_count"] == 1
        assert receipt["netlist_sha256"] == env["netlist_sha256"] == B.sha256(run / bench)
        assert {entry["sha256"] for entry in receipt["netlist_closure"]} == {B.sha256(dut)}


def stage_with(monkeypatch, hz: dict) -> dict:
    """Replay the committed campaign with chosen 27 C `ss` stage frequencies."""
    real = T.stage

    def patched(*args):
        out, engines, receipts = real(*args)
        out.update({("ss", v, 27.0): f for v, f in hz.items()})
        return out, engines, receipts

    monkeypatch.setattr(T, "stage", patched)
    return T.analyse(one("build-p3drawn"), one("calib-p3drawn"), one("stage-p3drawn"))


def test_reversed_supply_dependence_misses_window_and_span(monkeypatch, tmp_path):
    r = stage_with(monkeypatch, {3.0: 50e6, 3.3: 48e6, 3.6: 46e6})
    d = r["dies"]["ss"]
    assert d["window_fits"] == {"3.0": False, "3.3": True, "3.6": False}
    assert d["span_pt"] == pytest.approx(-8.333, abs=0.001) and d["width_pt"] == pytest.approx(8.333, abs=0.001)
    assert not d["span_fits"] and d["margin_pt"]["span_pt"] < 0
    T.write(tmp_path / "out", r)
    assert "3.0 V MISS, 3.3 V ok, 3.6 V MISS" in (tmp_path / "out" / "row4.md").read_text()


def test_excursion_at_nominal_supply_is_graded(monkeypatch):
    d = stage_with(monkeypatch, {3.0: 48e6, 3.3: 51e6, 3.6: 48e6})["dies"]["ss"]
    assert d["window_fits"] == {"3.0": True, "3.3": False, "3.6": True}
    assert d["span_pt"] == 0 and not d["span_fits"]


def copy_run(run: Path, tmp_path: Path) -> Path:
    out = tmp_path / run.name
    shutil.copytree(run, out)
    return out


@pytest.mark.parametrize(
    "frequencies, window, span_fits, zero_margins",
    [
        ((46_608_000, 48_000_000, 48_960_000), (True, True, True), True, ("3.0", "3.6", "span_pt")),
        ((46_607_999, 48_000_000, 48_959_999), (False, True, True), True, ("span_pt",)),
        ((46_608_001, 48_000_000, 48_960_001), (True, True, False), True, ("span_pt",)),
        ((46_608_000, 47_000_000, 48_911_001), (True, True, True), False, ("3.0",)),
        ((46_608_000, 47_999_999, 48_959_999.951), (True, True, True), True, ("3.0", "span_pt")),
    ],
)
def test_row4_inclusive_limits(tmp_path, frequencies, window, span_fits, zero_margins):
    run = copy_run(one("stage-p3drawn"), tmp_path)
    for supply, frequency in zip((30, 33, 36), frequencies):
        path = T._report(run, f"request_ss_v{supply}")
        report = json.loads(path.read_text())
        nominal = next(c for c in report["corners"] if c["temperature_c"] == 27.0)
        next(m for m in nominal["measurements"] if m["name"] == "fosc")["value"] = frequency
        path.write_text(json.dumps(report))

    result = T.analyse(one("build-p3drawn"), one("calib-p3drawn"), run, (one("bisect-run"),))
    ss = result["dies"]["ss"]
    assert ss["window_fits"] == dict(zip(("3.0", "3.3", "3.6"), window))
    assert ss["span_fits"] is span_fits
    assert {key for key, margin in ss["margin_pt"].items() if margin == 0} == set(zero_margins)


@pytest.mark.parametrize("digest", ["0" * 64, None])
def test_same_engine_version_does_not_establish_one_build(tmp_path, digest):
    run = copy_run(one("bisect-run"), tmp_path)
    path = T._report(run, "request_tt_c7F")
    report = json.loads(path.read_text())
    report["environment"]["engine_build"]["binary_sha256"] = digest
    path.write_text(json.dumps(report))

    result = T.analyse(one("build-p3drawn"), one("calib-p3drawn"), one("stage-p3drawn"), (run,))
    assert result["engine_versions"] == ["47"]
    assert not result["one_engine"]


@pytest.mark.parametrize("field,value", [(None, None), ("job_id", "klt-sim-other"), ("state", "running"),
                                         ("unit_count", 1), ("netlist_sha256", "0" * 64),
                                         ("netlist_closure", [{"sha256": "0" * 64}])])
def test_stage_receipt_must_match_its_report(tmp_path, field, value):
    run = copy_run(one("stage-p3drawn"), tmp_path)
    path = T._report(run, "request_ss_v36").with_name("batch-receipt.json")
    if field is None:  # another job's genuine receipt
        path.write_bytes(T._report(run, "request_tt_v30").with_name("batch-receipt.json").read_bytes())
    else:
        path.write_text(json.dumps({**json.loads(path.read_text()), field: value}))
    with pytest.raises(SystemExit, match="receipt does not match"):
        T.analyse(one("build-p3drawn"), one("calib-p3drawn"), run)


def test_calibration_receipt_is_required(tmp_path):
    run = copy_run(one("calib-p3drawn"), tmp_path)
    T._report(run, "request_ss_cBC").with_name("batch-receipt.json").unlink()
    with pytest.raises(SystemExit, match="no batch receipt"):
        T.analyse(one("build-p3drawn"), run, one("stage-p3drawn"))


def test_drc080_breakdown_shows_candidate_only_findings():
    base = {"non_ongrid_by_instance": {}}
    added = {"non_ongrid_by_instance": {"metal1.width.1": {"rcosc_trim_bank": 1}}}
    text = "\n".join(D.instance_lines(base, added))
    assert "identical" not in text and "candidate: 1 finding(s)" in text and "rcosc_trim_bank 1" in text
    assert "control: 0 finding(s)" in text
    assert "identical" in "\n".join(D.instance_lines(added, added))
