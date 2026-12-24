#!/usr/bin/env bash
# Pass 2 of this run: the two graded-corner members that pass 1 (run.sh) did not finish, its
# first (0xFF) after the fleet refused its launch three times and its last (0x00) at submission.
# Same requests, byte for byte; a separate -o so the two passes' manifests do not collide.
# Launched from this directory.
set -u
COMMON=(--backend batch --format json --wait-for-capacity 600 --capacity-retries 6 --portable-paths -o "$PWD/art-pass2")
klt sim --batch-set request_cFF_v36_ff.json request_c00_v36_ff.json "${COMMON[@]}" > batch_report_pass2.json 2> batch_stderr_pass2.txt
echo "rc=$?" > exit-code_pass2.txt
