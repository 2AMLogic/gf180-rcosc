# Work Log

Chronological record of merged pull requests and closed issues, maintained by the Loom Guide role. Newest activity appears first.

## Archives

- [2026-10](work_log/WORK_LOG_2026-10.md)
- [2026-09](work_log/WORK_LOG_2026-09.md)

## Entries

### 2026-12-30

- **PR #725**: Require ERC provenance during layout regeneration
- **PR #723**: Share the startup ramp deck and remove the row 8 generator import
- **PR #724**: refactor(sim): drop waveform generator import from trim-interface
- **Issue #696** (closed): Remove the provenance-free ERC fallback from layout regeneration
- **Issue #715** (closed): Share the startup ramp deck and remove the row 8 generator import
- **Issue #719** (closed): Remove the waveform generator import from trim-interface

### 2026-12-29

- **PR #720**: sim(pvt-postlayout): record refused attempts at the missing item-7 PEX leg
- **PR #721**: chore(loom): resync installed Loom to v0.20.203
- **PR #718**: sim(pvt-postlayout): record the partly submitted item-7 PEX campaign (#693)
- **PR #642**: feat(row4): measure the DR-0032 calibration trace on the drawn ladder
- **PR #639**: feat(row4): draw the DR-0023 ladder at 0.70x and measure row 4 on its extraction
- **PR #716**: chore(loom): resync installed Loom to v0.20.200
- **Issue #633** (closed): Measure row 4 on a physically resized DR-0023 ladder
- **Issue #640** (closed): Measure the DR-0032 calibration trace for the drawn ladder in PR #639

### 2026-12-28

- **PR #714**: chore(loom): resync installed Loom to v0.20.199
- **PR #712**: chore(loom): resync installed Loom to v0.20.196

### 2026-12-27

- **PR #711**: sim: measure rows 1-4 on the as-drawn high-sheet resistors (issue #676)
- **PR #709**: chore(loom): resync installed Loom to v0.20.192
- **PR #708**: Single-source LEF generation report verdicts in check_lef.py
- **Issue #676** (closed): layout: high-sheet poly resistor marker, SAB and Pplus geometry violates PDK rules
- **Issue #707** (closed): Single-source LEF generation report verdicts in check_lef.py

### 2026-12-26

- **PR #705**: chore(loom): resync installed Loom to v0.20.187
- **PR #704**: trim-dense: reuse the verified manifest and DUT hashes in the dense-trim preflight
- **PR #703**: Post-layout trim sweep on the current extraction; item-7 PVT rerun refused by the fleet (part of #693)
- **PR #700**: refactor(sim): reuse harness.bench.fosc_meas in five ta/tb request generators
- **PR #701**: Remove eight unread module-level constants
- **PR #697**: fix(supply-em): generate tap-Iq requests from the extraction the tap map pins (issue #695)
- **PR #699**: chore(loom): resync installed Loom to v0.20.186
- **PR #690**: layout: draw MOS implants, body taps and a substrate tie (post-layout sim still owed)
- **PR #692**: layout: fix high-sheet resistor marker, SAB and Pplus geometry (#676)
- **PR #689**: layout: fix MOSFET gate end cap, contact-to-gate and gate-pad space (post-layout sims still owed)
- **PR #694**: fix(layout): widen the MiM Metal5 jumper to the top-metal minimum and guard it
- **Issue #702** (closed): Reuse the verified manifest and DUT hashes in dense-trim preflight
- **Issue #698** (closed): Reuse the shared frequency measurement in five ta/tb request generators
- **Issue #688** (closed): Remove eight unread module-level constants from design/, signoff/ and sim/ scripts
- **Issue #695** (closed): Supply-EM request generation defaults to an extraction older than its tap map
- **Issue #674** (closed): layout: MOSFETs have no Nplus/Pplus implant, taps have no Nplus extension, and there is no substrate tap
- **Issue #678** (closed): layout: MiM Metal5 jumper is narrower than the minimum top-metal width

### 2026-12-25

- **PR #691**: fix(layout): snap every cell to the 0.005 um manufacturing grid and guard it
- **PR #685**: chore(loom): resync installed Loom to v0.20.184
- **PR #687**: refactor: remove uncalled tap_ids and seven unread parameters from sim/ scripts
- **PR #686**: signoff: item 3 is unmet; cite the PDK-deck DRC report (8 of 11)
- **PR #683**: refactor: remove inert fit scaffolding and unread locals from sim/discipline models
- **PR #680**: layout: PDK and current curated DRC cross-check of rcosc_top (not clean)
- **Issue #677** (closed): layout: 4820 off-grid vertex markers from off-grid placements, routing and resistor lengths
- **Issue #682** (closed): Remove the uncalled tap_ids function and seven unread parameters from sim/ scripts
- **Issue #679** (closed): signoff: item 3 is graded met from a deck that cannot see the known DRC defects
- **Issue #681** (closed): Remove inert fit scaffolding and unread locals from sim/discipline models
- **Issue #672** (closed): Run the PDK's native DRC deck and a current curated deck on rcosc_top and classify the findings

### 2026-12-24

