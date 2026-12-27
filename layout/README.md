# layout

**Status: full `rcosc_top` hierarchy, re-spun current with the post-#57
schematic (issues #13 + #27 + #44 + #50 + #57).** This directory carries a
DRC-clean, LVS-matched GDS for all of `rcosc_top`'s sub-blocks -- the bias
generator (`rcosc_bias`), the trim bank (`rcosc_trim_bank`), the two
comparators (`rcosc_comparator` for `XXCMPH`, and since issue #57 the
complementary PMOS-input `rcosc_comparator_p` for `XXCMPL`) -- plus the
`rcosc_top` top-level composition itself (the inline SR latch, `MDISCH`,
the `CTIMING` MiM cap, and the wiring that instantiates the four sub-cells
as real GDS sub-cells, not redrawn geometry) -- all reproducible from one
committed build script. The post-layout (PEX-extracted) PVT re-verification
this schematic-level layout enables was tracked separately as issue #28,
re-run against the bias re-spin as part of issue #44, and re-run against
the trim re-spin as part of issue #50; the post-#57 pass against the new
comparator cell is the pending follow-up in that series.

**Current with the gate and resistor fixes (issues #675 and #676).** All five cells are
redrawn: gate poly now runs 0.25 um past COMP (`PL.4`, at least 0.22), a
source/drain contact sits 0.15 um from a gate (`CO.7`, was 0.10) and the gate
landing pad stands 0.10 um off COMP (`PL.5a/b`). The pinned generator has no
parameter for any of the three, so `gen_lib.py` wraps its two MOS layout
helpers under the pin; ports and footprint move with the boxes and the routing
follows. `rcosc_top` is 1056.875 um wide and 112.690 um tall.
Gate W and L are unchanged. The GDS files now carry no PCell context (a reader
with klt's PCell library loaded would otherwise redraw each cell with its own
generator), and imported cells are renamed on a name clash.
`check_gate_geometry.py` (run by `run_checks.sh` and the `Cell generator`
workflow) guards the three dimensions, which the pinned curated deck has no rule
for. The [PDK cross-check of the combined layout](drc-crosscheck/2026-12-26-hres-and-taps/README.md)
covers the gate and resistor redraws, the #674 implants and taps, the #677 grid snap and the wider #678 MiM jumper.

**Post-layout measurements are still owed on this GDS.** The single-point probe in
`sim/pvt-postlayout/results/20261225T194500Z-klt-pex-probe/` used the
pre-grid-snap GDS (`b52a8df8…`). Issue #693 tracks the final-layout PVT and trim campaign. The EM bench also awaits measurements on this extraction.

**DRC coverage.** The older curated deck used for the per-cell checks lacks
the rules that still fire on the top cell in the PDK deck (eight die-level density rules). The
[original cross-check](drc-crosscheck/2026-12-25/README.md) records the
deck options and planted spacing control.

**Earlier issue #337 `w2.5r75` trim bank (adopted by the operator
ruling of 2026-12-06, [DR-0052](../spec/decision-records/0052-row4-calibrated-code-running-iq-w25r75-adopted-zero-dice-at-0xff-ff-hot-high-v-finding-open.md);
landed in the schematic, netlist and layout by [DR-0054](../spec/decision-records/0054-row4-w25r75-landed-in-schematic-netlist-and-layout-drc-clean-lvs-match-ss-span-5-37-pt-on-the-rebuilt-extraction.md)):**
`rcosc_trim_bank.gds` is re-drawn against the re-sized
`design/rcosc_trim_bank.sch` -- the sixteen transmission-gate pass devices
at 2.5x the issue-#50 width (60/40/30/20/15/12.5/10/7.5 µm at `L=0.28u`) and
`RFIX` at 75 % of its length -- and `rcosc_top.gds` is recomposed around the
wider cell; `rcosc_bias`, `rcosc_comparator` and `rcosc_comparator_p` GDS
are byte-for-byte unchanged. Same construction as issue #50's re-spin (one
row plus `Channel`, sixteen PMOS in one drawn n-well): the builder reads
every dimension from the regenerated netlist, so only the blocks grew.
DRC clean on all five cells, LVS match, supply ERC one island per supply
(62 `erc.floating_gate`, the disclosed Contact-omission artifact below), and
`build_cells.py --check` reproduces the committed cells under the pinned
toolchain. The extraction of that GDS is the DUT of `sim/row4-w25r75/`. The current
layout uses the `w2.5r20` bank. Its [as-drawn extraction](../sim/row4-hres/README.md)
keeps the 3.440 µm RFIX.

