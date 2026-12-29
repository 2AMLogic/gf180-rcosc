#!/usr/bin/env bash
# The 12 requests of the per-tap supply-current set (issue #658) that the fleet refused for
# capacity in results/20261224T043910Z-tap-iq-w25r20, submitted here, in a new results
# directory, so that run's committed receipts are not overwritten. The graded-corner requests
# (ff, highest code first) lead the set; the tt ones follow. Launched from this directory.
set -u
COMMON=(--backend batch --format json --wait-for-capacity 600 --capacity-retries 6 --portable-paths -o "$PWD/art")
klt sim --batch-set request_cFF_v36_ff.json request_cE0_v36_ff.json request_cBC_v36_ff.json \
  request_cA3_v36_ff.json request_c00_v36_ff.json request_cFF_v36_tt.json request_cF0_v36_tt.json \
  request_cE0_v36_tt.json request_cC0_v36_tt.json request_cBC_v36_tt.json request_cA3_v36_tt.json \
  request_c00_v36_tt.json "${COMMON[@]}" > batch_report.json 2> batch_stderr.txt
echo "rc=$?" > exit-code.txt
