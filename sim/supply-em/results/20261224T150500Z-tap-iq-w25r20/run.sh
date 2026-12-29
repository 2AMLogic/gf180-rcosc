#!/usr/bin/env bash
# The 9 requests left of the per-tap supply-current set (issue #658), generated again in a new
# results directory, byte-identical to the two earlier runs' (dut.txt pins the probed deck and
# the map), so that their committed receipts are not overwritten. The graded-corner requests
# (ff, 0xFF first: it decides the verdict) lead the set; the tt ones follow. At most three
# members launch at once: each launch attempt holds 32 vCPU of the fleet's budget while it is
# decided, and at 15:00Z orphaned reservations already held 160 of its 224 vCPU. A long
# --wait-for-capacity re-launches the SAME job; --capacity-retries is kept low because each
# re-submission abandons a queued job (klayout-tools#10053). Launched from this directory.
set -u
COMMON=(--backend batch --format json --wait-for-capacity 1500 --capacity-retries 3 --portable-paths -o "$PWD/art")
date -u +%Y-%m-%dT%H:%M:%SZ > launched_at.txt
klt sim --max-in-flight 3 --batch-set request_cFF_v36_ff.json request_c00_v36_ff.json \
  request_cA3_v36_ff.json request_c00_v36_tt.json request_cA3_v36_tt.json request_cBC_v36_tt.json \
  request_cC0_v36_tt.json request_cE0_v36_tt.json request_cF0_v36_tt.json "${COMMON[@]}" \
  > batch_report.json 2> batch_stderr.txt
rc=$?
echo "rc=$rc" > exit-code.txt
date -u +%Y-%m-%dT%H:%M:%SZ > finished_at.txt
