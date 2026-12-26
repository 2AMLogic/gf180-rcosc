"""Offline checks for the as-drawn row 1–4 campaign."""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("hres_dut", HERE / "prepare_dut.py")
dut = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dut)


def test_prepared_dut_keeps_raw_devices_and_adds_the_contacted_substrate(tmp_path):
    source = (dut.EXTRACTION / "rcosc_top.pex.spice").read_bytes()
    bench_header = b".SUBCKT rcosc_top vdd vss clk t0 t1 t2 t3 t4 t5 t6 t7\n"
    assert source.count(bench_header) == 1
    path = tmp_path / "as-drawn.spice"
    subprocess.run([sys.executable, "-I", HERE / "prepare_dut.py", path], check=True)
    expected = dut.PVT_SUBSTRATE_RETURN.encode() + b"\n" + source
    assert expected.splitlines().count(b"Vsubstrate_return vsubs 0 0") == 1
    assert path.read_bytes() == expected
    assert f"`{hashlib.sha256(expected).hexdigest()}`" in (HERE / "README.md").read_text()

    row4 = HERE.parent / "row4-layout-gap" / "gen.py"
    item5 = HERE.parent / "item5" / "gen_requests.py"
    for name, count, args in [
        ("calib", 1, [row4, path, "calib", tmp_path / "calib", "tt:0xBF"]),
        ("stage", 9, [row4, path, "stage", tmp_path / "stage", "tt=0xBF,ff=0xA5,ss=0xDD"]),
        ("item5", 15, [item5, "--dut", path, "--cal-code", "0xBF", "--out", tmp_path / "item5"]),
    ]:
        subprocess.run([sys.executable, "-I", *args], check=True)
        run = tmp_path / name
        requests = list(run.glob("request_*.json"))
        assert len(requests) == count
        for request in requests:
            tb = (run / json.loads(request.read_text())["netlist"]).read_text().splitlines()
            include, = [line.split('"')[1] for line in tb if line.startswith(".include ")]
            instance, = [line.split() for line in tb if line.startswith("XXDUT ")]
            assert instance[1:] == "vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7 rcosc_top".split()
            assert (run / include).read_bytes() == expected


@pytest.mark.parametrize("stale", ["GDS", "SPICE deck"])
def test_refuses_mismatched_extraction_before_writing(tmp_path, stale):
    report = json.loads((dut.EXTRACTION / "rcosc_top.pex.extract.json").read_text())
    if stale == "GDS":
        report["provenance"]["input"]["content_hash"] = "sha256:" + "0" * 64
    else:
        report["netlist_sha256"] = "0" * 64
    (tmp_path / "rcosc_top.pex.extract.json").write_text(json.dumps(report))
    (tmp_path / "rcosc_top.pex.spice").write_bytes((dut.EXTRACTION / "rcosc_top.pex.spice").read_bytes())
    out = tmp_path / "as-drawn.spice"
    with pytest.raises(ValueError, match=stale):
        dut.prepare(tmp_path, dut.GDS, out)
    assert not out.exists()