- **PR #671**: refactor: remove nine unreferenced module-level names from sim/ scripts
- **PR #670**: feat: measure the last 18 supply-tap cells as one batch job; the ladder tap and its return are over their 85 C via limit at trim 0xFF
- **PR #668**: refactor: remove unused imports and dead local bindings from sim/ campaign scripts
- **PR #666**: fix: trace a riser's Via2 cuts as one tap and rate a via by its cut count
- **Issue #669** (closed): Remove nine unreferenced module-level functions and constants from sim/ scripts
- **Issue #667** (closed): Remove unused imports and dead local bindings from sim/ campaign scripts
- **Issue #662** (closed): sim/supply-em: the tap tracer refuses a stacked Via2 and the report rates any via as one cut
- **PR #664**: feat: run the refused trim codes of the supply-tap set; the pin Via2 crosses at 0xE0, the 0xFF verdict stays open
- **PR #663**: chore(loom): resync installed Loom to v0.20.176
- **PR #661**: feat: trace the supply taps of rcosc_top and rate their currents
- **PR #659**: feat: add a generated LEF abstract of rcosc_top with its checker
- **Issue #656** (closed): rcosc_top: a LEF abstract and pin geometry for placing the oscillator in a chip

### 2026-12-23

- **PR #645**: Bump Repo Skills 0.29.20 -> 0.29.29

### 2026-12-22

- **PR #653**: refactor: build the calibrated-Iq code search from the shared builder
- **PR #651**: refactor: share the row 4 stage supply-span report
- **PR #650**: refactor: share the startup measurement request across benches
- **Issue #652** (closed): Build the calibrated-Iq trim-code search from the shared calibration builder
- **Issue #649** (closed): Reuse the w25r75 supply-span calculation in the layout-gap stage report
- **Issue #647** (closed): Share the startup request definition across the schematic, extracted and row 8 benches
- **PR #646**: chore(loom): resync installed Loom to v0.20.165
- **PR #643**: chore(loom): resync installed Loom to v0.20.164

### 2026-12-21

- **PR #638**: fix(sim): calibrated-Iq run.sh reuses run-lever.sh and run-ctl.sh
- **Issue #636** (closed): Reduce sim/row4-calibrated-iq/run.sh to gen.py + run-lever.sh + run-ctl.sh: its own submit loops kept a shard size klt refuses
- **PR #632**: docs: refresh the roadmap to 2026-12-21
- **Issue #204** (closed): Keep the layout geometry pin at klt 0.4.0 and decouple netlisting and ERC from it

### 2026-12-19

- **PR #630**: feat(signoff): cite a klt pex post-layout report for T1 item 7
- **Issue #70** (closed): Item 7: produce a grader-readable klt pex report for the current rcosc_top layout

### 2026-12-17

- **PR #627**: Bump Repo Skills 0.27.8 -> 0.29.20
- **PR #628**: refactor(sim): derive control deck .lib lines from shared settings
- **Issue #626** (closed): Derive calibrated-Iq control deck model directives from shared PDK settings

### 2026-12-16

- **PR #624**: chore(loom): resync installed Loom to v0.20.144
- **PR #623**: chore(loom): resync installed Loom to v0.20.136

### 2026-12-13

- **PR #622**: chore(loom): resync installed Loom to v0.20.125

### 2026-12-10

- **PR #618**: docs: remove foreign records from the oscillator work log
- **PR #617**: feat(row4): land the w2.5r20 trim bank and document the P3 model's 4.43 pt ss span (DR-0056)
- **PR #613**: feat(row4): own-layout bank candidate search; w2.5r20 clears ss span (4.43 pt), gap attributed (DR-0055)
- **PR #601**: feat: land the adopted w2.5r75 trim bank in schematic, netlist and layout; on the rebuilt extraction the ss span is 5.37 pt (row 4 open)
- **Issue #616** (closed): WORK_LOG.md's older history records another repository's PRs and issues
- **Issue #612** (closed): Row 4: search bank candidates measured on their own rebuilt layout (ss span <= 4.9 pt)
- **Issue #337** (closed): Measure running Iq at per-die calibrated codes for w3r65 and w2.5r75 before row 4 adoption

### 2026-12-08

- **PR #610**: sim+spec(row4-iq): tail W x0.80 clears ff hot/high-V 500 uA at calibrated codes on w2.5r75; x0.85 leaves 3 cells (DR-0053)
- **Issue #594** (closed): ff hot/high-V Iq exceeds 500 uA at baseline (374 of 4500 control cells): design finding
- **PR #608**: chore(loom): resync installed Loom to v0.20.112

### 2026-12-07

- **PR #606**: chore(loom): resync installed Loom to v0.20.108
- **PR #605**: fix(sim): make Monte Carlo grader report lookup status explicit
- **PR #604**: refactor(sim): build the running-Iq requests directly instead of rewriting calibration requests
- **PR #603**: fix: accept the Guide's first-line snapshot stamp in plan-region guard
- **PR #602**: refactor(sim): pass the item 5 DUT and calibration code explicitly instead of rewriting module globals
- **PR #600**: chore(loom): resync installed Loom to v0.20.103
- **PR #593**: chore(loom): resync installed Loom to v0.20.101
- **PR #449**: sim: matched-die calibrated-code Iq for w3r65/w2.5r75 - 0 of 1500 dice at 0xFF; graded at calibrated codes, w2.5r75 adopted, ff failure open in #594 (DR-0052)
- **Issue #599** (closed): Build running-Iq requests directly without rewriting calibration requests
- **Issue #598** (closed): Pass item 5 campaign inputs explicitly
- **Issue #597** (closed): Plan-region guard rejects the Guide's generated-at stamp and blocks docs PRs
- **Issue #595** (closed): Make Monte Carlo grading report lookup explicit

