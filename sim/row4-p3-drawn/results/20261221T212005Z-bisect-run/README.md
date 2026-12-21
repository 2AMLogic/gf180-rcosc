# DR-0032 calibration trace on the drawn ladder (candidate DUT of PR #639, issue #640)

Ten supplemental bisection probes at 27 C / 3.3 V on the candidate extraction, each a `klt sim` batch submission
(`--backend batch --wait-for-capacity 600`, profile `batch-runner-submit`), run from a role session on the EC2 crew
worker `loom-crew-5` on 2026-12-21 (`LOOM_WORKER_CAPABILITIES=cloud-profile:batch-runner-submit`). The requests and
testbenches are byte-identical to the ten prepared in `20261221T205000Z-bisect-probes`; that directory and its
`batch_launch_credentials` refusal envelope are kept unchanged.

DUT `rcosc_top_variant.spice` (= `rcosc_top_p3drawn.spice`): sha256 `c92ca9c92c34359f4e031e72c9ebd9dc9e30dbe4bb3eefd1ca305c7687e579e3`.

| process | code | fosc MHz | batch job | state | launched (UTC) | completed (UTC) | bench sha256 |
|---|---|---|---|---|---|---|---|
| ff | 0x3F | 45.8605 | `klt-sim-f5507442e380` | done | 2026-12-21 21:21:16 | 2026-12-21 21:22:54 | `269a1aee6563` |
| ff | 0x47 | 46.8046 | `klt-sim-917e15691fc6` | done | 2026-12-21 21:21:16 | 2026-12-21 21:22:26 | `8c07d9e50a09` |
| ff | 0x5F | 52.2448 | `klt-sim-40634d7f6e92` | done | 2026-12-21 21:23:34 | 2026-12-21 21:24:07 | `f5446cc78631` |
| ff | 0x7F | 61.5045 | `klt-sim-9a9936b66458` | done | 2026-12-21 21:21:15 | 2026-12-21 21:21:52 | `7b9b1cc89aa1` |
| ss | 0x7F | 38.1991 | `klt-sim-62bc609b7110` | done | 2026-12-21 21:21:17 | 2026-12-21 21:22:27 | `7b9b1cc89aa1` |
| ss | 0x9F | 38.2600 | `klt-sim-7b4e8e1748e8` | done | 2026-12-21 21:21:15 | 2026-12-21 21:21:52 | `49cc3bbe3424` |
| ss | 0xAF | 42.9742 | `klt-sim-82be9ff4f754` | done | 2026-12-21 21:22:20 | 2026-12-21 21:22:54 | `8ef87420cb08` |
| tt | 0x7F | 47.8107 | `klt-sim-529d18c7a1ee` | done | 2026-12-21 21:21:16 | 2026-12-21 21:21:52 | `7b9b1cc89aa1` |
| tt | 0xAF | 53.0584 | `klt-sim-ae90b3deb185` | done | 2026-12-21 21:21:17 | 2026-12-21 21:21:56 | `8ef87420cb08` |
| tt | 0xBF | 61.0198 | `klt-sim-369105cdc4b4` | done | 2026-12-21 21:21:34 | 2026-12-21 21:22:08 | `24721287434c` |

Engine: ngspice 47 on every report (one build).

## Submission record

- Pass 1 (`batch_report_pass1.json`): 9 launched, 1 refused before launch - `request_ff_c5F.json` with `batch_launch_credentials`: AWS credential resolution failed during batch-fleet-provision.sh launch (exit 1): EC2 instance metadata (IMDS) request failed or timed out. Check host IMDS availability and consider raising AWS_METADATA_SERVICE_TIMEOUT or AWS_METADATA_SERVICE_NUM_ATTEMPTS.
  Ten concurrent submits each resolve the submit role through EC2 instance metadata; one read timed out, the
  transient the provisioner documents for this host (2am#9953). Nothing was simulated for it and no job id exists.
- Pass 2 (`batch_report_pass2.json`): the one refused request resubmitted alone, 1 launched, job
  `klt-sim-40634d7f6e92`, report `pass`.
- `run.sh` records `exit-code.txt` = 1 because a pass returned non-zero; all ten `art/*/report.json` are `pass`.

## DR-0032 bisection replay (27 C / 3.3 V, virtual bounds -1 and 256)

`tables_p3.py ... --bisect-probes <this directory>`; selected code is nearest 48 MHz in the final bracket, lower on a tie.

| die | probe order | bracket | selected | f MHz | original sampled code | changed |
|---|---|---|---|---|---|---|
| tt | 0x7F, 0xBF, 0x9F, 0xAF, 0xA7, 0xA3, 0xA1, 0xA2 | 0xA2 / 0xA3 | 0xA3 | 48.154 | 0xA3 | no |
| ff | 0x7F, 0x3F, 0x5F, 0x4F, 0x47, 0x4B, 0x4D, 0x4C | 0x4C / 0x4D | 0x4D | 48.039 | 0x4D | no |
| ss | 0x7F, 0xBF, 0x9F, 0xAF, 0xB7, 0xBB, 0xBD, 0xBC | 0xBB / 0xBC | 0xBC | 48.056 | 0xBC | no |

No selected code differs from the original 13-code scan, so no midpoint was missing and no stage was re-measured;
the replay reuses the provenance-matched stage reports in `20261221T201716Z-stage-p3drawn`. For `ss`, `0xBF` measures
49.559 MHz (>= 48 MHz), which bounds the search to [0x7F, 0xBF]; the crossing above `0xC3` that follows the carry at
`0xBF` -> `0xC0` is never visited. The new row-4 table is `20261221T212453Z-row4-bisected/row4.md`.
