"""Offline tests for sim/supply-em/em_report.py (issue #658).

Synthetic measurements on the committed tap map: the current law that turns
tap currents into rail, riser and via currents, the limit arithmetic, the sum
check and the verdict. Nothing here needs the PDK, ``klt`` or a simulator.

Run (CI: .github/workflows/offline-suites.yml, supply-em-offline):

    python3 -I -m pytest -p no:cacheprovider sim/supply-em/test_em_report.py
"""
import importlib.util
import hashlib
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
_spec = importlib.util.spec_from_file_location("em_report", HERE / "em_report.py")
rpt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rpt)

MAP = json.loads((REPO / "layout" / "power" / "rcosc_top.supply-taps.json").read_text())
HISTORICAL_MAP = HERE / "maps" / "20261224-tap-iq-w25r20.json"
HISTORICAL_RUN = HERE / "results" / "20261224T043910Z-tap-iq-w25r20"


def _cell(**taps):
    """Measurements for one cell: every tap 10 uA unless overridden."""
    m = {f"i_{t['id']}": 10e-6 for n in MAP["nets"].values() for t in n["taps"]}
    m["i_vss_substrate"] = 0.0
    m.update({f"i_{k}": v * 1e-6 for k, v in taps.items()})
    m["iq_run"] = sum(m[f"i_{t['id']}"] for t in MAP["nets"]["vdd"]["taps"])
    m["fosc"] = 48e6
    return m


def _one_net_map(two_cuts=()):
    vdd = json.loads(json.dumps(MAP["nets"]["vdd"]))
    for t in vdd["taps"]:
        if t["id"] in two_cuts:
            t["via2_cuts"] = 2
    return {"nets": {"vdd": vdd}, "gds_sha256": "0" * 64}


def _vdd_cell(**taps):
    return {k: v for k, v in _cell(**taps).items() if not k.startswith("i_vss_")}


def test_element_arithmetic():
    e = rpt.element("r", "metal", 0.42, 469.8e-6)
    assert e["limit_ma"] == pytest.approx(2.09 * 0.42) and e["ratio"] == pytest.approx(0.5343, abs=1e-3)
    assert e["ratio125"] == pytest.approx(0.4698 / (0.67 * 0.42), abs=1e-3)
    v = rpt.element("v", "via", 1, 2.9e-4)
    assert v["limit_ma"] == 0.58 and v["ratio"] == pytest.approx(0.29 / 0.58) and v["ratio125"] == pytest.approx(0.29 / 0.18)
    assert v["current_ua"] == pytest.approx(290.0)
    v2 = rpt.element("v", "via", 2, 2.9e-4)
    assert v2["limit_ma"] == pytest.approx(1.16) and v2["ratio"] == pytest.approx(0.29 / 1.16)
    assert v2["ratio125"] == pytest.approx(0.29 / 0.36) and v2["current_ua"] == pytest.approx(290.0)


