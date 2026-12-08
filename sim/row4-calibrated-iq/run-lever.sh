#!/usr/bin/env bash
# Lever campaign driver for issue #594: the DR-0044 L=1 um control's ff hot/high-V running-Iq failure,
# measured with a comparator-H tail W lever on top of the adopted `w2.5r75` bank (variant `w2.5r75t<T>`).
# Same population, method and fleet invocation as run.sh (DR-0032 draws, 500 per process, seed 20261008,
# per-die in-session calibration, 9-point grid); every SPICE unit is a `klt sim` batch submission with
# --wait-for-capacity 600 - nothing runs locally.  Each candidate's three process requests are submitted
# together.  A request whose report is not `pass` gets one --resume pass (capacity-refused shards); the
# exit codes of both passes stay in exit-codes.txt and the run is marked failed, never re-run locally.
#
# Usage: sim/row4-calibrated-iq/run-lever.sh RUNID VARIANT [VARIANT ...]
#   RUNID    UTC stamp of the gen.py cand run dirs results/<RUNID>-cand-<VARIANT> (must exist)
# Example:  sim/row4-calibrated-iq/run-lever.sh 20261208T061752Z w2.5r75t85 w2.5r75t70
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUNID="${1:?usage: run-lever.sh RUNID VARIANT [VARIANT ...]}"
shift
KLT=(klt sim --backend batch --format json --max-units-per-job 15 --max-concurrent-jobs 10
     --capacity-retries 2 --wait-for-capacity 600)

submit() {  # submit DIR PROC TAG [extra klt args...]  -> appends "<TAG> <proc>=<rc>" to DIR/exit-codes.txt
  local d="$1" p="$2" tag="$3" sfx rc
  shift 3
  [[ "$tag" == pass1 ]] && sfx="" || sfx=".$tag"
  ( cd "$d" && KLT_SIM_BACKEND=batch "${KLT[@]}" "$@" "request_$p.json" -o "art_$p" > "report_$p.json" 2> "stderr_$p$sfx.txt" )
  rc=$?
  echo "$tag $p=$rc" >> "$d/exit-codes.txt"
  return $rc
}

passed() {  # passed DIR PROC
  python3 -c "import json,sys; sys.exit(0 if json.load(open('$1/report_$2.json')).get('status')=='pass' else 1)" 2>/dev/null
}

FAIL=0
for V in "$@"; do
  D="$HERE/results/${RUNID}-cand-$V"
  [[ -f "$D/request_tt.json" ]] || { echo "ERROR: $D has no request_tt.json (run gen.py cand first)" >&2; exit 1; }
  [[ -e "$D/exit-codes.txt" ]] && { echo "ERROR: $D was already submitted (exit-codes.txt exists)" >&2; exit 1; }
  echo "=== $V: submitting tt/ff/ss $(date -u +%FT%TZ)"
  pids=()
  for p in tt ff ss; do submit "$D" "$p" pass1 & pids+=($!); done
  for pid in "${pids[@]}"; do wait "$pid" || true; done   # a pass-1 exit 4 (shards lost to capacity) is resumed below
  # one --resume pass for any process whose report is not `pass` (capacity-refused / interrupted shards)
  pids=()
  for p in tt ff ss; do
    if ! passed "$D" "$p"; then
      echo "--- $V $p: not pass after pass1, resuming $(date -u +%FT%TZ)"
      submit "$D" "$p" resume1 --resume & pids+=($!)
    fi
  done
  for pid in "${pids[@]}"; do wait "$pid" || true; done
  # the leg's verdict is the FINAL report, never the first pass's exit code
  for p in tt ff ss; do passed "$D" "$p" || { echo "FAIL: $V $p report is not pass after resume1" >&2; FAIL=1; }; done
  echo "=== $V: done $(date -u +%FT%TZ) (exit codes: $(tr '\n' ' ' < "$D/exit-codes.txt"))"
done
echo "FAIL=$FAIL"
exit $FAIL
