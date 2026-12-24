#!/usr/bin/env bash
# Cancels the batch jobs this run's refused passes left queued. The fleet's provisioner has no
# cancel-queued (2AMLogic/klayout-tools#10053) and keeps the launch reservation of a queued job
# counted against its vCPU budget, so every pass of run-units.sh that was refused for its whole
# --wait-for-capacity left one job pending. The ids come from this directory's
# units_stderr_*.txt ("batch job <id>: submitted"); each is this run's own. A job that ran is
# skipped (the fleet refuses to cancel a finished job). Run from this directory; the result of
# the 2026-12-24 run is cancelled_jobs.txt (the first three lines, the per-code set, were
# cancelled by hand the same way).
set -uo pipefail
for j in $(grep -ho "batch job klt-sim-[0-9a-f]*: submitted" units_stderr_*.txt | awk '{print $3}' | sed 's/:$//' | sort -u); do
  echo "$j request_units_v36.json | before: $(klt sim --job-status "$j" request_units_v36.json 2>&1 | head -1 | sed 's/job: klt-sim-[0-9a-f]*  //') | cancel: $(klt sim --cancel "$j" request_units_v36.json 2>&1 | tail -1 | sed 's#s3://[^/]*/#s3://<bucket>/#g' | cut -c1-160)"
done
