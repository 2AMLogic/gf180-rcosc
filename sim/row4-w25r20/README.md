# sim/row4-w25r20 - the landed `w2.5r20` trim bank's extraction (issue #614, row 4)

[`results/20261210T080251Z-extract-w25r20`](results/20261210T080251Z-extract-w25r20/) contains two decks from `sim/cmph-fix/gen_dut.py`.

- `pex/rcosc_top.pex.spice` is the raw parasitic extraction of the committed GDS. It is byte-identical to the [DR-0055 candidate extraction](../row4-layout-gap/results/20261210T030348Z-build-w2.5r20/pex/rcosc_top.pex.spice) and has a 3.440 µm `RFIX`.
- `rcosc_top_p3_cmphfix.spice` is the P3 simulation model. It scales all nine extracted ladder lengths by 0.70, giving a 2.408 µm `RFIX`. Its circuit matches the DR-0055 calibration and supply-sweep decks. The reported 4.43 pt `ss` span comes from that P3 sweep. The signed endpoint margins are 0.11 pt at 3.0 V and 0.37 pt at 3.6 V. [DR-0056](../../spec/decision-records/0056-row4-w2-5r20-landing-and-p3-model-supply-span.md)

This append-only run contains the extraction and model. A supply sweep at the as-drawn lengths remains open.
