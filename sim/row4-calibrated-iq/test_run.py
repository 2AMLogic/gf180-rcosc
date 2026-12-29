"""Offline regression tests for the calibrated-Iq full campaign driver (issue #636).

sim/row4-calibrated-iq/run.sh used to carry its own copy of the fleet loop for each leg -- one `klt sim`
submission per process, a request whose report is not `pass` resumed once -- next to the two parameterised
drivers that implement the same contract: run-lever.sh for the candidate Monte Carlo requests and run-ctl.sh
for the control deck lists.  The copies drifted: the control leg submitted 15 decks per job, a shard size klt
refuses against the fleet's 3600 s whole-job ceiling (run-ctl.sh submits 11), and the candidate leg had no
--resume pass (run-lever.sh has one).  run.sh is now generation plus one call to each driver.  These tests run
a copy of run.sh in pilot mode (n=2) with the real gen.py and `klt` replaced by a shell function that logs
its arguments and replays the committed n=2 pilot reports: nothing is submitted to the fleet and nothing is
written under sim/*/results/.  Simulator- and PDK-free.

Run:  python3 -I -m pytest -p no:cacheprovider sim/row4-calibrated-iq/test_run.py
"""
import os
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
PILOT_CAND = {"w3r65": HERE / "results" / "20261119T220451Z-pilot-w3r65",
              "w2.5r75": HERE / "results" / "20261119T220451Z-pilot-w25r75"}
PILOT_CTL = HERE / "results" / "20261119T220451Z-pilot-ctl-w3r65"
PROCS = ("tt", "ff", "ss")
VARIANTS = ("w3r65", "w2.5r75")
RUNID = "19990101T000000Z"
SCRIPTS = ("gen.py", "run.sh", "run-lever.sh", "run-ctl.sh")

# A function, not an executable: bash skips a PATH stub on a noexec mount and runs the installed klt
# instead (the sim/mc/test_grade.py pattern).  One file per call, so the concurrent submissions of a leg
# cannot interleave.  Mode `fail-first` fails every pass-1 submission the way a capacity-refused shard does
# (exit 4, report not `pass`) and passes its --resume; `fail-always` never passes.
STUB = r"""
klt() {
  printf '%s\t%s\n' "$PWD" "$*" > "$(mktemp "$KLT_STUB_LOG_DIR/call.XXXXXXXX")"
  local req="" resume=0 a
  for a in "$@"; do case "$a" in request*.json) req="$a" ;; --resume) resume=1 ;; esac; done
  case "$KLT_STUB_MODE" in
    fail-always) echo '{"status": "fail"}'; return 4 ;;
    fail-first) [[ $resume -eq 0 ]] && { echo '{"status": "fail"}'; return 4; } ;;
  esac
  case "$req" in
    request_decks_*) echo '{"schema_version": 3, "mode": "decks", "status": "pass"}' ;;
    *) cat "$KLT_STUB_PILOT/report_${req#request_}" ;;
  esac
}
"""


def campaign(tmp_path: Path, mode: str) -> tuple[subprocess.CompletedProcess, Path, list[tuple[Path, list[str]]]]:
    """Run a copy of run.sh in pilot mode with klt stubbed; -> (the process, its results dir, the klt calls)."""
    sim = tmp_path / "sim"
    iq = sim / "row4-calibrated-iq"
    iq.mkdir(parents=True)
    # everything gen.py reaches under sim/ (modules, extractions, variant.py) resolves through symlinks;
    # only this directory is real, so its results/ land under tmp_path
    for entry in SIM.iterdir():
        if entry.name != "row4-calibrated-iq":
            os.symlink(entry, sim / entry.name, target_is_directory=entry.is_dir())
    for name in SCRIPTS:
        shutil.copy(HERE / name, iq / name)
    stub, log = tmp_path / "stub_klt.sh", tmp_path / "klt-calls"
    stub.write_text(STUB)
    log.mkdir()
    env = {**os.environ, "BASH_ENV": str(stub), "PYTHONDONTWRITEBYTECODE": "1",
           "KLT_STUB_LOG_DIR": str(log), "KLT_STUB_MODE": mode, "KLT_STUB_PILOT": str(PILOT_CAND["w3r65"])}
    proc = subprocess.run(["bash", str(iq / "run.sh"), RUNID, "pilot"], capture_output=True, text=True, env=env, check=False)
    calls = []
    for f in log.iterdir():
        cwd, args = f.read_text().rstrip("\n").split("\t", 1)
        calls.append((Path(cwd), shlex.split(args)))
    return proc, iq / "results", calls


