"""Offline tests for sim/row4-w25r75/set_request.py (issue #675): merge() then split() hands every corner of a set
report back to the source request it came from, and a reordered report is refused.

The requests, benches and reports are synthetic fixtures; no ngspice, PDK, klt or network is used.

Run:  python3 -I -m pytest -p no:cacheprovider sim/row4-w25r75/test_set_request.py
"""
import json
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
