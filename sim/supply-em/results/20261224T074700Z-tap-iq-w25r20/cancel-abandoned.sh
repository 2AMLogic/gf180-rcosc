#!/usr/bin/env bash
# Cancels the batch jobs this run's re-submissions left queued. The fleet's provisioner has no
# cancel-queued (2AMLogic/klayout-tools#10053), so each capacity re-submission abandons the
# member's earlier job; those stay `pending` and keep their launch reservation. The ids come
# from this run's batch_stderr.txt ("re-submitting without withdrawing <job>"); each is this
# run's own. Run from this directory. The result of the 2026-12-24 run is cancelled_jobs.txt.
set -euo pipefail
for j in $(grep -o "re-submitting without withdrawing klt-sim-[0-9a-f]*" batch_stderr.txt | awk '{print $NF}' | sort -u); do
  req=$(python3 -c "
import re, sys
for l in open('batch_stderr.txt'):
    m = re.search(r'batch job (\S+) \((\S+)\): submitted', l)
    if m and m.group(1) == sys.argv[1]:
        print(m.group(2)); break
" "$j")
  echo "$j $req | $(klt sim --job-status "$j" "$req" 2>&1 | head -1) | $(klt sim --cancel "$j" "$req" 2>&1 | tail -2 | tr '\n' ' ' | sed 's#s3://[^/]*/#s3://<bucket>/#g')"
done
