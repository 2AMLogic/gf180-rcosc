# Work Log

Chronological record of merged pull requests and closed issues, maintained by the Loom Guide role. Newest activity appears first.

## Archives

- [2026-09](work_log/WORK_LOG_2026-09.md)

## Entries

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
- **PR #328**: sim: row-5 comparator-H mirror-load L 0.7 um stage re-run clears ff hot/low-V (+6.93 -> +1.65 pt); DR-0038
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
- **PR #307**: sim(trim-dense): run campaign slice 39 on batch fleet (jobs 823-864 of 1536)
- **PR #225**: feat(sim): simulated 63-point startup factorial (61/63 pass, pre-re-centre design) and DR-0020 ratified
- **PR #305**: refactor(layout): remove unused wire_l and wire_z helpers
- **Issue #304** (closed): Remove dead Composer.wire_l/wire_z from layout/gen_lib.py
- **PR #302**: sim(trim-dense): run campaign slice 38 on batch fleet (jobs 793-822 of 1536)
- **PR #301**: docs(spec): attribute rows 4/5 fixed-code failure to process offset (DR-0031)

### 2026-11-10

- **PR #300**: sim(trim-dense): run campaign slice 37 on batch fleet (jobs 757-792 of 1536)
- **PR #298**: sim(trim-dense): run campaign slice 36 on batch fleet (jobs 721-756 of 1536)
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
- **PR #249**: docs: guard write-confinement investigation report and repro harness
- **PR #248**: sim(trim-dense): run campaign slice 3 on batch fleet (jobs 42-61 of 1536)
- **PR #245**: sim(trim-dense): campaign slice 2, 40 more batch jobs (42/1536)
- **PR #242**: sim(trim-dense): freeze campaign manifest, validate batch driver on live fleet slice
- **PR #241**: sim(trim-dense): resumable batch driver for the dense trim campaign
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

### 2026-10-28

- **PR #237**: build: attest T1 items 1, 9 and 10 with klt --attest inventories and CI drift checks
- **PR #208**: docs: state graded T1 verdict and missed ratified rows in README status
- **Issue #207** (closed): T1 status: correct README status and maturity-ladder claim — graded 8/11, items 5/6/7 unmet, two ratified rows missed

### 2026-10-27

- **PR #235**: refactor: share stream-generator scaffolding in flow/_stream_gen.py
- **PR #233**: build: re-stamp LVS/STA evidence under klt 0.8.0, cite functional-verification for T1 item 5
- **PR #229**: build: pin signoff grader to klayout-tools 0.8.0 and regenerate tier report
- **PR #226**: refactor: share one load_module helper across flow scripts and tests
- **PR #222**: docs(sim): document generated inputs and cold-clone runnability of benches
- **PR #205**: chore: move signoff and ERC klt pins to 0.8.0
- **Issue #203** (closed): Bump klayout-tools pin 0.4.0, 0.7.0, 2b1e55e51bb8 → 0.8.0

### 2026-10-23

- **PR #197**: feat(sim): store new campaign evidence via klt artifact, commit only manifests
- **Issue #196** (closed): Adopt the common artifact store for sim evidence (manifests in git, bytes via klt artifact)
- **PR #214**: feat(sim): device-inclusive C_SN of the compact v2 array

### 2026-10-21

- **PR #183**: ci: fold five offline-suite workflows into offline-suites matrix
- **Issue #182** (closed): Consolidate five remaining offline-suite workflows into offline-suites.yml matrix

### 2026-10-20

- **PR #209**: feat: re-characterise C_SN, parasitics and leakage for the compact bitcell layouts
- **Issue #100** (closed): Decision: 2T bitcell is 2.4x larger than public sky130 6T SRAM cell; README density requirement unmet

### 2026-10-17

- **PR #215**: feat: add paired netlist/SDF identifier sanitizer and item 7 retry record
- **PR #191**: sim(mc-groundwork): record retried batch smoke as a second diagnostic
- **PR #189**: docs(signoff): record item-6 Monte Carlo groundwork status and open gaps
- **Issue #186** (closed): T1 item 6: wire the DR-0022 mismatch injector into the MC bench, prove a klt yield envelope end to end, and declare the statistical row set
- **PR #188**: feat(mc-groundwork): add --inject-mismatch flag to gen_bench
- **PR #187**: feat(sim): add item-5 corner request set, row map and offline check
- **Issue #185** (closed): T1 item 5: express the ratified spec rows as klt sim corner requests and declare the item-5 row set in the manifest
- **PR #199**: refactor: share anchor-mutant helpers across integration mutation scripts
- **PR #198**: refactor: share klt sim request skeleton across sim generators
- **PR #193**: refactor: share mutation-check harness across digital run_mutation.sh scripts
- **PR #186**: refactor(sim): share sha256 and decided() helpers via _evidence_common
- **Issue #197** (closed): Consolidate anchor-style mutant helpers left over after #191 (3 run_mutation scripts)
- **Issue #191** (closed): Consolidate duplicated mutation-harness loop across digital/*/run_mutation.sh
- **Issue #187** (closed): Consolidate 6 copies of the gzip-aware JSON report loader into _evidence_common

