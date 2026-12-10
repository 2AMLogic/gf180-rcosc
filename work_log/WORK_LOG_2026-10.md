# Work Log Archive — 2026-10

Sections moved byte-for-byte from [WORK_LOG.md](../WORK_LOG.md) by `loom-daemon work-docs archive`.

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
