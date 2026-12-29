"""Offline tests of layout/views/lef-abstract.sh (issue #707).

The driver generates the LEF with the pinned `klt lef-abstract` and leaves
every report verdict to views/check_lef.py; what is its own is the
comparison of a regeneration with the committed view, and the order of its
two modes. A copy of the driver and of check_lef.py run in a temporary repo
skeleton holding copies of the committed view, with a fake `uv` that runs
the command it is given and a fake `klt` that writes a fixture LEF to `-o`
and prints a fixture report. Nothing here needs the PDK, `uv` or `klt`, and
nothing under layout/ is written.

Run (CI: .github/workflows/offline-suites.yml, lef-abstract-offline; needs
the `klayout` module on the `python3` of PATH):

    python3 -I -m pytest -p no:cacheprovider layout/views/test_lef_abstract.py
"""
import json
import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
LEF = "layout/views/rcosc_top.lef"
REPORT = "layout/views/rcosc_top.lef-abstract.json"
WROTE = f"wrote {LEF} and {REPORT}"


def _write_exec(path: Path, text: str) -> None:
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


class Driver:
    """The driver and the checker in a temporary repo skeleton, on a PATH of fake `uv` and `klt`."""

    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.root = tmp / "repo"
        views = self.root / "layout/views"
        (self.root / "layout/cells").mkdir(parents=True)
        views.mkdir()
        for name in ("lef-abstract.sh", "check_lef.py", "rcosc_top.lef", "rcosc_top.socket.json",
                     "rcosc_top.lef-abstract.json"):
            shutil.copyfile(HERE / name, views / name)
        shutil.copyfile(REPO / "layout/cells/rcosc_top.gds", self.root / "layout/cells/rcosc_top.gds")
        shutil.copyfile(REPO / "layout/README.md", self.root / "layout/README.md")
        self.pin = re.search(r'^LEF_KLT_VERSION="([^"]+)"', (views / "lef-abstract.sh").read_text(), re.M)[1]
        self.committed = json.loads((views / "rcosc_top.lef-abstract.json").read_text())
        self.good_lef = tmp / "good.lef"
        shutil.copyfile(views / "rcosc_top.lef", self.good_lef)
        self.calls = tmp / "uv-calls.txt"
        self.bin = tmp / "bin"
        self.bin.mkdir()
        _write_exec(self.bin / "uv", """#!/bin/sh
printf '%s\\n' "$@" >> "$FAKE_CALLS"
while [ "$#" -gt 0 ]; do
  case "$1" in run|--quiet|--no-project) shift ;; --with) shift 2 ;; *) break ;; esac
done
exec "$@"
""")
        _write_exec(self.bin / "klt", """#!/bin/sh
out=
while [ "$#" -gt 0 ]; do
  if [ "$1" = -o ]; then out=$2; shift; fi
  shift
done
cp "$FAKE_LEF" "$out"
cat "$FAKE_REPORT"
""")

    def commit(self, report: dict) -> None:
        (self.root / REPORT).write_text(json.dumps(report))

    def regeneration(self, **changes) -> dict:
        """A fresh report: the committed one under other host fields, plus `changes`."""
        report = {**self.committed, "tech_lef": "/elsewhere/nom.tlef", "output": "/scratch/rcosc_top.lef",
                  "provenance": {**self.committed["provenance"], "klt_version": "0.0.0-fake"}}
        report.update(changes)
        return report

    def run(self, mode: str, report: dict | None = None, lef: Path | None = None):
        fixture = self.tmp / "fresh.json"
        fixture.write_text(json.dumps(report if report is not None else self.regeneration()))
        env = {**os.environ, "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}", "FAKE_CALLS": str(self.calls),
               "FAKE_LEF": str(lef or self.good_lef), "FAKE_REPORT": str(fixture)}
        return subprocess.run(["bash", str(self.root / "layout/views/lef-abstract.sh"), mode],
                              env=env, capture_output=True, text=True)


@pytest.fixture
def driver(tmp_path):
    return Driver(tmp_path)


