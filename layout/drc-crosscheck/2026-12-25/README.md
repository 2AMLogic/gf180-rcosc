# DRC cross-check of `rcosc_top` (2026-12-25, issue #672)

**Update (issue #677):** the `*_OFFGRID` / `*.ongrid.*` rows below are
resolved. [The rerun on the rebuilt GDS](../2026-12-25-grid/README.md)
reports 0 grid markers on both decks and no other change; everything below
describes the GDS as it stood, `2452839b…`.

**Result: `rcosc_top` is not DRC clean.** The PDK's own deck and a current
released curated deck both report violations on the committed GDS, and most of
them are real layout defects. The committed item 3 report
(`layout/reports/rcosc_top.drc.json`, klt 0.4.0, `clean`) is correct about its
own rules; it has no rule for any of this. Item 3 should be read as **not met**.

Nothing here changes a layout, a deck pin or a report under `layout/reports/`.

## What was run

Input for both decks: `layout/cells/rcosc_top.gds`,
sha256 `2452839b6f43156ce0eb8aa51869243dbdee07578a85af9047ff71260d44ba26`.

| | native PDK deck | curated deck |
|---|---|---|
| report | [`native.json.gz`](native.json.gz) | [`curated.json.gz`](curated.json.gz) |
| klt | released `klayout-tools==0.10.10` (`a798840b`), via `uvx` | same |
| KLayout | 0.30.12 (klt warns it was tested with 0.30.14) | 0.30.12 (same warning) |
| deck | `gf180mcu.drc`, `sha256:e7c7d2597890cfcb4cf0e5312f5652051a119fb3e1cc1772a6e5c04594bc65d8` | `gf180mcu`, `sha256:7c0dac6079468624089ff27ed55de0b45b9718653d7798c26fff1833df1f848c` |
| deck tree | `sha256:8af3b4875893f3ffbff639bd7e2966c5e3b9b27f70d03e86d6da46ca9510fbc4` | n/a |
| PDK | gf180mcuC, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` | n/a |
| deck options | `variant=C metal_top=9K metal_level=5LM mim_option=B run_mode=deep threads=2`, all decks | none |
| result | `violations`: 5627 markers, 45 rules | `violations`: 4975 markers, 26 rules |

open_pdks `f6eeac7d…` is the worker install and the one
`layout/views/rcosc_top.lef-abstract.json` records.
`.github/workflows/cell-generator.yml` pins `c6d73a35…`, which was not run.

Rerun with [`run.sh`](run.sh) (pass a new output directory if the GDS changes).
Per-rule counts and locations are in [`markers.md`](markers.md).

### Native coverage

- **771 rule categories declared**, checked as an exact set against
  [`native.expected-categories.txt`](native.expected-categories.txt)
  (`--expect-rule-categories-file`). The set is the 763 the deck declares on an
  empty layout plus the 8 density categories that `rule_decks/density.rb`
  declares only when the limit is violated (`DCF.1b`, `PL.8`, `M1.4`–`M5.4`,
  `MT.3`).
- The deck log shows `DCF.1d` and `DBU` also evaluated. Both declare a category
  only on failure, so both passed and appear in no list.
- Other log-versus-category name differences are labels only:
  `ANT.16_iii_ANT.15_M4/M5_MIMB` are reported as `…ANT.14_…`, `LPW.3_LV` as
  `LPW.3`, and `MSLOT1.0`–`5.0` and `NP.5b` have no `Executing rule` log line.
  No rule was dropped.
- Rules for other stacks and options (6LM, 30 kÅ top metal, MIM option A) are
  not part of this option set.

The curated run evaluated 79 rules, found 49 inapplicable (no matching
geometry) and skipped none. `36/10` is its only drawn layer without a rule.

### Negative control

[`plant.py`](plant.py) copies the GDS and adds two Metal3 squares 0.10 µm apart
(minimum 0.28). Each deck was rerun with identical options on the copy
(`negctl-*.json.gz`):

| deck | rule | unplanted | planted | marker at the planted location (µm) |
|---|---|---|---|---|
| native | `M3.2a` | 0 | 1 | (501.000, 200.000) – (501.100, 201.000) |
| curated | `metal3.space.1` | 0 | 1 | (501.000, 200.000) – (501.100, 201.000) |

No other rule count changed.

## Classification

Classes: **real** (the drawn geometry breaks the rule), **die** (a density rule
that applies to a whole die), **artifact** (a report of something that is not a
separate defect). "Count" is placed instances in `rcosc_top`; the native deck
runs in deep mode and counts once per cell definition, which differs only for
`NP.5dii` (24 markers, 40 placed). Coordinates of an example marker are given in
µm; `markers.md` gives the extent of each rule.

### Native deck (45 rules)

| rule | rule text | count | class | location (example) and reason | issue |
|---|---|---|---|---|---|
| `DF.12` | COMP not covered by Nplus or Pplus is forbidden | 62 | real | every `mos_array`, e.g. (316.130, 0.000)–(317.970, 2.000). No implant is drawn on any transistor. | #674 |
| `NP.5dii` | Nplus extension beyond COMP inside Nwell ≥ 0.02 µm | 40 | real | the five ring taps, e.g. x = 411.860, y = 0–1.840. Nplus equals COMP: zero extension. | #674 |
| `PL.4_LV` | Poly2 end cap beyond COMP ≥ 0.22 µm | 167 | real | `mos_array` gates, e.g. (316.330–317.770, y = 0). Poly ends flush with COMP. | #675 |
| `DF.6_LV` | COMP extension beyond gate ≥ 0.24 µm | 167 | artifact | same edges as `PL.4_LV`. The source/drain overhang itself is 0.42 µm; the marker comes from the coincident poly and COMP edges and should clear with the end cap. | #675 |
| `CO.7` | COMP contact to Poly2 ≥ 0.15 µm | 170 | real | e.g. (316.450, 0.778)–(316.550, 1.222). The space is 0.10 µm. | #675 |
| `PL.5a_LV` | field Poly2 to unrelated COMP ≥ 0.1 µm | 32 | real | trim-switch arrays, e.g. (556.970–557.240, y = 12.500). The gate pad sits on the COMP edge. | #675 |
| `PL.5b_LV` | field Poly2 to related COMP ≥ 0.1 µm | 32 | real | same edges as `PL.5a_LV`. | #675 |
| `HRES.4` | RESISTOR overlap of Poly2 resistor ≥ 0.4 µm | 13 | real | every `res_array`, e.g. `rba_2` (1.610–102.450, y = 0–2). The marker is flush with the poly width edges. | #676 |
| `HRES.8` | SAB to contact on Poly2 resistor ≥ 0.22 µm | 26 | real | resistor heads, e.g. (1.929, 0.693)–(2.031, 1.307). The space is 0.10 µm. | #676 |
| `HRES.9` | SAB overlap of Poly2 resistor in width ≥ 0.28 µm | 26 | real | resistor long edges, e.g. (1.749–102.311, y = 0). Overlap is zero. | #676 |
| `HRES.10` | Pplus overlap of SAB exactly 0.1 µm | 13 | real | resistor bodies, e.g. (2.029–102.031, y = 0–2). Pplus is the same box as SAB. | #676 |
| `HRES.12a` | RES_MK length coincides with resistor length (set by Pplus space) | 13 | real | same bodies. Pplus covers the body, so there is no Pplus space to define the length. | #676 |
| `SB.4` | salicide block to contact ≥ 0.15 µm | 26 | real | resistor heads, e.g. (1.929, 0.777)–(2.031, 1.223). The space is 0.10 µm. | #676 |
| `SB.10` | Poly2 extension beyond salicide block ≥ 0.22 µm | 26 | real | resistor long edges, e.g. (1.810–102.250, y = 0). Extension is zero. | #676 |
| `SB.13` | SAB area ≥ 2 µm² | 1 | real | `r0_4`, (428.660, 0)–(429.408, 2). Area is 1.496 µm². | #676 |
| `MT.1` | top metal width ≥ 0.44 µm | 1 | real | MiM jumper, (1029.213, 5.790)–(1042.633, 6.210). Metal5 is 0.42 µm wide. | #678 |
| `comp_OFFGRID` | vertex off the 0.005 µm grid (all `*_OFFGRID`) | 244 | real | e.g. (438.948, 0.000) | #677 |
| `contact_OFFGRID` | 〃 | 808 | real | e.g. (439.048, 0.890) | #677 |
| `poly2_OFFGRID` | 〃 | 494 | real | e.g. (439.368, 0.000) | #677 |
| `nplus_OFFGRID` | 〃 | 32 | real | e.g. (956.533, 0.000) | #677 |
| `pplus_OFFGRID` | 〃 | 22 | real | e.g. (429.408, 0.000) | #677 |
| `nwell_OFFGRID` | 〃 | 16 | real | e.g. (869.473, -0.650) | #677 |
| `sab_OFFGRID` | 〃 | 22 | real | e.g. (429.408, 0.000) | #677 |
| `res_mk_OFFGRID` | 〃 | 22 | real | e.g. (429.408, 0.000) | #677 |
| `resistor_OFFGRID` | 〃 | 22 | real | e.g. (429.408, 0.000) | #677 |
| `cap_mk_OFFGRID` | 〃 | 4 | real | MiM, e.g. (1018.923, 0.500) | #677 |
| `mim_l_mk_OFFGRID` | 〃 | 4 | real | MiM, e.g. (1018.923, 0.500) | #677 |
| `fusetop_OFFGRID` | 〃 | 4 | real | MiM, e.g. (1019.423, 1.000) | #677 |
| `metal1_OFFGRID` | 〃 | 1580 | real | e.g. (963.023, 0.000) | #677 |
| `via1_OFFGRID` | 〃 | 788 | real | e.g. (836.643, 11.340) | #677 |
| `metal2_OFFGRID` | 〃 | 446 | real | e.g. (836.563, 11.260) | #677 |
| `via2_OFFGRID` | 〃 | 212 | real | e.g. (434.258, 102.550) | #677 |
| `metal3_OFFGRID` | 〃 | 72 | real | e.g. (434.178, 102.470) | #677 |
| `via3_OFFGRID` | 〃 | 8 | real | e.g. (1018.503, 5.870) | #677 |
| `metal4_OFFGRID` | 〃 | 8 | real | e.g. (1018.423, 0.000) | #677 |
| `via4_OFFGRID` | 〃 | 8 | real | e.g. (1029.293, 5.870) | #677 |
| `metal5_OFFGRID` | 〃 | 4 | real | e.g. (1029.213, 5.790) | #677 |
| `DCF.1b` | global COMP + dummy density ≥ 25 % | 1 | die | whole cell extent, (0, -0.650)–(1042.633, 110.690) | none |
| `PL.8` | Poly2 coverage over the die ≥ 14 % | 1 | die | whole extent | none |
| `M1.4` | Metal1 coverage over the die > 30 % | 1 | die | whole extent | none |
| `M2.4` | Metal2 coverage over the die > 30 % | 1 | die | whole extent | none |
| `M3.4` | Metal3 coverage over the die > 30 % | 1 | die | whole extent | none |
| `M4.4` | Metal4 coverage over the die > 30 % | 1 | die | whole extent | none |
| `M5.4` | Metal5 coverage over the die > 30 % | 1 | die | whole extent | none |
| `MT.3` | top metal coverage over the die > 30 % | 1 | die | whole extent | none |

The density rules are met by fill at chip assembly. This block has no fill, and
adding it is out of scope here.

### Curated deck (26 rules)

| rule | rule text | count | class | location and reason | issue |
|---|---|---|---|---|---|
| `comp.coverage.1` | COMP not covered by Nplus or Pplus | 62 | real | same shapes as `DF.12` | #674 |
| `nplus.enclosing.comp.1` | Nplus extension beyond NCOMP ≥ 0.16 µm | 40 | real | five ring taps, e.g. (411.860, 0)–(411.860, 1.840). Extension is zero. The curated rule cites `NP.5b` and applies 0.16 µm to every edge; inside Nwell the PDK limit is 0.16 µm (`NP.5di`) or 0.02 µm (`NP.5dii`) depending on the well overlap. Zero fails either. | #674 |
| `poly2.enclosing.sab.1` | Poly2 extension beyond related SAB | 26 | real | same edges as `SB.10` | #676 |
| `sab.separation.contact.1` | SAB spacing to contact | 26 | real | same as `SB.4` | #676 |
| `sab.area.1` | minimum SAB area | 1 | real | same as `SB.13` | #676 |
| `cap_mk.ongrid.1`, `comp.ongrid.1`, `contact.ongrid.1`, `fusetop.ongrid.1`, `metal1.ongrid.1`, `metal2.ongrid.1`, `metal3.ongrid.1`, `metal4.ongrid.1`, `metal5.ongrid.1`, `mim_l_mk.ongrid.1`, `nplus.ongrid.1`, `nwell.ongrid.1`, `poly2.ongrid.1`, `pplus.ongrid.1`, `res_mk.ongrid.1`, `resistor.ongrid.1`, `sab.ongrid.1`, `via1.ongrid.1`, `via2.ongrid.1`, `via3.ongrid.1`, `via4.ongrid.1` (21 rules) | vertex on the 0.005 µm grid | 4820 | real | per-layer counts and locations equal the native `*_OFFGRID` rows | #677 |

## Item 3 status

The five real-defect follow-ups (#674–#678) each affect item 3. The grader in
`signoff/` still reports it `met`, because it reads the unchanged 0.4.0 report;
that grade does not describe the cell's state under the PDK deck.

## Limits

- `klt gen mos_array` in 0.10.10 draws implants and a 0.25 µm end cap, so part
  of this comes from the 0.4.0 geometry pin (#204). The pin is unchanged here.
- The missing substrate tap noted in #674 was found by reading the geometry.
  Neither deck reports it: there is no P+ tap region to measure from.
- The electrical effect of the resistor findings (#676) and of the missing
  implants is not simulated or verified here.