### 2026-12-05

- **PR #590**: chore(loom): resync installed Loom to v0.20.92

### 2026-12-04

- **PR #589**: Install Repo Skills 0.27.8
- **Issue #585** (closed): Use one running-Iq report reader for both sides of the row-4 variant comparison
- **PR #587**: refactor: share the row-4 running-Iq report reader
- **Issue #584** (closed): Share the vdd filename tag helper across sim generators
- **PR #586**: refactor(sim): share VDD filename tags across request generators
- **PR #583**: fix(sim): preserve the row-5 screen trim code across imports
- **Issue #581** (closed): Pass the row-5 trim code explicitly and share the screen writer
- **PR #580**: refactor: share the 20-cycle oscillator frequency measurement
- **PR #579**: chore(loom): resync installed Loom to v0.20.87
- **Issue #578** (closed): Share the 20-cycle frequency measurement across six simulation generators
- **PR #575**: chore(loom): resync installed Loom to v0.20.86
- **PR #574**: refactor(sim): share the running-Iq integrator and charge measurements in harness.bench
- **Issue #573** (closed): Share the total running-Iq integrator across three simulation generators

### 2026-12-03

- **PR #571**: chore(loom): resync installed Loom to v0.20.84

### 2026-12-02

- **Issue #555** (closed): Shrink waveform fixtures for startup provenance and overwrite tests
- **PR #556**: test(sim): shrink startup-settled provenance fixtures to one 96-sample report
- **Issue #551** (closed): Consolidate duplicated klt sim report loading and waveform artifact resolution into sim/evidence_common.py
- **PR #552**: refactor(sim): single-source klt sim report reading in evidence_common
- **Issue #548** (closed): Share the per-die ngspice trim-calibration control builder between sim/mc-groundwork/gen_bench.py and sim/mc/gen_campaign.py
- **PR #549**: refactor: share the per-die trim-calibration .control builder

### 2026-12-01

- **PR #541**: chore(loom): resync installed Loom to v0.20.59

### 2026-11-30

- **Issue #542** (closed): Consolidate duplicated klt sim request skeleton across sim generators
- **PR #543**: refactor(sim): build the klt sim request envelope once in sim/_request_builder.py
- **Issue #538** (closed): Dedupe synthetic report/waveform test helpers across sim harnesses
- **PR #540**: refactor: consolidate synthetic report/waveform fixture builders into sim/_synthetic.py
- **Issue #536** (closed): signoff/verify-work-plan-region.py ALLOWED_SUFFIXES rejects *(held)* emitted by resynced guide.md
- **PR #537**: fix: accept renderer-emitted *(held)* suffixes in plan-region guard
- **Issue #531** (closed): Consolidate duplicated SPICE bench boilerplate and probed_dut across sim generators
- **PR #535**: refactor: share bench header, DC trim sources, and probe taps
- **Issue #533** (closed): Remove dr0044_table.py: hand-copied DR-0044 Iq table duplicates committed table.md
- **PR #534**: refactor: parse DR-0044 Iq table from committed table.md
- **Issue #529** (closed): Consolidate duplicated schematic rcosc_top DUT slicing from pvt_tb.spice into sim/pvt/pvt_sweep.py
- **PR #532**: refactor(sim): define the schematic rcosc_top DUT slicer once in pvt_sweep for every generator
- **Issue #527** (closed): Finish #526: trim-dense MODELS/sections and the manifest process_library_mapping "extra" literal
- **PR #530**: refactor(sim): consolidate the manifest extra section and trim-dense's models/sections into pvt_sweep
- **Issue #526** (closed): Consolidate duplicated PDK models/process-corner literals across sim request generators
- **PR #528**: refactor(sim): define PDK_MODELS / process_sections once in pvt_sweep for every request generator
- **Issue #523** (closed): Parameterize row-4/5/8 base request generators to eliminate global monkey-patching and duplicated CLI loops
- **PR #525**: refactor: parameterize row-4/5/8 request generators, drop global monkey-patching
- **Issue #521** (closed): Remove duplicate sha256 helpers superseded by sim/evidence_common.py
- **PR #524**: refactor: replace local sha256 helper copies with evidence_common
- **Issue #522** (closed): Fold the remaining two sim/ subprocess guards (temperature, trim-dense) into sim/conftest.py
- **Issue #519** (closed): Consolidate six duplicated no_sim offline-guard fixtures into one shared conftest
- **PR #520**: refactor: consolidate six per-suite no_sim offline guards into sim/conftest.py
- **Issue #516** (closed): Share the single-point PVT measurement and retry loop between pvt_sweep.py and pex_pvt_sweep.py
- **PR #518**: refactor: share the PVT single-point loop across sweep drivers
- **Issue #515** (closed): Unify all four channel-routed leaf cell builders in layout/build_cells.py
- **PR #517**: refactor: unify channel-routed leaf cell builders in build_cells.py
- **Issue #513** (closed): Share the row-2 bench writer between gen_screen.py and gen_full.py
- **PR #514**: refactor: extract shared write_bench helper for row2-trimsize CLIs
- **PR #510**: chore: resync installed Loom surfaces

