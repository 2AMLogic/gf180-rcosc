# `w2.5r75` as simulated vs the DUT extracted from the rebuilt layout

- variant: `sim/row45-rerun/results/20261112T200335Z-extract-l07/rcosc_top_p3_cmphfix.spice` + `sim/row4-nonron/variant.py` `w2.5r75` (netlist text, old-layout parasitics)
- rebuilt: `sim/row4-w25r75/results/20261207T112213Z-extract-w25r75/rcosc_top_p3_cmphfix.spice` (`sim/cmph-fix/gen_dut.py` recipe: `klt extract --parasitics` of the rebuilt
  `layout/cells/rcosc_top.gds`, then the DR-0023 P3 ladder x0.70 transform)
- device cards: 98 (variant) / 98 (rebuilt); model or terminal-count differences: 0
- device parameters differing by more than 0.0001 relative: 0; within it (extractor's 1 nm length grid): 1
- connectivity (nets joined through the star-resistance cards, compared as terminal sets + block pins): identical
- parasitic cards, variant / rebuilt: capacitors 475 / 475 (1702.2 / 2205.2 fF summed), resistors 322 / 322 (8045.8 / 9297.6 ohm summed) -- not expected to match: the rebuilt cell has different wiring

Verdict: same circuit at the device level

## parameter differences within tolerance (name, param, variant, rebuilt, relative)

- ('X$91', 'r_length', 9.02895, 9.0293, '0.0039 %')
