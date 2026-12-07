"""Offline tests for the item-6 grader's report lookup (issue #595).  Synthetic:
runs a copy of grade.sh with the real analyze.py, a stub `uvx` and synthetic
report_<case>.json files in temporary directories; writes nothing under sim/."""
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

MC = Path(__file__).parent
PROCESSES = ("tt", "ff", "ss")
REQUIRED = tuple(f"{k}_{p}" for p in PROCESSES for k in ("main", "inflated"))
SEEDED = tuple(f"ctrlr{r}_{p}" for p in PROCESSES for r in (2, 4, 5))
ZERO = ("zero_tt", "zero_ff", "zero_ss")
SENS = ("sens1_tt", "sens10_tt", "senszero_tt", "sens1fine_tt", "sens10fine_tt", "senszerofine_tt")
MEASUREMENTS = (("code_sel", 169), ("f_hold_hz", 48.0e6), ("s1_resid_abs_pct", 0.1),
                ("s2_margin_pct", 0.5), ("s3_margin_pct", 1.0),
                ("step_0x7f_0x80_hz", 400.0), ("step_0x7e_0x7f_hz", 40.0))


def write_report(run: Path, case: str, tag: str) -> Path:
    path = run / f"report_{case}.json"
    m = [{"name": n, "value": v} for n, v in MEASUREMENTS for _ in range(3)]
    path.write_text(json.dumps({"case": case, "tag": tag, "corners": [{"measurements": m}]}))
    return path


def grade(tmp_path: Path, runs: list[Path]) -> tuple[subprocess.CompletedProcess, Path]:
    here = tmp_path / "mc"
    here.mkdir()
    for name in ("grade.sh", "analyze.py", "limits_main.json"):
        shutil.copy(MC / name, here / name)
    # A function, not an executable: temporary directories may be mounted noexec,
    # where bash would skip a PATH stub and run the installed uvx instead.
    stub = tmp_path / "stub_uvx.sh"
    stub.write_text("uvx() { echo '{}'; }\n")
    env = {**os.environ, "BASH_ENV": str(stub)}
    proc = subprocess.run(["bash", str(here / "grade.sh"), "g1", *map(str, runs)],
                          capture_output=True, text=True, env=env, check=False)
    return proc, here / "results" / "g1"


def ledger(out: Path) -> list[tuple[str, Path]]:
    rows = [line.split("  ", 1) for line in (out / "sources.txt").read_text().splitlines()]
    return [(sha, Path(path)) for sha, path in rows]


def graded_ok(proc: subprocess.CompletedProcess, out: Path) -> None:
    assert proc.returncode == 0, f"exit {proc.returncode}; stderr: {proc.stderr!r}"
    assert proc.stderr == ""
    assert (out / "summary.md").read_text().startswith("# Item-6 Monte Carlo campaign summary")


def test_campaign_without_seeded_controls_or_sensitivity_grades_every_row(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    found = [write_report(run, case, "run") for case in REQUIRED + ZERO]
    proc, out = grade(tmp_path, [run])
    graded_ok(proc, out)
    assert sorted(p.name for p in out.glob("yield_*.json")) == sorted(
        f"yield_{p}_row{row}.json" for p in PROCESSES for row in (2, 4, 5))
    assert ledger(out) == [(hashlib.sha256(p.read_bytes()).hexdigest(), p) for p in found]


@pytest.mark.parametrize("missing", ["inflated_ff", "main_tt"])
def test_missing_required_report_exits_with_its_filename(tmp_path, missing):
    run = tmp_path / "run"
    run.mkdir()
    for case in REQUIRED:
        if case != missing:
            write_report(run, case, "run")
    proc, out = grade(tmp_path, [run])
    assert proc.returncode == 1
    assert proc.stderr.strip() == f"missing report_{missing}.json"
    assert not (out / "summary.md").exists()


def test_first_run_dir_wins_and_a_later_dir_fills_the_gaps(tmp_path):
    rerun, pilot = tmp_path / "rerun", tmp_path / "pilot"
    for d in (rerun, pilot):
        d.mkdir()
    rerun_reports = {c: write_report(rerun, c, "rerun") for c in SEEDED if c.startswith("ctrlr4_")}
    pilot_reports = {c: write_report(pilot, c, "pilot") for c in REQUIRED + SEEDED + ZERO + SENS}
    proc, out = grade(tmp_path, [rerun, pilot])
    graded_ok(proc, out)
    assert sorted(p.name for p in out.glob("yield_*_def.json")) == sorted(
        f"yield_{p}_row{row}_def.json" for p in PROCESSES for row in (2, 4, 5))
    order = [f"{k}_{p}" for p in PROCESSES for k in ("main", "inflated", "ctrlr2", "ctrlr4", "ctrlr5")]
    expected = [rerun_reports.get(c) or pilot_reports[c] for c in order + list(ZERO) + list(SENS)]
    assert ledger(out) == [(hashlib.sha256(p.read_bytes()).hexdigest(), p) for p in expected]
