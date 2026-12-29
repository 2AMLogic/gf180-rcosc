# Later attempts at the missing leg of 20261229T062515Z-klt-pex (#693)

Addendum to [`README.md`](README.md), kept as a separate file because sim results
are append-only. **Still incomplete: no `klt pex` report exists, and item 7 stays
withdrawn.**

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

The time window was recorded by the submitting session; the logs themselves carry
no timestamps.
