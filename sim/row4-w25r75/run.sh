#!/usr/bin/env bash
# Batch-fleet driver for sim/row4-w25r75 request sets (issue #337). Every SPICE unit is a `klt sim` batch submission:
# `--batch-set` never falls back to local ngspice, and this script launches no local solver loop. The run directory must
# already hold gen.py's request_*.json; each pass's aggregate envelope, stderr and exit code are kept beside them
# (append-only: a directory that was already submitted is refused).
#
# The fleet runner image and the submitting client must share a major.minor; klt refuses a skewed job with exit 87
# (`batch_runner_version_mismatch`) before simulating and never retries it. On 2026-12-07 the fleet rolled its image from
# klt 0.9.0 to 0.10.0 during this campaign, so a submission can meet either image: a member refused ONLY for that reason
# is submitted again in the next pass (at most 3 passes); any other failure is final and stays in the envelopes.
#
# Usage: sim/row4-w25r75/run.sh RUNDIR
set -uo pipefail
D="${1:?usage: run.sh RUNDIR}"
cd "$D" || exit 2
[[ -e exit-code.txt ]] && { echo "ERROR: $D was already submitted" >&2; exit 1; }
ls request_*.json >/dev/null 2>&1 || { echo "ERROR: no request_*.json in $D" >&2; exit 1; }

# request files still to run: no report, or a report refused only for a runner/client version skew
pending() {
  python3 -I - <<'PY'
import json, sys
from pathlib import Path
todo = []
for req in sorted(Path(".").glob("request_*.json")):
    rep = Path("art") / req.stem / "report.json"
    if not rep.is_file():
        todo.append(req.name)
        continue
    d = json.loads(rep.read_text())
    if d.get("status") == "pass":
        continue
    codes = {x.get("runner_code") or x.get("code") for c in d.get("corners", []) for x in c.get("diagnostics", [])}
    if d.get("status") == "error" and codes <= {"batch_runner_version_mismatch"}:
        todo.append(req.name)
if todo:
    print("\n".join(todo))
PY
}

fail=0
for pass in 1 2 3; do
  mapfile -t todo < <(pending)
  [[ ${#todo[@]} -eq 0 ]] && break
  echo "pass $pass: ${#todo[@]} request(s)" >&2
  KLT_SIM_BACKEND=batch klt sim --batch-set "${todo[@]}" --backend batch --wait-for-capacity 600 \
    --max-in-flight 12 --format json -o art > "batch_report_pass$pass.json" 2> "batch_stderr_pass$pass.txt"
  rc=$?
  echo "pass$pass=$rc" >> exit-codes.txt
  [[ $rc -eq 0 ]] || fail=1
done
mapfile -t todo < <(pending)
[[ ${#todo[@]} -eq 0 ]] || { echo "ERROR: ${#todo[@]} request(s) still not passed: ${todo[*]}" >&2; fail=1; }
echo "$fail" > exit-code.txt
exit "$fail"
