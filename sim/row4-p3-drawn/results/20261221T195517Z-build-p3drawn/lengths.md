# Ladder lengths, `p3-drawn` (um)

| resistor | schematic (`r_length`) | drawn (generator request) | explicit override | Resistor 62/0 box (1 nm grid) | extracted (`klt extract`) |
|---|---|---|---|---|---|
| RFIX | 2.4077 | 2.4077 | 2.4077 | 2.408 | 2.408 |
| R0 | 0.5237 | 0.5237 | - | 0.524 | 0.524 |
| R1 | 1.0476 | 1.0476 | 1.0476 | 1.048 | 1.048 |
| R2 | 2.0951 | 2.0951 | - | 2.095 | 2.095 |
| R3 | 4.1901 | 4.1901 | - | 4.19 | 4.19 |
| R4 | 8.3803 | 8.3803 | - | 8.38 | 8.38 |
| R5 | 16.7607 | 16.7607 | - | 16.761 | 16.761 |
| R6 | 33.5213 | 33.5213 | - | 33.521 | 33.521 |
| R7 | 67.0426 | 67.0426 | - | 67.043 | 67.043 |

DRC: rcosc_bias clean, rcosc_trim_bank clean, rcosc_comparator clean, rcosc_comparator_p clean, rcosc_top clean.

LVS: rcosc_bias match, rcosc_trim_bank match, rcosc_comparator match, rcosc_comparator_p match, rcosc_top match.

ERC: status violations, supply findings 0, floating-gate findings 62 (the disclosed Contact-omission artifact, graded absent by item 11).
