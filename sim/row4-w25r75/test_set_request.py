"""Offline tests for the set request and calibration-table handoff (issue #675).

The requests, benches and reports are synthetic fixtures; no ngspice, PDK, klt or network is used.

Run:  python3 -I -m pytest -p no:cacheprovider sim/row4-w25r75/test_set_request.py
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import set_request as sr  # noqa: E402


def _source(src: Path, stem: str, supply: str, trim: str, temps: list) -> None:
    (src / f"tb_{stem}.spice").write_text(f"* {stem}\nVDD vdd 0 DC {supply}\nVT0 t0 0 DC {trim}\n.end\n")
    (src / f"request_{stem}.json").write_text(json.dumps({
        "netlist": f"tb_{stem}.spice", "analysis": "tran 1n 1u", "measurements": [],
        "corners": {"process": [{"name": "tt"}], "temperature_c": temps}, "options": {}, "batch": {},
    }))


def _merged(tmp_path: Path) -> tuple[Path, dict]:
    src, run = tmp_path / "src", tmp_path / "run"
    src.mkdir()
    _source(src, "a", "3.0", "0", [-40, 27])
    _source(src, "b", "3.6", "3.6", [125])
    sr.merge(src, run)
    units = json.loads((run / "request_set0.json").read_text())["corners"]["units"]
    # What the fleet report carries: the process by name, everything else echoed, through a JSON round trip.
    corners = [{"process": u["process"]["name"], "temperature_c": u["temperature_c"],
                "supply_v": u["supply_v"], "tag": i} for i, u in enumerate(units)]
    return run, {"corners": corners}


def _report(run: Path, report: dict) -> None:
    (run / "art" / "request_set0").mkdir(parents=True)
    (run / "art" / "request_set0" / "report.json").write_text(json.dumps(report))


def test_split_returns_each_corner_to_its_source_request(tmp_path):
    run, report = _merged(tmp_path)
    _report(run, report)
    sr.split(run, tmp_path / "scratch")
    got = {stem: json.loads((tmp_path / "scratch" / stem / "report.json").read_text())["corners"]
           for stem in ("request_a", "request_b")}
    assert [c["tag"] for c in got["request_a"]] == [0, 1]
    assert [c["tag"] for c in got["request_b"]] == [2]
    assert got["request_b"][0]["supply_v"] == {"VDD": 3.6, "VT0": 3.6}


def test_split_refuses_a_reordered_report(tmp_path):
    run, report = _merged(tmp_path)
    report["corners"].reverse()
    _report(run, report)
    with pytest.raises(AssertionError, match="order differs"):
        sr.split(run, tmp_path / "scratch")


def _calib_run(run: Path, mhz_by_code: dict) -> None:
    """A synthetic tt set report with one measured frequency per trim code."""
    run.mkdir()
    stems, units, corners = [], [], []
    for code, mhz in mhz_by_code.items():
        levels = {"VDD": 3.3, **{f"VT{i}": 3.3 if code & (1 << i) else 0.0 for i in range(8)}}
        unit = {"process": {"name": "tt"}, "temperature_c": 27.0, "supply_v": levels}
        stems.append(f"request_tt_c{code:02X}")
        units.append(unit)
        corners.append({**unit, "process": "tt", "measurements": [{"name": "fosc", "value": mhz * 1e6}]})
    (run / "units.json").write_text(json.dumps({"request_set0": stems}))
    (run / "request_set0.json").write_text(json.dumps({"corners": {"units": units}}))
    _report(run, {"corners": corners})


def _calib_table(scratch):
    return subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("tables.py")), "calib", str(scratch)],
                          capture_output=True, text=True)


def test_second_split_cannot_mix_calibrations(tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    _calib_run(first, {0xA3: 48.0})
    _calib_run(second, {0xA4: 47.9, 0xA5: 48.2})
    scratch = tmp_path / "scratch"
    scratch.mkdir()  # An existing empty destination also works.
    sr.split(first, scratch)
    initial = _calib_table(scratch)
    assert initial.returncode == 0 and "**0xA3 48.000 MHz**" in initial.stdout

    with pytest.raises(FileExistsError):
        sr.split(second, scratch)
    assert not (scratch / "request_tt_cA4.json").exists()
    assert _calib_table(scratch).stdout == initial.stdout

    fresh = tmp_path / "fresh"
    sr.split(second, fresh)
    current = _calib_table(fresh)
    assert current.returncode == 0 and "**0xA4 47.900 MHz**" in current.stdout
    assert "0xA3" not in current.stdout


@pytest.mark.parametrize("interior", [
    {0xA3: 48.1, 0xA4: 48.5},  # above target
    {0xA3: 47.4, 0xA4: 47.9},  # below target
    {0xA3: 47.9, 0xA5: 48.5},  # missing the intervening code
    {0xBE: 47.4, 0xBF: 48.5, 0xC1: 47.9},  # second crossing at the carry still needs refinement
])
def test_calib_withholds_code_until_interior_scan_brackets_target(tmp_path, interior):
    run, scratch = tmp_path / "run", tmp_path / "scratch"
    _calib_run(run, {0x00: 27.0, **interior, 0xFF: 115.0})
    sr.split(run, scratch)
    result = _calib_table(scratch)
    assert result.returncode != 0
    table = (scratch / "table.md").read_text()
    assert "extend or refine" in table
    assert "**0x" not in table


def test_calib_accepts_a_descending_bracket_at_a_trim_carry(tmp_path):
    run, scratch = tmp_path / "run", tmp_path / "scratch"
    _calib_run(run, {0xBF: 48.1, 0xC0: 47.5})
    sr.split(run, scratch)
    result = _calib_table(scratch)
    assert result.returncode == 0 and "**0xBF 48.100 MHz**" in result.stdout