### 2026-11-26

- **PR #506**: refactor(sim): import solve_ls from fit_weights in analyze_screen
- **PR #507**: fix: compare untrimmed PVT process spread against its signed limits
- **PR #503**: fix: accept a pre-created empty bench directory in the row-2 generators
- **PR #501**: fix(sim): publish row2-trimsize member reports atomically in run_group
- **PR #497**: fix: batch row2-trimsize requests per (variant, corner) directory
- **PR #496**: docs: correct the trim screen ranges and per-code step claim in DR-0048
- **PR #502**: refactor: derive cell inventory in build_cells.py from the builder table
- **Issue #505** (closed): Reuse the dense trim-fit solver in the sparse row-2 screen
- **Issue #504** (closed): Compare untrimmed PVT process spread directly with its signed limits
- **Issue #500** (closed): Share the row-2 bench directory check so both generators accept an empty output directory
- **Issue #498** (closed): A partial tagged-report write makes the row-2 runner skip a completed job on resume
- **Issue #482** (closed): sim/row2-trimsize/run_set.py: make the batch-set cross-wiring guard structural, not procedural
- **Issue #483** (closed): DR-0048: two scope-inconsistent prose figures in the screen failure-mode list (measured)
- **Issue #499** (closed): Derive layout cell order and parser inputs from the builder table

### 2026-11-25

- **PR #473**: sim(row2-trimsize): row-2 trim-bank sizing screen is negative at every corner; DR-0048 names the thermometer upper bank as next option
- **Issue #460** (closed): Row 2: name a trim-bank sizing that meets 0.314 %/code with monotonic carries (simulation only, bounded screen)

### 2026-11-24

- **PR #466**: signoff: anchor plan-region suffix check to the end-of-line run
- **Issue #452** (closed): Plan-region guard: anchor the tag suffix match to end-of-line so an issue title cannot false-positive
- **PR #491**: sim: route row4/discipline path-based imports through _module_loader
- **PR #489**: sim: drive row4-iq-variant through row4-w3r65 main(); share decimal w<K>r<P> sizing in row4-nonron
- **PR #486**: feat(sim): seeded-defect negative controls per row set and fine-timing sensitivity pilot
- **Issue #490** (closed): sim: route the row4 generators' path-based imports through sim/_module_loader.py
- **Issue #487** (closed): Call the row-4 generator directly and share its trim-bank sizing rule
- **Issue #461** (closed): T1 item 6: define and prove a known-bad negative control per statistical row set (rows 2, 4, 5 x tt/ff/ss); the 3x-inflated control is detected in 2 of 12 cells

### 2026-11-23

- **PR #485**: docs(spec): annotate explicit amendments in the decision-record index
- **Issue #476** (closed): Decision-record index annotates 'supersedes' but not 'amends': DR-0023's row omits DR-0029's calibration re-centring
- **PR #481**: Match the exact rcosc_top subcircuit name in the post-layout driver
- **Issue #480** (closed): Share one exact rcosc_top header lookup in the post-layout driver
- **PR #478**: docs: add decision-record index rule to TEMPLATE.md and CLAUDE.md
- **PR #477**: fix: clean up temp dirs in decision-record index test fixtures
- **PR #468**: sim(row8): comparator-H tail x0.85 clears 500 uA at calibrated codes; DR-0050 records the screen (0xFF basis fails)
- **Issue #475** (closed): TEMPLATE.md does not tell record authors to add the spec/README.md index row, now a CI gate
- **Issue #474** (closed): signoff/test_verify_decision_record_index.py leaks temp dirs: bare mkdtemp with no cleanup
- **Issue #458** (closed): Row 8: screen the DR-0046 comparator-H current lever for running Iq < 500 uA at the ff corners (simulation only)

### 2026-11-22

- **PR #472**: fix(sim): fail trim-dense campaigns whose reports lack an identifiable engine_version
- **PR #471**: docs(spec): backfill the decision-record index and guard it against drift
- **PR #465**: sim: commit dense 256-code trim analysis and row-2 step/monotonicity decision record
- **Issue #470** (closed): trim-dense analyze.py: a report with no environment.engine_version is invisible to the mixed-version gate
- **Issue #469** (closed): spec/README.md decision-record index is 19 records behind spec/decision-records/
- **Issue #459** (closed): Row 2: commit the dense 256-code trim analysis and write the verdict decision record (finish what #87 left open)

### 2026-11-21

- **Issue #462** (closed): Share the trim-code bisection between schematic and post-layout calibration
- **PR #464**: refactor(sim): share the trim-code bisection between schematic and post-layout calibration

### 2026-11-20

- **Issue #451** (closed): gitignore gap: daemon-owned .loom/account-ranking.* false-positives check-main-clean
- **PR #455**: gitignore: ignore .loom/account-ranking.* token-pool ranking files
- **Issue #453** (closed): Read trim-bank LVS resistor terminals from the parsed netlist
- **PR #454**: fix: derive trim-bank LVS resistor terminals from parsed netlist nodes
- **PR #450**: feat(signoff): plan-region guard for WORK_PLAN.md's generated region (#448)
- **Issue #448** (closed): Guard WORK_PLAN.md's generated region against hand-annotations the Guide renderer cannot emit

