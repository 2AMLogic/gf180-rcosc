#!/usr/bin/env bash
# Control-leg driver for the issue #594 lever campaign: the L=1 um control at a lever run's per-die codes.
# Mirrors run.sh's control leg (the committed DR-0052 control): a PRE-COMPOSED DECK LIST per process, sharded,
# one --resume pass for a request whose report is not `pass`.  Every unit is a `klt sim` batch submission with
# --wait-for-capacity 600; nothing runs locally.  Exit codes stay in exit-codes.txt.
#
# Sharding: --max-units-per-job 11 x the per-deck timeout_s 300 = 3300 s + 120 s, under the fleet's 3600 s
# whole-job ceiling that the current klt enforces at submit time (batch_job_ceiling_exceeded; the committed
# DR-0052 control ran 15 decks/job before that check existed - the refused attempt is kept as *attempt1* files).
#
# Usage: sim/row4-calibrated-iq/run-ctl.sh CTLDIR [PROC ...]
#   CTLDIR   a gen.py ctl run dir (request_decks_<proc>.json per process)
#   PROC     processes to submit (default tt ff ss); a process with an empty deck list is skipped, and one
#            already recorded under the same TAG in exit-codes.txt is refused (append-only run dir).
#   TAG=passN (env)   names the exit-codes lines and stderr files of this attempt (default pass1; its resume
#            pass is resumeN).  Use a new TAG to re-attempt after a refused submission.
set -uo pipefail
D="${1:?usage: run-ctl.sh <ctl run dir> [proc ...]}"
shift
D="$(cd "$D" && pwd)"
TAG="${TAG:-pass1}"; RTAG="${TAG/pass/resume}"
PROCS=("$@"); [[ ${#PROCS[@]} -eq 0 ]] && PROCS=(tt ff ss)
for p in "${PROCS[@]}"; do
  grep -q -E "^$TAG $p=" "$D/exit-codes.txt" 2>/dev/null && { echo "ERROR: $D/$p already recorded under $TAG (exit-codes.txt)" >&2; exit 1; }
  [[ -f "$D/request_decks_$p.json" ]] || { echo "ERROR: $D has no request_decks_$p.json" >&2; exit 1; }
done
KLT=(klt sim --backend batch --format json --max-units-per-job 11 --max-concurrent-jobs 10
     --capacity-retries 2 --wait-for-capacity 600)
passed() { python3 -c "import json,sys; sys.exit(0 if json.load(open('$D/report_decks_$1.json')).get('status')=='pass' else 1)" 2>/dev/null; }

leg() {  # leg PROC TAG [extra klt args...]
  local p="$1" tag="$2" sfx rc; shift 2
  [[ "$tag" == pass1 ]] && sfx="" || sfx=".$tag"
  ( cd "$D" && KLT_SIM_BACKEND=batch "${KLT[@]}" "$@" "request_decks_$p.json" -o "art_decks_$p" > "report_decks_$p.json" 2> "stderr_$p$sfx.txt" )
  rc=$?
  echo "$tag $p=$rc" >> "$D/exit-codes.txt"
  return $rc
}

FAIL=0
pids=()
for p in "${PROCS[@]}"; do
  n=$(python3 -c "import json; print(len(json.load(open('$D/request_decks_$p.json'))['decks']))")
  if [[ "$n" == 0 ]]; then echo "=== $p: every die is covered by the committed control run, nothing to submit"; continue; fi
  echo "=== $p: submitting $n control decks ($TAG) $(date -u +%FT%TZ)"
  leg "$p" "$TAG" & pids+=($!)
done
for pid in "${pids[@]}"; do wait "$pid" || true; done   # a pass-1 exit 4 (shards lost to capacity) is resumed below
pids=()
for p in "${PROCS[@]}"; do
  [[ -f "$D/report_decks_$p.json" ]] || continue
  if ! passed "$p"; then
    echo "--- $p: not pass after $TAG, resuming $(date -u +%FT%TZ)"
    leg "$p" "$RTAG" --resume & pids+=($!)
  fi
done
for pid in "${pids[@]}"; do wait "$pid" || true; done
# the run's verdict is the FINAL report of every submitted process, never the first pass's exit code
for p in "${PROCS[@]}"; do
  [[ -f "$D/report_decks_$p.json" ]] && { passed "$p" || { echo "FAIL: $p report is not pass after $RTAG" >&2; FAIL=1; }; }
done
echo "=== done $(date -u +%FT%TZ) (exit codes: $(tr '\n' ' ' < "$D/exit-codes.txt"))"
echo "FAIL=$FAIL"
exit $FAIL
