# sim/row4-layout-gap - bank candidates measured on their own rebuilt layout (issue #612, row 4 `ss` span)

Follow-up to #337 (operator ruling 2026-12-09, `r33-q62`). [0054](../../spec/decision-records/0054-row4-w25r75-landed-in-schematic-netlist-and-layout-drc-clean-lvs-match-ss-span-5-37-pt-on-the-rebuilt-extraction.md)
left row 4 open: the landed `w2.5r75` bank reads `ss` span 5.37 pt on its own extraction (4.9 pt window) against 4.84 pt as netlist text. Outcome and
reading: [0055](../../spec/decision-records/0055-row4-w2-5r20-clears-the-ss-span-on-its-own-rebuilt-layout-4-43-pt-the-text-to-layout-gap-is-the-calibration-code.md).
Append-only. All SPICE is `klt sim --batch-set ... --backend batch --wait-for-capacity 600` via `sim/row4-w25r75/run.sh`; no local solver loop.

## Tools

- `build_candidate.py w<K>r<P> OUT` - a candidate's OWN layout and extraction, in a scratch tree. The 16 bank pass devices at K x the pre-#337 widths,
  `RFIX` at P % of the pre-#337 length (17.198 um); `layout/build_cells.py`, `gen_lib.py`, `netlist_parse.py` and the schematic netlist are copied and
  edited in the copy (only the `RFIX` layout nudge constant follows the candidate's length, klayout-tools#1551), the cells are drawn with the pinned
  toolchain (klayout-tools 0.4.0 / klayout 0.30.12, a venv outside the repo on `PATH`), then the committed recipe of `sim/cmph-fix/gen_dut.py`
  (`klt extract --parasitics`, P3 ladder x0.70). Nothing under `layout/` or `design/` is written.
  **Control**: `w2.5r75` through this script reproduces the committed `layout/cells/rcosc_top.gds` byte for byte and the committed
  `20261207T112213Z-extract-w25r75/rcosc_top_p3_cmphfix.spice` body (`results/*-build-control-w2.5r75`).
- `gen.py DUT.spice calib|stage|iq ...` - the `sim/row4-w25r75/gen.py` benches on a named DUT. `tables.py stage|calib RUNDIR` - the same tables, with a
  subset of dies allowed (`ss` only runs).

## Results (every number is `ss` / 27 C unless a die is named; `table.md` in each run directory)

- `*-build-<name>`: GDS, extraction (`pex/`), settled DUT, edited netlist and build log of each candidate (`w3r65 w3r60 w3r55 w3r45 w3r40 w4r40 w2.5r60
  w2.5r55 w2.5r45 w2.5r40 w2.5r20`). The trim bank of `w2.5r20` is DRC clean under the pinned deck (not committed; the other cells and LVS were not run).
- `*-attr-{old,new}-{D4,DD}` (attribution): `ss` stage at code 0xD4 / 0xDD on the text variant `w2.5r75` on the OLD extraction (`old`, `sim/row4-w3r65/gen.py`
  entry point) and on the rebuilt layout's extraction (`new`). Span (f at 3.3 V): old/0xD4 4.84 pt (47.72 MHz), old/0xDD 5.36 (52.40), new/0xD4 4.87 (43.80),
  new/0xDD 5.37 (48.12). Holding the code, the rebuilt cell's wiring changes the span by 0.03 / 0.01 pt; moving the code 0xD4 -> 0xDD changes it by 0.50 pt.
- `*-calib-ss-<name>`, `*-stage-<name>-<code>`: `ss` scans and stage runs per candidate (table below).
- `*-calib-w2.5r20-{coarse,fine}`, `*-stage-w2.5r20`, `*-iq-w2.5r20`: all three dies of the passing candidate (calibration 42 + 8 requests; stage 9 requests; Iq 12 requests / 108 cells).

| candidate (own layout) | `ss` code nearest 48 MHz | f (MHz) | `ss` span (pt) |
|---|---|---|---|
| `w2.5r75` (landed, 0054) | 0xDD | 48.118 | 5.37 |
| `w3r65` | 0xDE | 48.169 | 5.21 (0xDD 5.18, 0xDF 5.24) |
| `w4r40` | 0xDD / 0xDE | 47.725 / 48.450 | 5.05 / 5.18 |
| `w3r45` | 0xD9 | 48.522 | 5.16 (0xDA 5.22) |
| `w3r40` | 0xD7 | 48.508 | 5.21 (0xD8 5.25) |
| `w2.5r45` | 0xD4 | 48.192 | 5.21 (0xD3 5.19) |
| `w2.5r40` | 0xD2 | 47.902 | 5.12 (0xD3 5.21) |
| `w2.5r60`, `w2.5r55`, `w3r60`, `w3r55` | scan only (0xC8..0xDC step 2), nearest 0xD8 / 0xD6 / 0xDC / 0xDA | 47.7 / 47.8 / 47.7 / 47.4 | not run: RFIX shortening moves the code ~1 per 4 %, the neighbouring `r45` / `r40` runs bracket them at 5.1-5.2 |
| **`w2.5r20`** | **0xBC** | **47.833** | **4.43** (0xBD 4.52; 0xCB 4.79, 0xCC 4.81) |

`w2.5r20` (RFIX 3.4396 um): `tt` 0xA3 47.881 MHz, `ff` 0x4D 47.950, `ss` 0xBC 47.833 (`results/*-calib-w2.5r20-fine`). Row 4 span at 27 C `tt` 3.19 / `ff` 1.83 /
`ss` 4.43 pt. Row 5 `ff` 85 C / 3.0 V +1.71 pt, `ff` -40 C / 3.0 V -4.47 pt. Row 8 (max of 9 cells at each die's calibrated code) `tt` 420.0 / `ff` 520.1
(one cell, 3.6 V 85 C, the #594 finding) / `ss` 350.4 uA. Trim ends 0x00 / 0xFF, MHz: `tt` 27.734 / 116.959, `ff` 36.160 / 144.032, `ss` 22.037 / 94.894.
`ss` dip 0xBE 48.809 -> 0xC0 42.399 MHz (`tt` 0xBC 58.893 -> 0xC0 52.030).

Not in this directory: the 1500-die population Iq and Monte Carlo rows, the dense 256-code row 2 analysis, LVS / signoff of the `w2.5r20` cells, a five-temperature axis.