def test_a_two_cut_via_is_rated_by_its_cuts_at_the_pin_and_at_a_tap():
    m = _one_net_map(two_cuts=("vdd_t00", "vdd_t01"))
    net = m["nets"]["vdd"]
    cells = {"0x4D": _vdd_cell(vdd_t00=100, vdd_t01=200, vdd_t02=100, vdd_t03=100),
             "0xFF": _vdd_cell(vdd_t00=100, vdd_t01=900, vdd_t02=100, vdd_t03=100)}
    env = {("0x4D", "ff", "85"): cells["0x4D"], ("0xFF", "ff", "85"): cells["0xFF"]}
    stacked = {e["name"]: e for e in rpt.net_elements("vdd", net, cells["0xFF"])[0]}
    plain = {e["name"]: e for e in rpt.net_elements("vdd", _one_net_map()["nets"]["vdd"], cells["0xFF"])[0]}
    pin, ladder = "vdd pin Via2 (block fed through the pin)", "vdd_t01 (rcosc_trim_bank): Via2"
    own = "vdd_t00 (rcosc_bias; pin riser): Via2"
    assert stacked[pin]["size"] == 2 and stacked[pin]["current_ua"] == plain[pin]["current_ua"] == pytest.approx(1140)
    assert stacked[pin]["limit_ma"] == pytest.approx(1.16)
    assert stacked[pin]["ratio"] == pytest.approx(plain[pin]["ratio"] / 2) == pytest.approx(1.14 / 1.16)
    assert stacked[pin]["ratio125"] == pytest.approx(plain[pin]["ratio125"] / 2) == pytest.approx(1.14 / 0.36)
    assert stacked[ladder]["ratio"] == pytest.approx(0.9 / 1.16) and plain[ladder]["ratio"] == pytest.approx(0.9 / 0.58)
    assert stacked[own]["size"] == 2 and stacked[own]["ratio"] == pytest.approx(plain[own]["ratio"] / 2)
    for name in ("vdd_t02 (rcosc_trim_bank): Via2", "vdd pin riser, Via2 up to the pin", "vdd_t01 (rcosc_trim_bank): riser"):
        assert stacked[name] == plain[name], f"{name} is not a stacked Via2"
    lines, verdict, fails = rpt.report(env, m)
    _, plain_verdict, _ = rpt.report(env, _one_net_map())
    assert not fails
    over, over0 = verdict["over_limit_at_graded_corner"], plain_verdict["over_limit_at_graded_corner"]
    assert {pin, ladder} <= set(over0) and set(over) == set(over0) - {pin, ladder}, "only the two stacked Via2 come inside"
    stacked_names = (pin, ladder, own)
    assert {n: r for n, r in verdict["worst_ratio"].items() if n not in stacked_names} == \
           {n: r for n, r in plain_verdict["worst_ratio"].items() if n not in stacked_names}
    assert verdict["pin_via2_ratio85_by_code"] == pytest.approx(
        {c: r / 2 for c, r in plain_verdict["pin_via2_ratio85_by_code"].items()})
    assert verdict["pin_via2_ratio85_by_code"]["0xFF"] == pytest.approx(1.14 / 1.16)
    text = "\n".join(lines)
    assert "Via2 cuts on a rail: 1, 2" in text and "| vdd pin Via2 (block fed through the pin) | 2 cut(s) |" in text
    assert "cuts sharing its current equally" in text


def test_pin_and_rail_currents_follow_the_current_law():
    net = _one_net_map()["nets"]["vdd"]
    taps = net["taps"]
    # 0.1 mA on the pin tap (x 0.21), 0.2 / 0.3 / 0.4 on the next three east of it, 0 on the rest
    meas = _cell(vdd_t00=100, vdd_t01=200, vdd_t02=300, vdd_t03=400, vdd_t04=0, vdd_t05=0, vdd_t06=0, vdd_t07=0)
    els, cur, total = rpt.net_elements("vdd", net, meas)
    by = {e["name"]: e for e in els}
    assert total == pytest.approx(1.0e-3) and len(taps) == 8
    p = by["vdd pin Via2 (block fed through the pin)"]
    assert p["current_ua"] == pytest.approx(900) and p["size"] == 1
    assert by["vdd pin riser, Via2 up to the pin"]["current_ua"] == pytest.approx(1000)
    assert by["vdd pin riser, below the Via2"]["current_ua"] == pytest.approx(100)
    xs = sorted(taps, key=lambda t: t["x"])
    seg = by[f"vdd rail x {xs[0]['x']:g} to {xs[1]['x']:g}"]
    assert seg["current_ua"] == pytest.approx(900) and seg["limit_ma"] == pytest.approx(2.09 * net["rail_width_um"])
    assert by[f"vdd rail x {xs[1]['x']:g} to {xs[2]['x']:g}"]["current_ua"] == pytest.approx(700)
    assert by[f"vdd rail x {xs[2]['x']:g} to {xs[3]['x']:g}"]["current_ua"] == pytest.approx(400)
    assert by[f"vdd rail x {xs[3]['x']:g} to {xs[4]['x']:g}"]["current_ua"] == pytest.approx(0)
    t1 = next(t for t in taps if t["id"] == "vdd_t01")
    lab = f"vdd_t01 ({', '.join(c.rsplit('/', 1)[-1] for c in t1['cells'])})"
    assert by[f"{lab}: Via2"]["current_ua"] == pytest.approx(200) and by[f"{lab}: riser"]["current_ua"] == pytest.approx(200)
    assert by[f"{lab}: Via1 per cut"]["current_ua"] == pytest.approx(200 / t1["via1_cuts"])
    assert by[f"{lab}: Via1 per cut"]["ratio"] < by[f"{lab}: Via2"]["ratio"]


