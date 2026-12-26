# Gate and top-metal DRC on the combined layout

The PDK deck checked 771 rule categories on `layout/cells/rcosc_top.gds`
(SHA-256 `e2820e21dbc77744ebc30fe094bc47077ee559b988e11853fad806bf2aed1e21`).
The gate redraw retains the #677 grid snap and the #678 widened MiM jumper.
Reproduce the two decks and their planted Metal3 spacing control from the
repository root.

```sh
layout/drc-crosscheck/2026-12-25/run.sh layout/drc-crosscheck/2026-12-26-gate-top-metal
```

| Native rule | Top-metal fix on main | Grid and gate redraw | Combined |
|---|---:|---:|---:|
| PL.4_LV | 167 | 0 | 0 |
| DF.6_LV | 167 | 0 | 0 |
| CO.7 | 170 | 0 | 0 |
| PL.5a_LV | 32 | 0 | 0 |
| PL.5b_LV | 32 | 0 | 0 |
| MT.1 | 0 | 1 | 0 |
| NP.5dii (#674) | 24 | 40 | 40 |

Every other native rule retained its count across these three layouts. The
released curated deck reported the same 155 markers in five rules on all three.
The planted Metal3 spacing error added exactly one marker to each deck.
[Top-metal run](../2026-12-25-top-metal/README.md) ·
[Gate and grid run](../2026-12-25-issue675-grid/README.md) ·
[Combined counts and control locations](markers.md)

The native deck still reports 254 markers in 18 rules. `DF.12` and `NP.5dii`
belong to #674. The `HRES` and `SB` rules belong to #676. The other eight
rules measure die-level density. The signoff item 3 report is the decompressed
`native.json.gz` from this run.