**Issue #57 schematic re-spin:** `rcosc_bias`
was re-spun minimally (one new `pb` pad above P1's gate column, its GDS
otherwise byte-for-byte the #44 geometry) to export the beta-multiplier's
PMOS gate bus for the new cell's 4:1 tail mirror; `rcosc_comparator_p` is
new (one-row-plus-`Channel`, the load/buffer NMOS first, the five PMOS --
tail, input pair, both buffer pfets -- sharing one drawn n-well with its
`well_island` tap); `rcosc_top` recomposes with `XXCMPL` as the new cell
and routes the new `pb` net. `rcosc_trim_bank.gds` and
`rcosc_comparator.gds` are byte-for-byte unchanged from #50/#27 (reproced
identically by the pinned toolchain). Two verification-apparatus repairs
shipped with the re-run, both pre-existing on `main`: `run_checks.sh` now
**pins klt 0.4.0** (0.5.0's generators draw different geometry and would
silently rewrite every committed cell), and `erc-supply-spec.json`'s tie
uses the **32/0 tap marker layer** because klt erc 0.4.0 ignores
`tap_requires` (upstream klayout-tools#2358) -- the old 22/0 spelling
merged every in-well diffusion into the supply net and reported vdd/vss
shorted on the untouched pre-#57 GDS too. The hierarchy re-verified end to
end -- DRC clean, LVS matched, supply-ERC one island per supply for all
five cells.

**Issue #50 re-spin after #43:** the
`rcosc_trim_bank` cell geometry was re-drawn against the
transmission-gate shunt restructure issue #43 put on `main`
([DR-0014](../spec/decision-records/0014-trim-bank-pass-switch-restructure.md))
-- per-position `SW<i>`/`PW<i>` pairs at `L=0.28u` (widths
24/16/12/8/6/5/4/3 µm) with per-bit 2u/4u `L=0.5u` complement inverters,
a new `vdd` pin, and `vss` back as a real routed net. The restructure is
not planar in metal1 (`tb<i>` must cross every c-node column; the rails
cross the `t<i>` columns), so the cell moved from issue #13's two-row
planar shape to the same one-row-plus-`Channel` discipline the comparator
(#27) and the re-spun bias cell (#44) use, with all sixteen PMOS sharing
one drawn n-well + `well_island` tap on `vdd`. The recomposed `rcosc_top`
also fixes a latent pad-mapping bug the new pin exposed (two trim pins
land on the top's `vdd`; the pad table is collision-safe now). The
hierarchy was re-verified end to end -- DRC clean, LVS matched,
supply-ERC one-island-per-supply -- and the post-layout (PEX) PVT
re-verification re-run against the re-spun GDS: see
[DR-0015](../spec/decision-records/0015-trim-bank-respin-postlayout-pex-reverification.md),
which supersedes
[DR-0010](../spec/decision-records/0010-postlayout-pex-pvt-frequency-shift.md)'s
and
[DR-0013](../spec/decision-records/0013-bias-cell-respin-postlayout-pex-reverification.md)'s
figures for the post-#43 schematic (the parasitic frequency shift
deepened on the mean: −17.46 % … −40.92 %, mean −27.32 %, always
slower). The bias cell was re-spun current earlier per #44; the
comparator and its evidence are byte-for-byte the pre-re-spin cell
(verified against this toolchain's own reproducibility check over the
unmodified builders).


## What's checked in

```
layout/
  gen_lib.py           Composer: klt gen -> place -> wire -> pin-label -> GDS
  check_gate_geometry.py
                         gate end cap / contact-to-gate / gate-pad space
                         check on cells/*.gds (klayout module only)
  netlist_parse.py      tiny parser reading device geometry out of
                         design/netlist/rcosc_top.spice (never hand-retyped)
  build_cells.py        builds layout/cells/*.gds + layout/lvs_ref/*.spice
  run_checks.sh          regen-netlist + build + DRC + extract + LVS
                         + supply ERC, writes layout/reports/*.json
                         (toolchain-pin preflight first; see Reproducing),
                         then checks the LEF abstract is current
  check_implants.py     implant and body-tap check (issue #674), with
                         test_check_implants.py
  test_run_checks_preflight.py
                         offline test of that preflight (fake commands,
                         no PDK, writes nothing under layout/)
  erc-supply-spec.json  klt erc spec for the T1 item-11 supply-island read
                         (see "Supply ERC (T1 item 11)" below; every
                         stackup/via/label field is justified in its
                         _comment block)
  cells/
    rcosc_bias.gds
    rcosc_trim_bank.gds
    rcosc_comparator.gds
    rcosc_comparator_p.gds
    rcosc_top.gds          instantiates the other four as sub-cells
  lvs_ref/               hand-authored-but-generated LVS reference netlists
    rcosc_bias.spice     (see "LVS reference netlists" below for why these
    rcosc_trim_bank.spice are not the schematic netlist verbatim)
    rcosc_comparator.spice
    rcosc_comparator_p.spice
    rcosc_top.spice
  reports/                committed evidence -- DRC/extract/LVS ERC JSON,
                         fresh
    rcosc_bias.{drc,extract,lvs}.json
    rcosc_bias.extracted.spice
    rcosc_trim_bank.{drc,extract,lvs}.json
    rcosc_trim_bank.extracted.spice
    rcosc_comparator.{drc,extract,lvs}.json
    rcosc_comparator.extracted.spice
    rcosc_comparator_p.{drc,extract,lvs}.json
    rcosc_comparator_p.extracted.spice
    rcosc_top.{drc,extract,lvs}.json
    rcosc_top.extracted.spice
    rcosc_top.erc.json     T1 item 11 structural power-delivery evidence
                           (supply islands; input content-hash pinned to
                           the committed GDS)
  views/                what an integrator places rcosc_top through (issue
                         #656; see "LEF abstract and placement rules")
    rcosc_top.socket.json
                         klt socket descriptor: the bounding box, one entry
                         per pin at its label, one strap entry per supply
    rcosc_top.lef       klt lef-abstract's LEF abstract of cells/rcosc_top.gds,
                         generated -- never hand-edited
    rcosc_top.lef-abstract.json
                         that run's report (verdicts; pins the GDS's sha256)
    lef-abstract.sh      regen: rewrite the view; check: regenerate, compare
                         and verify (under its own klt pin); reads no report
                         verdict itself (issue #707)
    check_lef.py        the view against the GDS, the descriptor, the report's
                         verdicts and this file's restated facts (no PDK, no
                         klt; CI)
    test_check_lef.py   offline tests of check_lef.py
    test_lef_abstract.py offline tests of lef-abstract.sh on a stub generator
```

## Reproducing

```bash
PATH="/tmp/venv-klt40/bin:$PATH" layout/run_checks.sh
```

Verifies `design/netlist/` is current against the schematics
(`design/regen-netlist.sh --check` — verify-only, under the klt pin declared
in that script; a stale committed netlist **stops the run and is reported**, it
is never regenerated here: `build_cells.py` consumes the committed
`design/netlist/rcosc_top.spice`, so the run needs it *current*, not
rewritten — see [design/README.md](../design/README.md) for regenerating
deliberately), rebuilds all five GDS from generated MOS devices,
hand-drawn resistors and the MiM capacitor. It checks resistor implants
(`check_hres.py`), gate geometry (`check_gate_geometry.py`) and the manufacturing
grid (`check_grid.py`) before running
`klt drc` / `klt extract` / `klt lvs` for each cell, asserting `status ==
"clean"` / `"match"` and failing loudly otherwise — then the block-level
`klt erc` supply-island check of the section below. `layout/build_cells.py
--check` (no `design/regen-netlist.sh` re-run) verifies the committed GDS +
reference netlists are byte-identical to a fresh rebuild, without touching
them — the same "derived, not hand-written, and reproducible on change"
convention `design/regen-netlist.sh` documents for the schematic netlists.

**Toolchain preflight (issue #115; netlist currency since issue #348).**
Before it touches any netlist, GDS, LVS reference or report, `run_checks.sh`
validates *both* runtimes that take part in geometry: the `klt` CLI
(`klt --version` must report `0.4.0`) and the Python interpreter that runs
`build_cells.py`, whose installed distribution metadata must read
`klayout-tools==0.4.0` and `klayout==0.30.12` (checked via
`importlib.metadata`, not module version attributes). A `python3` on `PATH`
that imports both packages is used and must match — a mismatch fails the
run rather than switching interpreters; only when `python3` cannot import
them does the script fall back to an ephemeral `uv run --no-project --with
"klayout-tools==0.4.0" --with "klayout==0.30.12" python3`, which is
validated the same way. As the last step of the same read-only preflight it
then runs `design/regen-netlist.sh --check`, which netlists every entry
point under the klt build that script pins and fails the run if
any committed `design/netlist/*.spice` has drifted from its schematic (the
geometry CLI never sees a `netlist` subcommand — it has none, DR-0042). The
simplest way to satisfy both geometry pins is one pinned venv on `PATH`:

```bash
uv venv /tmp/venv-klt40
uv pip install --python /tmp/venv-klt40/bin/python "klayout-tools==0.4.0" "klayout==0.30.12"
PATH="/tmp/venv-klt40/bin:$PATH" layout/run_checks.sh
```

Running the builder directly (e.g. the non-mutating `--check`) uses the
same pins:

```bash
uv run --no-project --with "klayout-tools==0.4.0" --with "klayout==0.30.12" \
  python3 layout/build_cells.py --check
```

`build_cells.py --resistor-deltas` (same pins) prints each resistor's drawn
length against its schematic `r_length`, the manufacturing-grid section's
table. `layout/check_grid.py` needs only the `klayout` module:
`python3 -I layout/check_grid.py [CELL.gds ...]`.

The separately pinned ERC build (below) is unaffected by this preflight.
`layout/test_run_checks_preflight.py` exercises the preflight offline with
fake `klt` / `python3` / `uv` commands (import failure, version mismatch,
netlist-pin and netlist-drift refusals, pinned pass) without regenerating
any evidence:
`python3 -I -m pytest -p no:cacheprovider layout/test_run_checks_preflight.py`.

**Which `klt` reproduces which artifact (recorded here because it is
load-bearing, and discovered the hard way on issue #44's re-spin):** every
per-cell DRC/extract/LVS report in `layout/reports/` records the toolchain
that produced the committed cells — `klt 0.4.0` with `klayout 0.30.12` —
and byte-identical cell reproduction (and the re-spin's own bias/top
evidence) holds under exactly that pair, while `klt erc` requires a newer
build — the one `layout/run_checks.sh` pins — and `klt signoff` grading
uses the build `signoff/README.md` pins. For the value of either, read
`signoff/README.md`'s "**The grader pin is load-bearing.**" statement and
the `ERC_KLT` comment in `layout/run_checks.sh`; this file deliberately
does not restate it. Since issue #203 the two are the **same** build: the
newer graders' `klt erc` once refused the committed supply spec's
`_comment` annotation
([klayout-tools#2822](https://github.com/2AMLogic/klayout-tools/issues/2822)),
and now that it is closed the pinned build reads that spec unchanged, so
the ERC and grader pins no longer differ. The committed
`reports/rcosc_top.erc.json` records the build that last wrote it in its
own `provenance.klt_version` field; it is rewritten only when
`run_checks.sh` regenerates `layout/reports/`. `klt gen`'s
drawn output is **not stable across `klayout-tools` versions**: the
0.5.0-era generators render `res_array` footprints and an output grid
that differ from the 0.4.0 era, so under a newer `klt` alone
`layout/build_cells.py --check` reports the *unchanged* cells as stale —
reproduce layout GDS with the 0.4.0-era toolchain the reports record
(filed upstream per the friction protocol as
[klayout-tools#2246](https://github.com/2AMLogic/klayout-tools/issues/2246);
see [DR-0013](../spec/decision-records/0013-bias-cell-respin-postlayout-pex-reverification.md)'s
toolchain provenance note). That pins' load-bearing role is now enforced
automatically: `.github/workflows/cell-generator.yml` (added by issue #387)
runs `build_cells.py --check` under exactly this `klayout-tools==0.4.0` +
`klayout==0.30.12` pair on every pull request and push to `main`, so a
builder or netlist edit that moves geometry without regenerating fails CI
instead of waiting for the check to be hand-run. The check needs a real
PDK install to draw against, so the job provisions the same open_pdks
revision the committed evidence records (`c6d73a35…`, via a pinned
volare, cached across runs) and exports `PDK_ROOT` explicitly — the
workflow header carries the details.

## Supply ERC (T1 item 11)

`erc-supply-spec.json` + `reports/rcosc_top.erc.json` are this block's
structural power-delivery evidence for klayout-tools design-evidence-tiers
T1 item 11 (added 2026-09-17, klayout-tools#2025), whose analog/custom
branch reads: *"`klt erc` supply spec reports one island per supply and
zero `missing_tie`; LVS reference includes the supply nets (already true
for SPICE references)"*.

What the committed report says, and on what each part rests:

- **One island per supply.** `vdd` and `vss` are declared `kind:
  "supply"`; in the committed report zero `erc.unconnected_net` and zero
  `erc.supply_short` (and zero `erc.multiply_driven_net`) findings name
  either — which is exactly the one-island verdict: `erc.unconnected_net`
  fires on zero *and* on more-than-one island, so its absence plus no
  supply short is "each supply is one connected rail", not merely a
  missing check. The stackup covers the layers the supplies actually
  route on, measured on this GDS: Metal1–Metal2 (intra-block device tabs
  and channel-router columns/tracks) and Metal3–Metal4 (long top-level
  tracks and `CTIMING`'s MiM bottom plate, which `XCTIMING` wires to
  `vss`). `label_layer` is 36/10 (Metal2 pin text) only — verified
  against the stream: that is the one layer this merged GDS puts `vdd` /
  `vss` (and every other pin) text on.
- **`erc.missing_tie` is computed, and clean: zero findings.** The spec
  declares one `ties[]` entry — the upstream deck's own gf180mcu tap
  boolean (an `Nplus`-covered `Comp` shape inside `Nwell`, wired to
  `Metal1`, net `vdd`; the `tap_nplus` derivation of klayout-tools#1084,
  spelled with the optional `tap_requires` intersection key the #2169
  fix added) — so the committed report's zero is graded evidence:
  `erc_coverage` lists `erc.missing_tie:["nwell_vdd_tap"]` under
  `checked`, and every merged n-well polygon (the comparator's PMOS
  group, the top-level latch-PMOS group, the bias core's `P1`/`P2`
  mirror-pair well since issue #44's re-spin, and — since issue #50's
  re-spin — the trim bank's sixteen-pfet group, each with its
  `well_island` tap routed to the `vdd` track) carries a tap that reaches
  the `vdd` net. **Coverage caveat, kept visible rather than papered
  over:** this grades the *drawn-well* half only. gf180mcu has no drawn
  p-tub/substrate layer, so per `klt erc`'s own contract a substrate tie
  "cannot be declared at all: `well_layer` requires drawn geometry, so
  only the drawn-well half of such a design is graded". The substrate half
  is covered outside ERC, by `check_implants.py` and by item 4's LVS, which
  only matches when the drawn P+ taps join the NMOS bulks to `vss` (see
  "Implants and body taps" below). (Why `ties[]` was previously omitted and
  why that is obsolete under the `2b1e55e5` ERC build and later: the pre-#2169 model
  collapsed routed layouts into one island — see the gaps list below;
  the ERC build and later grader pins ship the fix, and `klt signoff`'s item 11 now
  *requires* a declared tie — "an uncomputed check is not a clean one".)
- **The report's overall `status` is `"violations"`, and item 11 does
  not grade that.** Its findings (62 on the combined GDS, 60 on the #50
  re-spin, 36 on the #44 re-spin and 32 before #44) are all `erc.floating_gate`, the
  disclosed artifact of omitting the `Contact` (33/0) vias entry: the
  bias generator's resistor ladder is drawn poly straight across the
  rails (`vdd→vh→vl→vss`, plus the trim chain
  `vdd→vc` and — on the re-spun core — `n2s→vss`'s degeneration
  resistor), and `klt erc` has no device recognition, so with
  `Contact` declared those resistor bodies conduct the two supplies into
  one island and report a false `erc.supply_short`. Omitting `Contact`
  keeps the supply verdict about the metal power delivery —
  measured both ways on the earlier GDS — at the cost of reporting every real,
  contacted gate as floating (klayout-tools#2183; item 11's own text
  pre-declares antenna-verdict and floating-gate findings non-blocking,
  klayout-tools#1994). Antenna verdicts themselves are all `"unchecked"`:
  the run passes no `--pdk`, and `klt erc`'s antenna-ratio table covers
  sky130 only.
- **Freshness is pinned, not asserted.** The report's
  `provenance.input.content_hash` is the sha256 of
  `cells/rcosc_top.gds` and `provenance.spec.content_hash` is the
  sha256 of the spec — `run_checks.sh` re-verifies the first on every
  run, and the signoff verifier re-verifies both (plus the manifest's
  item-11 pins) in CI, so a regenerated-but-stale pair fails the check.

## Approach: `klt gen` primitives, composed by hand

Every switch/diode-connected transistor is one `klt gen mos_array` call.
`layout/gen_lib.py`'s `Composer` imports each generated cell into one
composing `klayout.db` layout, places it at a computed offset, and wires ports
together with plain Manhattan metal rectangles. Two devices are drawn from
base layers instead: the MiM timing capacitor (below) and the resistors.

### High-sheet-rho resistors (issue #676)

Every resistor is one `Composer.place_high_sheet_resistor()` call (not a
*matched* array; each has its own binary-weighted length per "Trim bank
sizing" in `design/README.md`). The shape follows the PDK's own
`draw_ppolyf_u_high_Rs_res` PCell:

| Layer | Drawn |
|---|---|
| RES_MK (110/5) | the body: the schematic `r_length` x `r_width` |
| Poly2 | 0.64 um beyond RES_MK at each end |
| Pplus | the two heads only, ending at RES_MK; 0.18 um beyond the poly |
| SAB | RES_MK plus 0.1 um at each end (the Pplus overlap) and 0.28 um at each side; widened where needed to reach 2 um² |
| Resistor (62/0) | 0.4 um beyond the poly all round |
| Contact, Metal1 | one 0.22 um cut per head, 0.22 um from SAB, on a 0.42 um pad |

The contact count and position within the head are those of the earlier
`res_array` geometry; the PDK PCell draws a contact column.

Until issue #676 these were `klt gen res_array` cells plus a hand-added
`Resistor` marker. That build's `res_array` draws the generic `ppolyf_u`
shape, with Pplus over the whole body, and the PDK's LVS derivation does not
look at Pplus, so LVS and `klt extract` matched it as `ppolyf_u_1k` anyway.
`layout/check_hres.py` checks the drawn shape for that reason; `run_checks.sh`
and CI (`hres-geometry-offline`) run it. The PDK deck's result on the
redrawn cell, with zero `HRES.*` and `SB.*` markers, is in
`drc-crosscheck/2026-12-26-hres-and-taps/`. The same report lists eight die-level density violations, so `rcosc_top` is not yet DRC clean
under the PDK deck.

Every cell in the hierarchy is now channel-routed on
`gen_lib.Channel`'s two-layer discipline (metal1 columns, metal2 tracks —
the top level one layer pair higher): `rcosc_comparator` and `rcosc_top`
adopted it at issue #27, `rcosc_bias` at issue #44's re-spin (the PMOS
gate bus is not planar in metal1), and `rcosc_trim_bank` at issue #50's
re-spin (the `tb<i>` inverter buses and the two rails cross the c-node and
`t<i>` terminal runs). Issue #13's two-row planar trim bank — a resistor
chain with a row of shunt switches above it, wired with
`wire_segment` and since-removed dogleg helpers so each cross-row jog stayed
inside its own resistor's private x-window — survives only in history: it was
planar precisely because pre-#43 every shunt was one nfet, which the
transmission-gate restructure ended. The bias cell's own re-spin (#44)
forced the same move for its own reason ("the PMOS gate bus `pb` must
reach five terminals across the cell and `vl` must reach `SEED`'s gate
across them"), so it too shares the comparator's row-plus-`Channel` and
n-well constructions verbatim (one row of blocks, `P1`/`P2` sharing a
drawn n-well with a `well_island` tap on `vdd`). What
`rcosc_comparator`/`rcosc_top` (issue #27) additionally needed:

- **Multi-finger devices.** `rcosc_comparator`'s `MTAIL` is `nfet_03v3
  W=16u nf=8` — one folded 8-finger `mos_array` call
  (`finger_topology: "parallel"`, the default), not eight separate devices.
  `klt extract` correctly reports it as 8 parallel `W=2u` `nfet`s; `klt
  lvs`'s `options.combine_devices: ["nfet"]` folds them back into the
  reference's single `W=16u` card (see `run_checks.sh`) — scoped to `nfet`
  specifically so it can never quietly merge an unrelated series-resistor
  pair. Two independent `mos_array` calls are used for the `MINP`/`MINN`
  input pair rather than `klt gen diff_pair`'s common-centroid layout: the
  comparator's offset is a second-order contributor to this design's
  accuracy budget (dominated by R/C spread and trim resolution, DR-0003),
  so `diff_pair`'s mandatory guard ring — which would need cutting open on
  both sides to route four terminals out — was not judged worth it here.
- **A two-layer channel router** (`gen_lib.Channel`, used by `build_cells.py`'s
  `Row`/`Channel` helpers). `rcosc_comparator`'s `dn` net has to cross `dp`'s
  own run to the output buffer, which metal1 alone cannot route without a
  short; `rcosc_top`'s wiring between its four sub-blocks is denser still.
  One horizontal track per net in a channel above a row of blocks, reached
  by one vertical column per terminal below it (metal1 columns, metal2
  tracks) makes an arbitrary, non-planar netlist routable.
- **A shared n-well group** (`Composer.draw_nwell` / `klt gen well_island`).
  `rcosc_comparator`'s three PMOS devices share one drawn n-well with a
  `well_island` tap on `vdd` — without it every PMOS body extracts as an
  anonymous floating net and LVS cannot match a `vdd`-bodied reference.
- **A hand-drawn MiM capacitor** (`Composer.add_mim_cap`). `klt gen
  cap_array` has no gf180mcu plate-layer configuration (see "Known `klt`
  gaps" below) — `CTIMING` is the one device in this design drawn from base
  layers (Metal4 bottom plate, inset FuseTop top plate with `CAP_MK`/
  `MIM_L_MK`, `Via4` up to `Metal5`) rather than a `klt gen` primitive,
  sized to clear `mim.enclosing.fusetop.1`/`mim.space.1` with margin. Its
  Metal5 jumper is wider than the other wiring (`TOP_METAL_WIDTH_UM`): in
  this 5LM stack Metal5 is the top metal, whose own minimum width is wider
  than `metal5.width.1` — see "Top-metal width" below.

See `gen_lib.py`'s and `build_cells.py`'s module docstrings for the exact
floorplan and geometric constants (`ROW_GAP_UM`, `TRACK_PITCH_UM`, etc.) of
each cell.

## Known `klt` gaps this build works around (filed upstream)

Each is a genuine `klt gen`/`klt lvs` capability gap for this PDK, not a
design-specific issue — filed per `CLAUDE.md`'s friction protocol against
`2AMLogic/klayout-tools`, kept generic there (the last two entries below are
included for completeness — one worked as documented, needing no new issue):

- **[klayout-tools#1550](https://github.com/2AMLogic/klayout-tools/issues/1550)**
  (closed): `klt gen res_array` had no gf180mcu high-sheet-rho flavor. Later
  builds accept `flavor: "1k"`; the geometry pin here predates it, so the
  resistors are drawn by hand (see "High-sheet-rho resistors" above).
- **[klayout-tools#1551](https://github.com/2AMLogic/klayout-tools/issues/1551)**:
  `klt gen res_array --deck gf180mcu` draws a 219 nm (not the required
  220 nm minimum) end contact at `length_um=1.4965` exactly — reproduced in
  isolation at that one value among the lengths this design used at the
  time (every neighboring length is clean); looks like a half-nanometre
  grid-tie rounding bug in the generator's own contact-size math
  (`1.4965 um = 1496.5 nm` sits exactly on a 1 nm grid boundary).
  `R1`'s schematic value is exactly `1.4965 um`
  (`design/rcosc_trim_bank.sch`), so until issue #677 the build drew it at
  `1.4966 um` and `RFIX` 0.1 nm long (`_R1_LENGTH_NUDGE_UM` /
  `_RFIX_LENGTH_NUDGE_UM`: first `12.8986 um` for issue #337's
  `12.8985 um`, then `3.4397 um` for issue #614's `3.4396 um`), each
  disclosed in the LVS reference's tolerated-parameter delta below, never a
  schematic change.
  **Since issues #677 and #676 the nudges are gone.** Every resistor is
  drawn by hand (see "High-sheet-rho resistors" above) at its `r_length`
  snapped to the 5 nm manufacturing grid, so this design no longer reaches
  the generator bug.
- **(no issue filed, workaround only)** `klt lvs`'s `reference.form:
  "subckt-call"` normalizer (`klayout_tools.netlist_normalize`) only
  converts MOS device calls (anything carrying an `l`/`w` parameter) —
  a resistor `X` call (`r_length`/`r_width` parameters) passes through
  unchanged, so it is never actually converted to a comparable
  plain-element device, and `klt lvs` cannot compare it against the
  layout's real extracted resistor. Worked around by writing this design's
  LVS reference resistors directly in the plain-element `R` form `klt
  extract` itself writes (`R$RBA vdd vh vss 50000 ppolyf_u_1k`), computed
  from the same parsed `r_length`/`r_width` (`build_cells.py`'s
  `_res_r_ohm`) rather than retyped. Not filed as a third issue: this is
  the same underlying gap as klayout-tools#1550 (resistor support is a
  second-class citizen throughout this part of `klt`'s gf180mcu tooling),
  documented here rather than opening a duplicate.
- **[klayout-tools#1555](https://github.com/2AMLogic/klayout-tools/issues/1555)**:
  `klt gen cap_array` rejects the `gf180mcu` PDK family outright
  (`"PDK family 'gf180mcu' has no MiM capacitor plate layers configured --
  supported families: sky130, sg13g2"`). This is the specific gf180mcu
  follow-on issue #1117 (the issue that first added `cap_array`, sky130-only)
  explicitly anticipated splitting out as separate work, and that #1455 later
  filed and closed for `sg13g2` — but no equivalent gf180mcu issue existed
  before this repo hit the gap, so #1555 is that missing follow-on, not a
  duplicate. Worked around by hand-drawing `CTIMING` from base layers
  (`Composer.add_mim_cap`, see "Approach" above) instead of `cap_array` —
  DRC-clean and LVS-matched against `klt extract`'s existing `mim_cap`
  deck-option flavour selection (see below), just without `cap_array`'s
  row-layout/`matched_group_id` conveniences (moot here: `CTIMING` is a
  single fixed-size capacitor, not a matched array).
- **[klayout-tools#10758](https://github.com/2AMLogic/klayout-tools/issues/10758)**
  (*closed upstream 2026-12-24*): the curated `gf180mcu` deck graded
  Metal5 as an ordinary inner level on the 5LM variants
  (`metal5.width.1`, 0.28 um) where the PDK's own deck applies the
  top-metal rules (`MT.1`, 0.44 um for `metal_top=9K`), and disclosed
  none of it. Neither the geometry pin `run_checks.sh` runs nor the
  released build the DRC cross-check ran has the fix, so a `clean` from
  either says nothing about the top metal. Found here as the MiM
  jumper's `MT.1` marker (issue #678); worked around by drawing it
  `TOP_METAL_WIDTH_UM` wide, guarded by `layout/test_gen_lib.py` (see
  "Top-metal width").
- **(worked, not a gap)** `klt extract --deck-option
  mim_cap=cap_mim_1f0_m4m5_noshield` (`rcosc_top`'s `DECK_OPTIONS` in
  `run_checks.sh`) correctly selects this design's `cap_mim_1f0fF` MiM
  density (as opposed to the deck's `cap_mim_2f0_m4m5_noshield` default) —
  this is klayout-tools#1151's `--deck-option` mechanism, already merged
  upstream by the time this issue started; confirmed working as documented,
  not a new gap to file.
- **[klayout-tools#2169](https://github.com/2AMLogic/klayout-tools/issues/2169)**
  (*fixed* in the `2b1e55e5` ERC build, and in every later grader pin): `klt erc`'s pre-fix `ties[]` model
  registered the whole well layer as a conductor and shared its graph
  with `gates[]`, so a declared tie collapsed a real routed layout into
  one electrical island and reported a **false** `erc.supply_short`
  (reproduced four ways in `gf180-drone-fc`'s FRICTION F-034). Hit here
  while building the T1 item-11 supply spec ("Supply ERC" above):
  originally worked around by committing the spec without `ties[]`;
  the ERC build (`0.5.0+g2b1e55e51bb8`) ships the fix — a declared
  well is never a conductor, a tie contributes only its `tap_requires`
  tap sites, and `ties[]` runs in an extraction that cannot alter any
  other rule — so the spec now declares the tie (`Comp` intersected
  with `Nplus`, per the deck's own tap definition) and grades
  `erc.missing_tie` instead of omitting it. Regenerating the report
  with the tie declared reproduced the guarantee on this GDS: still
  exactly 32 `erc.floating_gate` findings, zero supply findings,
  byte-comparable `gates[]` and `coverage`.
- **[klayout-tools#2183](https://github.com/2AMLogic/klayout-tools/issues/2183)**:
  `klt erc` registers no device recognition, so a drawn resistor body is
  indistinguishable from a wire — any block whose topology deliberately
  spans two declared supplies through an on-chip resistor (this block's
  bias ladder and trim chain are exactly that) reports a **false**
  `erc.supply_short` with a spec that declares `Contact`, and likewise a
  MiM cap's top-plate `Via4` reads as a metal-to-metal short across the
  dielectric. Worked around here by omitting `Contact` and `Via4` from
  the supply spec's `vias[]` (each omission justified in the spec's
  `_comment`, measured both ways on the earlier GDS — see "Supply ERC" above):
  the supply-island verdict stays about the metal rails, and the cost —
  every real gate reported as `erc.floating_gate`, 32 findings — is
  disclosed and pre-declared non-blocking by item 11's own text. The
  LVS-side companion of this gap is this file's "LVS reference netlists"
  note: `klt extract`, which *does* recognize device bodies, is what
  keeps device-level connectivity honest.

## LVS reference netlists (`layout/lvs_ref/`)

Not the schematic's own `X...ppolyf_u_1k...`/`X...nfet_03v3...` subckt-call
text verbatim (the resistor-conversion gap above), but **every node is the
schematic's own, bulk terminals included**. NMOS and resistor bulks read
`vss` and PMOS bulks read `vdd`. The layout earns both: the P+ substrate
taps and N+ n-well taps of "Implants and body taps" below. `klt`'s curated
gf180mcu deck joins a drawn `Comp` & `Pplus` tap outside `Nwell` to its
substrate net, so the extraction puts those bulks on `vss`; with the taps
missing or floating they fall back to the synthesized `vsubs` global and LVS
mismatches. (Before issue #674 nothing was drawn and the references
rewrote these terminals to `vsubs`.)

Multi-finger devices (`MTAIL`, `N2`, the complementary comparator's three
pfets) are written `nf=1` at the same total width -- `klt`'s reference
normalizer rejects `nf>1` -- and the drawn fingers are folded back together
by `klt lvs`'s `options.combine_devices` (`layout/run_checks.sh`).

## Implants and body taps (issue #674)

`klt gen mos_array` at the geometry pin draws no source/drain implant, so
`build_cells.py` draws them (`_add_implants_and_taps`): Nplus or Pplus over
every transistor's `Comp`, extended 0.23 um (NP.5a gate overlap, NP.5b
extension), and one body tap directly below every transistor -- `Comp` with
contacts, P+ under an NMOS, N+ under a PMOS inside the group n-well, which
now reaches y = -1.90. The taps of one kind share a Metal1 strap at
y = -1.10: the substrate strap is fed from an NMOS source on `vss`, the well
strap from the `well_island` tap on `vdd`. Measured COMP to COMP, 57 devices have a tap 0.800 um below them
and the other five have a tap 1.620 um below them. Both satisfy the
20 um limit of DF.13/DF.14. The `well_island` taps'
Nplus is redrawn with 0.16 um extension. (The generator cells are still
named `pwell_tap_*`; they are n-well ties.)

`layout/check_implants.py` (run by `run_checks.sh`, and in CI with negative
controls by `test_check_implants.py`) checks the drawn geometry without a
PDK: every `Comp` under the correct implant, at least 0.16 um of implant
enclosure around each tap, every substrate tap
traced through contact and metal to `vss`, every well tap to `vdd`, and a
tap within 20 um of every device. For a PMOS the 20 um reach follows its
connected n-well. For an NMOS the checker uses the DF.14_LV diamond
and edge separation test, including diagonal gaps.

`rcosc_top`'s reference is written hierarchically (`XXBIAS`/`XXTRIM`/
`XXCMPH`/`XXCMPL` subcircuit calls, reading like the schematic) but compared
with `options.flatten_reference: true`, since `klt extract` always emits the
layout side flat — the sub-block `.SUBCKT` bodies in
`layout/lvs_ref/rcosc_top.spice` are byte-identical to the four per-cell
references above, so the hierarchy is verified against exactly what each
cell was already verified against on its own.

`rcosc_trim_bank`'s and `rcosc_top`'s LVS runs additionally opt into
`options.parameter_tolerance: 0.003` (klt's disclosed, opt-in relative
tolerance, `klayout_tools/lvs.py` issue #589). The reference is written from
each resistor's schematic `r_length`; the layout draws that length snapped
to the 5 nm manufacturing grid (issue #677, table in the manufacturing-grid
section below); the tolerance is what lets the compare pass the difference.
0.003 covers the worst case, `R0` at +0.24 %, and less than twice it. (Until
issue #677 it was 0.001, for the 1 nm database unit's own rounding and the
`R1`/`RFIX` nudges.) Every tolerated parameter difference is disclosed in
each cell's `reports/*.lvs.json` `device.parameter_tolerated` entries (both
original values; 8 per cell, `RFIX` and `R0`–`R6`), not silently absorbed.
The other three cells need no tolerance (`status: "match"`, 0 mismatches,
0 tolerated deltas).

## gf180mcu geometry notes

**The LSB trim-bank segment DRC risk `design/README.md` previously flagged
is resolved, empirically, not just asserted**: `rcosc_trim_bank.gds`'s `R0`
(`0.7482 um`, the shortest segment) is DRC-clean as drawn; `klt`'s curated
gf180mcu deck has no resistor minimum-*length* rule at all (only
`poly2.width.1`, a minimum *width* — i.e. perpendicular-to-current-flow —
of `0.18 um`, which every segment's `r_width=2u` clears trivially). The PDK
deck's `SB.13` minimum SAB area does bear on `R0`; its SAB is long enough to
pass at the standard width.

## Manufacturing grid (issue #677)

**Every vertex of every committed cell is on gf180mcu's 0.005 um
manufacturing grid, and `layout/check_grid.py` fails the build on any that
is not.** The pinned curated deck `run_checks.sh` runs has no grid rule. The
PDK's own deck and a current curated deck found 4820 off-grid markers on the
previous `rcosc_top.gds` (`2452839b...`,
[cross-check](drc-crosscheck/2026-12-25/README.md)); on the rebuilt GDS
(`189dc35c...`, before the #675 redraw) both report 0 and no other rule changes
([cross-check](drc-crosscheck/2026-12-25-grid/README.md)).

Where they came from, and what fixes each:

| source | cause | fix |
|---|---|---|
| 7 `res_array` cells (`R0`–`R6`) with off-grid vertices of their own | `klt gen res_array` rounds the poly it draws (`r_length + 0.84 um`) to the 1 nm database unit | `_res_params` snaps `r_length` and `r_width` to the grid before the call |
| 46 instance placements at off-grid offsets | `Row.place`/`place_cell` advance the cursor by each block's width, so the 7 off-grid resistors shifted every later block in `rcosc_trim_bank`, and everything after the trim bank in `rcosc_top` | `Row` keeps its cursor, block edges and `top_um` on the grid |
| hand-drawn routing, vias, wells, MiM capacitor, labels | `_um_to_dbu` rounded to the 1 nm database unit | `_um_to_dbu` snaps to the grid; it is the one place every drawn shape and placement goes through |

In the grid-only rebuild the three MOS-only cells were already on grid and byte-identical.
`rcosc_trim_bank` and `rcosc_top` grew 2 nm at their right edge.

The checker needs only the `klayout` module. `run_checks.sh` runs it after
the build and before any report; CI runs it on the committed cells
(`manufacturing-grid-offline`). It counts every shape's vertices without
merging, so it reports 5944 and 2526 on the previous cells where the decks
reported 4820 and 2268, and 0 on these. `layout/test_check_grid.py` builds
the cases it must catch, including an on-grid sub-cell placed 1 nm off and
an off-grid shape a merge would swallow (KLayout's own `Region.grid_check`
merges first and misses that one).

### Drawn resistor length against the schematic

The schematic is unchanged: `spec/` and `design/` are as DR-0052 and
DR-0055 sized them. The drawn length is `r_length` snapped to the grid, so
it differs from `r_length` by up to 2.5 nm. Regenerate the table with
`build_cells.py --resistor-deltas`; `layout/test_check_grid.py` pins it to
the committed netlist and to the LVS tolerance above. Lengths in um,
resistance `1000 Ω/sq × L / 2 um`:

| resistor | schematic `r_length` | drawn | delta | R schematic | R drawn | R delta |
|---|---|---|---|---|---|---|
| `RFIX` | 3.4396 | 3.440 | +0.4 nm | 1719.80 Ω | 1720.00 Ω | +0.0116 % |
| `R0` | 0.7482 | 0.750 | +1.8 nm | 374.10 Ω | 375.00 Ω | +0.2406 % |
| `R1` | 1.4965 | 1.495 | -1.5 nm | 748.25 Ω | 747.50 Ω | -0.1002 % |
| `R2` | 2.9930 | 2.995 | +2.0 nm | 1496.50 Ω | 1497.50 Ω | +0.0668 % |
| `R3` | 5.9859 | 5.985 | -0.9 nm | 2992.95 Ω | 2992.50 Ω | -0.0150 % |
| `R4` | 11.9719 | 11.970 | -1.9 nm | 5985.95 Ω | 5985.00 Ω | -0.0159 % |
| `R5` | 23.9438 | 23.945 | +1.2 nm | 11971.90 Ω | 11972.50 Ω | +0.0050 % |
| `R6` | 47.8876 | 47.890 | +2.4 nm | 23943.80 Ω | 23945.00 Ω | +0.0050 % |
| `R7` | 95.7751 | 95.775 | -0.1 nm | 47887.55 Ω | 47887.50 Ω | -0.0001 % |

`RBA`, `RBB`, `RBC` (100 um) and `RZ` (32 um) are on grid as sized: no
delta.

**Effect on the trim steps and range.** A trim step's size is its segment's
share of the chain, `R_i / R_chain`. With every segment in series the chain
is 97120.80 Ω schematic against 97122.50 Ω drawn, +0.00175 %, so that is all
the range endpoints move. Each step moves by its own segment's R delta in
the last column: the LSB step (`R0`) grows by 0.24 %, from 0.3852 % to
0.3861 % of the chain, the `R1` step shrinks by 0.10 %, and every other step
moves by under 0.07 %. Where the period follows the chain resistance, that
is a change of about 0.001 % of `fosc` in the LSB step.

Against the previously drawn values (1 nm rounding plus the two nudges:
`R0` 374.0, `R1` 748.5, `R2` 1496.5, `R3` 2993.0, `R4` 5986.0, `R5` 11972.0,
`R6` 23944.0, `R7` 47887.5 and `RFIX` 1720.0 Ω, 97121.5 Ω in all), the snap
moves the chain by +1.0 Ω and no segment by more than 1 Ω, so the
post-layout evidence re-run on this GDS
([`sim/pvt-postlayout`](../sim/pvt-postlayout/README.md)) is expected to
reproduce the previous campaign's deltas, not shift them.

## Top-metal width (issue #678)

**The Metal5 jumper off the MiM top plate is 0.46 um wide
(`gen_lib.TOP_METAL_WIDTH_UM`), not the 0.42 um every other wire is drawn
at.** In this block's 5LM stack Metal5 is the top metal. The PDK's own deck
runs its numbered `metal5` rules only where a metal level is *not* the top
one (`rule_decks/metal.rb`), and the top metal's own deck
(`rule_decks/metaltop.rb`) requires 0.44 um for `metal_top=9K` (`MT.1`).
`WIRE_WIDTH_UM`'s check is against `metal{2..4}.width.1` (0.28 um), and the
pinned curated deck `run_checks.sh` runs has no top-metal rule at all, so a
0.42 um jumper passed both while the PDK deck reported `MT.1` on it
([cross-check](drc-crosscheck/2026-12-25/README.md)). Until issue #678 the
jumper was drawn at `WIRE_WIDTH_UM`.

The [cross-check of the jumper fix before the gate redraw](drc-crosscheck/2026-12-25-top-metal/README.md)
reports no `MT.1`, `MT.2a`, `MT.2b` or `MT.4` marker (all four are among the
771 categories the deck checked), and no other rule appeared or changed
count. The curated report is unchanged rule for rule. `layout/test_gen_lib.py`
guards the width on the geometry `add_mim_cap` draws, since the curated deck
`run_checks.sh` runs would accept the old one; CI runs it with the grid
checker (`manufacturing-grid-offline`).

The jumper and its Metal4 pad set the east edge of the block. Widening
the jumper moved that edge by 0.02 um. The combined layout spans x 0 to
1056.875 um. The LEF `SIZE` and socket outline follow that edge. For the
jumper-only change, the other four cells were byte-identical and the
extraction was unchanged apart from provenance: the MiM capacitor is still
one `cap_mim_1f0_m4m5_noshield` of the same value on the same nets.

## LEF abstract and placement rules (`layout/views/`)

**Status (issue #656): `views/rcosc_top.lef` is the block's LEF abstract,
generated from the committed GDS and checked against it.** It is the view an
integrator places `rcosc_top` through
([2AMLogic/gf180-tiny10-mcu#30](https://github.com/2AMLogic/gf180-tiny10-mcu/issues/30)),
and this section states what it carries: the pin geometry, where a supply
strap lands, which orientations are legal and how far to keep neighbours.
Nothing under `cells/`, `reports/` or `spec/` changed to produce it. Where
the committed GDS limits what the abstract can promise, that is filed as
#658 rather than fixed here.

| | |
|---|---|
| Socket descriptor | `views/rcosc_top.socket.json`: the GDS bounding box as `outline`; eleven entries, one per pin, each at the pin's Metal2 label; and one strap entry more per supply, on its Metal3 rail. GDS coordinates in micrometres |
| LEF abstract | `views/rcosc_top.lef`: `MACRO rcosc_top`, `CLASS BLOCK`, 11 `PIN` blocks, 357 `OBS` shapes across Metal1 to Metal5. Generated by `klt lef-abstract`, never hand-edited |
| `klt lef-abstract` | **13 entries drawn, 0 synthesized, 0 unroutable, no warnings**; `self_check: pass`, `power_pins: pass` (`views/rcosc_top.lef-abstract.json`, which also pins the sha256 of the GDS it read) |
| `views/lef-abstract.sh check` | **passes**: the LEF regenerated from the committed GDS and descriptor is byte-identical to the committed one, the committed report matches the regeneration, and `check_lef.py` passes. `layout/run_checks.sh` runs it as its last step |
| `views/check_lef.py` | **passes** with no PDK and no `klt` (the `klayout` module only), which is why CI can run it (`.github/workflows/offline-suites.yml`, `lef-abstract-offline`). It fails when the LEF, the descriptor, the report or the tables this section restates disagree with the GDS |

### The frame and the header

The GDS bounding box is x 0 to 1056.875 and y **-1.90** to 110.79. Its
lower-left corner is not at the origin, because the body taps of the bottom
row (issue #674) and the n-wells around them lie below the device row. The LEF
puts that corner at
`ORIGIN 0 0` and records in `FOREIGN` the GDS point it sits on, so a LEF
coordinate is the GDS coordinate with 1.90 added to *y*. A reader that
honours `FOREIGN` (KLayout's LEF/DEF reader, the one `klt place-and-route`
merges a DEF through) lands the GDS content on the placed `SIZE` box.

| LEF statement | Value |
|---|---|
| `CLASS` | `BLOCK` |
| `ORIGIN` | `0 0` |
| `FOREIGN` | `rcosc_top 0.0000 -1.9000` |
| `SIZE` | `1056.8750 BY 112.6900` |
| `SYMMETRY` | `X Y` |

`check_lef.py` reads this table and the pin, strap and keep-away tables below. A
row that drifts from the LEF or the GDS fails the check, so the numbers here
cannot go stale while the view is checked.

### Pins

| Pin | `DIRECTION` / `USE` | GDS label (um) | Metal2 `PORT`, LEF frame (um) | Metal3 `PORT`, LEF frame (um) |
|---|---|---|---|---|
| `clk` | `OUTPUT` / `SIGNAL` | (977.065, 110.58) | x 976.855 to 977.275, y 101.98 to 112.69 | none |
| `t0` | `INPUT` / `SIGNAL` | (438.280, 110.58) | x 438.07 to 438.49, y 104.68 to 112.69 | none |
| `t1` | `INPUT` / `SIGNAL` | (455.715, 110.58) | x 455.505 to 455.925, y 105.58 to 112.69 | none |
| `t2` | `INPUT` / `SIGNAL` | (474.650, 110.58) | x 474.44 to 474.86, y 106.48 to 112.69 | none |
| `t3` | `INPUT` / `SIGNAL` | (496.575, 110.58) | x 496.365 to 496.785, y 107.38 to 112.69 | none |
| `t4` | `INPUT` / `SIGNAL` | (524.485, 110.58) | x 524.275 to 524.695, y 108.28 to 112.69 | none |
| `t5` | `INPUT` / `SIGNAL` | (564.370, 110.58) | x 564.16 to 564.58, y 109.18 to 112.69 | none |
| `t6` | `INPUT` / `SIGNAL` | (628.200, 110.58) | x 627.99 to 628.41, y 110.08 to 112.69 | none |
| `t7` | `INPUT` / `SIGNAL` | (739.915, 110.58) | x 739.705 to 740.125, y 110.98 to 112.69 | none |
| `vdd` | `INOUT` / `POWER` | (0.210, 110.58) | x 0 to 0.42, y 102.88 to 112.69 | the strap `PORT` below |
| `vss` | `INOUT` / `GROUND` | (314.850, 110.58) | x 314.64 to 315.06, y 103.78 to 112.69 | the strap `PORT` below |

- **Every pin is one column of metal that reaches the north edge.** Each
  label sits on a 0.42 um wide vertical Metal2 riser ending at y 110.79 (GDS
  frame). A Metal2 `PORT` is two overlapping `RECT`s, because the label point
  lies where two drawn Metal2 boxes meet (the riser and its top stub) and
  `klt lef-abstract` writes one `RECT` per drawn shape containing the
  declared point; the table gives their union. A wire can reach any pin from
  the north on Metal2.
- **The directions are the functional ones.** `clk` is the latch state and
  the block's only output (`design/README.md`); `t0` to `t7` drive the trim
  bank's switch gates. The schematic symbol types every pin `inout` (the
  xschem default), so the descriptor states them. `clk` is `SIGNAL`, not
  `CLOCK`: it is an output, and the integrator defines the clock on it.
- **`OBS` is every other drawn shape on the five routing layers** -- Metal1
  219, Metal2 114, Metal3 21, Metal4 2, Metal5 1 -- so a router crosses no
  metal the block draws, and no drawn metal is left out of the abstract
  (`check_lef.py` compares the two sets). The abstract uses `klt
  lef-abstract`'s default `detailed` mode on purpose: a coarse blockage would
  cover the whole block on every layer, while the block leaves its upper
  layers almost free. The abstract report's `routing_resource` gives the
  number of tracks that run unobstructed from one edge to the other.

| Routing layer | Free tracks |
|---|---:|
| Metal1 | 39 |
| Metal2 | 106 |
| Metal3 | 176 |
| Metal4 | 1846 |
| Metal5 | 123 |

### Supply strap landing

Each supply has a second `PORT`: the block's own Metal3 rail. It is where a
chip supply strap lands.

| Pin | Strap `PORT` |
|---|---|
| `vdd` | `Metal3 RECT 0.0000 102.6700 1027.7850 103.0900` |
| `vss` | `Metal3 RECT 314.6400 103.5700 1033.0650 103.9900` |

- **Where a strap can land: anywhere along either rail, as many as the
  floorplan wants.** Both are 0.42 um wide horizontal Metal3 tracks, the
  highest Metal3 track of their net. In the GDS frame `vdd` runs x 0 to
  1027.785 at y 100.77 to 101.19 and `vss` x 314.64 to 1033.065 at y 101.67
  to 102.09. Nothing is drawn above them: the block's only Metal4 and Metal5
  is the timing MiM, at x 1032.6 to 1056.9 and y 0 to 12. A strap on Metal4 or
  Metal5 can drop its vias onto a rail at any x in the table.
- **How the descriptor says it.** `klt lef-abstract` writes a `PORT` from
  the drawn shape that contains an entry's declared point. The strap entry's
  point is on the rail directly under the pin's own Metal2 riser, where that
  riser's Via2 lands: (0.210, 100.98) for `vdd` and (314.850, 101.88) for
  `vss`, both on 42/0. `check_lef.py` holds each strap entry under its pin's
  label riser and the resulting strap `PORT` to the table above, so a redraw
  that moves a rail, or puts another net's track under an entry, cannot pass
  silently. The label entry stays too, which is the supply's Metal2 `PORT`
  in the pins table.
- **What a rail and its taps may carry ([#658](https://github.com/2AMLogic/gf180-rcosc/issues/658),
  "Supply taps" below).** The nominal gf180mcu tech LEF gives Metal3 0.09 ohm
  per square on 0.54 um, so the rails are about 220 ohm (`vdd`) and 154 ohm (`vss`)
  from end to end. Against the gf180mcu design manual's limits at 85 C, the
  top of the block's range (2.09 mA per um of width, 0.58 mA per via), one
  0.42 um rail or riser may carry 0.88 mA and one Via2 0.58 mA.
  Measured on the pre-implant layout (deck `20261219T162816Z-klt-pex`) at
  `ff` / 3.6 V / 85 C, every tap is inside that limit through trim `0xF0`
  (the largest is comparator-H's 218 uA
  through one Via2, 0.37 of the limit). At trim `0xFF` the ladder tap,
  `vdd_t01`, and its return, `vss_t04`, are over it: 633 uA through one Via2
  each, 1.09 of the limit; every other tap is inside (comparator-H's 230 uA,
  0.40). The layout change that verdict calls for is the operator's to
  schedule (DR-0057). The single Via2 under each supply pin is over the limit
  from trim `0xE0` when the whole block is fed through that pin: 0.85 of the
  limit at trim `0xC0`, 1.02 at `0xE0`, 1.23 at `0xF0`, 1.94 at `0xFF`. A
  strap on each rail takes that current off the pin, and from `0xFF` a second
  strap on the far side of the ladder tap keeps every rail segment inside.
  The new layout awaits EM measurements. Its five substrate feeds share
  a return whose split is unresolved.
  The landing geometry states where a strap may land; what the metal carries
  is `sim/supply-em/README.md`.
- **The descriptor is not `klt socket-check` clean, by design.** That verb's
  `pins` check expects a text label at every entry, so it reports the two
  strap entries as `wrong_layer`; its `outline` check passes. `check_lef.py`
  grades what `socket-check` would have, entry by entry: a label for every
  pin name, drawn metal under every entry, an outline equal to the bounding
  box. Filed as
  [klayout-tools#10916](https://github.com/2AMLogic/klayout-tools/issues/10916).

### Supply taps (`layout/power/`)

**Status (issue #658): `power/rcosc_top.supply-taps.json` is the committed
GDS resolved into supply taps, checked against the GDS and the extraction of
it.** It identifies exclusive terminal feeds and the risers reaching the
shared substrate. It is built by `power/supply_taps.py` from `cells/rcosc_top.gds` and the
extraction of that GDS,
`sim/pvt-postlayout/results/20261226T045955Z-extract/rcosc_top.pex.spice`.

| | |
|---|---|
| What a tap is | One Metal2 riser under the rail with every Via2 cut on the rail above it (`via2_cuts`; one cut in the committed layout), and every device terminal that riser alone feeds |
| `power/supply_taps.py` | Traces each supply from its label, splits the net at the rail and follows metal through contact cuts. It checks exclusive metal paths and ties PMOS bodies to their contacted n-wells. It needs the `klayout` module only |
| `power/rcosc_top.supply-taps.json` | `vdd` has 8 taps and 62 terminals. `vss` has 10 taps and 31 exclusive terminals. The 59 NMOS and resistor bulks share one return through `vss_t00` to `vss_t04`. The map records each riser's box, narrowest width, Via1 and contact counts |
| Check | `power/supply_taps.py --check` regenerates the map and compares byte for byte; `.github/workflows/offline-suites.yml` runs it (`supply-taps-offline`) with `power/test_supply_taps.py` |

Two facts the trace corrects, both read from the GDS:

- **Every riser is 0.42 um wide at its narrowest.** The four latch risers
  with a supply on them are 2.18 um (`vdd`) or 2.03 um (`vss`) wide in a
  bounding box, but only a 0.42 um tall foot at the device is that wide; the
  column above it, up to the rail, is 0.42 um.
- **The trim bank is tapped twice on `vdd`.** Its `p` pad feeds RFIX's supply
  end and nothing else; its `vdd` pad feeds the switches and inverters. The
  trim bank's return leaves through the discharge switch's source, at
  `vss_t04`, not through its own `vss` pad.

The limits, historical currents and the December 19 layout’s verdict are in
[`sim/supply-em/README.md`](../sim/supply-em/README.md). The tech LEF's
`DCCURRENTDENSITY AVERAGE 0.67` is mA per um of width at 125 C, the manual's
Table 14.3 unidirectional column, not a density per um².

**What the trace rates.** The report rates Via2, the Metal2 riser and each
Via1 cut where the current is determined. For a path carrying a fraction of
the shared substrate current the rating is unresolved. The report omits
the width of the Metal1 between those cuts and the contacts inside the four
sub-cells, any further via on
that path, or the contacts, and makes no claim about them. If a tap has to
be re-laid out, the path below its Via1 cuts inside the sub-cell has to be
looked at with it: the ladder tap reaches RFIX's supply end through one
contact.

### Orientations

**Legal: `R0`, `R180` and both mirrors, `MX` and `MY`. Not declared: `R90`,
`R270` and their mirror forms.** The LEF says the same: `SYMMETRY X Y` and no
`R90`.

- **Nothing outside the block constrains it.** No structure in it is
  referenced to a die edge, a seal ring or a neighbour.
- **A mirror prints like the rotations already legal.** A mirror flips one
  in-plane axis; the 180° turn the floorplan uses flips both. So a mirrored
  placement prints every feature with the same axis orientation as `R0` or
  `R180` (vertical stays vertical, horizontal stays horizontal) and, axis by
  axis, with the same left-right and top-bottom asymmetry as one of them:
  `MX` as `R0` along x and `R180` along y, `MY` the other way round. This
  takes process effects to depend on each axis's direction and not on the
  handedness of a layout, which is how every gf180mcu standard cell is
  placed (the libraries declare `SYMMETRY X Y` and rows are mirrored) and
  what the foundry's own SRAM macro declares (`SYMMETRY X Y R90`). Each
  device also keeps its own wells, taps and surroundings, which move with it,
  so the matched pairs inside the block (`P1`/`P2`, `MINP`/`MINN`) stay
  matched.
- **Checked on the committed GDS.** With the top cell instanced once under
  each of the eight orientations, `klt drc --deck gf180mcu` is clean, `klt
  extract` (the deck options above) returns the same 99 devices, 45 nets and
  11 pins, and `klt lvs` (the options above) matches, in all eight. The run
  used the build of the geometry pin `run_checks.sh` declares. It is a
  one-off run, recorded here, not a step of `run_checks.sh`.
- **Why no `R90`.** A 90° turn swaps the axes: the gates and the resistors
  print along the other wafer axis. The rule deck and the extractor accept it
  (the point above), but no committed evidence covers that print and no
  floorplan asks for it, so the abstract does not declare it.
- **Not covered.** Wafer-orientation effects such as implant tilt are
  modelled by nothing in this repository, for the 180° turn as much as for a
  mirror: every electrical result here is a simulation of an extracted
  netlist, and a netlist cannot tell the orientations apart.

### Keep-away to neighbours

The LEF describes the metal and the placement boundary. Apply the
well, diffusion and implant spacing below when placing a neighbour. The sides are those of the
LEF frame, which is the GDS frame: the pins are at the north.

How far inside the `SIZE` box the nearest drawn shape of each layer stays:

| Layer | West | East | South | North |
|---|---|---|---|---|
| N-well (21/0) | 401.69 | 27.73 | 0.00 | 21.21 |
| Diffusion, COMP (22/0) | 317.45 | 28.38 | 0.50 | 50.79 |
| Pplus (31/0) | 1.430 | 34.290 | 0.340 | 50.560 |
| Nplus (32/0) | 317.220 | 28.220 | 0.340 | 50.560 |

- **The n-well touches the south edge**: five well islands of the bottom row
  end exactly on it. Diffusion stays 0.5 um inside on the south (the body
  taps, down to GDS y -1.40) and far inside on the other three sides. After
  the 180° turn of the floorplan the pins are at the placed south and this
  well edge at the placed north.

The rules, from the GF180MCU design rules' 3.3 V column (the ones `klt drc
--deck gf180mcu` and the PDK's own magic deck enforce):

| Between | Rule | um |
|---|---|---|
| N-well and N-well at the same potential | NW.2a | 0.60 |
| N-well and N-well at different potentials | NW.2b | 1.40 |
| N-diffusion outside a well and an N-well | DF.8 | 0.43 |
| Diffusion and diffusion | DF.3a_LV | 0.28 |
| P-ohmic tap and an N-well | DF.5 | 0.12 |
| Pplus and Pplus | PP.2 | 0.400 |
| Nplus and Nplus | NP.2 | 0.400 |

The minimum gap between this block's `SIZE` box and a neighbour's own
boundary is `max(0, rule - inset above + overhang)`, where the overhang is
the distance the facing feature extends past its neighbour's boundary toward
this block (negative for an inset). Use the largest gap required by the
facing features. For a feature that reaches the neighbour's boundary:

| Neighbour's feature, toward this block's | West, east, north | South |
|---|---|---|
| N-well at the same potential, toward the n-well | 0 | 0.60 |
| N-well at a different potential, toward the n-well | 0 | 1.40 |
| N-diffusion, toward the n-well | 0 | 0.43 |
| P-ohmic tap, toward the n-well | 0 | 0.12 |
| N-well, toward the diffusion | 0 | 0 |
| Diffusion, toward the diffusion | 0 | 0 |
| Pplus and Pplus | 0 | 0.060 |
| Nplus and Nplus | 0 | 0.060 |

At the south edge either implant has 0.340 um of inset. A facing
same-type implant flush with the neighbour's boundary needs a further
0.060 um between outlines. A 0.060 um inset on the neighbour provides
that spacing at abutment. Reflect the side assignments with the macro.

Include each neighbour's overhang when calculating the gap. The `gf180mcu_fd_sc_mcu9t5v0`
end cap, for instance, draws its n-well 2.93 um past its LEF boundary, so
beside this block's south edge it needs a 3.53 um gap at the same well
potential and 4.33 um at a different one, and it may abut on the other three
sides. The 5 V and 6 V diffusion spacing (0.36 um) clears the south inset as
the 3.3 V one does.

### What this does and does not prove

The abstract is the committed GDS: `check_lef.py` fails if a `PIN` or `OBS`
shape is not drawn metal or drawn metal is missing from the abstract, if the
report does not pin the GDS, or if a fact restated above drifts. The
orientation and keep-away statements are rule arithmetic and deck runs on the
committed GDS. Not shown:

- that a router or a PDN generator accepts the abstract: no place-and-route
  run has put an instance through one with it;
- any timing: the block has no Liberty view;
- a lifetime for the supply rails and their taps: #658 compares their
  currents with the design manual's limits, which buy a T0.1 above 100 k
  hours at an 85 C junction; nothing models lifetime;
- the keep-away beside a particular neighbour: that is the neighbour's
  overhang in the formula, and a DRC of the assembled chip;
- a silicon-level effect of any orientation, for any block placed on this
  PDK.

### Reproducing

```bash
layout/views/lef-abstract.sh                 # check: regenerate, compare, verify
layout/views/lef-abstract.sh regen           # rewrite views/rcosc_top.lef and its report
uv run --no-project --with klayout python3 -I layout/views/check_lef.py
python3 -I -m pytest -p no:cacheprovider layout/views/test_check_lef.py
python3 -I -m pytest -p no:cacheprovider layout/views/test_lef_abstract.py
```

`layout/run_checks.sh` runs the check as its last step. The view's `klt` pin
is `LEF_KLT_VERSION` in `views/lef-abstract.sh`: a build whose `lef-abstract`
writes `FOREIGN` with the GDS frame shift (klayout-tools#9153), which the
geometry and ERC pins in `run_checks.sh` predate. The last two lines need the
`klayout` module installed. The report's verdicts -- every entry drawn and
routable, no warning, `self_check` and `power_pins` passing -- are read by
`check_lef.py` alone (issue #707): `check` compares the committed report with
the regeneration first, so the committed report passing is the regeneration
passing, and `regen` says it wrote the view only once the checker passes.
