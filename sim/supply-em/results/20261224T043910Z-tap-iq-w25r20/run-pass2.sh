#!/usr/bin/env bash
# Passes 2 and 3 of the per-tap supply-current set (issue #658), launched from this directory.
# Pass 1 (all 18 requests, one klt sim --batch-set) got 4 requests through before the fleet's
# capacity refusals (BATCH_MAX_VCPU) parked the rest; art/set-manifest_pass1.json and
# batch_stderr_pass1.txt are its record. Pass 2 re-submits the graded-corner requests that did
# not run (ff, highest code first); pass 3 the tt ones. The four finished requests are not
# re-run; their receipts are where pass 1 put them.
set -u
COMMON=(--backend batch --format json --wait-for-capacity 600 --capacity-retries 6 --portable-paths -o "$PWD/art")
klt sim --batch-set request_cFF_v36_ff.json request_cBC_v36_ff.json request_cC0_v36_ff.json \
  request_cE0_v36_ff.json request_cF0_v36_ff.json request_cA3_v36_ff.json request_c00_v36_ff.json \
  "${COMMON[@]}" > batch_report_pass2.json 2> batch_stderr_pass2.txt
echo "rc=$?" > exit-code_pass2.txt
mv art/set-manifest.json art/set-manifest_pass2.json
klt sim --batch-set request_cFF_v36_tt.json request_cBC_v36_tt.json request_cC0_v36_tt.json \
  request_cE0_v36_tt.json request_cF0_v36_tt.json request_cA3_v36_tt.json request_c00_v36_tt.json \
  "${COMMON[@]}" > batch_report_pass3.json 2> batch_stderr_pass3.txt
echo "rc=$?" > exit-code_pass3.txt
mv art/set-manifest.json art/set-manifest_pass3.json
echo done > pass23.done