### 2026-11-19

- **PR #443**: docs: one 54-cell basis for DR-0047 Iq counts and the named re-centre baseline
- **Issue #441** (closed): DR-0047 / row4-iq-variant: two evidence-presentation corrections before the operator ruling
- **PR #440**: sim: row 4 variant search finds no bank variant clearing ss span without 0xFF Iq rise

### 2026-11-18

- **PR #436**: signoff: completeness check covers *.yml and *.yaml workflows
- **Issue #434** (closed): verify_workflow_concurrency()'s completeness check globs only *.yml; a .yaml workflow evades it
- **PR #432**: signoff: completeness-check REQUIRED_CHECK_WORKFLOWS against .github/workflows
- **Issue #431** (closed): REQUIRED_CHECK_WORKFLOWS is hand-maintained: an 8th workflow can join the ruleset with no merge_group assertion
- **PR #430**: signoff: assert merge_group trigger on all 7 required-check workflows
- **Issue #429** (closed): No check asserts the merge_group trigger survives in the 7 required-check workflows
- **Issue #426** (closed): Merge queue: add the merge_group trigger and adapt the PR-metadata gates
- **PR #428**: ci: report the required checks on merge_group commits (merge queue readiness)
- **Issue #425** (closed): Guide WORK_PLAN render diverges from render_plan_body(): invented *(held)* marker and operator-held issue leaked into Ready

### 2026-11-17

- **PR #421**: chore(loom): resync installed Loom to v0.19.1306

### 2026-11-16

- **PR #416**: feat(signoff): pin-restatement guard for klt pin values
- **Issue #408** (closed): Pin restatements are being refilled faster than they are drained: #348 added seven new ones while #363 was open
- **PR #413**: docs: drop stale 'current basis' claim and inline campaign list from design README
- **PR #411**: refactor: run recentre ngspice through shared run_ngspice_deck
- **PR #405**: docs: correct offline-suite fixture contract to admit read-only evidence replay
- **PR #403**: docs(layout): correct README cell set to five — counts and tree listing
- **Issue #409** (closed): design/README.md Non-goals preamble points at the #43 section as "the current basis"; the live PVT basis is DR-0017 (#57)
- **Issue #404** (closed): design/README.md: status block and the Non-goals pointer lag the current PVT basis (#57/DR-0017)
- **Issue #400** (closed): layout/README.md still says four GDS cells; run_checks.sh builds five
- **Issue #396** (closed): Doc accuracy: offline-suites.yml claims all fixtures are SYNTHETIC (3 sites) while 7 matrix entries replay committed sim/ evidence
- **Issue #381** (closed): sim/recentre/pexlib.py carries a fourth copy of the local ngspice-run contract that #361 did not consolidate
- **PR #406**: ci: gate build_cells.py output-neutrality in a dedicated workflow
- **PR #402**: docs(design): collapse four superseded PVT campaign sections into a history index
- **PR #401**: docs(proposal): date § 4 to its figures' commit, re-pin item 8 evidence
- **Issue #387** (closed): Suggestion: no automated gate enforces layout/build_cells.py output-neutrality
- **Issue #375** (closed): Chipalooza proposal dated-status note (AC 8 of #349) requires the characterization-envelope re-pin + pinned re-grade refresh contract
- **Issue #365** (closed): Collapse four superseded per-campaign PVT sections in design/README.md: a third copy of sim/README.md's run table and the DRs
- **PR #399**: sim(trim-dense): complete dense campaign, 1536/1536 batch jobs, reconcile slice 46 overlap
- **PR #398**: docs(signoff): drop stale klt pin version from workflow comment
- **PR #395**: fix(trim-dense): fail frozen-manifest gate closed on an unreadable manifest
- **PR #393**: fix(layout): verify netlist currency in the preflight so run_checks.sh runs end to end
- **PR #391**: refactor(sim): derive generator PROC tables from pvt_sweep.PROCESS_CORNERS
- **PR #389**: docs: add required --dut/--code flags to settled_report quickstart
- **PR #383**: docs: remove guard-confinement investigation report and harness
- **PR #382**: refactor: collapse the duplicated comparator cell builder into one shared helper
- **PR #364**: docs: stop restating klt pin values in signoff/ and layout/ READMEs
- **Issue #385** (closed): Consolidate hand-copied PROC corner tables in sim generators onto pvt_sweep.PROCESS_CORNERS
- **Issue #372** (closed): sim/startup-settled/README.md: the documented settled_report.py command omits the now-required --dut/--code
- **Issue #369** (closed): run_batch.py frozen-manifest gate fails open when manifest.json is present but unreadable
- **Issue #363** (closed): Stop restating the klt pin values in prose: six doc statements still name superseded pins as current
- **Issue #360** (closed): Collapse the duplicated comparator cell builder in layout/build_cells.py: 39 of 53 body lines identical, differences are pure parameter substitution
- **Issue #358** (closed): signoff.yml comment names klt 0.7.0 as the pinned grader; the install step pins 0.8.0
- **Issue #348** (closed): layout/run_checks.sh cannot run end to end: the 0.4.0 geometry pin lacks the klt netlist step it calls
- **Issue #310** (closed): Remove guard-confinement investigation docs: closed, unreferenced, upstream tooling
- **Issue #87** (closed): Dense 256-code freq-vs-code sweep and trim-bank monotonicity verdict (DR-0021 follow-ups a, b)

