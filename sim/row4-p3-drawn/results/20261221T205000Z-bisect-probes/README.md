# Candidate calibration probes pending batch execution

The 13 samples per process in the original scan do not contain the initial 0x7F bisection probe for any process. The expected paths to the sampled crossings use the following additional codes. The path taken depends on the **measured** frequencies.

| Process | Additional probe codes |
|---|---|
| tt | 0x7F, 0xBF, 0xAF |
| ff | 0x7F, 0x3F, 0x5F, 0x47 |
| ss | 0x7F, 0x9F, 0xAF |

The first submission stopped in preflight. With the provision script and AWS CLI available, a one-request retry returned `batch_launch_credentials` for the absent submit profile. Zero jobs launched. [Retry envelope](profile-retry.json)

Run from the repo root on a host runtime with the fleet submit profile. Generate requests into a fresh UTC-stamped directory to retain both attempts.

```sh
r=sim/row4-p3-drawn/results
stamp=$(date -u +%Y%m%dT%H%M%SZ)
extra="$r/$stamp-bisect-run"
build="$r/20261221T195517Z-build-p3drawn"
python3 -I sim/row4-layout-gap/gen.py "$build/rcosc_top_p3drawn.spice" calib "$extra" \
  tt:0x7f,0xbf,0xaf ff:0x7f,0x3f,0x5f,0x47 ss:0x7f,0x9f,0xaf
bash sim/row4-w25r75/run.sh "$extra"
python3 -I sim/row4-p3-drawn/tables_p3.py "$build" "$r/20261221T195546Z-calib-p3drawn" \
  "$r/20261221T201716Z-stage-p3drawn" "$r/$stamp-row4-bisected" --bisect-probes "$extra"
```

The replay starts at the DR-0032 bounds, follows each measured branch and records the visited codes. If a path departs from the anticipated bracket, measure the indicated missing probe on this candidate in a fresh run and repeat `--bisect-probes` for that directory. If a selected code changes, generate and submit a fresh stage with that code before publishing the new table.