def test_sum_check_and_verdict():
    m = _one_net_map()
    good = {("0x4D", "ff", "85"): _vdd_cell(vdd_t00=100, vdd_t01=200, vdd_t02=100, vdd_t03=100),
            ("0xFF", "ff", "85"): _vdd_cell(vdd_t00=100, vdd_t01=900, vdd_t02=100, vdd_t03=100)}
    lines, verdict, fails = rpt.report(good, m)
    assert not fails and "Worst 85 deg C ratio" in "\n".join(lines)
    pin = verdict["worst_ratio"]["vdd pin Via2 (block fed through the pin)"]
    assert pin["ratio85"] == pytest.approx(1.14 / 0.58) and pin["cell"] == ["0xFF", "ff", "85"]
    assert set(verdict["over_limit_at_graded_corner"]["vdd pin Via2 (block fed through the pin)"]) == {"0xFF"}
    assert verdict["over_limit_at_graded_corner"]["vdd_t01 (rcosc_trim_bank): Via2"] == ["0xFF"]
    assert "0x4D" not in verdict["over_limit_at_graded_corner"].get("vdd pin riser, Via2 up to the pin", [])
    short = _vdd_cell(vdd_t00=100)
    short["iq_run"] *= 0.9                                   # the taps sum to more than the measured total
    bad = {("0x4D", "ff", "85"): short}
    lines, verdict, fails = rpt.report(bad, m)
    assert fails and verdict["sum_check_fails"], "a cell whose taps do not sum to the total is reported, never bounded once"


def _envelope(proc, cells):
    return json.dumps({"corners": [{"process": proc, "temperature_c": t,
                                    "measurements": [{"name": k, "value": v} for k, v in m.items()]} for t, m in cells.items()]})


def _write_cells(root, code, proc, cells):
    d = root / f"request_{code}_v36_{proc}"
    d.mkdir(parents=True)
    (d / "report.json").write_text(_envelope(proc, cells))
    return d


def _write_record(run):
    (run / "dut.txt").write_text(
        f"tap_map_sha256: {hashlib.sha256(rpt.MAP.read_bytes()).hexdigest()}\n"
        f"source_dut_sha256: {MAP['deck_sha256']}\ngds_sha256: {MAP['gds_sha256']}\n"
        "substrate_model: ideal-vsubs-to-vss\n")


