#!/usr/bin/env bash
# Control-leg driver for the issue #594 lever campaign: the L=1 um control at a lever run's per-die codes.
# Mirrors run.sh's control leg (the committed DR-0052 control): a PRE-COMPOSED DECK LIST per process, sharded
# --max-units-per-job 15 --max-concurrent-jobs 10 (a 500-deck request as one batch job exceeds the fleet's
# 3600 s job cap), one --resume pass for a request whose report is not `pass`.  Every unit is a `klt sim`
# batch submission with --wait-for-capacity 600; nothing runs locally.  Exit codes stay in exit-codes.txt.
#
# Usage: sim/row4-calibrated-iq/run-ctl.sh CTLDIR
#   CTLDIR   a gen.py ctl run dir (request_decks_<proc>.json present); processes with an empty deck list are
#            skipped.  Submitting a dir twice is refused.
set -uo pipefail
D="${1:?usage: run-ctl.sh <ctl run dir>}"
D="$(cd "$D" && pwd)"
[[ -e "$D/exit-codes.txt" ]] && { echo "ERROR: $D was already submitted (exit-codes.txt exists)" >&2; exit 1; }
KLT=(klt sim --backend batch --format json --max-units-per-job 15 --max-concurrent-jobs 10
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
for p in tt ff ss; do
  [[ -f "$D/request_decks_$p.json" ]] || continue
  n=$(python3 -c "import json; print(len(json.load(open('$D/request_decks_$p.json'))['decks']))")
  if [[ "$n" == 0 ]]; then echo "=== $p: every die is covered by the committed control run, nothing to submit"; continue; fi
  echo "=== $p: submitting $n control decks $(date -u +%FT%TZ)"
  leg "$p" pass1 & pids+=($!)
done
for pid in "${pids[@]}"; do wait "$pid" || FAIL=1; done
pids=()
for p in tt ff ss; do
  [[ -f "$D/report_decks_$p.json" ]] || continue
  if ! passed "$p"; then
    echo "--- $p: not pass after pass1, resuming $(date -u +%FT%TZ)"
    leg "$p" resume1 --resume & pids+=($!)
  fi
done
for pid in "${pids[@]}"; do wait "$pid" || FAIL=1; done
echo "=== done $(date -u +%FT%TZ) (exit codes: $(tr '\n' ' ' < "$D/exit-codes.txt"))"
echo "FAIL=$FAIL"
exit $FAIL