### 2026-11-15

- **PR #394**: sim(trim-dense): run slice 46, 14 sch_tt curve jobs on batch fleet (1326/1536)
- **PR #379**: refactor(sim): extract pex_pvt_sweep.py report/record helpers (#353)
- **Issue #397** (closed): signoff/README.md:411's `the grader pin` appositive still names 0.7.0 as the pin
- **Issue #353** (closed): Split pex_pvt_sweep.py's 585-line main() into the report/record helpers its sibling campaign drivers already have
- **PR #390**: sim/trim-dense: opt-in engine_version request pin and paired ngspice 46 vs 47 A/B (verdict: immaterial)
- **PR #388**: fix(layout): correct two stale ERC provenance claims in run_checks.sh comments
- **PR #386**: sim(trim-dense): run slice 45, 32 sch_tt curve jobs on batch fleet (1312/1536)
- **PR #384**: sim(trim-dense): run slice 44, 128 sch_ss curve jobs on batch fleet (1280/1536)
- **PR #380**: sim: one shared run_ngspice_deck helper for the local ngspice invocation
- **PR #376**: docs: refresh README status block and ladder to the graded and post-grade record
- **PR #374**: sim(trim-dense): run slice 43, 128 sch_ss curve jobs on batch fleet (1152/1536)
- **PR #373**: feat(sim): per-stage running-Iq attribution for row 8 (issue #347)
- **PR #366**: refactor(sim): consolidate run-writer idioms (results.csv block, dash closure, prologue, json header) onto evidence_common
- **Issue #378** (closed): Dense trim campaign is split across ngspice 46 and 47: analyze.py rejects the dataset and #87's verdict slice cannot close
- **Issue #371** (closed): layout/run_checks.sh's ERC_KLT comment says the committed ERC envelope is still the 2b1e55e5 build's output — it records 0.8.0
- **Issue #361** (closed): Collapse the triplicated local ngspice invocation in the PVT sweep drivers
- **Issue #359** (closed): Consolidate four duplicated run-writer idioms in sim/ onto evidence_common (#260)
- **Issue #349** (closed): README status block and maturity-ladder paragraph are stale: #66 is closed and items 5 and 6 have campaigns
- **Issue #347** (closed): Row 8: attribute running Iq over 500 uA at the ff corners by stage and name a candidate lever
- **PR #370**: sim: re-run row-9 startup bench on the L 0.7 um extraction at 0xA4 (63/63 pass)
- **PR #368**: sim: trim-dense slice 42 completes sch_ff curve; run_batch frozen-manifest gate
- **PR #362**: refactor: delete four zero-reference definitions from the cell generator and signoff suite
- **Issue #356** (closed): Remove dead device-partition constants in layout/build_cells.py: zero references, misleading in a well-grouping file
- **Issue #346** (closed): Re-run the startup bench (row 9) on the current netlist after the comparator-H L 0.7 um change

### 2026-11-14

- **PR #357**: chore: git-ignore per-corner .spiceinit under sim/
- **PR #355**: chore: drop package.json's dead scripts block, document the real test entry point
- **PR #354**: refactor(layout): drop never-read Placed/Port members from gen_lib
- **PR #350**: refactor(layout): collapse the trim bank's duplicate MOS reference-card writer
- **PR #345**: docs: roadmap as of 2026-11-13
- **PR #312**: sim(trim-dense): run slice 41, 42 more sch_ff curve jobs on batch fleet (948/1536)
- **Issue #351** (closed): Stop committing per-corner .spiceinit: 2324 tracked copies of 3 distinct 2-line configs
- **Issue #352** (closed): Remove package.json's dead scripts block: four exit-0 stubs and one missing-helper alias
- **Issue #344** (closed): Remove dead Placed/Port members from layout/gen_lib.py: x1_um, y1_um, bbox_um, Placed.name, Port.direction_deg
- **Issue #343** (closed): Remove _trim_mos_ref_card: duplicate of _mos_ref_card, verified output-neutral to merge

### 2026-11-13

- **PR #339**: sim: w3r65 bank candidate on the rebuilt-layout extraction clears ss span 4.68 pt, 0xFF running Iq +18..28 % (DR-0045)
- **PR #336**: sim: row-5 comparator-H L 0.7 um trim range and running Iq on the rebuilt-layout extraction (DR-0044)
- **Issue #321** (closed): Row 5: make comparator-H trip track supply to fix ff hot/low-V delay collapse

### 2026-11-12

