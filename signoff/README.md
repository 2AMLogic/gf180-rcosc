# signoff/ — the machine-graded T1 verdict of record

This directory carries this block's `klt signoff` block manifest (klayout-tools
[design-evidence-tiers](https://github.com/2AMLogic/klayout-tools/blob/main/docs/design-evidence-tiers.md)
T1 checklist), the graded report it produces, and the verifier that keeps both
honest. **The gap-to-T1 tracker (issue #5) points here as the verdict of
record** — the hand-maintained checkbox list it used to carry is retired: "what
is the block's T1 state" is now answered by re-running a grader, not by
re-reading prose that was written against whatever the checklist said that day.

## Contents

| file | what it is |
|---|---|
| `block-manifest.json` | the block manifest `klt signoff --manifest` grades: `block`, `kind`, and per-T1-item evidence citations with pinned `content_hash` |
| `characterization-envelope.json` | the hand-rolled **generic evidence envelope** for T1 item 8 (the characterization report, which no `klt` verb produces) wrapping this repo's characterization report |
| `design-sources-envelope.json` | artifact-bound generic envelope for T1 item 1, bound to `design-sources-inventory.md` |
| `design-sources-inventory.md` | the committed design-source inventory: xschem sources, the derived netlist, the regeneration command, and its audit |
| `layout-envelope.json` | artifact-bound generic envelope for T1 item 2, bound to `layout/cells/rcosc_top.gds` |
| `testbench-envelope.json` | artifact-bound generic envelope for T1 item 9, bound to `testbench-inventory.md` |
| `testbench-inventory.md` | the committed testbench inventory: every claimed measurement against its run, bench, cold-start command and recorded PDK identity |
| `repo-hygiene-envelope.json` | artifact-bound generic envelope for T1 item 10, bound to `.github/workflows/signoff.yml` |
| `signoff-report.json` | the committed output of the grading run — the graded T1 item table, per item `met`/`unmet` + machine-readable `reason` |
| `verify-report.py` | the anti-rot verifier CI runs on every push and PR (see below) |
| `verify-doc-citations.py` | stdlib-only check that docs cite existing, current `sim/<bench>/results/<ts>/` dirs (see "Doc citation currency"); CI: `.github/workflows/doc-citations.yml` |
| `citations.json` | sidecar for the above: the current run (and listed probes) per bench, and the strict-scope docs |
| `verify-pin-restatements.py` | stdlib-only pin-restatement guard: tracked prose must not restate a klt/klayout pin value (see "Pin restatements"); sidecar `pin-restatements.json`; CI: `.github/workflows/doc-citations.yml` |
| `pin-restatements.json` | sidecar for the above: the dated-history / report-quotation / install-line exemptions, each with its reason |
| `verify-test-coverage.py` | stdlib-only orphaned-test guard: every tracked `test_*.py` must be named (outside comments) in some `.github/workflows/*.yml`; tests in `test_verify_test_coverage.py`; CI: `.github/workflows/doc-citations.yml` |
| `verify-work-plan-region.py` | stdlib-only plan-region guard: `WORK_PLAN.md`'s text between the `guide:plan-body` markers must be emittable by `render_plan_body()`, plus the Guide's fixed-shape `_Generated: <UTC instant> (snapshot; compare against live labels)_` stamp alone on the region's first line (no other `_Generated:` line, no suffix beyond `*(curated)*`/`*(architect)*`/`*(hermit)*` and the `*(held)*`/`*(held: <reason>)*` hold markers the renderer appends); tests in `test_verify_work_plan_region.py`; CI: `.github/workflows/doc-citations.yml` |
| `verify-decision-record-index.py` | stdlib-only index guard: every numbered `spec/decision-records/NNNN-*.md` must have exactly one `spec/README.md` index row pointing at it, in numeric order, and no two record files may share an `NNNN` (partial-supersession annotations live in that table, so a missing row hides them); titles/statuses are free text; tests in `test_verify_decision_record_index.py`; CI: `.github/workflows/doc-citations.yml` |

## Block kind: `analog`

Confirmed against the block, not assumed from the filing issue: the whole of
`rcosc_top` — bias generator, comparator, the SR latch, the discharge switch,
the trim bank — is designed and captured as transistor-level SPICE
(xschem schematics in `design/`), verified by PVT corner sweeps, with no RTL,
no synthesis step, and no place-and-route anywhere in the flow. The 8-bit trim
interface is a digitally-*driven* switch bank on the timing capacitor, not a
digital partition; there is no boundary across which a `digital` column's
artifacts (RTL, P&R output, STA) could apply, so `mixed-signal` (which demands
an explicit partition boundary and both columns' evidence) would assert a
partition that does not exist. `analog` is the honest declaration.

## How to re-run the grading

`klt signoff --manifest` is PDK-free — it grades the committed JSON envelopes,
it does not run the gates — so the grading can be re-run anywhere:

```bash
python -m pip install "klayout-tools==0.8.0"
klt signoff --manifest signoff/block-manifest.json --format json > signoff/signoff-report.json
python3 signoff/verify-report.py
```

Without installing anything into the host Python, the same two steps run in
a throwaway `uv` environment (`uv run --with` puts the pinned `klt` beside the
interpreter, which is where `verify-report.py` looks first):

```bash
PIN="klayout-tools==0.8.0"
uv run --no-project --with "$PIN" klt signoff --manifest signoff/block-manifest.json --format json > signoff/signoff-report.json
uv run --no-project --with "$PIN" python3 signoff/verify-report.py
```

(The report is committed with the trailing-newline form `klt` emits; regenerate
it with the exact command above rather than by hand.)

**Grade from a git checkout.** The four artifact-bound envelopes (items 1,
2, 9, 10) name their artifacts repo-relatively (`"scope": "repo"`), and the
grader resolves that scope against the nearest ancestor that contains
`.git`. From a source archive or any copy without `.git`, those four rows
grade `unmet`/`unverifiable_provenance` even though no bytes changed, and
`verify-report.py` reports the drift. CI's `actions/checkout` is a git
checkout. This was found during issue #64 and filed upstream as
klayout-tools#2878.

**The grader pin is load-bearing.** The committed report records the build
that graded it (`build.git_commit`) and the hash of the rulebook it graded
under (`source_doc_content_hash`), and `verify-report.py` fails if either
differs from a fresh grade. The pin is the klayout-tools **0.8.0** release from PyPI
(`klt --version`: `klt 0.8.0`; the report records `git_tag: v0.8.0`,
`is_release: true`, `git_commit: c572046b…`). Its rulebook is the one that first graded T1
items 1, 2, 9 and 10 from an **artifact-bound generic envelope**
(klayout-tools#2718; see "Items 1, 2, 9, and 10: bind them to an audited
artifact" in klayout-tools `docs/cli/signoff.md`). When moving it, follow the
refresh contract below, starting with a pin-only re-grade of the unchanged
manifest.

**Pin move to 0.8.0 (issue #203).** The pin was the 0.7.0 release
(`git_commit: 0e2362bd…`). The unchanged manifest graded identically: no row
changed status or reason (8 of 11 `met`; items 5, 6, 7 `no_evidence`). What
changed is the `build` block, `source_doc_content_hash`,
`grading_ruleset_id`, some rulebook item text, and item 10's envelope hash
(the workflow bytes moved, so the repo-hygiene envelope, manifest pin and
report were refreshed together).

**Pin move to 0.7.0 (issue #72).** The pin was klayout-tools commit
`3a75c3ae…` (`0.6.0+g3a75c3ae705b`, a development build, git-pinned). The
unchanged manifest graded identically under both builds: no row changed,
`source_doc_content_hash` is identical, and the only differences in the whole
report are the `build` block (`version`, `package_version`, `git_commit`,
`git_tag`, `is_release`) and the item-10 envelope hash.
The workflow bytes changed (item 10 binds them), so the repo-hygiene
envelope, manifest pin and report were refreshed together.

**Earlier pin history.** Before `3a75c3ae…`, the pin was `2b1e55e5…` (`0.5.0+g2b1e55e51bb8`),
chosen because the 11-item rulebook (item 11, klayout-tools#2025) had not
shipped in a release. Issue #64 moved it. Before any manifest change, the
unchanged manifest was graded under both builds:

- **No row changed status or reason.** Items 2, 3, 4, 8 and 11 stayed `met`.
  Items 1, 5, 6, 7, 9 and 10 stayed `unmet`/`no_evidence`, at 5 of 11.
- What did change: `source_doc_content_hash` (the bundled rulebook text was
  revised; the item texts of 6, 8 and 11 changed wording). New block-level
  keys appeared: `build` and `build_t1_item_count` (11). Every row gained
  `graded_by_build: true`, and every citation gained an `input_verified`
  field. Items 2, 3, 4 and 8 render it `null` (they rest on their recorded
  hash). Item 11's ERC part renders `true`, because the newer grader
  re-hashes the GDS it names. Item 11's `power_delivery` block gained three
  empty fields (`ties_checked_by_assertion`, `ties_checked_by_well_assertion`,
  `supply_unlabelled_islands`).
- Items 4 and 11 rest on the klt-0.4.0-era LVS envelope, which has no
  recorded input hash. The newer grader accepts it unchanged
  (`content_hash: null`, `input_verified: null`), so no LVS regeneration was
  needed. Item 11's ERC half was written by the old build. The new grader
  re-reads the spec it names and verifies the recorded spec hash, and grades
  it `met`, so no ERC regeneration was needed either.

## Current verdict, and the claims behind each row

`klt signoff` exits `3` when the block grades below T1 — that exit code is
**data** ("some items are unmet"), not an error; the JSON report is the payload.
Today the machine grades this block (`klt signoff --manifest`, committed
`signoff-report.json`):

- **met, 7 of 11: item 1 (Design sources), item 2 (Layout), item 4 (LVS
  clean), item 8 (Characterization report), item 9 (Testbenches shipped),
  item 10 (Repo hygiene), item 11 (Power delivery, structural)**
- **unmet: item 3 (DRC clean, `check_failed`), item 5 (`check_failed`), item 6
  (`negative_control_not_detected`)**
- **`no_evidence`: item 7 (Post-layout verification), citation withdrawn**

Item 3 has been `unmet` since 2026-12-25 (issue #679): the manifest now cites
the PDK-deck DRC report, which finds violations (see the item-3 section).

Item 7 was `met` from 2026-12-19, when the first `klt pex` report was cited
(issue #70), until issue #677 rebuilt the layout on the manufacturing grid on
2026-12-25. That report pins the previous GDS, so the citation is withdrawn
and the item reads `no_evidence` until the campaign is rerun on the current
GDS. The item-7 section records the later attempts and their outcomes.

The block therefore still grades **below T1** (`tier: null`, exit `3`).

Items 1, 2, 9 and 10 are met through artifact-bound generic envelopes. Each
envelope declares `t1_item`, names its audited artifact in
`provenance.input.path` (repo-scoped) with that artifact's sha256, and the
manifest pins the same sha256. The grader re-hashes the artifact and records
`citation.artifact_binding` with `input_verified: true` on the row. The
envelope's `status: "pass"` is still this repo's own assertion. The grader
does not re-audit an inventory. What the binding adds is that the assertion
names the exact bytes it was made about, cannot be cited for another item,
and turns `unmet` (`stale_evidence`) the moment those bytes change.

`no_evidence` means exactly what it says mechanically: the manifest names no
citation for that item. It is **not** an assertion that the underlying work is
absent — that was item 7's standing until 2026-12-19: the post-layout
campaign existed, but no envelope of the kind the item requires backed it.
What exists, per item, is stated below — this is
the claim side the grader cannot grade, and it is stated here precisely so
nobody has to guess whether an unmet row means "missing" or "present but
ungradeable".

The two-tier honesty rule from the tier doc cuts both ways: **`met` rows are
weaker than they look** (their coverage gaps are disclosed below) and **`unmet`
rows may be stronger than they look** (the substance noted below) — the
machine verdict is the starting point for each read, not the whole of it.

### met — item 1 (Design sources): `signoff/design-sources-envelope.json` → `signoff/design-sources-inventory.md`

The inventory lists the committed xschem sources of the whole hierarchy
(`rcosc_top`, `rcosc_bias`, `rcosc_comparator`, `rcosc_comparator_p`,
`rcosc_trim_bank`: `.sch` + `.sym` each, plus `design/xschemrc`), the
derived netlist `design/netlist/rcosc_top.spice`, and the regeneration
command `design/regen-netlist.sh`. That script is invoked first by every
evidence generator (`layout/run_checks.sh` and the `sim/` wrappers). Its
audit section records that the committed netlist re-derives from the
committed schematics (identical after normalising xschem 3.4.4-vs-3.4.7
line wrapping and the absolute `sch_path`/`sym_path` comments). The binding
covers the inventory's bytes, not each listed source's. Every listed path
is checked to exist by `verify-report.py`. This item attests that the
sources and their derivation are committed. It does not attest that the
design meets the spec (that is item 8's record, and issue #66).

### met — item 2 (Layout): `signoff/layout-envelope.json` → `layout/cells/rcosc_top.gds`

The envelope binds directly to the committed GDS, the same bytes items 3
and 11 pin (`sha256:fee9a23c…`). Until issue #64 this row was met through
the `klt extract` report (`layout/reports/rcosc_top.extract.json`). The
grader accepts any passing native envelope for item 2 without checking
that it bears on the item (no `artifact_binding` on the row), so that
citation was replaced. The extraction report is still committed and still
the device inventory for this GDS. It records **99 devices** (46 NFETs,
39 PFETs, 13 resistors and one MiM capacitor), **45 nets and 11 pins**. `rcosc_top.gds` instantiates
`rcosc_bias`, `rcosc_trim_bank`, `rcosc_comparator` and
`rcosc_comparator_p` as real GDS sub-cells, so the pinned artifact is the
composed whole block. The manifest pin, the envelope's recorded hash, and
the current bytes of the GDS are cross-checked on every CI run by
`verify-report.py`.

### unmet — item 3 (DRC clean): `layout/reports/rcosc_top.drc-pdk.json`, `check_failed`

The PDK deck reports eight markers on the unfilled macro, one for each
die-level density rule (`DCF.1b`, `PL.8`, `M1.4`, `M2.4`, `M3.4`,
`M4.4`, `M5.4`, `MT.3`). The cited file is the decompressed
`native.json.gz` for the GDS pinned by item 2. The released curated deck
reports zero markers. Both decks detected the planted Metal3 spacing defect.
[Combined-layout cross-check](../layout/drc-crosscheck/2026-12-26-hres-and-taps/README.md)

The older curated-deck report, `layout/reports/rcosc_top.drc.json`
(`status: clean`, deck `gf180mcu`), is still committed and regenerated by
`layout/run_checks.sh`, but is no longer cited: it is correct about its own
rules and has no rule for any of these defects. The standalone sub-block DRC
reports under `layout/reports/` come from that same deck, so their `clean` has
the same limit.

**What restores item 3:** satisfy the density rules with fill, or explicitly
scope them out and disclose that scope, then cite a clean PDK report.
The claim must disclose the cited report's `coverage` gaps,
as the tier doc requires. `layout/run_checks.sh` does not write the PDK-deck
report: after a layout change, re-run
[`run.sh`](../layout/drc-crosscheck/2026-12-25/run.sh) into a new dated
directory and refresh the cited report from its `native.json.gz`.

**The PDK deck confirms the grid, top-metal width, gate and resistor fixes.** Until
#677, this report carried 21 `*_OFFGRID` rules with 4820 markers; on the
rebuilt GDS both decks report none, and no other rule appeared or changed
count ([rerun](../layout/drc-crosscheck/2026-12-25-grid/README.md)). The grid
is guarded from here on by `layout/check_grid.py`, which
`layout/run_checks.sh` and CI run, because the pinned curated deck has no
rule for it. Until #678 it carried `MT.1` for the MiM jumper's top-metal
width; on the rebuilt GDS the PDK deck reports no top-metal width, spacing,
wide-run or area marker, and again nothing else changed. The curated deck
has no top-metal rule either, so a `clean` from it was never evidence for
this one. The combined layout also clears `PL.4_LV`, `DF.6_LV`, `CO.7`,
`PL.5a_LV` and `PL.5b_LV` for the #675 gate redraw. The #674 implant coverage and
well-tap enclosure markers also clear. CI checks implant polarity, 0.16 um
enclosure at each body tap, its supply connection and its reach in the GDS.

### met — item 4 (LVS clean): `layout/reports/rcosc_top.lvs.json`

`status: match`, engine `klayout`, against the committed extraction
(`rcosc_top.extracted.spice`) and the reference netlist
(`layout/lvs_ref/rcosc_top.spice`, generated from the schematic's own device
geometry via `layout/netlist_parse.py`). Two disclosures the grader does not
grade:

- **Warnings-only mismatches (9, all disclosed by the envelope itself):**
  8× `device.parameter_tolerated` (matched resistor `r` differing by
  0.005%–0.24% within the requested 0.3% `parameter_tolerance` — the 5 nm
  manufacturing-grid snap of the trim bank's segment lengths, issue #677:
  the reference keeps each schematic `r_length`, the layout draws it snapped;
  both original values are in the JSON, and the table is in
  `layout/README.md`) and 1× `topology.flattened` (the hierarchical reference
  flattened to meet the extract's flat netlist). No error-count entries;
  `category_error_counts` is empty.
- **No pin.** The committed envelope was generated by klt 0.4.0, which predates
  the `provenance.input.content_hash` population that `klt lvs` gained later
  (klayout-tools#1969) — there is no recorded input hash a manifest pin could
  be checked against, and an unpinned bare-string citation is the tool's own
  documented pattern for that case (see `examples/signoff/manifest.json` in
  klayout-tools). Its freshness is instead verified mechanically on every CI
  run: `verify-report.py` re-hashes the two committed netlists the envelope
  did compare and matches them against the digests its own `environment` block
  records (`layout_sha256` = `rcosc_top.extracted.spice`, `reference_sha256` =
  `lvs_ref/rcosc_top.spice`).

Also disclosed: this klt-0.4.0-era envelope predates both the
`power_connectivity` block (klayout-tools#1952) and the `body_verification`
block — neither question was *asked* by this compare, so the match says
nothing about per-instance power pin-to-net reach or body ties. The supply
question itself is now item 11's, graded met (see the met-item-11 section
below) from this same envelope's `net_correspondence` rows plus an ERC
half written by a post-0.4.0 build; the
`power_connectivity`/`body_verification` blocks stay unasked by this pair,
which is why item 11's analog branch does not lean on them.

### met — item 8 (Characterization report): `signoff/characterization-envelope.json`

`docs/chipalooza/challenge-5-proposal.md` is this repo's single aggregated,
current artifact summarizing per-spec-row performance — 11 ratified rows, each
with a per-row verdict citing the `sim/` evidence path it rests on. The generic
envelope's `status: "pass"` asserts **the record is present and current** — it
is **not** a claim that every spec row passes. In the record's own §4 verdict
vocabulary: **Met** (rows 1, 3, 8, 11), **Within** the ratified bound (row 4),
**Not met** (row 2 — trim range), **Exceeds** (rows 5–6 — post-trim accuracy,
both methodologies — and row 9 — Iq off-reference), **Not evaluated** (row 7), **Simulated, not measured** (row 10 — startup; current design 63/63 on the DR-0028 stage, pre-re-centre design 61/63 as history; fixed trim = the design's tt/27 °C/3.3 V calibration code, held fixed per DR-0020 and the operator ruling of 2026-11-10 on #225) — every miss undisguised, with causes traced in §4 and DR-0009/DR-0011. The
envelope pins the document's content hash (`provenance.input.content_hash`),
mirrored in the manifest pin, so a citation against a stale characterization
record rots in CI the same way the layout pins do.

### met — item 11 (Power delivery, structural): `layout/reports/rcosc_top.erc.json` + `layout/reports/rcosc_top.lvs.json`

The one compound citation in the manifest (klayout-tools#2025): item 11 is
the single T1 item no one artifact proves, so its manifest entry is a *list*
of evidence parts — the ERC report of the supply-spec run (pinned to the
GDS the way items 2/3 are) and the same `rcosc_top.lvs.json` item 4 grades
(unpinned, klt-0.4.0-era, re-verified through its own recorded netlist
digests). The committed report's `power_delivery` citation block records
the branch that graded it: `partition_kind: "analog"`, no PDN citation, so
the analog path — ERC supply-continuity plus LVS `net_correspondence` — is
what the grade rests on. What each half proves, and the disclosures the
grader does not grade:

- **ERC half.** `layout/erc-supply-spec.json` declares `vdd`/`vss`
  (`kind: "supply"`, the one-island-per-supply clauses) and one `ties[]`
  entry — the upstream deck's own gf180mcu tap boolean (an `Nplus`-covered
  `Comp` shape inside `Nwell`, wired to `Metal1`, net `vdd`; the
  `tap_requires` intersection key the klayout-tools#2169 fix added). The
  committed run reports zero `erc.unconnected_net`, zero `erc.supply_short`,
  and zero `erc.missing_tie` — with `erc.missing_tie` listed under
  `checked` in the envelope's `erc_coverage`, so the zero is graded
  evidence, not an uncomputed absence. Disclosed, not graded: the report's
  overall `status` is `"violations"` from its `erc.floating_gate`
  findings (62 on the current GDS) — the
  pre-declared artifact of omitting `Contact` from `vias[]`
  (klayout-tools#2183, declared non-blocking by item 11's own text,
  klayout-tools#1994); and this tie grades the *drawn-well* half only —
  gf180mcu has no drawn p-tub layer, so per `klt erc`'s own contract a
  substrate tie "cannot be declared at all" and the p-substrate half of
  the question is outside what this run can ask. Layout-side detail lives
  in `layout/README.md`'s "Supply ERC (T1 item 11)" section; why `ties[]`
  was previously omitted (the pre-#2169 collapse that made a declared tie
  report a false supply short) and why the klayout-tools#2169 fix (in the
  `2b1e55e5` ERC build and every later one) retires
  that rationale is recorded in both that section and the spec's own
  `_comment`.
- **LVS half.** Item 4's own `rcosc_top.lvs.json` at `status: "match"`,
  carrying `VDD`/`VSS` in `net_correspondence` paired to reference-side
  nets as pins — the analog branch's "the reference includes the supply
  nets" clause, satisfied by a SPICE reference by construction. This
  resolves the LVS-envelope open question of issue #42 by grader output:
  the freshly graded committed report shows the pinned grader (every
  grader pin this repo has used) accepting the committed klt-0.4.0-era
  envelope on this branch — no LVS regeneration
  was needed, and with no PDN citation the `power_connectivity` block the
  PDN branch would read is never consulted (`power_connectivity_status`
  is `null` in the citation, and that null is why the analog branch, not
  the PDN branch, applied).

The flip itself (evidence landed in PR #41, citation + re-grade made here)
is the refresh contract's step sequence executed once: regenerate the
affected evidence the documented way, pin from the regenerated envelopes'
`provenance` blocks, re-grade with the exact pinned command, and let
`verify-report.py` fail until all three agree. The ERC part's manifest pin
names the GDS input hash the envelope records, and the spec hash the
envelope records is re-verified against the spec's current bytes on every
CI run alongside it — the compound-entry extension of the artifact table
at the top of `verify-report.py`.

### unmet — item 5 (Full corner verification vs a ratified spec): campaign run on the settled netlist, `check_failed`

Issue #201 ran the item-5 requests (`sim/item5/`, regenerated on the settled
P3 netlist of #66 / DR-0023) through `klt sim`'s batch backend: 15 envelopes,
315 points, `sim/item5/results/20261106T051832Z/` (`summary.md`, per-row
verdicts in `rows.md` from `report_rows.py`). The manifest cites all 15 with
per-citation `rows` and declares the row set under `spec_rows."5"`; the
grader reports no `uncovered_rows`, and the only declared gaps are row 6
(reserved, DR-0004), row 9 (startup not run on the settled netlist) and the
Monte Carlo remainders of rows 2, 4 and 5 (DR-0019 S1-S3). Content hashes
pin each envelope's `provenance.input.content_hash` (the bench netlist).

The item reads `unmet` / `check_failed`, and the record says why. The five
3.0 V envelopes pass. The ten 3.3 V and 3.6 V envelopes error at one corner,
fs / -40 C, where the oscillator does not start in the bench (follow-up
filed). Per row on the ratified numbers: rows 1 and 3 pass; row 2 fails on the
LSB step (0.501 %/code vs 0.314 %/code; the range ends pass); rows 4 and 5
fail with one calibration code held across process corners; row 8 fails at
ff / 85 C / 3.6 V (576.2 uA at the tt code); rows 7 and 10 fail on the
fs / -40 C no-oscillation. Only two corner-wide limits are declared in the
requests (`fosc` >= 1 MHz, and `iq_run_ua` < 500 uA on the calibration-code
requests) because the grader requires a checked limit and the other rows are
not corner-wide limits. Nothing in the ratified spec was relaxed.

### unmet — item 6 (Statistical claims carry Monte Carlo evidence): campaign run, `negative_control_not_detected`

The Monte Carlo campaign now exists (issue #202, [`sim/mc/`](../sim/mc/README.md),
[DR-0030](../spec/decision-records/0030-item-6-monte-carlo-campaign-results-s2-ss-and-s3-ff-fail-controls-incomplete.md)):
500 samples per process corner on the P3 netlist, seed `20261008`, the
DR-0022 matching model, one `klt yield` report per (process, row set) in
`sim/mc/results/20261106T072000Z/`. The manifest cites all nine under
`evidence."6"` with `rows`, and declares `spec_rows."6"` = rows 2, 4, 5 with
`ratified: false` (DR-0019 is `proposed`, so even a clean pass would grade
`unratified_rows`, not `met`). The grader reports, per citation:

* `check_failed`: `ss` row 4 (0 % yield) and `ff` row 5 (60.4 % yield);
* `negative_control_not_detected`: every other cell except `ff` row 4 (the 3x
  inflated control did not degrade the claim, so the harness cannot show it would
  have failed it);
* `met`: `ff` row 4 only.

The item therefore reads `unmet` / `negative_control_not_detected` with
`failed_rows` 2 and 5. The controls and the passing cells' lack of a verdict
are in `sim/mc/README.md`; the ratified rows and the controls are unchanged.
Anything that makes rows 2/4/5 pass (a design fix for the `ss` supply span and
the `ff` temperature spread, a stronger or differently defined negative control,
DR-0019/0022 ratification) lands as a new run and a re-grade, never an edit of
these results. `testbench-inventory.md` carries the campaign (item 9 re-pinned).

Issue #461 / [DR-0051](../spec/decision-records/0051-item-6-seeded-defect-negative-controls-and-the-fine-timing-sensitivity-pilot.md)
(proposed) adds seeded known-bad negative controls per row set, kept alongside the 3x and zero controls,
and a pilot (N = 40, DR-0043 extraction): 11 of 12 measurement verdicts detected,
`ss` row 4 deferred to #317. With a passing design and these controls at N = 500 the item would grade
`unratified_rows` (`met` once DR-0019 is ratified); this committed report is unchanged and the re-grade
stays with #202.

### no_evidence — item 7 (Post-layout verification): withdrawn until the rerun lands

Cited from 2026-12-19 (issue #70) to 2026-12-25 (issue #677):
`sim/pvt-postlayout/results/20261219T162816Z-klt-pex/rcosc_top.klt-pex.json`,
a `klt pex` envelope (kind `pex`, `check_status: pass`), pinned in the
manifest by the sha256 of the layout it ran on — `2452839b…`,
`layout/cells/rcosc_top.gds` as it stood then (the DR-0056 trim-bank build).
It is the first `klt pex` report this repo cited.

**Withdrawn.** Item 7 grades `no_evidence`. The combined GDS has the
manufacturing-grid snap, gate and resistor redraws, body taps and wider MiM jumper. Its
[raw extraction](../sim/pvt-postlayout/results/20261226T045955Z-extract/README.md)
supplies the EM and as-drawn trim benches. The manifest omits item 7 and `verify-report.py`
sets `ITEM7_WITHDRAWN`.

The three grid-only attempts on 2026-12-25 shared a byte-identical
extraction. The fleet refused two and the third was stopped while pending.
The fleet also refused the subsequent launches on the body-tap layout
(`5db7b48d…`) and the widened-jumper layout (`179407db…`). Their extraction
and launch records are listed in the [post-layout run history](../sim/pvt-postlayout/README.md).
The final-layout PVT and trim campaign is tracked in
[#693](https://github.com/2AMLogic/gf180-rcosc/issues/693).

A further attempt on the combined #677 and #675 GDS
(`20261225T214700Z-klt-pex`, `--wait-for-capacity` 420 s) was refused with
`batch_no_capacity` after 5 launch attempts. It kept the extracted deck only.

The next extraction includes the widened #678 jumper as well
(`sim/pvt-postlayout/results/20261226T020520Z-klt-pex/`, GDS `e2820e21…`).
The batch client lacked its AWS submission profile and stopped before uploading
the first request. That extraction predates the body taps. Item 7 remains open.

**The attempt on the current GDS (2026-12-26, #693).**
[`sim/pvt-postlayout/results/20261226T065843Z-klt-pex/`](../sim/pvt-postlayout/results/20261226T065843Z-klt-pex/COMMAND.txt)
reran the item-7 command on `fee9a23c…` as a `--submit-only` run with a
capacity wait of 600 s or longer per window, from a client of the published
runner's own build. The
extraction ran on the client and is byte-identical to the raw extraction
above; every launch of the first leg was refused `batch_no_capacity` from
06:59 to 08:44 UTC (48 to 96 vCPU running, 160 to 224 vCPU of launches in
flight and 64 vCPU held by two durable request holds of finished jobs, against
the fleet's 224 vCPU budget; `submit-attempts.txt`, and
2am#10366 for the holds). No leg was submitted, so no `klt pex` report exists
and item 7 stays withdrawn.

**Partly submitted campaign (2026-12-29, #693).**
[`20261229T062515Z-klt-pex`](../sim/pvt-postlayout/results/20261229T062515Z-klt-pex/README.md)
has legs on the fleet but no `klt pex` report yet, so item 7 stays withdrawn.
Resume it rather than starting the fresh campaign described below.

**Post-layout trim on the current extraction.** The three fleet jobs measured
66 codes at each of 27 points. Both 48.000 MHz and the ratified 28.8–67.2 MHz
window lie between the endpoint frequencies at every point. All 34 rising
brackets around 48 MHz span four codes. Their mean slopes are
347.449–1309.669 kHz/code against the item-5 row 2 LSB of 150.588 kHz/code.
The three intervening codes in each bracket are unmeasured. Seven brackets
fall back below 48 MHz, five at `0xBC`→`0xC0` and two at `0xDC`→`0xE0`.
[Corrected analysis of the trim sweep](../sim/pvt-postlayout/results/20261226T071133Z-klt-trim/row2-reanalysis/summary.md)

**To re-cite item 7**, start a fresh PVT campaign using the
[batch submit and attach commands](../sim/pvt-postlayout/README.md#retry-the-item-7-pvt-campaign).
The refused run has no legs to resume. Keep the extraction, artifacts,
logs and final report under the new run directory, and resume subsequent
submissions there. After a successful 27-point run, add
item 7 back to `block-manifest.json` pinned to the new report's layout hash,
set `ITEM7_WITHDRAWN = False` and re-point
`PINNED_ARTIFACTS["7"]` in `verify-report.py`, and re-grade. The rest of this
section describes the 2026-12-19 report, of the previous GDS.

**What ran.** The command is the directory's `COMMAND.txt`: the 2026-10-14
command verbatim but for the client and `--wait-for-capacity 600` — `klt pex`
on the three committed requests `sim/pvt-postlayout/klt-pex/request_v30.json`,
`request_v33.json` and `request_v36.json` (tt/ff/ss x −40/27/85 °C each, one
per VDD; together the 27-point corner-endpoint subset, trim code `0xA3`
held), with `--deck gf180mcu --top rcosc_top --pdk gf180mcuC`,
`poly_res=1k`, `mim_cap=cap_mim_1f0_m4m5_noshield` and
`--pins vdd,vss,clk,t0,…,t7`, `--backend batch`. The client was
`klayout-tools==0.10.0` with `klayout==0.30.13` in a throwaway `uvx`
environment; the report records client `0.10.0` and engine `0.30.13` (why
not the grader pin: below). The grid was not run locally: `klt pex`
extracted on the client (99 devices, 46 nets; the committed
`rcosc_top.pex.spice` beside the report hashes to the `netlist_sha256`
`db4f3511…` it records) and sent both simulation legs to the Spot batch
fleet as six jobs, each `done` with exit 0:

| request | schematic leg | extracted leg |
|---|---|---|
| `request_v30` | `klt-sim-1f28b7620094` | `klt-sim-cb85f685d3c7` |
| `request_v33` | `klt-sim-5b3ae5b3700b` | `klt-sim-869d44202391` |
| `request_v36` | `klt-sim-cc30635ec08c` | `klt-sim-d8cbda435a85` |

Every job records `runner_klt_version` = `client_klt_version`,
`runner_compatibility: match`, and the worker PDK variant `gf180mcuC`
(open_pdks `f6eeac7d…`) — the variant the 2026-10-14 campaign lacked.

**What it shows.** 81 delta rows (3 requests x 9 corners x the measurements
`ta`, `tb`, `fosc`), all `pass` with finite values on both legs, 81 of 81
comparisons checked and none skipped. `fosc` runs 39.36–71.78 MHz schematic
against 28.30–48.75 MHz extracted over the 27 points: the extracted
oscillator is **slower at every point, by 27.21 % to 32.34 % (mean
−29.97 %)** — the widest gap at `ff`/85 °C/3.0 V, the narrowest at
`ss`/−40 °C/3.6 V. That is the expected, honest outcome (issue #70's scope
note): the parasitic shift DR-0018 first recorded on an earlier GDS pair
persists on the current pair. Nothing was tuned to shrink it; re-centring
the design is separate work and not this item's.

**`pass` is not an accuracy verdict.** The requests declare no `limits` (the
ratified accuracy rows are post-trim percentages against a calibrated
reference, not per-corner limits), so `klt signoff` passed item 7 because
the report compared both legs, and `klt pex` passes every row that returned
a number. `met` there meant a post-layout re-simulation of the committed
layout existed and was pinned to it; it did not say any spec row passes
post-layout. The spec rows remain item 5's business (`check_failed`).

**`body_bias`, read from this report as the item requires:** `status:
"biased"`, `unbiased_device_count: 0`, `unbiased_nets: []`,
`unbiased_pmos_body_nets: []`. Every device body in the extracted netlist
had a DC bias path, so these post-layout numbers were measured on a properly
biased netlist and are comparable with the schematic leg. (The extracted
side also carries one substrate DC tie, `vsubs`, a 1e12 Ω shunt to ground.)
The grader surfaces the block verbatim (`citation.body_bias`) and does not
grade on it; `verify-report.py` does — `verify_post_layout_citation` fails
the build if the cited report's `body_bias` ever stops agreeing with this
paragraph.

**Other diagnostics in the report, stated plainly.**

- `pin_count_mismatch`, `pin_order_mismatch`, `flat_dut_mismatch` and
  `backend_failure` are `null` and `unfinished` is `[]`: both legs bound the
  same 11-pin positional testbench and every job finished.
- `model_mismatch` (`kind: model_set`): the schematic leg instantiates four
  local subcircuits (`rcosc_bias`, `rcosc_comparator`, `rcosc_comparator_p`,
  `rcosc_trim_bank`) and its timing cap as the PDK subcircuit
  `cap_mim_1f0fF` (`c_width=20u c_length=10u`); the flat extraction inlines
  that hierarchy (46 `nfet_03v3` and 39 `pfet_03v3` in the top cell) and
  instantiates the same drawn plate as `cap_mim_1f0_m4m5_noshield`
  (`c_length=20U c_width=10U`, the same area and perimeter), the deck's
  device class for it. The hierarchy half is the false-positive shape
  `klt pex` documents for a hierarchical schematic against a flat
  extraction (its remedy, `--flatten-schematic`, was not used); the cap half
  is two PDK names for one drawn device, and the report does not say
  whether the two subcircuits are electrically identical — so part of the
  delta may be device representation, not wiring parasitics. Reported, never
  graded: it does not change `status`.
- `instance_params_not_carried`: the extracted cards leave out the
  schematic's call-site `m`, `nf`, `nrd`, `nrs`, `sa`, `sb`, `sd` (fets) and
  `m` (poly resistors), which therefore sit at the PDK model's own defaults
  on the extracted leg. Part of the delta may be parameter default rather
  than parasitics — a disclosure `klt pex` reports and does not enforce.
- `extraction.parasitic_integrity`: 45 nets checked, no findings.
- The client-side PDK search read the `~/.ciel` install of `gf180mcuC`, the
  first of two installs (both recorded under `provenance.pdk`); the one it
  read is the runner image's open_pdks commit, so extraction and simulation
  used one PDK revision.

**Why the generator changed.** A first single-corner probe on the committed
inputs (`20261219T161451Z-klt-pex-probe`) returned `pin_order_mismatch`
with the extracted leg skipped: since klayout-tools#5255 the `--pins` order
is the extracted `.SUBCKT` header's order, so `--pins vdd,vss,clk,…` now
writes the schematic's own pin order, and the alphabetical wrapper
subcircuit `gen_requests.py` wrote as a workaround for klayout-tools#2890
became the thing that disagreed. `gen_requests.py` no longer writes a
wrapper: the schematic DUT is `pvt_tb.spice`'s unmodified `rcosc_top`
hierarchy and the testbench instantiates it with `pvt_tb.spice`'s own
`XXDUT` line. The corrected single-corner probe
(`20261219T162429Z-klt-pex-probe`, tt / 27 °C / 3.3 V) passes on both legs
and reproduces the campaign's value at that point exactly (52.784 MHz
schematic against 36.962 MHz extracted, −29.98 %).

**Why the simulation client is not the grader pin.** The batch runner
refuses a client whose `klt` major.minor differs from the published runner
image's; the image published for this run was `0.10.0`, so the run used a
`klayout-tools==0.10.0` client (the pinned-client remedy the refusal itself
names) while the grader stays at the pin declared in
`.github/workflows/signoff.yml`. The grader reads the report unchanged —
`schema_version: 2`, newer fields additive — and re-hashed all ten
schematic-side inputs `verified`. The klayout engine was pinned to
`0.30.13`, the version that build declares it was tested against: with it
`provenance.klayout_version_mismatch` is `false`, and the extraction is
byte-identical to the probe's run on the default-resolved engine
(`netlist_sha256` `db4f3511…` in both reports). The build-skew marker the
grader attaches to a report from another build is report-only. No tool
friction was filed for this run: the pin-order check did its job.

**History.** Before this report the post-layout re-verification of record
was the custom-harness campaign
`sim/pvt-postlayout/results/20260923T152954Z/` — a real `klt extract
--parasitics` run (`rcosc_top.pex.extract.json`, klt 0.4.0) on the GDS of
its day (`8cd7c47a…`; the layout has since been rebuilt for DR-0056, so that
extraction no longer matches item 2's pin), re-simulated by
`pex_pvt_sweep.py` over the same 27-point subset at `0xA3` (oscillator
−18.78 % to −36.86 % slower than schematic at every point, mean −25.65 % —
DR-0018). Earlier runs for earlier GDS pairs remain committed as the respin
sequence's evidence (historical, superseded: DR-0013's `20260921T164434Z`;
historical, superseded: DR-0015's `20260922T004322Z`). Both the plain and
the parasitic extraction of that run report **no unbiased PMOS body nets**
(`unbiased_pmos_body_nets: []`). That harness remains the broader
post-layout evidence — per-corner trim calibration and guardrails, which
the `klt pex` report does not do — but no such run exists yet for the
current GDS pair.

The 2026-10-14 batch attempt (`20261014T1000Z-klt-pex-batch`, diagnostic
only, not cited) produced no measurement: its job report records
`runner_klt_version` and `client_klt_version` agreeing, but the runner image
of the day carried `gf180mcuD` only and every corner failed with
`no supported-layout PDK install providing variant 'gf180mcuC' was found`
(klayout-tools#3251). Its 81 rows are `error`; the cause was read from a
`klt sim` re-run of one schematic-leg request (job `klt-sim-f1b20c55cce8`).
An earlier single-corner local probe (`20261008T220500Z/klt-pex-probe/`,
tt / 27 °C / 3.3 V at `0xA3`, on the pre-DR-0056 GDS) first showed the flow
working end to end (48.206 MHz schematic against 35.961 MHz extracted,
−25.40 %); it is not cited — one corner is not the campaign — and its
testbench carried an absolute include path.

**What this report does and does not cover.** It re-simulates one frequency
figure (`fosc`, with its two edge times) at one trim code on the schematic
and on the lumped-RC extracted netlist, with coupling limited to vertical
overlap (the report's `extraction.model` block). It does not cover the trim
range or resolution, the post-trim accuracy rows, Iq, or startup.

### met — item 9 (Testbenches shipped): `signoff/testbench-envelope.json` → `signoff/testbench-inventory.md`

The inventory lists every measured figure the top-level `README.md` and the
characterization report currently quote. Each figure is tied to the
committed run it comes from, the bench that produced it, the bench's
cold-start command (`sim/pvt/run-pvt-sweep.sh`, `sim/pvt/delay_probe.py`
(no wrapper script), `sim/iq/run-iq-sweep.sh`,
`sim/pvt-postlayout/run-pex-pvt-sweep.sh`, `design/run-smoke-test.sh`), the
run's git sha and dirty flag, and the PDK identity the run recorded. It
also names the ratified rows with no claimed measurement (runtime
discipline, startup time) so their absence is visible rather than
implied.

**PDK identity is disclosed, not repaired.** Every pre-layout PVT
campaign and both delay-probe runs record only the family name
(`gf180mcuC`) and an install path, with no PDK revision. The cited Iq
run's `manifest.json` records only the install path; the family name
appears only in its generated README. The smoke-test log records no PDK
identity at all. Only the post-layout runs' `klt extract` envelopes record
an open_pdks commit, and they were not all on one revision. Per run
(historical except where noted): the first run
`sim/pvt-postlayout/results/20260907T131703Z` (historical) records `c6d73a35…`;
`sim/pvt-postlayout/results/20260921T164434Z` (historical) and
`sim/pvt-postlayout/results/20260922T004322Z` (historical) record `f6eeac7d…`;
the current run `20260923T152954Z` and the `20261008T220500Z` single-corner
`klt pex` probe record `c6d73a35…`. (This section previously said the
post-layout extraction pins `c6d73a35…` for the current run only; the
per-run commits above are what each run's `klt extract` envelope records.) Historical revisions
that were not recorded stay unknown. **For new runs the gap is closed
(issue #65):** the three campaign drivers write `pdk_revision` (an open_pdks
commit with its source, or `"unknown"` plus a reason) via the shared
`sim/pdk_provenance.py`, and no absolute install path. Every committed
campaign above predates this and keeps its disclosed limitation; none was
rewritten.

### met — item 10 (Repo hygiene): `signoff/repo-hygiene-envelope.json` → `.github/workflows/signoff.yml`

Bound to the CI workflow that keeps the evidence formats valid: it re-grades
this manifest and re-verifies every pin on each push and pull request. The
envelope's summary records the rest of the audit: the top-level `README.md`
states what the block is, carries the ratified spec table with its basis
citations, and documents evidence reproduction, and `LICENSE` (Apache-2.0)
is committed. Only the workflow's bytes are bound. **Any edit to the
workflow, including moving the grader pin, must refresh this envelope,
its manifest pin and the report together**, or CI fails on its own
workflow.

## Freshness and the refresh contract

Every `content_hash` pin in the manifest names the **current bytes** of a
committed artifact, and `verify-report.py` proves it: manifest pin == the
cited envelope's recorded hash == the artifact's sha256 today. For the
artifact-bound items (1, 2, 9, 10) it also checks the envelope's `t1_item`
and `provenance.input.path`, that the fresh grade carries
`artifact_binding.input_verified: true`, and that every path the two
inventories list exists. When item 7 is cited (it is withdrawn since issue
#677), its `klt pex` report is pinned by its layout's sha256 the same way, and `verify_post_layout_citation` additionally holds it
to its content: the committed requests, testbenches and schematic DUT, the
whole corner subset compared on both legs by clean batch jobs, a biased
extraction, and a fresh grade whose re-hashed inputs are all `verified`.
The
klt-0.4.0-era LVS envelope is the one citation without a manifest pin, and
its two inputs are re-hashed against its own recorded digests instead. Write
the pins from what the evidence actually records — never by hand from hope.

After changing any cited artifact or any cited envelope:

1. regenerate the evidence the documented way (`sim/` campaigns append a new
   timestamped results directory; `layout/run_checks.sh` regenerates
   `layout/reports/` wholesale);
2. update the affected manifest pins (and, if a new citation kind is added,
   the artifact table at the top of `verify-report.py`) from the regenerated
   envelopes' `provenance` blocks. For the four hand-written bound envelopes
   (items 1, 2, 9, 10) that means: re-audit the changed artifact (an
   inventory edit is an audit change, not a formality), write its new
   sha256 into the envelope's `provenance.input.content_hash`, and pin the
   same value in the manifest;
3. re-grade and commit `signoff-report.json` with the exact command above;
4. run `python3 signoff/verify-report.py` — it fails until 1–3 are all true
   together, including in CI.

Provenance-hygiene note: the tier doc's "repo-relative paths only" rule binds
writers *from now on*; the committed layout/sim envelopes predate this
manifest and record the absolute paths of the worktrees they were generated
in. They are not rewritten — rewriting evidence records destroys their
verifiability, which is the point of publishing them. This directory's own
artifacts (manifest, envelopes, report) contain no machine or author
identifiers: paths are repo-relative throughout.

## Doc citation currency

`python3 signoff/verify-doc-citations.py` (stdlib only, no PDK; CI:
`.github/workflows/doc-citations.yml`, a sibling of `signoff.yml` because that
workflow is a hashed artifact) keeps prose from rotting against `sim/`:

1. **Existence, every tracked `*.md`** (evidence trees excluded): each cited
   `sim/<bench>/{results,corners}/<ts>` (full, `../../sim/...`, shortened
   `pvt/results/<ts>`, or a bare `<ts>` resolved against the nearest bench
   mention on its line, else its paragraph) must be a real directory.
2. **Currency, only the strict docs** listed in `citations.json`
   (`README.md`, this file, the characterization report): a cite must name the
   bench's `current` run or a listed `probes` entry. "Current" is declared in
   `citations.json`, not derived, because probe dirs sit beside campaigns in
   the same tree. The script also fails if a newer dir holding `manifest.json`
   or `summary.md` exists that is neither, so landing a campaign forces the
   sidecar (and the strict docs) to be revisited in the same PR.

**Marker convention.** A strict-doc line that deliberately cites a non-current
run passes only if the same line contains `superseded`, `historical` or
`(was ...)`, or the line sits under a heading containing `Historical`. Do not
add markers to hide a stale claim; a marker states that the cite is
intentionally retrospective. Other docs (`design/README.md`, `sim/README.md`,
decision records) are narrative and are checked for existence only.

## Pin restatements

`python3 -I signoff/verify-pin-restatements.py` (stdlib only, no PDK; CI:
`.github/workflows/doc-citations.yml`) keeps prose from restating the klt
pin values. The declarations are the single source of pin identity —
`KLT_VERSION_EXPECTED` / `KLAYOUT_VERSION_EXPECTED` and the `ERC_KLT` line in
`layout/run_checks.sh`, the grader install line in
`.github/workflows/signoff.yml`, `KLT_NETLIST_VERSION_EXPECTED` in
`design/regen-netlist.sh`, and — since issue #656 — the LEF abstract's
`LEF_KLT_VERSION` in `layout/views/lef-abstract.sh`
— and the guard reads them at run time. Any version mention in klt context
in tracked prose (or in the comments of the three pin-owning scripts) fails
unless `signoff/pin-restatements.json` exempts it with a reason; a mention
naming a value no declaration pins fails as a stale restatement. Dated
history, report quotations and provenance statements are the legitimate
classes and live in the sidecar; the canonical statement this file keeps
("The grader pin is load-bearing") and its install lines are exempt too.
When prose names a pin, point at the declaration instead of repeating its
value — the convention issues #363/#364 established and this guard enforces
(issue #408).
