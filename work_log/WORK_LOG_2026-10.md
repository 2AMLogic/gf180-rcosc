# Work Log Archive — 2026-10

Sections moved byte-for-byte from [WORK_LOG.md](../WORK_LOG.md) by `loom-daemon work-docs archive`.

### 2026-10-10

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

### 2026-10-09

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

### 2026-10-08

- **PR #80**: feat(sim): startup-time testbench for the 10 us row (partial evidence) (#78)
- **Issue #78** (closed): Add a startup-time testbench for the ratified 10 us row (currently not evaluated)
- **PR #75**: Item 7: klt pex inputs + single-corner probe (grid blocked by fleet runner version) (#70)
- **PR #74**: docs(spec): DR-0019 classify spec rows statistical vs deterministic, MC evidence plan
- **PR #73**: chore(signoff): move grader pin to klayout-tools 0.7.0 release
- **PR #67**: signoff: bind T1 items 1, 2, 9, 10 to audited artifacts; move grader pin to klayout-tools 3a75c3ae
- **Issue #72** (closed): Evaluate moving the signoff grader pin from a klayout-tools git commit to the 0.7.0 release
- **Issue #71** (closed): Item 6: decision record classifying spec rows as statistical vs deterministic, with the Monte Carlo evidence plan
- **Issue #64** (closed): T1 items 1, 9, 10 (and item 2's binding): cite artifact-anchored evidence now that klt signoff can bind it (klayout-tools#2843)