- **PR #334**: sim: re-confirm comparator-H L 0.7 um on the rebuilt-layout extraction, ff hot/low-V +1.66 pt (DR-0043)
- **PR #333**: layout: rebuild comparator-H for mirror-load L 0.7 um, DRC clean and LVS match (DR-0042)
- **PR #332**: sim: row-5 L 0.7 um trim range and running Iq unchanged on schematic netlist (DR-0041)
- **PR #331**: sim: re-confirm comparator-H mirror-load L 0.7 um on the real schematic netlist
- **PR #330**: feat(design): comparator-H mirror-load L 0.7 um in schematic and netlists (DR-0039)
- **PR #328**: sim: row-5 comparator-H mirror-load L 0.7 um stage re-run clears ff hot/low-V; DR-0038
- **PR #326**: sim,spec: record comparator-H mirror-load L and tail current as the row-5 ff hot/low-V lever
- **PR #325**: sim(row4-nonron): ss supply span is the bank pass gates, not parasitic C; re-centred 3x-W candidate (DR-0037)
- **Issue #320** (closed): Row 4: isolate non-Ron ss supply dependence in trim-bank RC term and cut span >= 1.2 pt
- **PR #324**: sim,spec: record that comparator-H output inverter sizing does not cut the ff hot/low-V skew
- **PR #319**: sim,spec: bank pass-gate Ron confirmed as part of the ss RC term; 2x width lever refuted (DR-0034)
- **PR #318**: docs(spec): stage-level attribution of rows 4/5 on the DR-0028 netlist (DR-0033)
- **Issue #314** (closed): Rows 4/5: reduce ss supply span and ff hot/low-supply skew (Monte Carlo fails per-die basis)
- **PR #315**: feat(sim/mc): grade rows 4/5 by Monte Carlo on the DR-0028 netlist (DR-0032)
- **Issue #236** (closed): Item 6 Monte Carlo: ss row 4 supply span exceeds the ratified window, ff row 5 spread, and controls that do not discriminate

### 2026-11-11

- **PR #309**: sim(trim-dense): campaign slice 40, 42 more sch jobs on batch fleet (906/1536)
- **PR #308**: docs(signoff): cite DR-0020 fixed-trim ruling in row 10
- **Issue #287** (closed): signoff: drop stale 'awaits an operator ruling' on DR-0020 trim-code clause
- **Issue #82** (closed): Run startup-time PVT factorial on batch fleet and close row 10 (follow-up to #78/PR #80)
- **PR #307**: sim(trim-dense): run campaign slice 39 on batch fleet (jobs 823-864 of 1536)
- **PR #225**: feat(sim): simulated 63-point startup factorial (61/63 pass, pre-re-centre design) and DR-0020 ratified
- **PR #305**: refactor(layout): remove unused wire_l and wire_z helpers
- **Issue #304** (closed): Remove dead Composer.wire_l/wire_z from layout/gen_lib.py
- **PR #302**: sim(trim-dense): run campaign slice 38 on batch fleet (jobs 793-822 of 1536)
- **PR #301**: docs(spec): attribute rows 4/5 fixed-code failure to process offset (DR-0031)

### 2026-11-10

- **PR #300**: sim(trim-dense): run campaign slice 37 on batch fleet (jobs 757-792 of 1536)
- **PR #298**: sim(trim-dense): run campaign slice 36 on batch fleet (jobs 721-756 of 1536)
- **PR #237**: sim(mc): item-6 Monte Carlo campaign on the P3 netlist, graded with klt yield (rows 4 and 5 fail, controls incomplete)
- **PR #296**: sim(trim-dense): run campaign slice 35 on batch fleet (jobs 685-720 of 1536)
- **PR #295**: refactor(design): use klt netlist in regen-netlist.sh
- **PR #294**: sim(trim-dense): run campaign slice 34 on batch fleet (jobs 649-684 of 1536)
- **Issue #292** (closed): Simplify design/regen-netlist.sh: use klt netlist instead of raw xschem + hand-rolled PDK resolve
- **PR #291**: sim(trim-dense): run campaign slice 33 on batch fleet (jobs 625-648 of 1536)
- **PR #290**: sim(trim-dense): run campaign slice 32 on batch fleet (jobs 601-624 of 1536)
- **PR #289**: sim(trim-dense): run campaign slice 31 on batch fleet (jobs 589-600 of 1536)
- **PR #288**: sim(trim-dense): run campaign slice 30 on batch fleet (jobs 577-588 of 1536)
- **PR #286**: sim(trim-dense): run campaign slice 29 on batch fleet (jobs 565-576 of 1536)
- **PR #285**: sim(trim-dense): run campaign slice 28 on batch fleet (jobs 553-564 of 1536)
- **PR #284**: sim(trim-dense): run campaign slice 27 on batch fleet (jobs 542-552 of 1536)
- **PR #283**: sim(trim-dense): run campaign slice 26 on batch fleet (jobs 528-541 of 1536)
- **PR #281**: sim(trim-dense): run campaign slice 25 on batch fleet (jobs 512-527 of 1536)

### 2026-11-09

- **PR #279**: sim(trim-dense): run campaign slice 24 on batch fleet (jobs 496-511 of 1536)
- **PR #278**: sim(trim-dense): run campaign slice 23 on batch fleet (jobs 480-495 of 1536)
- **PR #277**: sim(trim-dense): run campaign slice 22 on batch fleet (jobs 464-479 of 1536)
- **PR #276**: sim(trim-dense): run campaign slice 21 on batch fleet (jobs 448-463 of 1536)
- **PR #275**: sim(trim-dense): run campaign slice 20 on batch fleet (jobs 434-447 of 1536)

### 2026-11-08

