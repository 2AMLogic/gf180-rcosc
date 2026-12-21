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
VARIANTS=(w3r65 w2.5r75)

gen() { python3 -I "$HERE/gen.py" "$@"; }

# Campaign status: a leg whose FINAL report (after its one --resume retry) is not `pass` fails the run.
# Logs (exit-codes.txt, stderr_*.txt, report_*.json) are always kept; nothing is re-run locally.
FAIL=0

# Every candidate dir is written first: run-lever.sh checks each one for request_tt.json up front.
for V in "${VARIANTS[@]}"; do
  D="$ROOT/${RUNID}-cand-$V"
  [[ -e "$D" ]] && { echo "ERROR: $D exists" >&2; exit 1; }
  gen cand "$V" "$D" "$N" || exit 1
done
bash "$HERE/run-lever.sh" "$RUNID" "${VARIANTS[@]}" || FAIL=1

# Control decks need the finished candidate reports (per-die seeds + calibrated codes).
# Sharding is REQUIRED: a 500-deck request as one batch job exceeds the fleet's 3600 s job cap
# (batch_job_timeout). The shard size is run-ctl.sh's, the one klt's submit-time whole-job ceiling
# check accepts; capacity-refused shards resume there with --resume.
for V in "${VARIANTS[@]}"; do
  D="$ROOT/${RUNID}-ctl-$V"
  [[ -e "$D" ]] && { echo "ERROR: $D exists" >&2; exit 1; }
  CTL_N=(); [[ $N == 2 ]] && CTL_N=(2)   # pilot restricts to 2 dice; full mode passes no count (all candidate dice)
  gen ctl "$D" "$ROOT/${RUNID}-cand-$V" "${CTL_N[@]}" || { FAIL=1; continue; }
  bash "$HERE/run-ctl.sh" "$D" || FAIL=1
done

[[ $FAIL -eq 0 ]] || { echo "ERROR: campaign $RUNID has failed legs; see exit-codes.txt and stderr_*.txt under $ROOT/${RUNID}-*" >&2; exit 1; }

# Analysis (offline):
#   tables.py check  results/<runid>-cand-<V> results/<runid>-ctl-<V>
#   tables.py <V>    results/<runid>-cand-<V> results/<runid>-ctl-<V> results/<runid>-analysis-<V>