def test_cells_from_two_directories_join_and_a_duplicate_is_refused(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for root, code, proc in ((a, "c4D", "ff"), (a, "c80", "ff"), (b, "cFF", "ff"), (b, "c4D", "tt")):
        _write_cells(root, code, proc, {85: _cell(), 27: _cell()})
    env, per_dir = rpt.load_envelopes(a, b)
    assert list(per_dir.values()) == [4, 4], "each directory is credited with the cells read from it"
    assert sorted(env) == [("0x4D", "ff", "27"), ("0x4D", "ff", "85"), ("0x4D", "tt", "27"), ("0x4D", "tt", "85"),
                           ("0x80", "ff", "27"), ("0x80", "ff", "85"), ("0xFF", "ff", "27"), ("0xFF", "ff", "85")]
    _write_cells(tmp_path / "dup", "c4D", "ff", {85: _cell()})
    with pytest.raises(AssertionError, match="reported under two directories"):
        rpt.load_envelopes(a, tmp_path / "dup")


def _cell_both_nets(ladder=0):
    """A cell of the whole map whose two nets sum to the measured total."""
    m = _cell(vss_t08=0, vss_t09=0, vdd_t01=10 + ladder, vss_t04=10 + ladder)
    m["iq_run"] = sum(m[f"i_{t['id']}"] for t in MAP["nets"]["vdd"]["taps"])
    return m


def test_report_states_its_directories_and_the_pin_by_code(tmp_path):
    a, b = tmp_path / "first" / "art", tmp_path / "second" / "art"
    _write_cells(a, "c4D", "ff", {85: _cell_both_nets(), 27: _cell_both_nets()})
    _write_cells(b, "cFF", "ff", {85: _cell_both_nets(890), 27: _cell_both_nets(890)})
    _write_record(a.parent)
    _write_record(b.parent)
    out, js = tmp_path / "table.md", tmp_path / "verdict.json"
    rpt.main([str(a), str(out), "--also", str(b), "--json", str(js)])
    text = out.read_text()
    assert f"Cells by results directory: `{a}` (2); `{b}` (2)." in text
    assert "so its Via2 ratio bounds them" not in text and "contacts are not graded here" in text
    v = json.loads(js.read_text())
    assert v["substrate_model"] == "ideal-vsubs-to-vss" and v["substrate_model"] in text
    assert v["tap_map_sha256"] == hashlib.sha256(rpt.MAP.read_bytes()).hexdigest()
    assert v["sources"] == {str(a): 2, str(b): 2}
    assert v["pin_via2_ratio85_by_code"] == {"0x4D": None, "0xFF": None}
    assert v["pin_via2_ratio85_by_net"]["vdd"] == {"0x4D": pytest.approx(70 / 580), "0xFF": pytest.approx(960 / 580)}
    assert v["pin_via2_ratio85_by_net"]["vss"] == {"0x4D": None, "0xFF": None}
    line = [l for l in text.splitlines() if l.startswith("- Pin Via2, the block fed through the pin")]
    assert len(line) == 1 and "the worst net is unresolved" in line[0]


def test_shared_return_counts_once_and_only_partial_paths_are_unresolved():
    net = MAP["nets"]["vss"]
    meas = _cell_both_nets(ladder=890)
    meas.update(i_vss_t04=800e-6, i_vss_substrate=100e-6)
    els, cur, total = rpt.net_elements("vss", net, meas)
    by = {e["name"]: e for e in els}
    assert cur["vss_t04"] == pytest.approx(800e-6)
    assert total == pytest.approx(970e-6)
    assert by["vss pin riser, Via2 up to the pin"]["current_ua"] == pytest.approx(970)
    pin = "vss pin Via2 (block fed through the pin)"
    via = "vss_t04 (rcosc_top): Via2"
    tap_x = {tap["id"]: tap["x"] for tap in net["taps"]}

    def rail(left, right):
        return f"vss rail x {tap_x[left]:g} to {tap_x[right]:g}"

    for name in (pin, via, "vss_t04 (rcosc_top): riser", "vss_t04 (rcosc_top): Via1 per cut",
                 "vss pin riser, below the Via2", rail("vss_t03", "vss_t04")):
        assert by[name]["current_ua"] is by[name]["ratio"] is by[name]["ratio125"] is None
    assert by[rail("vss_t04", "vss_t05")]["current_ua"] == pytest.approx(30)
    assert by["vss_t05 (rcosc_top): Via2"]["ratio"] == pytest.approx(10 / 580)
    key = ("0xFF", "ff", "85")
    lines, verdict, fails = rpt.report({key: meas}, MAP)
    assert not fails
    assert verdict["cells"]["0xFF|ff|85"]["shared_substrate_ua"]["vss"] == pytest.approx(100)
    assert {pin, via} <= set(verdict["unresolved_elements"])
    assert via not in verdict["worst_ratio"] and via not in verdict["over_limit_at_graded_corner"]
    assert "vdd_t01 (rcosc_trim_bank): Via2" in verdict["over_limit_at_graded_corner"]
    assert "| vss_t04 (rcosc_top): Via2 | 1 cut(s) | unresolved |" in lines
    assert "**Unresolved**" in "\n".join(lines)

    # With the pin outside the shared group the whole return crosses its Via2.
    other = json.loads(json.dumps(net))
    other["shared_substrate"]["risers"] = ["vss_t01", "vss_t02"]
    rated = {e["name"]: e for e in rpt.net_elements("vss", other, meas)[0]}
    assert rated[pin]["current_ua"] == pytest.approx(960)
    assert rated[rail("vss_t00", "vss_t01")]["current_ua"] == pytest.approx(960)
    del meas["i_vss_substrate"]
    with pytest.raises(ValueError, match="i_vss_substrate"):
        rpt.report({key: meas}, MAP)


def test_cli_fails_a_current_sum_check(tmp_path):
    short = _cell_both_nets()
    short["iq_run"] *= 0.9
    _write_cells(tmp_path / "art", "c4D", "ff", {85: short})
    _write_record(tmp_path)
    with pytest.raises(AssertionError, match="sum check FAILED"):
        rpt.main([str(tmp_path / "art"), str(tmp_path / "table.md")])


@pytest.mark.parametrize("map_file", [HISTORICAL_MAP, rpt.MAP])
def test_cli_rejects_mixed_runs_before_writing_a_verdict(tmp_path, map_file, capsys):
    current = tmp_path / "art"
    _write_cells(current, "cFF", "ff", {85: _cell_both_nets()})
    _write_record(tmp_path)
    md, js = tmp_path / "table.md", tmp_path / "verdict.json"
    with pytest.raises(SystemExit, match="2"):
        rpt.main([str(HISTORICAL_RUN / "art"), str(md), "--also", str(current),
                  "--map", str(map_file), "--json", str(js)])
    assert "dut.txt: tap_map_sha256" in capsys.readouterr().err
    assert not md.exists() and not js.exists()


def test_cli_requires_a_record_and_rejects_the_old_floating_bench_on_the_same_map(tmp_path, capsys):
    art = tmp_path / "art"
    _write_cells(art, "cFF", "ff", {85: _cell_both_nets()})
    args = [str(art), str(tmp_path / "table.md")]
    with pytest.raises(SystemExit, match="2"):
        rpt.main(args)
    assert "missing run record" in capsys.readouterr().err
    _write_record(tmp_path)
    record = tmp_path / "dut.txt"
    record.write_text(record.read_text().split("substrate_model:")[0])
    with pytest.raises(SystemExit, match="2"):
        rpt.main(args)
    assert "substrate_model is 'as-extracted'" in capsys.readouterr().err
    assert not (tmp_path / "table.md").exists()


def test_cli_checks_probe_groups_even_with_matching_record(tmp_path):
    # An envelope copied into a historical run still measures the shared return.
    (tmp_path / "dut.txt").write_bytes((HISTORICAL_RUN / "dut.txt").read_bytes())
    art = tmp_path / "art"
    _write_cells(art, "cFF", "ff", {85: _cell_both_nets()})
    with pytest.raises(ValueError, match="unexpected .*i_vss_substrate"):
        rpt.main([str(art), str(tmp_path / "table.md"), "--map", str(HISTORICAL_MAP)])
    assert not (tmp_path / "table.md").exists()


def test_historical_36_cell_replay_reproduces_every_original_verdict_field(tmp_path, monkeypatch):
    monkeypatch.chdir(REPO)
    results = HERE.relative_to(REPO) / "results"
    second = results / "20261224T074700Z-tap-iq-w25r20"
    last = results / "20261224T150500Z-tap-iq-w25r20"
    js = tmp_path / "verdict.json"
    rpt.main([str(HISTORICAL_RUN.relative_to(REPO) / "art"), str(tmp_path / "table.md"),
              "--also", str(second / "art"), "--also", str(last / "art-units-e"),
              "--map", str(HISTORICAL_MAP), "--json", str(js)])
    replay = json.loads(js.read_text())
    original = json.loads((last / "verdict.json").read_text())
    assert len(replay["cells"]) == 36 and replay["substrate_model"] == "as-extracted"
    assert {k: replay[k] for k in original} == original


def test_archived_measurements_reject_the_redraw_map(tmp_path, capsys):
    results = REPO / "sim" / "supply-em" / "results"
    first = results / "20261224T043910Z-tap-iq-w25r20" / "art"
    second = results / "20261224T074700Z-tap-iq-w25r20" / "art"
    third = results / "20261224T150500Z-tap-iq-w25r20" / "art-units-e"
    out, js = tmp_path / "table.md", tmp_path / "verdict.json"

    with pytest.raises(SystemExit, match="2"):
        rpt.main([str(first), str(out), "--also", str(second), "--also", str(third), "--json", str(js)])

    error = capsys.readouterr().err
    assert str(first.parent / "dut.txt") in error
    assert "tap_map_sha256" in error and "Use --map" in error
    assert not out.exists() and not js.exists()


@pytest.mark.parametrize("problem", ["different", "missing-file", "missing-hash", "duplicate-hash"])
def test_every_additional_run_must_pin_the_selected_map(tmp_path, capsys, problem):
    first, second = tmp_path / "first" / "art", tmp_path / "second" / "art"
    _write_cells(first, "c4D", "ff", {85: _cell_both_nets()})
    _write_cells(second, "cFF", "ff", {85: _cell_both_nets()})
    _write_record(first.parent)
    record = second.parent / "dut.txt"
    if problem == "different":
        other_map = tmp_path / "other-map.json"
        other_map.write_text(json.dumps(MAP))
        record.write_text(f"tap_map_sha256: {hashlib.sha256(other_map.read_bytes()).hexdigest()}\n")
    elif problem == "missing-hash":
        record.write_text(f"gds_sha256: {MAP['gds_sha256']}\n")
    elif problem == "duplicate-hash":
        _write_record(second.parent)
        record.write_text(record.read_text() * 2)

    out, js = tmp_path / "table.md", tmp_path / "verdict.json"
    with pytest.raises(SystemExit, match="2"):
        rpt.main([str(first), str(out), "--also", str(second), "--json", str(js)])

    assert str(record) in capsys.readouterr().err
    assert not out.exists() and not js.exists()


def test_limits_are_the_design_manual_columns():
    assert rpt.LIMITS["85"] == {"metal_ma_per_um": 2.09, "via_ma": 0.58}
    assert rpt.LIMITS["125"] == {"metal_ma_per_um": 0.67, "via_ma": 0.18}
    assert rpt.GRADE_C == "85"


def _units_envelope(cells):
    """A set request's report: one corner per (code, process, T), its code on the trim sources."""
    return json.dumps({"corners": [
        {"process": proc, "temperature_c": t, "supply_v": {f"VT{i}": 3.6 * ((code >> i) & 1) for i in range(8)},
         "measurements": [{"name": k, "value": v} for k, v in m.items()]} for code, proc, t, m in cells]})


def test_a_set_requests_units_are_keyed_by_the_code_their_trim_sources_encode(tmp_path):
    d = tmp_path / "art-units" / "request_units_v36"
    d.mkdir(parents=True)
    (d / "report.json").write_text(_units_envelope(
        [(0xFF, "ff", 85, _cell()), (0x00, "tt", 85, _cell()), (0xA3, "ff", 27, _cell()), (0xBC, "ff", 85, _cell())]))
    env, per_dir = rpt.load_envelopes(tmp_path / "art-units")
    assert sorted(env) == [("0x00", "tt", "85"), ("0xA3", "ff", "27"), ("0xBC", "ff", "85"), ("0xFF", "ff", "85")]
    assert list(per_dir.values()) == [4], "one directory, however many codes its request holds"
    a = tmp_path / "a"
    _write_cells(a, "cFF", "ff", {85: _cell()})
    with pytest.raises(AssertionError, match="reported under two directories"):
        rpt.load_envelopes(tmp_path / "art-units", a)          # ff / 0xFF / 85 C from both request forms
    half = tmp_path / "half" / "request_units_v36"
    half.mkdir(parents=True)
    (half / "report.json").write_text(_units_envelope([(0xFF, "ff", 85, _cell())]).replace('"VT7": 3.6', '"VT7": 1.8'))
    with pytest.raises(AssertionError, match="neither 0 V nor"):
        rpt.load_envelopes(tmp_path / "half")
    (half / "report.json").write_text(_units_envelope([(0xFF, "ff", 85, _cell())]).replace(', "VT7": 3.6', ''))
    with pytest.raises(AssertionError, match="some but not all"):
        rpt.load_envelopes(tmp_path / "half")