def test_check_passes_when_only_the_host_fields_differ(driver):
    proc = driver.run("check")
    assert proc.returncode == 0, proc.stderr
    assert "PASS: the LEF regenerated from layout/cells/rcosc_top.gds" in proc.stdout
    assert f"PASS: the committed report {REPORT} matches the regeneration (its provenance aside)" in proc.stdout
    assert "PASS: MACRO rcosc_top" in proc.stdout
    assert "lef-abstract report:" not in proc.stdout      # the verdicts are the checker's to report
    calls = driver.calls.read_text()
    assert f"klayout-tools=={driver.pin}" in calls
    assert "--require-power-pins" in calls


def test_check_fails_on_a_stale_lef(driver):
    stale = driver.tmp / "stale.lef"
    stale.write_text(driver.good_lef.read_text().replace("CLASS BLOCK ;", "CLASS CORE ;"))
    proc = driver.run("check", lef=stale)
    assert proc.returncode == 1
    assert f"ERROR: {LEF} is stale" in proc.stderr
    assert "PASS: MACRO" not in proc.stdout


@pytest.mark.parametrize("change, named", [
    ({"warnings": ["a stub"]}, "warnings differs from a fresh regeneration"),
    ({"self_check": {"status": "fail"}}, "self_check differs from a fresh regeneration"),
    ({"symmetry": ["X"]}, "symmetry differs from a fresh regeneration"),
])
def test_check_fails_on_a_verdict_only_the_regeneration_carries(driver, change, named):
    proc = driver.run("check", report=driver.regeneration(**change))
    assert proc.returncode == 1
    assert f"ERROR: {REPORT}: {named}" in proc.stderr
    assert "PASS: MACRO" not in proc.stdout


@pytest.mark.parametrize("null_side, named", [
    ("fresh", "warnings is missing from a fresh regeneration"),
    ("committed", "warnings is missing from the committed report"),
])
def test_a_missing_field_is_not_a_null_one(driver, null_side, named):
    fresh = driver.regeneration()
    if null_side == "fresh":
        del fresh["warnings"]
        driver.commit({**driver.committed, "warnings": None})
    else:
        fresh["warnings"] = None
        driver.commit({k: v for k, v in driver.committed.items() if k != "warnings"})
    proc = driver.run("check", report=fresh)
    assert proc.returncode == 1
    assert f"ERROR: {REPORT}: {named}" in proc.stderr
    assert "PASS: MACRO" not in proc.stdout


def test_a_verdict_defect_in_both_reports_is_the_checkers_to_reject(driver):
    """The comparison passes; the one validator of the report must not."""
    driver.commit({**driver.committed, "self_check": {"status": "fail"}})
    proc = driver.run("check", report=driver.regeneration(self_check={"status": "fail"}))
    assert proc.returncode == 1
    assert f"PASS: the committed report {REPORT} matches the regeneration" in proc.stdout
    assert "FAIL: 1 problem(s) in rcosc_top.lef" in proc.stdout
    assert "the report's self_check is not pass: {'status': 'fail'}" in proc.stdout


def test_regen_runs_the_checker_on_the_report_it_wrote(driver):
    proc = driver.run("regen")
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.index("PASS: MACRO rcosc_top") < proc.stdout.index(WROTE)
    assert proc.stdout.rstrip().endswith(WROTE)
    assert json.loads((driver.root / REPORT).read_text())["tech_lef"] == "/elsewhere/nom.tlef"


@pytest.mark.parametrize("drop, change, named", [
    ("pin_count", {}, "the report has no 'pin_count' field"),
    ("obs_shape_count", {}, "the report has no 'obs_shape_count' field"),
    (None, {"warnings": None}, "the report's warnings is None, expected list"),
    (None, {"power_pins": {"status": "fail"}}, "the report's power_pins is not pass: {'status': 'fail'}"),
])
def test_regen_says_wrote_only_once_the_checker_passes(driver, drop, change, named):
    report = driver.regeneration(**change)
    if drop:
        del report[drop]
    proc = driver.run("regen", report=report)
    assert proc.returncode == 1
    assert named in proc.stdout
    assert "wrote " not in proc.stdout
