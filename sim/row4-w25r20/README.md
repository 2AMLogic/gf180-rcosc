# sim/row4-w25r20 - the landed `w2.5r20` trim bank's extraction (issue #614, row 4)

[`results/20261210T080251Z-extract-w25r20`](results/20261210T080251Z-extract-w25r20/) contains two decks from `sim/cmph-fix/gen_dut.py`.

- `pex/rcosc_top.pex.spice` is the raw parasitic extraction of the committed GDS. It is byte-identical to the [DR-0055 candidate extraction](../row4-layout-gap/results/20261210T030348Z-build-w2.5r20/pex/rcosc_top.pex.spice) and has a 3.440 µm `RFIX`.
- `rcosc_top_p3_cmphfix.spice` is the P3 simulation model. It scales all nine extracted ladder lengths by 0.70, giving a 2.408 µm `RFIX`. Its circuit matches the DR-0055 calibration and supply-sweep decks. The reported 4.43 pt `ss` span comes from that P3 sweep. The signed endpoint margins are 0.11 pt at 3.0 V and 0.37 pt at 3.6 V. [DR-0056](../../spec/decision-records/0056-row4-w2-5r20-landing-and-p3-model-supply-span.md)

This append-only run contains the extraction and model. A supply sweep at the as-drawn lengths remains open.

## Re-extraction on the manufacturing-grid rebuild (issue #677)

[`results/20261225T184403Z-extract-w25r20`](results/20261225T184403Z-extract-w25r20/) is the same two decks from the same `gen_dut.py`, on `layout/cells/rcosc_top.gds` after every vertex was snapped to the 0.005 µm grid (sha256 `189dc35c…`; the run above is of `2452839b…`). The schematic is unchanged.

- `pex/rcosc_top.pex.spice`: 99 devices and the same card list; 311 of 1900 lines differ. Seven are the ladder's device cards, with exactly the layout's snapped lengths against the previous 1 nm rounding ([`layout/README.md`](../../layout/README.md), manufacturing grid); 77 are the device-position comments beside them (no device moved by more than 2 nm); 227 are parasitic resistor and capacitor cards. The sum of every parasitic capacitor is unchanged to four digits (2.172e-13 F).

  | | `RFIX` | `R0` | `R1` | `R2` | `R3` | `R4` | `R5` | `R6` | `R7` |
  |---|---|---|---|---|---|---|---|---|---|
  | previous `r_length`, µm | 3.440 | 0.748 | 1.497 | 2.993 | 5.986 | 11.972 | 23.944 | 47.888 | 95.775 |
  | this `r_length`, µm | 3.440 | 0.750 | 1.495 | 2.995 | 5.985 | 11.970 | 23.945 | 47.890 | 95.775 |

  The ladder with `RFIX` sums to 97122.5 Ω against 97121.5 Ω before, +1.0 Ω (+0.001 %).
- `rcosc_top_p3_cmphfix.spice`: the P3 model of that extraction, ladder ×0.70, `RFIX` 2.408 µm as before. 312 of 1819 lines differ from the run above's model: the same seven ladder cards and the same 227 parasitics.

The calibration and stage benches of DR-0055, regenerated on this model with their original code lists, are under [`sim/row4-layout-gap`](../row4-layout-gap/README.md) as
`20261225T184403Z-calib-w2.5r20-coarse`, `20261225T184403Z-calib-w2.5r20-fine` and `20261225T184403Z-stage-w2.5r20`. They carry no measurement: the Spot fleet would not launch the block's post-layout campaign in that window, so DR-0055's figures still stand on the previous extraction.
