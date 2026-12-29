# DRC cross-check of `rcosc_top` after the manufacturing-grid fix (2026-12-25, issue #677)

**Result: the off-grid findings of [the first cross-check](../2026-12-25/
README.md) are gone on both decks, and nothing else changed.** `rcosc_top` is
still not DRC clean: every remaining rule fired with the same count on the
previous GDS and belongs to another issue (#674–#678).

This is the same run as the first cross-check -- [`../2026-12-25/run.sh`](../2026-12-25/run.sh)
with this directory as its output -- on the rebuilt GDS. Nothing under
`layout/cells/` or `layout/reports/` is changed by it.

## What was run

Input for both decks: `layout/cells/rcosc_top.gds`,
sha256 `189dc35c77a04e69ab63f8e3a69a7954029414c48bb0255c26ba28ef47c598e3`
(previously `2452839b6f43156c…`).

| | native PDK deck | curated deck |
|---|---|---|
| report | [`native.json.gz`](native.json.gz) | [`curated.json.gz`](curated.json.gz) |
| klt | released `klayout-tools==0.10.10` (`a798840b`), via `uvx` | same |
| KLayout | 0.30.12 (klt warns it was tested with 0.30.14) | 0.30.12 (same warning) |
| deck | `gf180mcu.drc`, `sha256:e7c7d259…` (unchanged) | `gf180mcu`, `sha256:7c0dac60…` (unchanged) |
| PDK | gf180mcuC, open_pdks `f6eeac7d…` (unchanged) | n/a |
| deck options | `variant=C metal_top=9K metal_level=5LM mim_option=B run_mode=deep threads=2`, all decks | none |
| result | `violations`: **807** markers, **24** rules (were 5627, 45) | `violations`: **155** markers, **5** rules (were 4975, 26) |

The 771 declared rule categories were checked as the same exact set as the
first run ([`native.expected-categories.txt`](native.expected-categories.txt)
is identical to it). Per-rule counts and locations are in
[`markers.md`](markers.md).

## The grid findings

| | native `*_OFFGRID` (21 rules) | curated `*.ongrid.*` (21 rules) |
|---|---|---|
| previous GDS `2452839b…` | 4820 | 4820 |
| this GDS `189dc35c…` | **0** | **0** |

All 21 layers of both decks are clear, on the GDS and on the planted copy
(`negctl-*.json.gz`). `layout/check_grid.py`, which `layout/run_checks.sh`
and CI run, guards this from here on; it reports 5944 and 2526 off-grid
vertices on the previous `rcosc_top` and `rcosc_trim_bank` and 0 on these,
because it counts every shape's vertices where the decks count after merging.

## No rule category appeared or grew

Comparing each report with its counterpart in `../2026-12-25/`:

- **No category fires that did not fire before**, on either deck or either
  negative control. `contact.width.1` in particular does not fire: the fix
  snaps every resistor length to the 5 nm grid, which replaces the 0.1 nm
  nudges that worked around klayout-tools#1551.
- **Every remaining rule has exactly its previous count** (per-rule tables in
  both `markers.md` files). Marker positions move only with the snapped row,
  by 2 nm across the block (x to 1042.635 µm).

## Rules still firing

| issue | native | curated |
|---|---|---|
| #674 implants and taps | `DF.12` 62, `NP.5dii` 24 (40 placed) | `comp.coverage.1` 62, `nplus.enclosing.comp.1` 40 |
| #675 gate geometry | `PL.4_LV` 167, `DF.6_LV` 167, `CO.7` 170, `PL.5a_LV` 32, `PL.5b_LV` 32 | none |
| #676 resistor layers | `HRES.4` 13, `HRES.8` 26, `HRES.9` 26, `HRES.10` 13, `HRES.12a` 13, `SB.4` 26, `SB.10` 26, `SB.13` 1 | `poly2.enclosing.sab.1` 26, `sab.separation.contact.1` 26, `sab.area.1` 1 |
| #678 Metal5 jumper | `MT.1` 1 | none (the curated deck has no rule for it) |
| none (met by fill at assembly) | `DCF.1b`, `PL.8`, `M1.4`–`M5.4`, `MT.3`, 1 each | none |

`SB.13` and `sab.area.1` moved with `R0`: its body is now 0.750 µm long, so
the marker is (428.660, 0)–(429.410, 2), 1.500 µm² against a 2 µm² minimum.

## Negative control

Unchanged from the first run: [`../2026-12-25/plant.py`](../2026-12-25/plant.py)
adds two Metal3 squares 0.10 µm apart. Each deck was rerun on the copy
(`negctl-*.json.gz`): `M3.2a` and `metal3.space.1` go from 0 to 1 at
(501.000, 200.000) – (501.100, 201.000), and no other rule count changes.

## Limits

The first cross-check's limits still apply: the geometry pin is unchanged,
so `klt gen mos_array` still draws no implants and a 0.25 µm end cap, and
neither deck reports the missing substrate tap noted in #674.