### 2026-10-16

- **PR #181**: sim: re-qualify sense-stage under open_pdks f6eeac7
- **PR #178**: docs(layout): re-qualify G5 layout and sign-off records under open_pdks f6eeac7
- **Issue #172** (closed): Re-verify G5 layout and sign-off evidence under open_pdks f6eeac7
- **Issue #170** (closed): Re-qualify G3 sense-path records under open_pdks f6eeac7

### 2026-10-15

- **PR #176**: docs(spec): DR-0024 free-running rcosc_top, no enable pin
- **Issue #131** (closed): Decision record: enable/standby interface for rcosc_top and the start event behind the Startup and Iq rows
- **PR #173**: docs(pdk): inventory reference records to re-qualify under open_pdks f6eeac7
- **Issue #175** (closed): docs(pdk): reconcile stamped-file counts in pdk-requalification-inventory.md
- **Issue #117** (closed): Isolation-gate sizing and offset study: stored-'1' sense input erodes at fs/27 C with the #114 column slice
- **Issue #114** (closed): Design the column periphery (precharge, write driver, column select) to replace ideal sources in the read/write studies

### 2026-10-14

- **PR #172**: Item 7: batch klt pex campaign attempt (blocked on fleet PDK variant)

### 2026-10-13

- **PR #132**: ci: reproduce routability-corpus fixtures with flow/corpus.sh (#129)
- **PR #155**: feat(leakage): geometry-matched access-device leakage at extracted AD/AS/PD/PS (#149)
- **Issue #149** (closed): Geometry-matched access-device leakage: re-measure with extracted AD/AS/PD/PS (testbench passes none)

### 2026-10-12

- **Issue #148** (closed): Auditor Capability Request: Python runtime for offline signoff validation

### 2026-10-11

- **PR #168**: test: offline negative fixtures for signoff artifact provenance and binding guards
- **Issue #165** (closed): Signoff: add offline negative fixtures for artifact provenance and binding guards
- **Issue #68** (closed): signoff docs: correct post-layout open_pdks revision disclosure and stale 'pinned grader' wording (follow-up to #67)
- **Issue #98** (closed): Prepare offline trim-code batch requests and step-analysis harness
- **Issue #150** (closed): Tests: cover unresolved recursive deletion and shared-stash guard denials
- **Issue #153** (closed): CI: preserve all started signoff checks while superseding pending runs
- **Issue #161** (closed): Guard decision: preserve installed-file write protection for unresolved scratch fixture copies
- **Issue #163** (closed): Signoff: reject duplicate item keys before comparing fresh and committed grades
- **PR #160**: test: add offline regression suite for guard scratch-protection denials
- **PR #162**: CI: preserve all started signoff checks while superseding pending runs
- **PR #164**: docs: correct per-run open_pdks record and ERC/grader wording (#68)
- **PR #166**: signoff: reject duplicate item keys before comparing grades
- **PR #167**: Offline dense trim-code batch request generator and step analyzer (#98)
- **PR #158**: design: re-centre the timing ladder for extracted parasitics, DR-0023 proposed (Part of #66)
- **PR #157**: refactor(sim): consolidate remaining importlib loaders onto _module_loader
- **Issue #155** (closed): Consolidate remaining importlib loaders in sim analyzers and tests onto _module_loader
- **PR #153**: feat(layout): pin the array generation toolchain and compare --check output with the committed 4x4
- **PR #151**: feat(digital): SPI-configured scheduler driving the phase sequencer (#146)
- **PR #150**: Array-context C_SN comparison and proposed retention-input decision (#89)
- **Issue #91** (closed): Committed 4x4 array GDS no longer reproduces from generate_array.sh with current klt (0.6.0 vs 0.7.0 geometry drift)
- **Issue #89** (closed): Array-context storage-node capacitance is 17-22% below the single-cell C_SN used by retention
- **Issue #157** (closed): Define the physical SPI crossing and reset architecture before controller synthesis
- **Issue #156** (closed): Guard telemetry: retain confinement for unresolved scratch writes