- **PR #273**: sim(trim-dense): run campaign slice 19 on batch fleet (jobs 418-433 of 1536)
- **PR #272**: sim(trim-dense): run campaign slice 18 on batch fleet (jobs 402-417 of 1536)
- **PR #271**: sim(trim-dense): run campaign slice 17 on batch fleet (jobs 386-401 of 1536)
- **PR #270**: sim(trim-dense): run campaign slice 16 on batch fleet (jobs 370-385 of 1536)
- **PR #269**: sim(trim-dense): run campaign slice 15 on batch fleet (jobs 354-369 of 1536)
- **PR #268**: sim(trim-dense): run campaign slice 14 on batch fleet (jobs 338-353 of 1536)

### 2026-11-07

- **PR #266**: sim(trim-dense): run campaign slice 13 on batch fleet (jobs 322-337 of 1536)
- **PR #265**: sim(trim-dense): run campaign slice 12 on batch fleet (321 of 1536 jobs)
- **PR #263**: refactor(sim): share sha256, evidence banner and new-run guard across drivers
- **PR #262**: sim(trim-dense): run campaign slice 11 on batch fleet (jobs 290-305 of 1536)
- **PR #261**: sim(trim-dense): run campaign slice 10 on batch fleet (jobs 262-289 of 1536)
- **PR #259**: sim(trim-dense): run campaign slice 9 on batch fleet (jobs 222-261 of 1536)
- **Issue #260** (closed): Consolidate duplicated sim helpers (sha256, synthetic-evidence banner, new-run guard) into one shared module
- **PR #257**: sim(trim-dense): run campaign slice 8 on batch fleet (jobs 204-221 of 1536)

### 2026-11-06

- **PR #255**: sim(trim-dense): run campaign slice 7 on batch fleet (jobs 164-203 of 1536)
- **PR #253**: sim(trim-dense): run campaign slice 6 on batch fleet (jobs 118-163 of 1536)
- **PR #252**: sim(trim-dense): run campaign slice 5 on batch fleet (jobs 77-116 of 1536)
- **PR #250**: sim(trim-dense): run campaign slice 4 on batch fleet (jobs 62-76 of 1536)
- **Issue #149** (closed): Guard refinement: worktree-write-confinement blocks sweep checkpoint bookkeeping
- **PR #249**: docs: guard write-confinement investigation report and repro harness
- **PR #248**: sim(trim-dense): run campaign slice 3 on batch fleet (jobs 42-61 of 1536)
- **PR #245**: sim(trim-dense): campaign slice 2, 40 more batch jobs (42/1536)
- **PR #242**: sim(trim-dense): freeze campaign manifest, validate batch driver on live fleet slice
- **PR #241**: sim(trim-dense): resumable batch driver for the dense trim campaign
- **PR #233**: sim(trim-dense): follow DUT pin order in prepare.py and record Step 0 batch gate
- **PR #240**: docs(item5): cite the 0xA4 -> 0xA5 step in ROWS row 2
- **PR #238**: sim(item5): re-centre calibration code to 0xA4 after the comparator-H fix (DR-0029)
- **PR #234**: fix(comparator): narrow the comparator-H output pull-down so a logic high is produced at fs / -40 C
- **PR #232**: sim(trim-transition): converge lsb_first bench and record nine-corner campaign
- **Issue #239** (closed): docs(item5): ROWS.md row 2 still says nominal LSB comes from the 0xA9 -> 0xAA step
- **Issue #235** (closed): Re-centre the calibration code after the comparator-H output-stage fix (row 1 fails at 0xA9)
- **Issue #229** (closed): Comparator-H output stage stalls oscillator at fs / -40 C, VDD >= 3.3 V (settled netlist)
- **Issue #103** (closed): Live trim-code transition bench: runt pulses and period excursions when code changes on a running oscillator
- **PR #230**: sim(startup): fs/-40 C no-oscillation is a real settled-netlist failure; settled startup bench run
- **PR #228**: sim(item5): run the 15-envelope corner campaign on the settled netlist; item 5 graded, still unmet
- **PR #226**: sim(trim-transition): record partial nine-corner batch run and DR-0025
- **PR #224**: feat(sim): measured 27-point clk waveform campaign, convergence check and DR-0025
- **PR #223**: sim(recentre): P3 27-point batch confirmation and range/accuracy grader
- **Issue #227** (closed): Investigate fs / -40 C / VDD >= 3.3 V no-oscillation on the settled netlist; run startup bench (row 9) on it
- **Issue #213** (closed): Physical clock pulse-width and jitter campaign (deferred from #91)
- **Issue #201** (closed): T1 item 5 (corner verification): run the sim/item5 klt sim requests on the settled sizing and cite them with the row set
- **Issue #66** (closed): design: re-centre the oscillator for extracted parasitics and size a trim range that covers them (T1 item 5; operator ruling 2026-10-08)

### 2026-11-05

- **PR #221**: docs: record failed nine-corner batch re-run on v10 runner
- **PR #219**: sim: record second batch attempt of the P3 27-point grid
- **PR #220**: docs(sim): record startup batch attempt on runner v10 (worker lacks gf180mcuC PDK)

### 2026-11-04

- **PR #217**: refactor: share git HEAD/dirty capture across sim drivers
- **Issue #216** (closed): Consolidate duplicated git-revision helpers across sim drivers (inconsistent provenance on failure)
- **PR #214**: docs: record failed batch preflight for waveform campaign
- **Issue #91** (closed): Characterize clk output pulse width and period jitter (unspecified quantities the discipline model assumes)

