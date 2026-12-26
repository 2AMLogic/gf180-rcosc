"""Offline tests for sim/supply-em/gen_tap_iq_requests.py (issue #658).

Exercise the generator on synthetic fixtures and the committed deck and tap
map. Both CLI request modes run without the PDK, ``klt`` or a simulator.

Run (CI: .github/workflows/offline-suites.yml, supply-em-offline):

    python3 -I -m pytest -p no:cacheprovider sim/supply-em/test_gen_tap_iq_requests.py
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("gen_tap_iq_requests", HERE / "gen_tap_iq_requests.py")
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)

DECK = """* cell rcosc_top
.SUBCKT rcosc_top vdd vss clk t0 t1 t2 t3 t4 t5 t6 t7
* device instance $1 r0 *1 0,0 nfet
X$1 a__t0 vdd__t0 vss__t0 vsubs nfet_03v3 L=0.5U W=2U
* device instance $2 r0 *1 0,0 nfet
X$2 vdd__t0 vdd__t1 vss__t1 vsubs nfet_03v3 L=0.5U W=2U
Rvdd_t0 vdd__t0 vdd 1.0
Rvdd_t1 vdd__t1 vdd 1.0
Rvss_t0 vss__t0 vss 1.0
Rvss_t1 vss__t1 vss 1.0
.ENDS rcosc_top
"""
MAP = {"nets": {
    "vdd": {"taps": [
        {"id": "vdd_t00", "fed_terminals": [["X$1", 1, "vdd__t0", "sd"], ["X$2", 0, "vdd__t0", "sd"]]},
        {"id": "vdd_t01", "fed_terminals": [["X$2", 1, "vdd__t1", "bulk"]]}]},
    "vss": {"taps": [
        {"id": "vss_t00", "fed_terminals": [["X$1", 2, "vss__t0", "sd"]]},
        {"id": "vss_t01", "fed_terminals": []}]}}}


def _load(tmp_path, m=MAP):
    p = tmp_path / "map.json"
    p.write_text(json.dumps(m))
    return gen.load_map(p)


def test_every_arm_keeps_its_own_node_and_the_tap_sums_them():
    text, pins = gen.probed_dut(DECK, MAP)
    lines = text.splitlines()
    assert pins == ["pq_vdd_t00", "pq_vdd_t01", "pq_vss_t00"], "an empty tap gets no pin"
    assert lines[1].endswith("t7 pq_vdd_t00 pq_vdd_t01 pq_vss_t00")
    assert "X$1 a__t0 Vvdd_t00_0_n Vvss_t00_0_n vsubs nfet_03v3 L=0.5U W=2U" in lines
    assert "X$2 Vvdd_t00_0_n Vvdd_t01_0_n vss__t1 vsubs nfet_03v3 L=0.5U W=2U" in lines
    src = [l for l in lines if l.startswith("V")]
    assert src == ["Vvdd_t00_0 Vvdd_t00_0_n vdd__t0 0", "Vvdd_t01_0 Vvdd_t01_0_n vdd__t1 0",
                   "Vvss_t00_0 Vvss_t00_0_n vss__t0 0"]
    b = {l.split()[0]: l for l in lines if l.startswith("Bint_")}
    assert b["Bint_vdd_t00"].endswith("I=-(i(Vvdd_t00_0))")
    assert b["Bint_vss_t00"].endswith("I=(i(Vvss_t00_0))"), "a return current integrates positive"
    assert ".ic v(pq_vdd_t01)=0" in lines and "Rint_vss_t00 pq_vss_t00 0 1e15" in lines
    assert lines.index("Vvdd_t00_0 Vvdd_t00_0_n vdd__t0 0") < lines.index(".ENDS rcosc_top")
    assert "Rvdd_t0 vdd__t0 vdd 1.0" in lines, "no parasitic is edited"


def test_an_arm_under_two_taps_is_refused(tmp_path):
    bad = json.loads(json.dumps(MAP))
    bad["nets"]["vdd"]["taps"][1]["fed_terminals"] = [["X$2", 1, "vdd__t0", "bulk"]]
    with pytest.raises(AssertionError, match="under two taps"):
        _load(tmp_path, bad)
    ghost = json.loads(json.dumps(MAP))
    ghost["nets"]["vss"]["taps"][0]["fed_terminals"].append(["X$9", 0, "vss__t9", "sd"])
    with pytest.raises(AssertionError, match="rewrote 4 terminals, the map wants 5"):
        gen.probed_dut(DECK, ghost)


@pytest.mark.parametrize("args", [(), ("--units", "tt:0x00")], ids=["per-code", "set"])
def test_cli_defaults_generate_from_the_committed_layout(tmp_path, args):
    subprocess.run(
        [sys.executable, "-I", str(HERE / "gen_tap_iq_requests.py"), str(tmp_path), *args],
        check=True,
    )
    record = dict(line.split(": ", 1) for line in (tmp_path / "dut.txt").read_text().splitlines())
    layout = gen.REPO / "layout" / "cells" / "rcosc_top.gds"
    assert record["gds_sha256"] == hashlib.sha256(layout.read_bytes()).hexdigest()
    deck = gen.REPO / record["source_dut"]
    assert record["source_dut_sha256"] == hashlib.sha256(deck.read_bytes()).hexdigest()
    assert record["source_dut_sha256"] == gen.load_map()["deck_sha256"]
    requests = {path.name for path in tmp_path.glob("request_*.json")}
    if args:
        assert requests == {"request_units_v36.json"}
        request = json.loads((tmp_path / "request_units_v36.json").read_text())
        assert len(request["corners"]["units"]) == 2
    else:
        assert requests == {f"request_c{code:02X}_v36_{proc}.json" for code in gen.CODES for proc in gen.PROCS}


def test_generate_writes_one_request_per_code_and_process(tmp_path, monkeypatch):
    deck = tmp_path / "deck.spice"
    deck.write_text(DECK)
    monkeypatch.setattr(gen, "REPO", tmp_path)
    names = gen.generate(tmp_path / "run", map_path=_map_at(tmp_path), deck=deck, codes=(0x4D, 0xFF), procs=("ff",))
    assert names == ["request_c4D_v36_ff.json", "request_cFF_v36_ff.json"]
    run = tmp_path / "run"
    r = json.loads((run / "request_c4D_v36_ff.json").read_text())
    assert r["netlist"] == "tb_c4D_v36.spice" and r["analysis"] == {"kind": "tran", "args": "200p 4000n"}
    assert [p["name"] for p in r["corners"]["process"]] == ["ff"]
    assert r["corners"]["temperature_c"] == [85.0, 27.0] and r["batch"] == {"capacity_wait_s": 600}
    assert 2 * r["options"]["timeout_s"] + 120 < 3600, "the job bound stays under the fleet's whole-job ceiling"
    want = ["f_ta", "f_tb", "fosc", "q_a", "q_b", "iq_run"] + [f"{n}_{t}" for t in ("vdd_t00", "vdd_t01", "vss_t00")
                                                              for n in ("q", "q", "i")]
    got = [m["name"] for m in r["measurements"]]
    assert got[:6] == want[:6] and got[6::3] == ["q_vdd_t00_a", "q_vdd_t01_a", "q_vss_t00_a"]
    assert got[8::3] == ["i_vdd_t00", "i_vdd_t01", "i_vss_t00"]
    tb = (run / "tb_c4D_v36.spice").read_text()
    assert "XXDUT vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7 pq_vdd_t00 pq_vdd_t01 pq_vss_t00 rcosc_top" in tb
    assert "VT0 t0 0 DC 3.6" in tb and "VT1 t1 0 DC 0" in tb and "I=-i(VDD)" in tb
    rec = (run / "dut.txt").read_text()
    assert f"source_dut_sha256: {gen.hashlib.sha256(deck.read_bytes()).hexdigest()}" in rec
    assert "substrate_model: as-extracted" in rec
    assert "Vsubstrate_return" not in (run / "rcosc_top_probed.spice").read_text()


def _map_at(tmp_path):
    p = tmp_path / "map.json"
    m = json.loads(json.dumps(MAP))
    m["deck_sha256"] = gen.hashlib.sha256(DECK.encode()).hexdigest()
    m["gds_sha256"] = "0" * 64
    p.write_text(json.dumps(m))
    return p


def test_defaults_generate_requests_for_the_committed_layout(tmp_path):
    gds = gen.REPO / "layout" / "cells" / "rcosc_top.gds"
    assert gen.load_map()["gds_sha256"] == gen.hashlib.sha256(gds.read_bytes()).hexdigest()
    assert gen.generate(tmp_path, codes=(0xA3,), procs=("tt",)) == ["request_cA3_v36_tt.json"]
    deck = (tmp_path / "rcosc_top_probed.spice").read_text().splitlines()
    bench = (tmp_path / "tb_cA3_v36.spice").read_text().splitlines()
    pins = next(line.split()[2:] for line in deck if line.startswith(".SUBCKT rcosc_top "))
    nodes = next(line.split()[1:-1] for line in bench if line.startswith("XXDUT "))
    assert ["0" if pin == "vss" else pin for pin in pins] == nodes


def test_generate_refuses_a_map_built_from_another_deck(tmp_path, monkeypatch):
    deck = tmp_path / "deck.spice"
    deck.write_text(DECK)
    monkeypatch.setattr(gen, "REPO", tmp_path)
    m = _map_at(tmp_path)
    m.write_text(m.read_text().replace(gen.hashlib.sha256(DECK.encode()).hexdigest(), "0" * 64))
    with pytest.raises(AssertionError, match="not built from this deck"):
        gen.generate(tmp_path / "run", map_path=m, deck=deck)


def test_regenerating_requests_cannot_change_the_runs_recorded_map(tmp_path, monkeypatch):
    deck = tmp_path / "deck.spice"
    deck.write_text(DECK)
    monkeypatch.setattr(gen, "REPO", tmp_path)
    tap_map = _map_at(tmp_path)
    run = tmp_path / "run"
    gen.generate(run, map_path=tap_map, deck=deck, codes=(0x4D,))
    record = (run / "dut.txt").read_bytes()
    cells = [(0x4D, "ff", 85.0)]
    gen.generate_set(run, cells, map_path=tap_map, deck=deck)
    request = (run / gen.SET_REQUEST).read_bytes()

    changed = json.loads(tap_map.read_text())
    changed["gds_sha256"] = "1" * 64
    tap_map.write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="different DUT provenance"):
        gen.generate_set(run, [(0xFF, "ff", 85.0)], map_path=tap_map, deck=deck)

    assert (run / "dut.txt").read_bytes() == record
    assert (run / gen.SET_REQUEST).read_bytes() == request


def test_cannot_assign_provenance_to_an_existing_unrecorded_run(tmp_path, monkeypatch):
    deck = tmp_path / "deck.spice"
    deck.write_text(DECK)
    monkeypatch.setattr(gen, "REPO", tmp_path)
    run = tmp_path / "run"
    (run / "art").mkdir(parents=True)

    with pytest.raises(ValueError, match="without DUT provenance"):
        gen.generate(run, map_path=_map_at(tmp_path), deck=deck, codes=(0x4D,))

    assert list(run.iterdir()) == [run / "art"]


def test_a_set_request_is_one_job_with_each_cell_a_unit_and_its_code_on_the_trim_sources(tmp_path, monkeypatch):
    deck = tmp_path / "deck.spice"
    deck.write_text(DECK)
    monkeypatch.setattr(gen, "REPO", tmp_path)
    cells = [(0xFF, "ff", 85.0), (0xFF, "ff", 27.0), (0x00, "ff", 85.0), (0xA3, "tt", 85.0)]
    names = gen.generate_set(tmp_path / "run", cells, map_path=_map_at(tmp_path), deck=deck)
    assert names == ["request_units_v36.json"]
    run = tmp_path / "run"
    r = json.loads((run / "request_units_v36.json").read_text())
    units = r["corners"]["units"]
    assert "process" not in r["corners"] and "temperature_c" not in r["corners"], "nothing is crossed: each cell is one unit"
    assert [u["process"]["name"] for u in units] == ["ff", "ff", "ff", "tt"]
    assert units[3]["process"] == {"name": "tt", "sections": gen.process_sections("tt")}
    assert units[0]["process"] == {"name": "ff", "sections": gen.process_sections("ff")}
    assert [u["temperature_c"] for u in units] == [85.0, 27.0, 85.0, 85.0]
    assert units[0]["supply_v"] == {f"VT{i}": 3.6 for i in range(8)}
    assert units[2]["supply_v"] == {f"VT{i}": 0.0 for i in range(8)}
    assert [units[3]["supply_v"][f"VT{i}"] for i in range(8)] == [3.6, 3.6, 0.0, 0.0, 0.0, 3.6, 0.0, 3.6], "0xA3"
    assert r["batch"] == {"capacity_wait_s": 600, "job_timeout_s": gen.JOB_TIMEOUT_S}
    assert r["options"]["timeout_s"] == gen.UNIT_TIMEOUT_S and r["batch"]["job_timeout_s"] < 3600
    assert r["netlist"] == "tb_units_v36.spice" and r["netlist_source"] == "extracted" and r["engine"] == "ngspice"
    pins = gen.probed_dut(DECK, gen.load_map(_map_at(tmp_path)))[1]
    per = gen.make_request("cFF_v36_ff", "tb_cFF_v36.spice", pins, "ff")
    assert per["measurements"] == r["measurements"] and per["analysis"] == r["analysis"], "a cell measures the same either way"
    assert per["options"]["timeout_s"] != r["options"]["timeout_s"] and "job_timeout_s" not in per["batch"]
    tb = (run / "tb_units_v36.spice").read_text()
    assert [l for l in tb.splitlines() if l.startswith("VT")] == [f"VT{i} t{i} 0 DC 0" for i in range(8)], \
        "the bench holds code 0x00; a unit's supply_v sets its code"
    assert "--units" in tb.splitlines()[0]
    gen.generate(tmp_path / "per", map_path=_map_at(tmp_path), deck=deck, codes=(0x00,), procs=("ff",))
    assert (tmp_path / "per" / "rcosc_top_probed.spice").read_text() == (run / "rcosc_top_probed.spice").read_text(), \
        "both forms probe the same deck"
    with pytest.raises(AssertionError, match="listed twice"):
        gen.generate_set(tmp_path / "again", cells + [cells[0]], map_path=_map_at(tmp_path), deck=deck)


def test_the_default_deck_is_the_one_the_committed_tap_map_was_built_from():
    want = gen.load_map(gen.MAP)["deck_sha256"]
    assert gen.hashlib.sha256(gen.DUT.read_bytes()).hexdigest() == want, "repoint DUT with the tap map"


def test_both_benches_record_and_measure_the_lumped_parasitic_return(tmp_path):
    per, units = tmp_path / "per", tmp_path / "units"
    gen.generate(per, codes=(0xFF,), procs=("ff",))
    gen.generate_set(units, [(0xFF, "ff", 85)])
    for run, bench in [(per, "tb_cFF_v36.spice"), (units, gen.SET_NETLIST)]:
        assert '.include "rcosc_top_probed.spice"' in (run / bench).read_text()
        assert "XXDUT vdd 0 clk" in (run / bench).read_text()
        assert "substrate_model: ideal-vsubs-to-vss" in (run / "dut.txt").read_text()
        lines = (run / "rcosc_top_probed.spice").read_text().splitlines()
        assert lines.count("Vsubstrate_return vsubs vss 0") == 1
        measured = [line for line in lines if "i(Vsubstrate_return)" in line]
        assert len(measured) == 1 and measured[0].startswith("Bint_vss_substrate ")
        assert measured[0].endswith("+i(Vsubstrate_return))")


def test_regeneration_cannot_relabel_an_existing_runs_substrate_model(tmp_path):
    gen.generate(tmp_path, codes=(0xFF,), procs=("ff",))
    path = tmp_path / "dut.txt"
    old = path.read_text().split("substrate_model:")[0]
    path.write_text(old)
    with pytest.raises(ValueError, match="Use a new run directory"):
        gen.generate_set(tmp_path, [(0xFF, "ff", 85)])
    assert path.read_text() == old and not (tmp_path / gen.SET_REQUEST).exists()


def test_substrate_arms_share_one_integrator_on_the_committed_deck():
    data = gen.load_map()
    vss = data["nets"]["vss"]
    shared = vss["shared_substrate"]
    assert shared["risers"] == [f"vss_t{k:02d}" for k in range(5)]
    assert len(shared["fed_terminals"]) == 59
    assert all(t[3] == "bulk" for t in shared["fed_terminals"])
    assert all(t[3] != "bulk" for tap in vss["taps"] for t in tap["fed_terminals"])
    text, pins = gen.probed_dut(gen.DUT.read_text(), data)
    assert pins.count("pq_vss_substrate") == 1
    assert [m["name"] for m in gen.measurements(pins)].count("i_vss_substrate") == 1
    lines = text.splitlines()
    integrator = next(line for line in lines if line.startswith("Bint_vss_substrate "))
    assert integrator.count("i(Vvss_substrate_") == 59
    assert "i(Vvss_t" not in integrator
    devices = {line.split()[0]: line.split() for line in lines if line.startswith("X$")}
    for dev, idx, arm, _ in shared["fed_terminals"]:
        node = devices[dev][1 + idx]
        assert node.startswith("Vvss_substrate_")
        assert f"{node.removesuffix('_n')} {node} {arm} 0" in lines
    assert devices["X$26"][3].startswith("Vvss_t04_")
