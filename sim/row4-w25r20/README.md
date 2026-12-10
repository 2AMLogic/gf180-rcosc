# sim/row4-w25r20 - the landed `w2.5r20` trim bank's extraction (issue #614, row 4)

`results/20261210T080251Z-extract-w25r20`: `sim/cmph-fix/gen_dut.py`'s recipe (`klt extract --parasitics` of the committed `layout/cells/rcosc_top.gds` under the
pinned geometry toolchain, then the DR-0023 P3 ladder x0.70) after the bank landed ([0056](../../spec/decision-records/0056-row4-w2-5r20-landed-in-schematic-netlist-and-layout-drc-clean-lvs-match-ss-span-4-43-pt-on-the-committed-extraction.md)).
`pex/rcosc_top.pex.spice` is byte-identical to `sim/row4-layout-gap/results/20261210T030348Z-build-w2.5r20/pex/rcosc_top.pex.spice`, and the settled DUT is identical to that
build's apart from header comments; so the `sim/row4-layout-gap` `w2.5r20` runs (`ss` span 4.43 pt) are measurements of this extraction. No SPICE was run here. Append-only.