### 2026-10-10

- **PR #201**: verification: validate ConfigMem map and transaction input before functional verdicts (#200)
- **PR #194**: docs(flow): document gate-sim scripts and add script-to-evidence index
- **PR #192**: Gate verification: replay route diagnostics on the synthesized tile (#189)
- **PR #190**: feat(flow): enforce append-only on sim/ evidence ledgers at PR time (#183)
- **PR #185**: feat(sim): control-jump directional route diagnostic through frame programming (#181)
- **PR #182**: Pin-index experiment: registered regcasc case with one-register transition equivalence (#160)
- **PR #179**: feat(sim): LUT-input directional route diagnostic through frame programming (#176)
- **PR #175**: G5: LUT basis diagnostic, every truth-table address on every BEL through the generated tile (#172)
- **PR #174**: ci: select generated-tile differential replay on its RTL and helper dependencies
- **PR #171**: ci: trigger harness-format drift check on document and fixture changes
- **PR #159**: Bound simulator processes; timeouts are infrastructure failures (#157)
- **PR #154**: fix(sim): default legacy sweep drivers to --jobs 2 (#139)
- **PR #152**: docs(readme): reconcile accuracy summary and ST comparison with DR-0017
- **Issue #139** (closed): Cap legacy sweep drivers' default --jobs and point grid runs at klt sim requests
- **Issue #143** (closed): README: reconcile accuracy summary and signed comparisons with DR-0017
- **Issue #146** (closed): Append-only guard: fail when Git comparison fails instead of certifying unchecked evidence
- **PR #147**: fix(sim): append-only guard fails when git comparison fails
- **Issue #65** (closed): T1 item 9: record the PDK revision in every simulation campaign manifest, not only the PDK family name
- **PR #145**: feat(sim): record PDK revision in campaign manifests (#65)
- **Issue #140** (closed): Align netlist-consistency workflow action pins with the rest of CI (checkout@v4/setup-python@v5 -> v7)
- **PR #142**: ci: align netlist-consistency action pins to v7 and split pytest install
- **Issue #119** (closed): Consolidate five copy-pasted offline pytest workflows into one matrix workflow
- **PR #141**: ci: consolidate offline pytest workflows into one matrix (#119)
- **Issue #130** (closed): Consolidate copy-pasted importlib module loaders in sim harnesses
- **PR #138**: refactor(sim): consolidate importlib module loaders in request generators
- **Issue #135** (closed): Implement and unit-test the DR-0022 mismatch-injection generator offline ahead of the item-6 campaign
- **PR #137**: feat(sim): offline DR-0022 mismatch-injection generator (#135)
- **Issue #134** (closed): CI never runs sim/discipline/test_outage.py (SOF-loss model tests); add it and an orphaned-test guard
- **PR #136**: ci: run discipline test_outage.py and guard against orphaned test files
- **Issue #128** (closed): Runtime discipline: model SOF reference loss and reacquisition offline
- **PR #133**: feat(sim): model SOF reference loss and reacquisition offline
- **Issue #125** (closed): Interior-temperature sweep: measure frequency-vs-T curvature between the -40/27/85 C grid points
- **PR #129**: feat(sim): offline interior-temperature curvature harness (#125)
- **Issue #122** (closed): Clk output-load sensitivity: frequency and edge shift vs capacitive load (no load ever swept; --load-f unused)
- **PR #127**: feat(waveform): offline clk output-load sensitivity sweep (#122)
- **Issue #112** (closed): Guard decision: preserve confinement for raw sweep checkpoint setup in main
- **Issue #109** (closed): Guard decision: keep unresolved write confinement for temporary research downloads
- **Issue #120** (closed): Add offline regression tests and CI job for the DR-0021 discipline model (sim/discipline has none)
- **PR #124**: test(discipline): offline regression tests and CI job for the DR-0021 model
- **Issue #121** (closed): Add offline unit tests and CI for legacy sim drivers' analysis cores (pvt_sweep calibrate/spread, startup_report, iq verdict)
- **PR #123**: test(sim): offline tests and CI for legacy sim drivers' analysis cores
- **Issue #115** (closed): Validate the layout builder Python runtime against the geometry toolchain pins
- **PR #118**: fix(layout): validate builder Python runtime against geometry pins (#115)
- **Issue #107** (closed): CI guard: offline consistency check between pvt_tb.spice, rcosc_top.spice and the per-bench DUT netlist copies
- **PR #116**: CI guard: offline netlist consistency check (#107)
- **PR #114**: Offline trim-input DC selection and static-current characterization harness
- **Issue #106** (closed): Prepare offline trim-input DC selection and static-current characterization harness
- **PR #140**: Couple scheduler budgets to phase durations and verify executed-refresh deadlines (#138)
- **PR #126**: docs(sim): narrow 'a PR cannot weaken the check' claim
- **PR #122**: sim: closed-loop refresh operation, measured t_row_refresh_op (#110)
- **Issue #62** (closed): CI: enforce append-only sim/ results mechanically
- **Issue #138** (closed): Couple scheduler budgets to phase durations and verify executed-refresh deadlines
- **Issue #132** (closed): Auditor guard review: worktree-write-confinement-unresolved-var
- **Issue #110** (closed): Measure t_row_refresh_op with a closed-loop sense and write-back refresh operation
- **Issue #104** (closed): Auditor: worktree confinement rejects scratch-directory layout validation with shell variables

