#!/usr/bin/env bash
# Matched-die calibrated-code running-Iq campaign driver (issue #337, operator ruling q178).
# Every SPICE unit is a `klt sim` batch submission; this script never launches a local
# ngspice loop. Results go to NEW results/<runid>* dirs (append-only; a non-empty target
# is refused). If a submit ultimately fails, its exit code stays in exit-codes.txt and the
# case is NOT re-run locally.
#
# Usage: sim/row4-calibrated-iq/run.sh <runid> [pilot]
#   <runid>  UTC stamp, e.g. 20261119T220503Z
#   pilot    n=2 fleet pilots instead of the n=500 full population
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUNID="${1:?usage: run.sh <runid> [pilot]}"
N=500; [[ "${2:-}" == "pilot" ]] && N=2
ROOT="$HERE/results"
KLT=(klt sim --backend batch --format json --max-units-per-job 15 --max-concurrent-jobs 10
     --capacity-retries 2 --wait-for-capacity 600)

gen() { python3 -I "$HERE/gen.py" "$@"; }

# Campaign status: a leg whose FINAL klt exit (after its one --resume retry) is non-zero fails the run.
# Logs (exit-codes.txt, stderr_*.txt, report_*.json) are always kept; nothing is re-run locally.
FAIL=0

for V in w3r65 w2.5r75; do
  D="$ROOT/${RUNID}-cand-$V"
  [[ -e "$D" ]] && { echo "ERROR: $D exists" >&2; exit 1; }
  gen cand "$V" "$D" "$N"
  ( cd "$D" && bad=0 && for p in tt ff ss; do
      KLT_SIM_BACKEND=batch "${KLT[@]}" "request_$p.json" -o "art_$p" > "report_$p.json" 2> "stderr_$p.txt"
      rc=$?
      echo "$p=$rc" >> exit-codes.txt
      [[ $rc -eq 0 ]] || { echo "FAIL: cand-$V $p exit $rc (logs kept in $D)" >&2; bad=1; }
    done; exit $bad ) || FAIL=1
done

# Control decks need the finished candidate reports (per-die seeds + calibrated codes).
# Sharding is REQUIRED: a 500-deck request as one batch job exceeds the fleet's 3600 s
# job cap (batch_job_timeout, see ...-ctl-w3r65/attempt1 files); 15 decks/job x 10
# concurrent jobs finishes a leg in ~20 min. Capacity-refused shards resume with --resume.
for V in w3r65 w2.5r75; do
  D="$ROOT/${RUNID}-ctl-$V"
  [[ -e "$D" ]] && { echo "ERROR: $D exists" >&2; exit 1; }
  CTL_N=(); [[ $N == 2 ]] && CTL_N=(2)   # pilot restricts to 2 dice; full mode passes no count (all candidate dice)
  gen ctl "$D" "$ROOT/${RUNID}-cand-$V" "${CTL_N[@]}" || { FAIL=1; continue; }
  ( cd "$D" && bad=0 && for p in tt ff ss; do
      KLT_SIM_BACKEND=batch klt sim "request_decks_$p.json" --backend batch --format json \
        --max-units-per-job 15 --max-concurrent-jobs 10 --capacity-retries 2 \
        --wait-for-capacity 600 -o "art_decks_$p" > "report_decks_$p.json" 2> "stderr_$p.txt"
      rc=$?
      echo "$p=$rc" >> exit-codes.txt
      if ! python3 -c "import json,sys; sys.exit(0 if json.load(open('report_decks_$p.json')).get('status')=='pass' else 1)"; then
        KLT_SIM_BACKEND=batch klt sim "request_decks_$p.json" --backend batch --format json \
          --max-units-per-job 15 --max-concurrent-jobs 10 --capacity-retries 2 \
          --wait-for-capacity 600 --resume -o "art_decks_$p" > "report_decks_$p.json" 2> "stderr_$p.resume1.txt"
        rc=$?
        echo "resume $p=$rc" >> exit-codes.txt
      fi
      [[ $rc -eq 0 ]] || { echo "FAIL: ctl-$V $p exit $rc after resume (logs kept in $D)" >&2; bad=1; }
    done; exit $bad ) || FAIL=1
done

[[ $FAIL -eq 0 ]] || { echo "ERROR: campaign $RUNID has failed legs; see exit-codes.txt and stderr_*.txt under $ROOT/${RUNID}-*" >&2; exit 1; }

# Analysis (offline):
#   tables.py check  results/<runid>-cand-<V> results/<runid>-ctl-<V>
#   tables.py <V>    results/<runid>-cand-<V> results/<runid>-ctl-<V> results/<runid>-analysis-<V>
