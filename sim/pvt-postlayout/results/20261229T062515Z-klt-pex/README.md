# 20261229T062515Z-klt-pex: partly submitted item-7 campaign (#693)

**Incomplete. No `klt pex` report exists, and item 7 stays withdrawn.** Five of
six legs ran on the Spot batch fleet; the `v36` extracted leg never launched
(`batch_no_capacity` on the shared 1024 vCPU budget). Client
`klayout-tools==0.10.0`, `klayout==0.30.13`; GDS `fee9a23c…`. The extraction
(`71ec54c8…`) is byte-identical to the one the trim sweep
`../20261226T071133Z-klt-trim/` ran on.

| leg | job id | state on 2026-12-29 |
|---|---|---|
| v30 schematic | `klt-sim-fe74d66ea943` | finished, pass |
| v30 extracted | `klt-sim-6f79feeea10a` | finished, pass |
| v33 schematic | `klt-sim-40477d59a71c` | finished, pass |
| v33 extracted | `klt-sim-0d91af3a7201` | finished, pass |
| v36 schematic | `klt-sim-f42877030604` | finished, pass |
| v36 extracted | none | not launched |

## Measured so far (not cited)

`fleet-reports/` holds the five workers' `outputs/report.json`, copied from the
job bucket. Over the 18 points with both legs (3.0 and 3.3 V, code `0xA3`),
extracted `fosc` is 32.32 % to 35.49 % below schematic (mean -33.90 %). These
are raw worker reports: `klt pex` has not assembled or checked them
(runner compatibility and body bias are unverified).

**Watch at collection time:** against the trim sweep at `0xA3`, these 18
extracted frequencies differ by at most 0.0167 %. That is above the 0.01 %
limit `klt-trim/analyze.py --pex-report` requires, so that comparison is
expected to fail at one or more points. The cause has not been investigated.

## Later attempts at the missing leg

Five more `--submit-only` attempts on 2026-12-29, from 12:08 to 14:32 UTC on
`loom-crew-9`, were all refused. The manifest still records five of six legs,
and the re-run extraction is unchanged (`71ec54c8…`). Each job id below was
staged and never launched.

| log directory | staged job id | refusal code | capacity wait | launch attempts |
|---|---|---|---|---|
| `submit-arGPza` | `klt-sim-4cecf11c90d4` | `batch_concurrency_cap` | 600 s | 4 |
| `submit-YKWsYO` | `klt-sim-49946e96f33d` | `batch_concurrency_cap` | 1800 s | 7 |
| `submit-Hn2K6b` | `klt-sim-eaabc627b619` | `batch_no_capacity` | 1800 s | 7 |
| `submit-9XnHwU` | `klt-sim-3e2212fe88a5` | `batch_no_capacity` | 1800 s | 7 |
| `submit-iMhQHq` | `klt-sim-e03f07c8ba13` | `batch_no_capacity` | 1800 s | 7 |

`batch_concurrency_cap` is the 64-instance limit
(`BATCH_MAX_CONCURRENT_INSTANCES`), separate from the vCPU budget.
`batch_no_capacity` is the 1024 vCPU budget (`BATCH_MAX_VCPU`).

## Resume

From the repository root, on a batch host with the `batch-runner-submit`
profile. The manifest records absolute paths under
`.loom/worktrees/issue-693`, so use that worktree path. The first command
submits only the missing leg; the second collects all six.

```bash
export AWS_PROFILE=batch-runner-submit
run=sim/pvt-postlayout/results/20261229T062515Z-klt-pex
pex=(uvx --from "klayout-tools==0.10.0" --with "klayout==0.30.13"
     klt pex layout/cells/rcosc_top.gds sim/pvt-postlayout/klt-pex/request_{v30,v33,v36}.json
     --deck gf180mcu --top rcosc_top --pdk gf180mcuC
     --deck-option poly_res=1k --deck-option mim_cap=cap_mim_1f0_m4m5_noshield
     --pins vdd,vss,clk,t0,t1,t2,t3,t4,t5,t6,t7 --backend batch --wait-for-capacity 600
     -o "$run/rcosc_top.pex.spice" --outdir "$run/artifacts" --format json)
attempt=$(mktemp -d "$run/submit-XXXXXX")
"${pex[@]}" --submit-only > "$attempt/pex-submit.stdout.json" 2> "$attempt/submit-stderr.txt"
"${pex[@]}" --attach "$run/artifacts/pex-submit.json" > "$run/rcosc_top.klt-pex.json" 2> "$run/stderr.txt"
```

Each leg was admitted only after repeated 600 s capacity waits
(`submit-*/`). Job ids in those logs that are not in the table were staged and
never launched.