### 2026-10-09

- **PR #146**: Gate-sim negative controls: require completed functional rejection (#141)
- **PR #139**: G5: replay routability corpus against composed-tile gate netlist
- **PR #134**: G6: generate as-built harness bitstream-format table with drift check
- **PR #128**: G5: bounded single-tile routability corpus to inform ADR-0004 (#115)
- **PR #121**: feat(sim): gate-level bitstream-driven run on composed-tile netlist (#119)
- **PR #111**: feat(layout): experimental DRC/LVS/ERC observations + routing pitch on composed tile (G3, #108)
- **PR #110**: ci: run flow/audit-evidence.sh on PRs (#109)
- **PR #107**: feat(layout): experimental composed-tile physical canary (G2, #102)
- **PR #104**: Verify switch-matrix RTL against FABulous; fix generator select order (#96)
- **PR #93**: feat(rtl): composed LOGIC4 tile (BELs + switch matrix), RTL-only (#90)
- **PR #91**: G1: run pinned nextpnr on the generated LOGIC4 model (#87)
- **PR #88**: Generate LOGIC4 switch-matrix RTL and verify in sim/
- **PR #84**: spec: ADR-0004 for the five G1 tile-description discrepancies
- **PR #81**: feat(timing): cite a multi-corner klt sta envelope for T1 item 5 (#68)
- **Issue #97** (closed): Guard decision: preserve rejection of gh api literal body=@path
- **Issue #95** (closed): Keep stash scope guard and document explicit scoped alternatives
- **PR #108**: sim/supply-transient: offline supply-step and ripple bench (generator, analyzer, tests, CI)
- **PR #105**: Live trim-code transition bench: generator, analyzer, offline suite (results pending batch runner) (#103)
- **Issue #92** (closed): Dynamic supply-transient and ripple response bench (only static VDD corners are characterized today)
- **PR #102**: ci: run offline waveform fixture suite (#101)
- **PR #100**: feat(waveform): offline clk waveform-shape harness (#91, offline subset)
- **Issue #101** (closed): Run the offline waveform fixture suite in CI
- **PR #96**: feat(signoff): doc-citation check for sim/ run dirs
- **PR #94**: docs(spec): DR-0022 Monte Carlo matching model for trim-ladder resistors and MIM cap
- **PR #90**: docs: index DR-0020 and un-indexed committed runs
- **PR #89**: ci(sim): append-only guard for sim results (#84)
- **PR #86**: feat(sim): runtime-discipline SOF loop model and trim-math note; DR-0021 (#79)
- **PR #83**: feat(sim): item-6 Monte Carlo groundwork - mismatch feasibility verdict and per-sample trim-selection bench (#77)
- **Issue #93** (closed): CI check that prose citations of sim result directories are not stale (recurring doc-drift issues)
- **Issue #88** (closed): Docs: index DR-0020 in spec/README.md and add committed-runs tables for sim/startup, mc-groundwork, discipline
- **Issue #85** (closed): Decision record: Monte Carlo matching model for trim-ladder resistors and MIM capacitor (before the item-6 campaign)
- **Issue #84** (closed): CI guard: mechanically enforce append-only sim/ results
- **Issue #79** (closed): Runtime-discipline trim-math: behavioural SOF loop model against the committed freq-vs-code data
- **Issue #77** (closed): Item 6 groundwork: verify gf180mcu mismatch models under klt sim monte_carlo and build the per-sample-trim MC bench
- **Issue #76** (closed): Keep unresolved removal scope guard for historical external-checkout cleanup
- **PR #99**: feat(digital): integrate SPI config with runtime refresh scheduler (#93)
- **PR #95**: Monte Carlo mismatch study of the sense stage: input-referred offset at the restricted corners (#81)
- **PR #87**: feat(digital): proposed SPI control interface model (#83)
- **PR #79**: Refresh scheduler behavioral model with deadline-invariant testbench (#24 item 3)
- **PR #77**: Sense-stage characterization at the restricted corners (#60)
- **PR #71**: ci(sim): guard simulation evidence with exact byte-prefix comparisons
- **PR #70**: spec: proposed operating-range restriction for the cold corner (outcome C)
- **PR #69**: fix(signoff): scope T1 items 3/4 evidence to analog partition (met 5 -> 3)
- **PR #66**: refactor(sim): consolidate duplicated SPICE/waveform helpers (#58)
- **PR #65**: feat: refresh-overhead envelope (N_rows x t_row_refresh_op) (#59)
- **PR #64**: ci: run evidence-chain Python checks (test_analysis, test_variants, check_evidence_index)
- **PR #113**: feat(digital): analog phase-control contract, sequencer and mutation suite
- **PR #112**: design: sense latch schematic + derived netlist tied to sense-stage deck (#109)
- **PR #106**: CI: run behavioral SPI and refresh Verilog regressions with pinned Icarus (#105)
- **PR #103**: docs(sim): define correction-record mechanism for appended evidence
- **PR #101**: Density vs 6T SRAM: area per bit from committed 4x4 array (#97)
- **Issue #83** (closed): Propose the SPI control interface spec with a behavioral SPI-slave model and testbench (#24 item 4)
- **Issue #82** (closed): Draft macro-level pass conditions for epic #24 items 2-6 as a PROPOSED record
- **Issue #81** (closed): Monte Carlo mismatch study of the sense stage: input-referred offset at the restricted corners
- **Issue #80** (closed): Extract read-bitline and wordline parasitics from the 4x4 array to replace the C_RBL assumption
- **Issue #74** (closed): Refresh scheduler behavioral model with deadline-invariant testbench (#24 item 3)
- **Issue #67** (closed): CI: guard simulation evidence with exact byte-prefix comparisons
- **Issue #63** (closed): README: reflect cold-corner finding and restricted operating range by reference (after #56)
- **Issue #60** (closed): Sense-stage characterization at the restricted corners (after #56)
- **Issue #59** (closed): Refresh-overhead envelope: evaluate the ratified §7 formula over N_rows x t_row_refresh_op
- **Issue #58** (closed): Consolidate duplicated waveform/SPICE helpers in sim runners into _evidence_common
- **Issue #56** (closed): spec: write the operating-range restriction for the cold corner as a proposed decision record (outcome C, operator ruling 2026-10-08)
- **Issue #55** (closed): T1 items 3 and 4: stop the bitcell's DRC/LVS reports grading the unbuilt digital partition
- **Issue #108** (closed): Define the digital-to-analog phase-control contract with an ordering-checked sequencer model
- **Issue #105** (closed): CI: run behavioral SPI and refresh Verilog regressions with a pinned simulator

