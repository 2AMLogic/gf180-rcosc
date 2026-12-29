# DRC cross-check of `rcosc_top` after the top-metal width fix (2026-12-25, issue #678)

**Result: `MT.1` no longer fires, and nothing else changed.** The Metal5
jumper of the MiM capacitor is now 0.46 µm wide against the 0.44 µm the PDK
requires, and the PDK's own deck reports no top-metal width, spacing, wide-run
or area marker on it. `rcosc_top` is still not DRC clean: every other rule
that fired before fires with the same count and belongs to another issue
(#674–#676) or to die-level density.

This is the same run as the two earlier cross-checks --
[`../2026-12-25/run.sh`](../2026-12-25/run.sh) with this directory as its
output -- on the rebuilt GDS. Nothing under `layout/cells/` or
`layout/reports/` is changed by it.

## What was run

Input for both decks: `layout/cells/rcosc_top.gds`,
sha256 `179407db024c88f42ee7001a6c75ec384446eb2d863f80f0438021e98be82b5d`
(previously `189dc35c77a0…`, before that `2452839b6f431…`).

| | native PDK deck | curated deck |
|---|---|---|
| report | [`native.json.gz`](native.json.gz) | [`curated.json.gz`](curated.json.gz) |
| klt | released `klayout-tools==0.10.10` (`a798840b`), via `uvx` | same |
| KLayout | 0.30.12 (klt warns it was tested with 0.30.14) | 0.30.12 (same warning) |
| deck | `gf180mcu.drc`, `sha256:e7c7d259…` (unchanged) | `gf180mcu`, `sha256:7c0dac60…` (unchanged) |
| deck tree | `sha256:8af3b487…` (unchanged) | n/a |
| PDK | gf180mcuC, open_pdks `f6eeac7d…` (unchanged) | n/a |
| deck options | `variant=C metal_top=9K metal_level=5LM mim_option=B run_mode=deep threads=2`, all decks | none |
| result | `violations`: **806** markers, **23** rules (were 807, 24) | `violations`: **155** markers, **5** rules (unchanged) |

The 771 declared rule categories were checked as the same exact set as the
two earlier runs ([`native.expected-categories.txt`](native.expected-categories.txt)
is identical to theirs), and none was skipped. Per-rule counts and locations
are in [`markers.md`](markers.md).

## The top-metal finding

| rule | limit (`rule_decks/metaltop.rb`, `metal_top=9K`) | previous GDS `189dc35c…` | this GDS `179407db…` |
|---|---|---|---|
| `MT.1` | top metal width ≥ 0.44 µm | 1 | **0** |
| `MT.2a` | top metal spacing ≥ 0.46 µm | 0 | **0** |
| `MT.2b` | space to a wide top-metal run ≥ 0.6 µm | 0 | **0** |
| `MT.4` | top metal area ≥ 0.5625 µm² | 0 | **0** |
| `MT.3` | top metal coverage over the die > 30 % | 1 | 1 (die-level, see below) |

The previous marker was the whole jumper, (1029.215, 5.790) – (1042.635,
6.210) µm, 0.42 µm wide -- the width every other wire of this layout is drawn
at, which the pinned curated deck accepts because it has no top-metal rule.
The jumper and the Metal4 pad it lands on are now 0.46 µm wide: the jumper is
(1029.195, 5.770) – (1042.655, 6.230) µm, 6.19 µm². All four rules are in the
771 checked categories, so the zeros are computed, not omitted.

## No rule category appeared or grew

Comparing each report with its counterpart in
[`../2026-12-25-grid/`](../2026-12-25-grid/README.md):

- **No category fires that did not fire before**, on either deck or either
  negative control, and `MT.1` is the only one that stopped.
- **Every remaining rule has exactly its previous count.** The curated
  reports are unchanged rule for rule: the curated deck has no rule for the
  top metal, so the fix is invisible to it.
- Marker positions are unchanged except that the eight die-level markers now
  span the cell to its new east edge, x = 1042.655 µm (was 1042.635): the
  widened jumper is the easternmost shape of the block.

## Rules still firing

| issue | native | curated |
|---|---|---|
| #674 implants and taps | `DF.12` 62, `NP.5dii` 24 (40 placed) | `comp.coverage.1` 62, `nplus.enclosing.comp.1` 40 |
| #675 gate geometry | `PL.4_LV` 167, `DF.6_LV` 167, `CO.7` 170, `PL.5a_LV` 32, `PL.5b_LV` 32 | none |
| #676 resistor layers | `HRES.4` 13, `HRES.8` 26, `HRES.9` 26, `HRES.10` 13, `HRES.12a` 13, `SB.4` 26, `SB.10` 26, `SB.13` 1 | `poly2.enclosing.sab.1` 26, `sab.separation.contact.1` 26, `sab.area.1` 1 |
| none (met by fill at assembly) | `DCF.1b`, `PL.8`, `M1.4`–`M5.4`, `MT.3`, 1 each | none |

## Negative control

Unchanged from both earlier runs: [`../2026-12-25/plant.py`](../2026-12-25/plant.py)
adds two Metal3 squares 0.10 µm apart. Each deck was rerun on the copy
(`negctl-*.json.gz`): `M3.2a` and `metal3.space.1` go from 0 to 1 at
(501.000, 200.000) – (501.100, 201.000), and no other rule count changes.

## Limits

The first cross-check's limits still apply: the geometry pin is unchanged,
so `klt gen mos_array` still draws no implants and a 0.25 µm end cap, and
neither deck reports the missing substrate tap noted in #674. The curated
deck's clean result for the top metal is not evidence of anything: only the
PDK deck checks it.
