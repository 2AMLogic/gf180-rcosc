"""Offline regression tests for the running-Iq request generator (issue #599).

gen_row5_iq_schematic.request() builds its `klt sim` envelope through
_request_builder.build_request directly: the f_ta / f_tb edge times come from
harness.bench.fosc_meas and the integrator entries from iq_run_measurements.  It
used to call the calibration request builder and overwrite netlist, source,
corners, analysis and measurements in place, taking the edge times from the
first two entries of the calibration request, so a calibration-only change to
that order would have moved the running-Iq window.  These tests pin the
envelope, the API its callers rely on (the extracted / control-L1 / row-4
generators, and the row-8 screen's custom filename with one process), and that
regenerating reproduces the committed request and bench files byte for byte.
Simulator- and PDK-free: nothing is launched and the committed sim/ results are
replayed read-only.

Run:  python3 -I -m pytest -p no:cacheprovider sim/row45-rerun/test_gen_row5_iq.py
"""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "sim"))
sys.path.insert(0, str(REPO / "sim" / "pvt"))
sys.path.insert(0, str(HERE))
from harness.bench import INTEG_LINES, fosc_meas, iq_run_measurements, vdd_tag  # noqa: E402
from pvt_sweep import process_sections  # noqa: E402

import gen_calib_requests as gc  # noqa: E402
import gen_row5_iq_schematic as gi  # noqa: E402

KEYS = ["netlist", "engine", "netlist_source", "models", "corners", "analysis", "measurements", "batch", "options"]
MEASUREMENTS = ["f_ta", "f_tb", "q_a", "q_b", "iq_run"]
# the committed running-Iq sets this generator wrote, one per netlist source (replayed read-only)
COMMITTED_RUNS = {
    "schematic": HERE / "results" / "20261112T194358Z-iq-schematic",      # DR-0041
    "extracted": HERE / "results" / "20261113T064105Z-iq-extracted-l07",   # DR-0044
}
# the row-8 screen's control set (DR-0050): the held codes, one process per request
ROW8_CONTROL_IQ = HERE / "results" / "20261120T211042Z-row8-cmph-iq-screen" / "control" / "iq"
ROW8_HELD_CODES = {"tt": 0xA4, "ff": 0x4F, "ss": 0xD4}


def dump(request: dict) -> str:
    """The bytes every caller writes (json.dumps keeps the envelope's key order)."""
    return json.dumps(request, indent=2) + "\n"


def test_request_is_built_directly_not_from_a_calibration_request(monkeypatch):
    """The calibration request's measurement order is no input to the running-Iq window."""

    def refuse(*args, **kwargs):
        raise AssertionError("running-Iq request built from a calibration request")

    monkeypatch.setattr(gc, "request", refuse)
    r = gi.request(gi.PROCS, 0xFF, 3.3)
    assert r["measurements"] == fosc_meas(3.3)[:2] + iq_run_measurements(3.3)


@pytest.mark.parametrize("vdd", gi.VDDS)
@pytest.mark.parametrize("code", [0x00, 0xA4, 0xFF])
def test_request_is_the_running_iq_envelope_in_the_committed_key_order(code, vdd):
    r = gi.request(gi.PROCS, code, vdd)
    assert list(r) == KEYS
    assert r["netlist"] == f"tb_c{code:02X}_{vdd_tag(vdd)}.spice"
    assert r["netlist_source"] == "schematic"
    assert r["corners"] == {
        "process": [{"name": p, "sections": process_sections(p)} for p in ("tt", "ff", "ss")],
        "temperature_c": [-40.0, 27.0, 85.0],
    }
    assert r["analysis"] == {"kind": "tran", "args": "200p 4000n"}
    assert [m["name"] for m in r["measurements"]] == MEASUREMENTS
    assert r["measurements"] == fosc_meas(vdd)[:2] + iq_run_measurements(vdd)
    assert r["batch"] == {"capacity_wait_s": 600}
    assert r["options"] == {"timeout_s": 1800, "keep_artifacts": True, "ngspice_init": ["set measureprec=8"]}


@pytest.mark.parametrize("source", sorted(COMMITTED_RUNS))
def test_request_keeps_the_process_order_custom_filename_and_source(source):
    r = gi.request(["ss", "tt"], 0x4F, 3.6, netlist="tb_iq_ss_c4F_v36.spice", netlist_source=source)
    assert list(r) == KEYS
    assert [p["name"] for p in r["corners"]["process"]] == ["ss", "tt"]
    assert r["netlist"] == "tb_iq_ss_c4F_v36.spice"
    assert r["netlist_source"] == source


@pytest.mark.parametrize("source", sorted(COMMITTED_RUNS))
def test_write_iq_writes_the_dut_benches_and_requests_per_code_and_supply(tmp_path, source):
    codes = [0x00, 0x5A, 0xC0, 0xFF]
    dut = "* synthetic DUT\n"
    names = gi.write_iq(tmp_path, dut, codes, netlist_source=source, req_prefix="request_iq")
    assert [p.name for p in names] == [
        f"request_iq_c{c:02X}_{vdd_tag(v)}.json" for c in codes for v in gi.VDDS
    ]
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(
        [gc.DUT, *[p.name for p in names], *[f"tb_c{c:02X}_{vdd_tag(v)}.spice" for c in codes for v in gi.VDDS]]
    )
    assert (tmp_path / gc.DUT).read_text() == dut
    for c in codes:
        for v in gi.VDDS:
            tag = vdd_tag(v)
            assert (tmp_path / f"tb_c{c:02X}_{tag}.spice").read_text() == gc.bench(c, v) + INTEG_LINES
            assert (tmp_path / f"request_iq_c{c:02X}_{tag}.json").read_text() == dump(
                gi.request(gi.PROCS, c, v, netlist_source=source)
            )


@pytest.mark.parametrize("vdd", gi.VDDS)
@pytest.mark.parametrize("code", [0x00, 0x80, 0xC0, 0xFF])
@pytest.mark.parametrize("source", sorted(COMMITTED_RUNS))
def test_regenerating_reproduces_the_committed_running_iq_requests_byte_for_byte(source, code, vdd):
    """DR-0041 (schematic netlist) and DR-0044 (extraction of the rebuilt layout), the four codes of both runs."""
    committed = (COMMITTED_RUNS[source] / f"request_c{code:02X}_{vdd_tag(vdd)}.json").read_text()
    assert dump(gi.request(gi.PROCS, code, vdd, netlist_source=source)) == committed


@pytest.mark.parametrize("vdd", gi.VDDS)
@pytest.mark.parametrize(("proc", "held"), sorted(ROW8_HELD_CODES.items()))
def test_regenerating_reproduces_the_row8_held_code_requests_and_benches_byte_for_byte(proc, held, vdd):
    """The row-8 screen's control set: one process per request, the bench named per process."""
    stem = f"iq_{proc}_c{held:02X}_{vdd_tag(vdd)}"
    r = gi.request([proc], held, vdd, netlist=f"tb_{stem}.spice", netlist_source="extracted")
    assert dump(r) == (ROW8_CONTROL_IQ / f"request_{stem}.json").read_text()
    assert gc.bench(held, vdd) + INTEG_LINES == (ROW8_CONTROL_IQ / f"tb_{stem}.spice").read_text()
