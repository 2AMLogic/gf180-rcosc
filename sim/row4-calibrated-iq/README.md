# sim/row4-calibrated-iq - running Iq at per-die calibrated codes for w3r65 / w2.5r75 (issue #337, ruling q178)

Sim-only measurement. Both bank candidates (DR-0037 `w3r65`, DR-0047 `w2.5r75`, applied as netlist text to the
extraction of the rebuilt layout, `sim/row45-rerun/results/20261112T200335Z-extract-l07/rcosc_top_p3_cmphfix.spice`)
are measured over the DR-0032 population: 500 mismatch draws per process (`tt`/`ff`/`ss`, `seed 20261008`,
`vary: mismatch` - klt's derived per-sample seeds reproduce DR-0032's `sim/mc/results/20261112T025135Z` draws
sample-for-sample; `tables.py check` asserts it). Each die calibrates inside one ngspice session (`.control`
bisection, the `sim/mc/gen_campaign.py` method) for the code nearest 48.000 MHz at 27 C / 3.3 V, then holds it
across the DR-0044 grid 3.0/3.3/3.6 V x -40/27/85 C, measuring frequency and running Iq at every point. Running
Iq is the DR-0044 integrator (`-i(VDD)` on 1 nF, window = clk rising edges 5..25); probes stop at 1200 n like
every established extraction probe (`gen_calib_requests.py`, `gen_stage_requests.py`) - the window is
edge-indexed, so the stop time does not move it.

The control is DR-0044's L=1 um same-recipe extraction of the previous layout (`sim/cmph-fix/rcosc_top_p3_cmphfix.spice`),
run as a `klt sim` **deck list**: deck `k` carries `.options seed=<derived seed of the candidate's k-th sample>`
(read from the candidate report) and that die's calibrated code, so every delta is matched on draw, code, supply
and temperature. Draw matching was verified three ways before the full grid (pilot run dirs): derived-seed parity
with DR-0032, bit-identical inline-vs-`.include` RNG behaviour, and identical 14-term DR-0022 injector manifests
across all three DUTs. All SPICE `klt sim --backend batch --wait-for-capacity 600`; nothing runs locally.
Append-only.

```
run.sh RUNID [pilot]                                    # full driver: gen.py + run-lever.sh + run-ctl.sh (batch fleet)
                                                        # exits non-zero if any leg still fails after its one --resume; logs are kept
python3 -I sim/row4-calibrated-iq/gen.py cand w3r65 OUTDIR [N]          # benches + MC requests
python3 -I sim/row4-calibrated-iq/gen.py ctl OUTDIR CANDRUNDIR [N]      # control deck list from a cand run
python3 -I sim/row4-calibrated-iq/tables.py check CANDDIR CTLDIR        # draw-identity checks
python3 -I sim/row4-calibrated-iq/tables.py TAG CANDDIR CTLDIR OUTDIR   # distribution / delta tables
```

Run dirs (append-only, under `results/`):

- `*-pilot-*` - n=2 fleet pilots for both variants and the control deck path (seed parity, RNG equivalence,
  `$PDK_ROOT` deck resolution). Pilot units keep their FULL `stdout.bin`; the n=500 campaign units commit a
  trimmed `stdout.txt` (circuit banner + the 18 measurement lines) - the raw stdout is ~210 kB of transient
  node tables per die and `strip-ctl-units.sh` trims it before commit.
- `*-cand-w3r65`, `*-cand-w25r75` - the n=500 Monte Carlo campaigns (3 requests each).
- `*-ctl-w3r65`, `*-ctl-w25r75` - the control deck lists (500 decks per process). Sharded
  `--max-units-per-job 15 --max-concurrent-jobs 10` - a 500-deck request as ONE batch job exceeds the fleet's
  3600 s job cap (`batch_job_timeout`; the kept `attempt1` files in the w3r65 dir are that failure).
  Capacity-refused shards (`batch_no_capacity`) resume with `--resume`; `exit-codes.txt` records the leg
  history. Per-unit `dut_control.spice` and deck copies are stripped from the collected trees before
  committing (byte-identical to the request-side files; each unit's `unit.json` keeps the deck sha256);
  `stdout.txt` / `stderr.bin` / `unit.json` are the evidence.
- `*-analysis-*` - `tables.py` output (`table_vs_control.md`, `summary.json`).

Outcome: `spec/decision-records/0052-*.md`.

## Lever campaign (issue #594): the DR-0050 comparator-H tail W lever on the adopted bank

Same population, method and fleet invocation, with the lever applied as netlist text **on top of** the adopted
`w2.5r75` bank (variant `w2.5r75t<T>` = the bank change above plus the eight comparator-H tail fingers X$39..X$46
at W x<T>/100, `sim/row45-rerun/variant.py` `first_stage`, the DR-0050 lever) on the same extraction. The
baseline is the committed `w2.5r75` campaign (`20261119T220503Z-cand-w25r75`) and the committed L=1 um control
(`20261119T220503Z-ctl-w25r75`); no baseline unit is re-run. A control deck is fully determined by (proc, sample,
seed, code), so a lever die whose (seed, code) the committed control already measured is matched by that unit, and
only the dice whose calibrated code moved get a new control deck (`gen.py ctl ... <committed codes.json>`).

```
sim/row4-calibrated-iq/run-lever.sh RUNID VARIANT [VARIANT ...]   # submits gen.py cand dirs results/<RUNID>-cand-<VARIANT>
                                                                   # (tt/ff/ss together, one --resume pass; batch fleet only)
python3 -I sim/row4-calibrated-iq/gen.py ctl OUTDIR CANDRUNDIR [COVERED_CODES_JSON]
                                                                   # control decks for the dice not in COVERED
sim/row4-calibrated-iq/run-ctl.sh OUTDIR                          # submits OUTDIR's request_decks_<proc>.json
                                                                   # (tt/ff/ss together, sharded, one --resume pass; batch fleet only)
sim/row4-calibrated-iq/strip-ctl-units.sh OUTDIR                   # before committing the control dir
python3 -I sim/row4-calibrated-iq/lever_tables.py lever CANDDIR OUTDIR [CTLDIR_NEW]   # vs w2.5r75 + control
python3 -I sim/row4-calibrated-iq/lever_tables.py cross OUTDIR SUMMARY_JSON [...]     # one table across levers
```

Run dirs (append-only, under `results/`):

- `20261208T061752Z-cand-w2.5r75t85`, `20261208T061752Z-cand-w2.5r75t80` - the n=500 lever campaigns (3 requests
  each, `run-lever.sh`; t80 needed one `--resume` per process). `20261208T061752Z-cand-w2.5r75t70` was submitted
  but never completed (its `tt` report is empty after the session was cut off); only its generated requests/benches
  are kept, no table is drawn from it; the benches differ from the committed `w2.5r75` benches in exactly the eight tail lines.
- `20261208T061752Z-ctl-w2.5r75t85`, `20261208T061752Z-ctl-w2.5r75t80` - the control decks for the lever dice whose code moved (others reused).
- `20261208T061752Z-analysis-w2.5r75t85`, `20261208T061752Z-analysis-w2.5r75t80` - `lever_tables.py` output (`table_vs_w25r75.md`, `summary.json`).

Frequency rows in the lever tables use the DR-0032 grader basis (`sim/mc/gen_campaign.py`: e vs 48 MHz), not the
nominal-die span of DR-0047 / PR #601. Outcome: `spec/decision-records/0053-*.md`.
