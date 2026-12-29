# Work Plan

Loom Guide generates this backlog snapshot from GitHub labels. The [project roadmap](docs/ROADMAP.md) describes the engineering priorities.

<!-- guide:plan-body:start -->
_Generated: 2026-12-28T20:03:48Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#633**: Measure row 4 on a physically resized DR-0023 ladder

## Important

`loom:important`; taken before unlabelled work.

- **#202**: T1 item 6 (Monte Carlo): klt yield campaigns for DR-0019 statistical rows 2, 4 and 5 *(held)*
- **#317**: Rows 4/5: trim-bank switch supply dependence (ss) and comparator-H hot/low-V delay collapse (ff) *(held)*
- **#614**: Row 4: land the w2.5r20 trim bank (DR-0055) in schematic, netlist, layout and extraction
- **#634**: Refresh T1 item 5 corner evidence on the settled row 4 netlist *(held)*
- **#640**: Measure the DR-0032 calibration trace for the drawn ladder in PR #639
- **#675**: layout: MOSFET gate end cap, contact-to-gate space and gate-pad space violate PDK rules *(held)*
- **#693**: Rerun post-layout PVT/trim on the on-grid layout and re-cite signoff item 7 *(held)*

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

- **#614**: Row 4: land the w2.5r20 trim bank (DR-0055) in schematic, netlist, layout and extraction — open PR #619 (held)

## In Progress

Issues currently being built (`loom:building`).

- **#633**: Measure row 4 on a physically resized DR-0023 ladder
- **#640**: Measure the DR-0032 calibration trace for the drawn ladder in PR #639

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

- **#639**: feat(row4): draw the DR-0023 ladder at 0.70x and measure row 4 on its extraction *(held)*

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides), and PRs marked `*(draft: not queued)*` are drafts the Champion queue skips.

- **#642**: feat(row4): measure the DR-0032 calibration trace on the drawn ladder

## Proposed

Issues carrying `loom:curated`.

- **#202**: T1 item 6 (Monte Carlo): klt yield campaigns for DR-0019 statistical rows 2, 4 and 5 *(curated)* *(held)*
- **#614**: Row 4: land the w2.5r20 trim bank (DR-0055) in schematic, netlist, layout and extraction *(curated)*
- **#640**: Measure the DR-0032 calibration trace for the drawn ladder in PR #639 *(curated)*
- **#658**: rcosc_top supply taps: ladder tap and return exceed the 85 C via limit at trim 0xFF; decide whether and when to change the layout (DR-0057) *(curated)* *(held)*
- **#675**: layout: MOSFET gate end cap, contact-to-gate space and gate-pad space violate PDK rules *(curated)* *(held)*
- **#693**: Rerun post-layout PVT/trim on the on-grid layout and re-cite signoff item 7 *(curated)* *(held)*
- **#710**: Installed destructive guard no longer denies issue #150's two scratch-work cases: the v0.20.192 default Rust engine allows them *(curated)* *(held)*

## Proposed (Architect / Hermit)

- **#634**: Refresh T1 item 5 corner evidence on the settled row 4 netlist *(architect)* *(held)*
- **#635**: Re-measure the 63-point startup time on the final trim bank *(architect)* *(held)*
- **#696**: Remove the provenance-free ERC fallback from layout regeneration *(hermit)* *(held)*

## Epics

- **#5**: Track the gap to T1 sim-validated / bronze (klayout-tools design-evidence tiers) *(held)*

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 0 |
| Very important | 1 |
| Important | 7 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 2 |
| Held, no other bucket | 2 |
| PRs awaiting review | 1 |
| Approved PRs awaiting merge | 1 |
| Curated | 7 |
| Architect / Hermit proposals | 3 |
| Active epics | 1 |
<!-- guide:plan-body:end -->
