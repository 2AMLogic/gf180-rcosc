# sim/pvt-postlayout — post-layout (PEX-extracted) PVT re-verification (issue #28)

Per `CLAUDE.md` ("Verification is the product... `sim/` results are
append-only evidence"), this directory holds the post-layout counterpart to
`sim/pvt/`'s schematic-level PVT campaign: the same corner-endpoint subset
(process = `tt`/`ff`/`ss` x temperature = -40/+27/+85 C x
VDD = 3.0/3.3/3.6 V, 27 points) re-simulated against a parasitic-annotated
netlist extracted from the full-hierarchy `layout/cells/rcosc_top.gds`
(issue #27), at the fixed post-#24 (DR-0009) single-code post-trim
methodology's own calibration code.

```
sim/pvt-postlayout/
  README.md               this file
  pex_pvt_sweep.py         the driver (issue #28)
  run-pex-pvt-sweep.sh     wrapper: regenerates netlists, then runs pex_pvt_sweep.py
  klt-pex/                 the item-7 `klt pex` requests, testbenches and
                            schematic DUT (gen_requests.py)
  klt-trim/                the post-layout trim-sweep requests and testbenches
                            (gen_requests.py) and its analyzer (analyze.py),
                            issue #693
  corners/<runid>/         raw ngspice logs, one per (side, operating point)
  results/<runid>/         results.csv, manifest.json, summary.md, plus the
                            extracted netlist (rcosc_top.pex.spice) and the
                            `klt extract` JSON report -- exactly what was
                            compared, committed as evidence
```

**Regenerate / extend the evidence**:

```bash
# Requires: ngspice, xschem, klt, python3, and a gf180mcuC PDK resolvable
# the same way design/regen-netlist.sh resolves it, plus the configured artifact store.
sim/pvt-postlayout/run-pex-pvt-sweep.sh --baseline-runid 20260923T030125Z
```

Default `--jobs` is 2 (shared hosts); grids of more than a handful of corners belong in a `klt sim` corners request (see sim/startup/README.md, Run section); this driver is for single-unit/debug use or dedicated simulation hosts.

The driver accepts two options for reproducing the comparison.

- `--guardrails` additionally re-verifies the current decision record's
  schematic-basis guardrails against the extracted netlist inside the same
  run — since DR-0018, DR-0017's two: the Row-4 guardrail cell
  (`0x80`/`ff`/85 °C/3.6 V) on both sides vs the schematic baseline's own
  `pretrim` row at that cell, and a per-process (`tt`/`ff`/`ss`)
  single-point trim calibration at 27 °C/3.3 V against the ratified
  48.000 MHz target on both sides (the very binary search
  `sim/pvt/pvt_sweep.py`'s `calibrate` performs, shared via
  `pvt_sweep.bisect_trim_code` since issue #462). Results land in the
  run's `guardrails.csv`, the manifest's `guardrails` key, and the
  summary's guardrail sections.
- `--baseline-runid <runid>` selects the schematic campaign explicitly.
  The default auto-picks the newest `sim/pvt/results/<runid>/` — which is
  wrong the moment the newest run is a probe campaign whose manifest
  carries no `calibration_spec_target` (exactly what happened when
  DR-0017's `20260923T030905Z` delay-probe run landed): pass
  `--baseline-runid` naming the calibration campaign the comparison
  should anchor to.

## Methodology

Each of the 27 points is simulated **twice** with the supply, trim sources
and transient measurement window from `design/netlist/pvt_tb.spice`.

- **Schematic runs** use the same unmodified `design/netlist/pvt_tb.spice`
  that `sim/pvt/pvt_sweep.py` simulates.
- **Extracted runs** substitute the `klt extract --parasitics` DUT in
  schematic pin order and connect its parasitic substrate to DUT VSS
  (node 0) with `Vsubstrate_return vsubs 0 0`. The local PVT sweep, its
  optional trim guardrails and the `klt pex` templates use the same tie.

The local run's `manifest.json` records `substrate_model` as
`ideal-vsubs-to-vss`. The `raw_extraction_sha256` identifies the archived
`rcosc_top.pex.spice`, including its 1 TΩ shunt. The
`extracted_harness_sha256` identifies `extracted_harness.spice`, the stored
bench before the driver inserts the per-corner models and measurement controls.

## Why not `klt pex` / `klt sim` request JSON files verbatim

`klt pex --help` (confirmed on the installed build, `klt 0.4.0`) is real and
does exactly what its docstring says: "extract a parasitic-annotated
netlist from a routed layout (`klt extract --parasitics`), re-run one or
more `klt sim` testbench requests against it per corner, and report a
per-corner, per-spec-row schematic-vs-extracted delta." It was not used
directly here for two concrete, checked reasons:

1. **No `--deck-option`/`--pins` passthrough.** `klt extract` (the
   subcommand `klt pex` drives internally) accepts `--deck-option
   poly_res=1k --deck-option mim_cap=cap_mim_1f0_m4m5_noshield` to select
   the exact resistor sheet-rho and MiM-cap density this design commits to
   (`layout/run_checks.sh`, DR-0003 sec 5.1/6.1) -- `klt pex`'s own
   `--help` output has no equivalent flags. `poly_res` happens to default
   to this design's `1k` choice, but `mim_cap` defaults to
   `cap_mim_2f0_m4m5_noshield` (2x this design's actual 1.0 fF/um^2
   density) -- running `klt pex` directly would silently extract the
   *wrong* MiM-cap density for this design's own drawn timing capacitor,
   invalidating every delta it reports. Confirmed by reading
   `klayout_tools/decks/gf180mcu.py`'s own flavour-default documentation,
   not assumed.
2. Even with that gap fixed, `klt sim`'s request-JSON `corners.supply_v`
   axis only supports `alter <source>=<value>` (an independent-source
   magnitude), not a `.param` sweep -- and this testbench's `.meas ...
   when v(clk)=<vdd/2> rise=N` threshold needs the VDD value at `.meas`-card
   authoring time, not post-elaboration. Reusing `sim/pvt/pvt_sweep.py`'s
   own already-proven deck composition (`compose_deck`, run per point) both
   sidesteps this and is the literal "reuse `sim/pvt/`'s existing
   testbench/sweep infrastructure" the issue asks for.

`klt extract --parasitics` (the extraction half) **is** used directly, with
the correct deck options -- see `pex_pvt_sweep.py`'s `run_extract`. Both
gaps above, plus a third (`klt extract --pdk <variant> --parasitics`
annotating its one recognised MiM-cap *device* card with a non-numeric,
non-`.model`-backed flavour-name token that ngspice's native `C`-element
parser refuses to parse -- see `pex_pvt_sweep.py`'s
`CAP_MODEL_TAG_RE`/`strip_capacitor_model_annotations` docstring for the
full mechanism and the one-line fix applied here) were filed as friction
against `2AMLogic/klayout-tools` per `CLAUDE.md`'s friction protocol
(tool-generic description, no design-specific detail):
[2AMLogic/klayout-tools#1558](https://github.com/2AMLogic/klayout-tools/issues/1558).

## Committed runs

| Run id | Notes |
|---|---|
| [`20260907T131703Z`](results/20260907T131703Z/summary.md) | First post-layout PEX PVT re-verification (issue #27's `rcosc_top.gds`, issue #28). 27-point corner-endpoint subset, both sides, 0 failed runs. **Materially diverges**: schematic-vs-extracted delta is negative (slower) at every point, -1.88% to -29.52%, exceeding the +-1.1% calibration-point accuracy budget on its own. See [DR-0010](../../spec/decision-records/0010-postlayout-pex-pvt-frequency-shift.md). *Superseded for the post-#39 schematic by the issue-#44 run below; figures valid only against the pre-#39 GDS pair.* |
| [`20260921T164434Z`](results/20260921T164434Z/summary.md) | Post-layout PEX PVT re-verification of the **re-spun** bias cell (issue #44's `rcosc_bias.gds`/`rcosc_top.gds`, against the post-#39 schematic campaign `sim/pvt/results/20260921T075822Z/` at its own calibration code `0xD0`). 27-point corner-endpoint subset, both sides, 0 failed runs, 203.4 s at 8 jobs. **Materially diverges, deeper than the pre-#39 pass**: delta negative (slower) at every point, -11.24% to -41.42% (mean -19.56%), worst at `ff`/-40 C/3.6 V; in-run schematic-side cross-check vs the committed campaign: 0.00% at matched points. See [DR-0013](../../spec/decision-records/0013-bias-cell-respin-postlayout-pex-reverification.md). *Superseded for the post-#43 schematic by the issue-#50 run below; figures valid only against the pre-#43 GDS pair.* |
| [`20260922T004322Z`](results/20260922T004322Z/summary.md) | Post-layout PEX PVT re-verification of the **re-spun** trim bank (issue #50's `rcosc_trim_bank.gds`/`rcosc_top.gds`, against the post-#43 schematic campaign `sim/pvt/results/20260921T173529Z/` at its own auto-read ratified-target calibration code `0x9D`). 27-point corner-endpoint subset, both sides, 0 failed runs, 338.0 s at 8 jobs. **Materially diverges, deeper on the mean than the pre-#43 pass**: delta negative (slower) at every point, -17.46% to -40.92% (mean -27.32%), worst at `ff`/-40 C/3.6 V; in-run schematic-side cross-check vs the committed post-#43 campaign: 0.18% at matched points. See [DR-0015](../../spec/decision-records/0015-trim-bank-respin-postlayout-pex-reverification.md). *Superseded for the post-#60 schematic by the issue-#61 run below; figures valid only against the pre-#57 GDS pair.* |
| [`20260923T152954Z`](results/20260923T152954Z/summary.md) | Post-layout PEX PVT re-verification of the **DR-0017 re-spun** comparator hierarchy (`rcosc_comparator_p`/`rcosc_top.gds`, against the post-#60 schematic campaign `sim/pvt/results/20260923T030125Z/` at its own calibration code `0xA3`, selected via `--baseline-runid` — the newest `sim/pvt/results/` run is DR-0017's delay-probe campaign, which carries no calibration manifest). 27-point corner-endpoint subset, both sides, 0 failed runs, 166.3 s at 8 jobs (`klt 0.4.0` pinned per `layout/run_checks.sh`, ngspice-46, Linux host). **Materially diverges, same always-slower sign and worst-corner signature**: delta negative at every point, -18.78% to -36.86% (mean -25.65%), worst at `ff`/-40 C/3.6 V; in-run schematic-side cross-check vs the committed DR-0017 campaign: 0.00% at matched points. **Both DR-0017 guardrails hold extracted-side** (this run's `--guardrails` pass): the Row-4 guardrail cell `0x80`/`ff`/85 C/3.6 V runs 31.16% below its DR-0017 campaign basis, and every corner still calibrates inner-range against 48.000 MHz (`tt 0xA3→0xD9`, `ff 0x59→0xB3`, `ss 0xCD→0xF7`), none saturated — `ss` with 8 LSBs / ≈+4.7% headroom to `0xFF`. See [DR-0018](../../spec/decision-records/0018-comparator-pmos-respin-postlayout-pex-reverification.md). |
| `20261219T162816Z-klt-pex` | The `klt pex` campaign of 2026-12-19 (issue #70) on the **December 19 (DR-0056) GDS/schematic pair** — the report `signoff/block-manifest.json` cited for T1 item 7 until issue #677: 27 corner-endpoint points, both legs on the batch fleet, all 81 delta rows finite; extracted oscillator 27.21–32.34 % slower than schematic at `0xA3` (mean −29.97 %). Not a trim/calibration campaign; see the "`klt pex` layer" section. *Superseded for the issue-#677 GDS by the runs below.* |
| `20261225T182919Z-klt-pex` | **Refused by the fleet, diagnostic only, not cited.** The first rerun of the same command on the GDS rebuilt on the manufacturing grid (issue #677, sha256 `189dc35c…`): the extraction ran on the client (`rcosc_top.pex.spice`, 99 devices) and the first leg's launch (`klt-sim-d8c9e01ddf87`, schematic side of `request_v30`) was refused three times in its 600 s capacity wait with `batch_no_capacity`: 0 vCPU running, 256 vCPU of launches in flight and 544 vCPU held by 17 other waiting launches, against the fleet's 224 vCPU Spot budget (`stderr.txt`). The job never left `pending`; `rcosc_top.klt-pex.json` is empty. |
| `20261225T184554Z-klt-pex` | **Refused by the fleet, diagnostic only, not cited.** Same command with `--wait-for-capacity 3000`: job `klt-sim-1c2894d78d64` was refused seven times over the full 3000 s, the queue having grown to 16 vCPU running, 480 vCPU in flight and 1120 vCPU held by 35 other waiting launches (`stderr.txt`). Its client-side extraction is byte-identical to the run above's. |
| `20261225T194100Z-klt-pex` | **Stopped while still waiting, diagnostic only, not cited.** Same command with `--wait-for-capacity 1800`, started 20:04 UTC. By then the fleet was running other tenants' jobs (112 of 224 vCPU in use), but job `klt-sim-6f64352b9e2c` was never admitted and never left `pending`; the client was stopped at 20:27 UTC when this change was committed, so `stderr.txt` records only the submission. Its extraction is byte-identical to the two runs above's. |
| `20261225T213924Z-extract` | **Extraction only, not cited.** The GDS with both the #677 grid snap and the #674 implants and taps (sha256 `5db7b48d…`); the simulation launch was refused with `batch_no_capacity` (`stderr.txt`). `20261225T182200Z-extract` is the earlier #674-only extraction, of a GDS that is no longer committed. |
| `20261225T224525Z-klt-pex` | **Refused by the fleet, diagnostic only, not cited.** The same command as the first rerun (`--wait-for-capacity 600`) on the GDS with the widened MiM top-metal jumper (issue #678, sha256 `179407db…`): the extraction ran on the client (`rcosc_top.pex.spice`; the MiM capacitor is the same device on the same nets) and the first leg's launch (`klt-sim-3b796da4897d`, schematic side of `request_v30`) was refused five times in its 600 s capacity wait with `batch_no_capacity`: 32 vCPU running, 224 vCPU of launches in flight and 800 vCPU held by 25 other waiting launches, against the fleet's 224 vCPU Spot budget (`stderr.txt`). The job never left `pending`; `rcosc_top.klt-pex.json` is empty. Against the three runs above's, the extraction differs only in the order the parasitic-star nodes of three nets are numbered in, and in the parasitics of the MiM top-plate net, where the jumper sits: every parasitic resistance of that net is 0.03 % lower, its capacitance to the substrate 0.02 % higher and its coupling capacitance to `vss` 1.6 aF (1.2 %) higher. |
| [`20261226T020500Z-extract`](results/20261226T020500Z-extract/README.md) | Raw parasitic extraction of the combined #674 and #678 GDS (`aa52f585…`). |
| [20261226T031609Z-extract](results/20261226T031609Z-extract/README.md) | Extraction of the gate redraw with body taps (GDS `3fe9f782…`). This extraction predates the high-sheet resistor redraw. |
| [20261226T045955Z-extract](results/20261226T045955Z-extract/README.md) | Current GDS with high-sheet resistors and body taps (`fee9a23c…`). Supplies the tap map and as-drawn trim bench. |
| `20261226T065843Z-klt-pex` | **Refused by the fleet, diagnostic only, not cited.** The item-7 command (`--submit-only`, client `klayout-tools==0.10.0`, the published runner's own build) rerun on that GDS for #693: the extraction ran on the client (`rcosc_top.pex.spice`, byte-identical to `20261226T045955Z-extract`'s) and the first leg's launch (schematic side of `request_v30`) was refused `batch_no_capacity` in every capacity window from 06:59 to 08:44 UTC — 48 to 96 vCPU running, 160 to 224 vCPU of launches in flight and 64 vCPU held by two durable requests of finished jobs (2am#10366), against the fleet's 224 vCPU Spot budget. `submit-attempts.txt` keeps the six 600 s windows (33 refused launches); the two 1500 s windows before them were stopped with their client output not kept. No leg was submitted; no `klt pex` report exists and item 7 stays withdrawn. |
| [20261226T071133Z-klt-trim, corrected analysis](results/20261226T071133Z-klt-trim/row2-reanalysis/summary.md) | Post-layout trim sweep on the extraction of the run above, on the fleet (the `klt-trim` layer below): three jobs (`klt-sim-939d77b409c4`, `klt-sim-869554bbca7a`, `klt-sim-f631b8819102`), 594 units each, 1782 finite passing `fosc` over the 27 points; each request's launch was refused `batch_no_capacity` repeatedly before one was admitted (`v*/submit-attempts.txt`). f(0x00) 14.68–27.23 MHz against f(0xFF) 70.81–125.48 MHz: **48.000 MHz is inside the extracted trim range at all 27 points**, and so is the ratified 28.8–67.2 MHz window. The 34 rising brackets around 48 MHz each span four codes. Their means are **347.449–1309.669 kHz/code** against the item-5 row 2 LSB of 150.588 kHz/code. The individual crossing steps are unmeasured. Five falling brackets cross back below 48 MHz from `0xBC` to `0xC0`, and two from `0xDC` to `0xE0`. The nearest sampled code is 0.04% to 2.81% from the target. |

## `klt pex` layer (issue #70)

Since issue #693 the bench models the contacted P+ substrate as equipotential
with the DUT's `vss` pin (`substrate_model: ideal-vsubs-to-vss`). The PVT
templates and the `klt-trim` testbenches connect the extractor's global
`vsubs` to that pin (node 0) with `Vsubstrate_return vsubs 0 0`. The
schematic uses no `vsubs` net. The raw parasitic deck retains its 1 TΩ DC
reference. This lumped model omits substrate spreading resistance. The
December 19 campaign below used the original extracted substrate boundary
condition: its testbenches predate the tie.

`klt-pex/` holds the grader-readable item-7 layer (`signoff/README.md`):
`gen_requests.py` writes three requests (one per VDD, tt/ff/ss x -40/27/85 C),
their testbench bodies, and the schematic DUT copy from
`design/netlist/pvt_tb.spice` — the unmodified `rcosc_top` hierarchy. Trim
code `0xA3`. The earlier "why not `klt pex`" reasons are resolved in the
current tool: `--deck-option` and `--pins` exist, and since
klayout-tools#5255 the `--pins` order is the extracted `.SUBCKT` header's
order, so the run passes `--pins vdd,vss,clk,...,t7` (the schematic's own
order) and no wrapper subcircuit is needed — `klt pex` compares the two
orders and skips the extracted leg on a `pin_order_mismatch`
(klayout-tools#2890). Until 2026-12-19 the generator wrapped the hierarchy
in an alphabetical-order subcircuit instead; see the first probe below.

**Campaign of 2026-12-19 —
[`results/20261219T162816Z-klt-pex/`](results/20261219T162816Z-klt-pex/COMMAND.txt).**
`klt pex` (client `klayout-tools==0.10.0` with `klayout==0.30.13`, the
engine that build was tested against) on the three requests with
`--deck gf180mcu --top rcosc_top --pdk gf180mcuC --deck-option poly_res=1k
--deck-option mim_cap=cap_mim_1f0_m4m5_noshield --backend batch
--wait-for-capacity 600`; command in `COMMAND.txt`, report in
`rcosc_top.klt-pex.json`, the extracted netlist in `rcosc_top.pex.spice`,
each leg's `klt sim` report and batch receipt under `artifacts/`. This is
the report `signoff/block-manifest.json` cited for item 7 until issue #677. Outcome:

- `status: pass`; 81 of 81 delta rows (3 requests x 9 corners x `ta`,
  `tb`, `fosc`) with finite values on both legs; nothing skipped.
- Six batch jobs, all exit 0, `runner_compatibility: match` (runner and
  client both `0.10.0`), worker PDK `gf180mcuC` (open_pdks `f6eeac7d…`,
  the same commit the client-side extraction read): `klt-sim-1f28b7620094`
  and `klt-sim-cb85f685d3c7` (v30, schematic and extracted),
  `klt-sim-5b3ae5b3700b` and `klt-sim-869d44202391` (v33), `klt-sim-cc30635ec08c`
  and `klt-sim-d8cbda435a85` (v36).
- `fosc` 39.36–71.78 MHz schematic against 28.30–48.75 MHz extracted: the
  extracted oscillator is slower at every one of the 27 points, by
  27.21 % to 32.34 % (mean −29.97 %). This is the expected result, not a
  regression to tune away here — the DR-0018 shift on the current
  (DR-0056) GDS/schematic pair; re-centring is design work.
- `body_bias`: `biased`, 0 unbiased devices. `pin_count_mismatch`,
  `pin_order_mismatch`, `flat_dut_mismatch`, `backend_failure`: `null`.
- Disclosures the report carries and does not grade: `model_mismatch`
  (hierarchy against the flat extraction, and the timing cap instantiated
  as `cap_mim_1f0fF` on the schematic leg against
  `cap_mim_1f0_m4m5_noshield` on the extracted leg) and
  `instance_params_not_carried` (call-site `m`, `nf`, `nrd`, `nrs`, `sa`,
  `sb`, `sd` left at model defaults on the extracted cards), so part of
  the delta may be device representation rather than wiring parasitics.
- `status: pass` is not an accuracy verdict: the requests declare no
  `limits`. The report covers one frequency figure at one trim code; trim
  range, post-trim accuracy, Iq and startup are outside it.

The grid was not run locally. The client is not the grader pin because the
batch runner refuses a client whose `klt` major.minor differs from the
published runner image's (`0.10.0` that day). The generated `artifacts/*`
files embed absolute worktree paths (tool output, left as produced).

Two single-corner probes precede it, both tt / 27 C / 3.3 V on batch:

| Probe | Result |
|---|---|
| [`results/20261219T161451Z-klt-pex-probe/`](results/20261219T161451Z-klt-pex-probe/COMMAND.txt) | On the committed inputs as they stood (alphabetical wrapper): `status: error`, `pin_order_mismatch`, extracted leg skipped. The schematic leg ran on the fleet (job `klt-sim-d62a07113658`, `fosc` 52.784 MHz), proving the `gf180mcuC` batch path; the finding is why `gen_requests.py` dropped the wrapper. |
| [`results/20261219T162429Z-klt-pex-probe/`](results/20261219T162429Z-klt-pex-probe/COMMAND.txt) | On the regenerated inputs (no `--with klayout==...`, so the default-resolved engine, flagged `klayout_version_mismatch: true` in its provenance): `status: pass`, jobs `klt-sim-6ee753fde93d` (schematic) and `klt-sim-8ef95c9dd680` (extracted); `fosc` 52.784 MHz against 36.962 MHz (−29.98 %), the campaign's value at that point. Its extraction is byte-identical to the campaign's (`netlist_sha256` `db4f3511…`). |

**Earlier attempts (diagnostic only, not cited).** The 27-point grid was
submitted on 2026-10-14 (run `results/20261014T1000Z-klt-pex-batch/`,
`klayout-tools==0.7.0`) and produced no measurement: the job report records
`runner_klt_version` 0.7.0, `client_klt_version` 0.7.0,
`runner_compatibility: match`, but the runner image carried `gf180mcuD` only
and every corner failed with `no supported-layout PDK install providing
variant 'gf180mcuC' was found` (klayout-tools#3251). That `klt pex` report
has `status: error`, 81 `error` rows and no per-corner diagnostic (the
cause was found by re-running the schematic leg of `request_v30.json` alone
with `klt sim`: `diag-sim-schematic-v30/`, job `klt-sim-f1b20c55cce8`). The
single-corner probe in `results/20261008T220500Z/klt-pex-probe/` (tt / 27 C
/ 3.3 V, build `0.6.0+g3a75c3ae705b`, local backend, pre-DR-0056 GDS) was
the first finite `klt pex` output; its testbench carries an absolute include
path. Command: `COMMAND.txt` in each results directory.

## `klt-trim` layer (issue #693)

The `klt pex` requests hold trim code `0xA3`, so the item-7 report says
nothing about the trim range or its resolution post-layout. `klt-trim/`
answers that on the campaign's own extraction: `gen_requests.py` writes one
`klt sim` request per VDD over the extracted netlist (`netlist_source:
extracted`, `.include` of `results/<runid>-klt-pex/rcosc_top.pex.spice`, the
`klt pex -o` output), each the whole process x temperature grid with the
trim code as a `corners.params` axis on a top-level `.param code`. The
testbench is the `klt pex` one -- same `XXDUT` line, same
`ideal-vsubs-to-vss` substrate tie, same `ta`/`tb`/`fosc` cards -- with the
eight trim pins driven by `VT<i> t<i> 0 DC {<vdd>*b<i>}`, the bits decoded
from `code` by `floor` arithmetic, so the `alterparam` + `reset` the axis
applies re-drives them exactly as the static `VT<i>` cards do. 66 codes per
point (every fourth, `0xFF`, and `0xA3` to cross-check the campaign), 27
points, 1782 units, `tran 200p 2400n` (at code `0x00` the slow extracted
corners free-run near 15 MHz and edge 25 falls past the campaign's 1200 ns
window). Per-corner logs are not kept; each report carries every
measurement, its batch job identity and the sha256 of the testbench and the
extraction in its `netlist_closure`.

For each VDD, `analyze.py` requires a complete grid of passing frequencies,
a successful batch job with a matching runner, and closure records that
match the committed testbench and the SPICE file it includes. It checks
the extraction digest against the worker's closure as well. It reports the
endpoint range, every sampled bracket around 48 MHz, and the nearest sampled
code. The span mean is Δf/Δcode in Hz/code. DR-0003 sets the item-5 row 2
LSB at 38.4 MHz / 255 = 150.588 kHz/code. At TT, 27 °C, 3.3 V, for
example, the frequency rises from 47.9401 MHz at `0xD4` to 50.6364 MHz at
`0xD8`. The four-code mean is 674.1 kHz/code. Measuring the three
intervening codes would resolve the individual crossing step.

The corrected `row2-reanalysis/` supersedes the original slope calculation
in this run's top-level `analysis.json` and `summary.md`. The frequency
measurements are in the original `trim.csv`. To reproduce the CSV and both
corrected analysis files in a scratch directory, run

```bash
python3 sim/pvt-postlayout/klt-trim/analyze.py \
  sim/pvt-postlayout/results/20261226T071133Z-klt-trim --output-dir "$(mktemp -d)"
```

For a new run, `--write` saves the files beside its reports. Once a
`klt pex` report exists for this extraction, pass `--pex-report PATH` to
compare the two benches at `0xA3`. This requires a matching extraction
digest and one passing extracted `fosc` in the PEX `delta` rows at each of
the 27 operating points. The absolute frequency difference at every
compared point must be less than 0.01% of the PEX frequency. The refused
campaign produced no PEX report for this comparison.

## PDK revision provenance (issue #65)

New manifests carry `pdk_revision` (an open_pdks commit, or `"unknown"` with
`pdk_revision_reason`), `pdk_revision_source`, and a root-relative
`model_dir`; no absolute install paths. See [`../README.md`](../README.md)
and [`../pdk_provenance.py`](../pdk_provenance.py).

Committed runs predate the field and are not rewritten. The simulation half
of each records only family and install path; the only revision evidence is
the committed `klt extract` envelope: `open_pdks c6d73a35...` for
`20260923T152954Z`, `open_pdks f6eeac7d...` for `20260921T164434Z` and
`20260922T004322Z`. Earlier runs are not asserted here.

`results/20261225T214700Z-klt-pex/` is the attempt on the layout that combines
the #677 grid snap with the #675 gate-geometry fix (`rcosc_top.gds`
`1554fc72…`). The fleet refused it with `batch_no_capacity`; only the extracted
deck and `stderr.txt` are evidence, and no frequency was measured.

`results/20261226T020520Z-klt-pex/` contains the extraction of the combined
gate, grid and top-metal layout (GDS `e2820e21…`). The extracted deck
(`6f12f68d…`) predates the body taps. The client could
not upload the first schematic request because its AWS submission profile was
unavailable. The 27-point simulation report is empty.

The combined gate and resistor layout before body taps (`8c4f7a17…`) has an
[as-drawn extraction](../row4-hres/results/20261226T025627Z-extract-as-drawn/)
that predates the current tap map. On the current GDS the 27-point `klt pex`
campaign was refused again on 2026-12-26 (`20261226T065843Z-klt-pex`, above)
and the trim sweep landed all three VDD legs; the PVT rerun remains open
under #693 until the fleet admits its launches.

The 2026-12-29 campaign
[`20261229T062515Z-klt-pex`](results/20261229T062515Z-klt-pex/README.md) got
part of the grid submitted. Its extraction is byte-identical to the one the
trim sweep ran on. **Resume that directory instead of starting a fresh one.**
Its
[later refused attempts](results/20261229T062515Z-klt-pex/ATTEMPTS-2.md) at the
missing leg are recorded beside it.

### Retry the item-7 PVT campaign

The refused campaign recorded zero submitted legs. Its `COMMAND.txt`
records the original paths. From the repository root on a batch host, create
a fresh directory for the next campaign and save its name:

```bash
run="sim/pvt-postlayout/results/$(date -u +%Y%m%dT%H%M%SZ)-klt-pex"
mkdir -- "$run" || exit 1
printf '%s\n' "$run"
```

Build the command in Bash with all outputs under that directory. To resume
in a later shell, set `run` to the saved path before this block.

```bash
pex=(uvx --from "klayout-tools==0.10.0" --with "klayout==0.30.13"
     klt pex layout/cells/rcosc_top.gds sim/pvt-postlayout/klt-pex/request_{v30,v33,v36}.json
     --deck gf180mcu --top rcosc_top --pdk gf180mcuC
     --deck-option poly_res=1k --deck-option mim_cap=cap_mim_1f0_m4m5_noshield
     --pins vdd,vss,clk,t0,t1,t2,t3,t4,t5,t6,t7 --backend batch --wait-for-capacity 600
     -o "${run:?}/rcosc_top.pex.spice" --outdir "$run/artifacts" --format json)
```

Run the submit block again after a capacity refusal. Each attempt keeps its
own logs. Subsequent submissions reuse the legs recorded in this campaign's
`artifacts/pex-submit.json`.

```bash
attempt=$(mktemp -d "$run/submit-XXXXXX") &&
  "${pex[@]}" --submit-only > "$attempt/pex-submit.stdout.json" 2> "$attempt/submit-stderr.txt"
```

After all legs have been submitted, collect the report in the same campaign:

```bash
"${pex[@]}" --attach "$run/artifacts/pex-submit.json" \
  > "$run/rcosc_top.klt-pex.json" 2> "$run/stderr.txt"
```