def request(argv: list[str]) -> str:
    return next(a for a in argv if a.startswith("request") and a.endswith(".json"))


def without_resume(argv: list[str]) -> list[str]:
    return [a for a in argv if a != "--resume"]


def exit_codes(run: Path) -> list[str]:
    return sorted((run / "exit-codes.txt").read_text().splitlines())


def test_full_driver_submits_each_leg_through_its_parameterised_driver(tmp_path):
    proc, results, calls = campaign(tmp_path, mode="pass")
    assert proc.returncode == 0, f"exit {proc.returncode}; stderr: {proc.stderr!r}"
    assert len(calls) == 12, calls   # 2 variants x 3 processes x 2 legs
    shard = {}
    for cwd, argv in calls:
        assert argv[0] == "sim"
        assert argv[argv.index("--backend") + 1] == "batch"
        assert argv[argv.index("--wait-for-capacity") + 1] == "600"
        assert "--resume" not in argv
        shard[(cwd.name, request(argv))] = argv[argv.index("--max-units-per-job") + 1]
    for v in VARIANTS:
        cand, ctl = results / f"{RUNID}-cand-{v}", results / f"{RUNID}-ctl-{v}"
        for p in PROCS:
            assert shard[(cand.name, f"request_{p}.json")].isdigit()
            # the control leg's shard size is run-ctl.sh's: 11 decks x 300 s under the fleet's 3600 s job ceiling
            assert shard[(ctl.name, f"request_decks_{p}.json")] == "11"
            # the stub replays the committed w3r65 pilot reports for every variant, so gen.py rebuilt the
            # pilot's requests (the candidate request does not depend on the variant)
            assert (cand / f"request_{p}.json").read_bytes() == (PILOT_CAND[v] / f"request_{p}.json").read_bytes()
            assert (ctl / f"request_decks_{p}.json").read_bytes() == (PILOT_CTL / f"request_decks_{p}.json").read_bytes()
        assert exit_codes(cand) == sorted(f"pass1 {p}=0" for p in PROCS)
        assert exit_codes(ctl) == sorted(f"pass1 {p}=0" for p in PROCS)


@pytest.mark.parametrize("mode, rc", [("fail-first", 0), ("fail-always", 1)])
def test_full_driver_resumes_once_and_judges_the_final_report(tmp_path, mode, rc):
    proc, results, calls = campaign(tmp_path, mode=mode)
    assert proc.returncode == rc, f"exit {proc.returncode}; stderr: {proc.stderr!r}"
    resumes = [argv for _, argv in calls if "--resume" in argv]
    firsts = [argv for _, argv in calls if "--resume" not in argv]
    assert sorted(without_resume(a) for a in resumes) == sorted(firsts)   # one --resume per pass-1 submission
    final = "0" if mode == "fail-first" else "4"
    expected = sorted([f"pass1 {p}=4" for p in PROCS] + [f"resume1 {p}={final}" for p in PROCS])
    for v in VARIANTS:
        assert exit_codes(results / f"{RUNID}-cand-{v}") == expected
    if mode == "fail-first":
        assert len(calls) == 24   # every submission of both legs resumed once; all final reports `pass`
        for v in VARIANTS:
            assert exit_codes(results / f"{RUNID}-ctl-{v}") == expected
    else:
        assert len(calls) == 12   # the candidate leg failed: no control deck is built from a report that is not `pass`
        assert not any(f"{RUNID}-ctl-" in cwd.name for cwd, _ in calls)
        assert "ERROR: campaign" in proc.stderr