### 2026-10-08

- **PR #76**: feat(design): pin FABulous 2.2.0 and commit LOGIC4 tile description (G1)
- **PR #80**: feat(sim): startup-time testbench for the 10 us row (partial evidence) (#78)
- **Issue #78** (closed): Add a startup-time testbench for the ratified 10 us row (currently not evaluated)
- **PR #75**: Item 7: klt pex inputs + single-corner probe (grid blocked by fleet runner version) (#70)
- **PR #74**: docs(spec): DR-0019 classify spec rows statistical vs deterministic, MC evidence plan
- **PR #73**: chore(signoff): move grader pin to klayout-tools 0.7.0 release
- **PR #67**: signoff: bind T1 items 1, 2, 9, 10 to audited artifacts; move grader pin to klayout-tools 3a75c3ae
- **Issue #72** (closed): Evaluate moving the signoff grader pin from a klayout-tools git commit to the 0.7.0 release
- **Issue #71** (closed): Item 6: decision record classifying spec rows as statistical vs deterministic, with the Monte Carlo evidence plan
- **Issue #64** (closed): T1 items 1, 9, 10 (and item 2's binding): cite artifact-anchored evidence now that klt signoff can bind it (klayout-tools#2843)
- **PR #57**: feat: cite T1 item 11 (analog) via psub substrate tie; pin klt v0.6.0 (#54)
- **Issue #54** (closed): T1 item 11 (analog): declare the array's substrate tie, re-run klt erc and LVS, and cite the power-delivery row

### 2026-10-07

- **PR #50**: Prepare supply and reliability decision record for the sense-path contract (#49)

### 2026-10-05

- **Issue #45** (closed): [Epic #24] Characterize achievable stored levels and loaded-column read separation
