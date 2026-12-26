# DRC cross-check of `rcosc_top` after the gate-geometry fix (issue #675)

The run of [`../2026-12-25/`](../2026-12-25/README.md), repeated unchanged on the
rebuilt layout:

```
layout/drc-crosscheck/2026-12-25/run.sh layout/drc-crosscheck/2026-12-25-issue675
```

Input: `layout/cells/rcosc_top.gds`, sha256
`b52a8df8c1f5dde8af7e38ad74c6ea24b7199fe279c48d86d4494380ab4f07a2`. Decks, klt,
KLayout, PDK revision and options are those of the #672 run (PDK deck with
`variant=C metal_top=9K metal_level=5LM mim_option=B run_mode=deep threads=2`).

**`rcosc_top` is still not DRC clean.** The five gate-geometry rules are gone;
the rest belong to their own issues and are not waived.

| Rule (PDK deck) | `2452839b…` | `b52a8df8…` |
|---|---|---|
| `PL.4_LV` | 167 | 0 |
| `DF.6_LV` | 167 | 0 |
| `CO.7` | 170 | 0 |
| `PL.5a_LV` | 32 | 0 |
| `PL.5b_LV` | 32 | 0 |

No rule fires on the new GDS that did not fire on the old one, on either deck,
and the planted-violation control still reports its marker on both.

Still firing (per-rule counts in [`markers.md`](markers.md)):

| Rules | Issue |
|---|---|
| `DF.12`, `NP.5dii`; curated `comp.coverage.1`, `nplus.enclosing.comp.1` | #674 |
| `HRES.4/8/9/10/12a`, `SB.4/10/13`; curated `poly2.enclosing.sab.1`, `sab.separation.contact.1`, `sab.area.1` | #676 |
| every `*_OFFGRID` (PDK) and `*.ongrid.1` (curated) | #677 |
| `MT.1` | #678 |
| `DCF.1b`, `PL.8`, `M1.4`–`M5.4`, `MT.3` | none: whole-die density |

The other counts equal the old ones, except `NP.5dii`: 24 markers before, 40
now, for the same 40 placed shapes. The deep-mode run counts once per cell
definition, and the ring taps are no longer shared definitions.
