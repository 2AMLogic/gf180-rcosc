# gf180-rcosc roadmap

A free-running, digitally trimmable 48 MHz RC relaxation oscillator on gf180mcu,
built by AI agents to a ratified spec with an append-only evidence trail. The
deliverable it is driving toward is the T1 sim-validated grade: 11 of 11 items
`met` in [`signoff/signoff-report.json`](../signoff/signoff-report.json), on a
committed netlist and layout whose ratified rows pass across PVT corners and
Monte Carlo, with no ratified window relaxed to get there. Every klayout-tools
gap met on the way is filed against the tool ([`CLAUDE.md`](../CLAUDE.md),
friction protocol). Past T1, the README maturity ladder ends at a shuttle seat
and measured silicon.

Status as of 2026-12-21, `main` @ `3ec00905c`. This file orders the work. It is
not evidence: [`signoff/signoff-report.json`](../signoff/signoff-report.json) is
the graded verdict of record, [`spec/README.md`](../spec/README.md) indexes the
decision records (DR-nnnn below), and [`WORK_PLAN.md`](../WORK_PLAN.md) is the
generated label view of the tracker. Row numbers follow
[`sim/item5/ROWS.md`](../sim/item5/ROWS.md).

## Where it stands

Graded T1 verdict: **7 of 11 items met, tier not awarded**
([`signoff/README.md`](../signoff/README.md), tracker [#5](https://github.com/2AMLogic/gf180-rcosc/issues/5)).

| Item | State | Evidence or reason |
|---|---|---|
| 1 Design sources, 2 Layout, 4 LVS | met | `signoff/*-envelope.json`, `layout/reports/rcosc_top.lvs.json` |
| 3 DRC | unmet, `check_failed` | cites `layout/reports/rcosc_top.drc-pdk.json`: the PDK deck finds violations on the current GDS ([#674](https://github.com/2AMLogic/gf180-rcosc/issues/674), [#675](https://github.com/2AMLogic/gf180-rcosc/issues/675), [#678](https://github.com/2AMLogic/gf180-rcosc/issues/678); [#677](https://github.com/2AMLogic/gf180-rcosc/issues/677), the off-grid vertices, and [#676](https://github.com/2AMLogic/gf180-rcosc/issues/676), the high-sheet resistor geometry, are fixed) |
| 8 Characterization, 9 Testbenches, 10 Hygiene, 11 Power delivery | met | `signoff/` envelopes, `layout/reports/rcosc_top.erc.json` |
| 5 Corner verification | unmet, `check_failed` | cites `sim/item5/results/20261106T051832Z/`, a campaign older than the current netlist |
| 6 Monte Carlo | unmet, `negative_control_not_detected` | cites `sim/mc/results/20261106T072000Z/`; DR-0019 and DR-0022 are still `proposed` |
| 7 Post-layout | unmet, `no_evidence` | citation withdrawn: `sim/pvt-postlayout/results/20261219T162816Z-klt-pex/`, the `klt pex` report of 2026-12-19 ([#70](https://github.com/2AMLogic/gf180-rcosc/issues/70)), is of the GDS before the [#677](https://github.com/2AMLogic/gf180-rcosc/issues/677) grid rebuild and the [#676](https://github.com/2AMLogic/gf180-rcosc/issues/676) resistor redraw (extracted oscillator 27.21–32.34 % slower than schematic at every point at the fixed code). Of three reruns on 2026-12-25 the Spot fleet refused two (`batch_no_capacity`) and never admitted the third; re-cite when one lands |

Design state, by ratified row. The trim bank on `main` is `w2.5r20`, the third
bank since November; every record below except DR-0052 is `proposed`.

- **Row 4 (accuracy at the calibration point)**: the one open design failure
  that gates everything else. The `ss` supply span must fit a 4.9 pt window.
  - `w2.5r75` was adopted by operator ruling on 2026-12-06 (DR-0052, ratified)
    and landed, but reads 5.37 pt on its own rebuilt extraction (DR-0054).
  - The operator then ruled a search measured on rebuilt layouts (2026-12-09,
    [#337](https://github.com/2AMLogic/gf180-rcosc/issues/337)); it named
    `w2.5r20` (DR-0055), which is landed LVS matched and DRC clean under the older curated deck only (see item 3), and reads
    4.43 pt on the P3 model (DR-0056).
  - The P3 model scales the nine ladder lengths by 0.70 (DR-0023, `proposed`).
    The layout as drawn does not carry that ladder. PR
    [#619](https://github.com/2AMLogic/gf180-rcosc/pull/619) measures the drawn
    GDS at 5.09 pt, a miss; it is not merged (see Blocked and waiting).
- **Row 5 (accuracy over temperature)**: the `ff` 85 C / 3.0 V miss is fixed by
  the comparator-H mirror-load change, +1.66 pt against a +8.8 % limit on the
  extraction (DR-0038 to DR-0044). Its Monte Carlo yield is not yet measured.
- **Row 2 (trim).** On the DR-0028 netlist at `tt`, 27 C and 3.3 V, both
  ends covered the 28.8–67.2 MHz target, but the step from `0xA4` to `0xA5`
  measured 0.539 %/code against 0.314 %/code
  ([November row results](../sim/item5/results/20261106T071555Z/rows.md)).
  The dense sweep found frequency drops at four carries (DR-0049).
  On the current `w2.5r20` P3 model, the `tt` endpoints cover the target
  (27.734–116.959 MHz). At `ff`, code `0x00` gives 36.160 MHz, above the
  28.8 MHz lower target. High-code steps are larger than on `w2.5r75`
  (DR-0055). DR-0048 names a segmented upper bank as the next sizing option.
- **Row 8 (running Iq < 500 uA)**: graded at each die's calibrated code on the
  absolute figure (DR-0052, ratified). `ff` hot / high-V still exceeds it:
  520.1 uA peak on the `w2.5r20` P3 model (DR-0056). Comparator-H tail W x0.80
  brought the `w2.5r75` bank to 492.5 uA worst case at a row-4 span cost; not
  adopted (DR-0053, [#594](https://github.com/2AMLogic/gf180-rcosc/issues/594)).
- **Row 1 (48.000 MHz)** passed at code `0xA4` on the DR-0028 netlist (DR-0029);
  the calibrated codes have moved with each bank (`tt` `0xA3` in DR-0056).
- **Rows 7, 9, 10**: the startup bench reads 63/63 at code `0xA4` on the
  mirror-load netlist (`sim/startup-settled/results/20261114T221218Z/`,
  [#346](https://github.com/2AMLogic/gf180-rcosc/issues/346)). It has not been
  re-run since the trim bank changed.
- **Item 6 controls**: seeded-defect negative controls exist per statistical
  row set; the pilot detected 11 of 12 (DR-0051,
  [#461](https://github.com/2AMLogic/gf180-rcosc/issues/461)).

The README maturity-ladder paragraph still describes row 4 as of DR-0045
(`w3r65`, #337 open); the status block above it is current.

## Now

1. **Finish the `w2.5r20` landing** ([#614](https://github.com/2AMLogic/gf180-rcosc/issues/614), `loom:building`).
   The schematic, netlist, layout and DR-0056 are merged. Parked PR #619
   reports a row 4 `ss` span of 5.09 pt on the as-drawn ladder against the
   4.9 pt limit. Its dense row 2 sweep and population Iq run both use the
   scaled P3 ladder (2.408 µm fixed resistor). Population Iq on the as-drawn
   3.440 µm resistor remains unmeasured.
2. **Cite the klayout-tools gap behind the duplicate-report workaround**
   ([#620](https://github.com/2AMLogic/gf180-rcosc/issues/620), `loom:triage`, `loom:blocked`).
   The upstream issue for duplicate report emission can be filed now. The
   citation edits in the batch driver and its README must wait for #619 to merge.

Nothing in the tracker is dispatchable today: every other open issue is held.

## Next

- **500-die Monte Carlo on the final netlist, rows 4 and 5** ([#317](https://github.com/2AMLogic/gf180-rcosc/issues/317)).
  Done when `sim/mc/results/<stamp>/` holds the campaign on the per-die basis
  (DR-0032) with DR-0051's seeded-defect controls, and a decision record gives
  per-row, per-corner yield. Parked on #614.
- **Item 6 re-grade** ([#202](https://github.com/2AMLogic/gf180-rcosc/issues/202)).
  Done when `signoff/signoff-report.json` cites a `klt yield` report per row set
  for rows 2, 4 and 5. It uses #317's campaign and can grade `met` only once
  DR-0019 is ratified.

Once row 4 is settled, both benches below can run independently using the
final netlist and its calibration code. Neither has a tracking issue yet.

- **Item 5 corner verification.** Regenerate `sim/item5/requests/`, commit
  the resulting envelopes, and cite them in the manifest.
- **Startup.** Re-run the 63-point bench. The previous 63/63 result predates
  both bank changes.

## Later

- **Layout geometry pin 0.4.0 to 0.8.0** ([#204](https://github.com/2AMLogic/gf180-rcosc/issues/204)). A rebuild under
  0.8.0 gave 203 DRC violations in `rcosc_bias` and a changed database unit.
  Question first: adapt `layout/gen_lib.py` to the newer generators, or keep
  the old pin and say why, in a decision record. Background: DR-0042
  records that the geometry pin (klt 0.4.0) lacks the `klt netlist` command
  `layout/run_checks.sh` calls first; #348 made the script runnable (closed).
- **Runtime discipline loop (row 6)**, reserved and not designed (README spec
  table; DR-0021 models it and finds the 8-bit interface short of it).
- **Shuttle seat and measured silicon**, the last rungs of the README maturity
  ladder. [`docs/chipalooza/challenge-5-proposal.md`](chipalooza/challenge-5-proposal.md)
  predates the November and December design changes and would need a refresh.

## Blocked and waiting

- **PR #619, and with it #614, waits on the DR-0023 ladder.** Operator ruling
  of 2026-12-19 on the PR: keep it parked, because row 4 is unmet on the drawn
  GDS, pending DR-0023's 0.70x ladder resize. DR-0023 is `proposed` and no
  issue owns ratifying it or drawing the ladder. The PR also stands at the
  review-cycle cap with open evidence findings on its decision record.
- **#317 waits on #614; #202 waits on #317.**
- **DR-0019, DR-0022 and DR-0023 are `proposed`.** Until DR-0019 is ratified,
  item 6 can grade `unratified_rows` at best. DR-0055 and DR-0056 keep their
  normal ratification gate; `w2.5r20` was selected as the campaign DUT by an
  automated disposition on #317, not by an operator ruling.
- **#204 stopped on its own acceptance rule**: the rebuild is not DRC clean and
  the fix is not mechanical, so it needs a decision record first.
- **#5 is a tracking checklist under a policy hold**, by operator ruling. It is
  not work to decompose and its `loom:blocked` label is not stale.

## Not planned

- Active temperature compensation (DR-0004, ratified), and an enable pin
  (DR-0024, operator ruling on #131).
- Per-corner trim, or relaxing a ratified window to make a row pass (DR-0032;
  [`CLAUDE.md`](../CLAUDE.md): agents do not relax the ratified spec).
- Clock pulse width as a graded row: it is informational (DR-0025).

## Open direction questions

1. PR #619 is parked pending DR-0023's 0.70x ladder resize, but no issue owns
   it. Should DR-0023 be ratified and the resized ladder drawn into the
   schematic and layout as the next row-4 step, and should an issue be filed
   for that now?
2. Row 2: DR-0048 found no binary-bank sizing that meets 0.314 %/code with
   monotonic carries. Is the segmented upper bank it names to be designed, or
   is the final bank's measured step to be recorded as the design's resolution?
3. Row 8: is comparator-H tail W x0.80 (DR-0053) to be adopted on the final
   bank despite its row-4 span cost, or is `ff` hot / high-V over 500 uA
   carried as a stated miss?
4. Row 6: is the runtime discipline loop part of this block or of its user
   (DR-0004, DR-0021)?
5. Shuttle seat: must rows 2, 4, 5 and 8 all pass first, or may any be carried
   as stated misses?
