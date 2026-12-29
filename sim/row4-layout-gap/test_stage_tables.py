"""Offline tests for the row 4 stage table that `sim/row4-w25r75/tables.py stage` and `sim/row4-layout-gap/tables.py stage` share
(issue #649): which dies each command reports, and that a reported die needs its whole grid.

Every input is a committed `klt sim` report set. Its `report.json` files are copied into pytest's temporary directory first, because
both commands write `<RUNDIR>/table.md`. Nothing is measured evidence; no ngspice, PDK, klt or network is used and nothing is written
under sim/*/results/.

Run:  python3 -I -m pytest -p no:cacheprovider sim/row4-layout-gap/test_stage_tables.py
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
COMMANDS = {"w25r75": REPO / "sim" / "row4-w25r75" / "tables.py", "layout-gap": HERE / "tables.py"}
FULL = REPO / "sim" / "row4-w25r75" / "results" / "20261207T115421Z-stage"  # tt, ff and ss, nine cells each
SLOW_ONLY = HERE / "results" / "20261210T021522Z-stage-w2.5r20-BC"  # ss alone


def _scratch(src: Path, tmp_path: Path) -> Path:
    """The stage reports of a committed run, without its `table.md`."""
    run = tmp_path / src.name
    for report in sorted(src.glob("art/request_*/report.json")):
        target = run / report.relative_to(src)
        target.parent.mkdir(parents=True)
        shutil.copyfile(report, target)
    return run


def _stage(command: str, run: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(COMMANDS[command]), "stage", str(run)],
                          capture_output=True, text=True, check=False)


def _drop_corner(run: Path, stem: str, temperature_c: float) -> None:
    path = run / "art" / stem / "report.json"
    report = json.loads(path.read_text())
    kept = [c for c in report["corners"] if c["temperature_c"] != temperature_c]
    assert len(kept) == len(report["corners"]) - 1
    report["corners"] = kept
    path.write_text(json.dumps(report))


def _assert_rejected(result: subprocess.CompletedProcess, run: Path, cell: tuple) -> None:
    """Exit 1 naming the missing cell, with no table printed or written."""
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.rstrip().endswith(f"KeyError: {cell!r}")
    assert not (run / "table.md").exists()


def test_full_grid_is_reported_by_both_commands(tmp_path):
    run = _scratch(FULL, tmp_path)
    committed = (FULL / "table.md").read_text()
    assert committed.endswith("(limit -10.8).\n")

    strict = _stage("w25r75", run)
    assert (strict.returncode, strict.stdout) == (0, committed)
    assert (run / "table.md").read_text() == committed

    subset = _stage("layout-gap", run)  # the same table, without the footer's final period
    assert (subset.returncode, subset.stdout) == (0, committed[:-2] + "\n")
    assert (run / "table.md").read_text() == subset.stdout


def test_slow_only_run_is_reported_by_layout_gap_and_rejected_by_w25r75(tmp_path):
    run = _scratch(SLOW_ONLY, tmp_path)
    _assert_rejected(_stage("w25r75", run), run, ("tt", 3.3, 27.0))

    committed = (SLOW_ONLY / "table.md").read_text()
    assert committed.endswith("Row 4 span at 27 C (limit 4.9 pt): ss 4.43\n")
    subset = _stage("layout-gap", run)
    assert (subset.returncode, subset.stdout) == (0, committed)
    assert (run / "table.md").read_text() == committed


@pytest.mark.parametrize("command", sorted(COMMANDS))
@pytest.mark.parametrize("die", ["tt", "ff", "ss"])
@pytest.mark.parametrize("lost", ["corner", "report"])
def test_reported_die_without_its_reference_is_rejected(tmp_path, command, die, lost):
    """The die still has stage reports, so the layout-gap command must not report the other two as if it had not been run."""
    run = _scratch(FULL, tmp_path)
    if lost == "corner":
        _drop_corner(run, f"request_{die}_v33", 27.0)  # eight of the die's nine cells remain
    else:
        shutil.rmtree(run / "art" / f"request_{die}_v33")  # its 3.0 V and 3.6 V reports remain
    _assert_rejected(_stage(command, run), run, (die, 3.3, 27.0))


@pytest.mark.parametrize("command", sorted(COMMANDS))
def test_reported_die_missing_another_cell_is_rejected(tmp_path, command):
    run = _scratch(FULL, tmp_path)
    _drop_corner(run, "request_ff_v36", -40.0)
    _assert_rejected(_stage(command, run), run, ("ff", 3.6, -40.0))
