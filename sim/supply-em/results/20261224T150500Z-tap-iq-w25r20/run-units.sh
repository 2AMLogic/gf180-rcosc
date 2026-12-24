#!/usr/bin/env bash
# The 18 cells left of the per-tap supply-current set (issue #658) as ONE request, so that one
# admitted launch runs them all: request_units_v36.json (gen_tap_iq_requests.py --units) lists
# every cell as an entry of corners.units, its trim code the supply_v of VT0..VT7. Launched from
# this directory once per launcher letter: ./run-units.sh a 7. A pass is one job and waits up to
# 600 s for the fleet's vCPU budget; a pass refused for the whole wait leaves its job queued
# (klayout-tools#10053) and the next pass submits the request again. The fleet's runner takes 8
# units at a time and batch.job_timeout_s: 900 bounds the job. Three launchers ran at once: a, b
# and c from 15:23 UTC, then a, d and e (d and e replace b and c, staggered by 200 s and 400 s so
# that one launcher polls through more of each pass's backoff). Before this, three launchers of
# the per-code requests got no admission in 15 min (2am#10101).
set -u
L="${1:?launcher letter}"
PASSES="${2:-7}"
for pass in $(seq 1 "$PASSES"); do
  date -u +%Y-%m-%dT%H:%M:%SZ > "launched_at_units_${L}${pass}.txt"
  klt sim request_units_v36.json --backend batch --format json --wait-for-capacity 600 \
    --portable-paths -o "$PWD/art-units-$L/request_units" \
    > "units_report_${L}${pass}.json" 2> "units_stderr_${L}${pass}.txt"
  rc=$?
  echo "rc=$rc" > "exit-code_units_${L}${pass}.txt"
  [ "$rc" -eq 0 ] && exit 0
done
exit 1
