"""Offline checks for the T1 item-5 request set (issue #185).

Synthetic-free but evidence-free: parses the committed requests and ROWS.md,
and asserts the map is complete. Runs no simulator and needs no PDK.
"""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROWS = HERE / "ROWS.md"
REQS = HERE / "requests"
GEN = HERE / "gen_requests.py"
ALT_DUT = HERE.parent / "recentre" / "p3" / "rcosc_top_p3.spice"
IQ_LIMIT = {"max": 500.0}

# Row table lines look like "| 4 | ... |".
ROW_RE = re.compile(r"^\|\s*(\d+)\s*\|")
PATH_RE = re.compile(r"`((?:\.\./startup-settled/|\.\./startup/|requests/)[A-Za-z0-9_./*<>-]+\.json)`")
# results/ run directories cited in the row cells (startup-settled only; #346)
RESULTS_RE = re.compile(r"`\.\./startup-settled/results/([A-Za-z0-9_.-]+)/`")


def table_rows():
    return [l for l in ROWS.read_text().splitlines() if ROW_RE.match(l)]


def test_every_ratified_row_appears_exactly_once():
    nums = [int(ROW_RE.match(l).group(1)) for l in table_rows()]
    assert sorted(nums) == list(range(1, 11))


def test_row_6_is_a_declared_gap_citing_dr_0004():
    (row6,) = [l for l in table_rows() if ROW_RE.match(l).group(1) == "6"]
    assert "DR-0004" in row6 and "declared gap" in row6


def test_statistical_rows_declare_the_monte_carlo_remainder():
    for n in ("2", "4", "5"):
        (row,) = [l for l in table_rows() if ROW_RE.match(l).group(1) == n]
        assert "Monte Carlo remainder" in row and "DR-0019" in row, n


def test_every_row_is_mapped_or_a_declared_gap():
    for l in table_rows():
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        assert cells[2] != "none" or "declared gap" in cells[4], l


def test_row9_startup_results_directories_exist():
    """Row 9's cited startup-settled result runs must exist (issue #346)."""
    (row9,) = [l for l in table_rows() if ROW_RE.match(l).group(1) == "9"]
    runs = RESULTS_RE.findall(row9)
    assert runs, "row 9 must cite at least one startup-settled results run"
    base = HERE.parent / "startup-settled" / "results"
    for run in runs:
        assert (base / run / "summary.md").is_file(), run


def test_cited_requests_exist():
    cited = set()
    for l in table_rows():
        cited.update(PATH_RE.findall(l))
    assert cited
    for p in cited:
        if "*" in p:
            assert list((HERE / p).parent.glob(Path(p).name)), p
        else:
            assert (HERE / p).is_file(), p


def test_requests_parse_and_reference_existing_netlists():
    files = sorted(REQS.glob("request_*.json"))
    assert len(files) == 15
    for f in files:
        req = json.loads(f.read_text())
        assert (REQS / req["netlist"]).is_file(), f
        assert len(req["corners"]["process"]) == 7
        assert req["corners"]["temperature_c"] == [-40.0, 27.0, 85.0]
        assert {m["name"] for m in req["measurements"]} >= {"fosc", "iq_run_ua"}
        lim = {m["name"]: m.get("limits") for m in req["measurements"]}
        assert lim["fosc"] == {"min": 1.0e6}
        assert lim["iq_run_ua"] == ({"max": 500.0} if f.name.startswith("request_ca4_") else None)


def test_regeneration_is_byte_identical(tmp_path):
    subprocess.run([sys.executable, "-I", str(GEN), "--out", str(tmp_path)], check=True)
    fresh = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    committed = {p.name: p.read_bytes() for p in REQS.iterdir()}
    assert fresh == committed


@pytest.fixture
def gen():
    spec = importlib.util.spec_from_file_location("item5_gen_requests", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_in_process(gen, monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", [str(GEN), *argv])
    gen.main()


def _tree(out: Path) -> dict:
    return {p.name: p.read_bytes() for p in out.iterdir()}


def _iq_limits(out: Path) -> dict:
    return {f.name: {m["name"]: m.get("limits") for m in json.loads(f.read_text())["measurements"]}["iq_run_ua"]
            for f in sorted(out.glob("request_*.json"))}


def _codes_vdds(codes) -> set:
    return {f"request_c{c}_v{v}.json" for c in codes for v in ("30", "33", "36")}


def test_in_process_override_does_not_leak_into_a_later_default_run(tmp_path, monkeypatch, gen):
    """A `--dut` / `--cal-code` run followed by a default run in one process (issue #598): the second run copies
    the default DUT and puts the row 8 limit on the 0xA4 requests, byte-identical to the committed set."""
    custom, default = tmp_path / "custom", tmp_path / "default"
    _run_in_process(gen, monkeypatch, "--out", str(custom), "--dut", str(ALT_DUT), "--cal-code", "0xA9")
    _run_in_process(gen, monkeypatch, "--out", str(default))

    assert (custom / "rcosc_top_p3.spice").read_bytes() == ALT_DUT.read_bytes()
    assert set(_iq_limits(custom)) == _codes_vdds(("00", "80", "a9", "aa", "ff"))
    assert {n for n, lim in _iq_limits(custom).items() if lim == IQ_LIMIT} == _codes_vdds(("a9",))

    assert (default / "rcosc_top_p3.spice").read_bytes() == (REQS / "rcosc_top_p3.spice").read_bytes()
    assert set(_iq_limits(default)) == _codes_vdds(("00", "80", "a4", "a5", "ff"))
    assert {n for n, lim in _iq_limits(default).items() if lim == IQ_LIMIT} == _codes_vdds(("a4",))
    assert _tree(default) == _tree(REQS)


def test_in_process_override_matches_the_standalone_cli(tmp_path, monkeypatch, gen):
    in_process, cli = tmp_path / "in_process", tmp_path / "cli"
    _run_in_process(gen, monkeypatch, "--out", str(in_process), "--dut", str(ALT_DUT), "--cal-code", "0xA9")
    subprocess.run(
        [sys.executable, "-I", str(GEN), "--out", str(cli), "--dut", str(ALT_DUT), "--cal-code", "0xA9"],
        check=True)
    assert len(_tree(cli)) == 31
    assert _tree(in_process) == _tree(cli)
