# Ladder lengths, `control` (um)

| resistor | schematic (`r_length`) | drawn (generator request) | explicit override | Resistor 62/0 box (1 nm grid) | extracted (`klt extract`) |
|---|---|---|---|---|---|
| RFIX | 3.4396 | 3.4397 | 3.4397 | 3.44 | 3.44 |
| R0 | 0.7482 | 0.7482 | - | 0.748 | 0.748 |
| R1 | 1.4965 | 1.4966 | 1.4966 | 1.497 | 1.497 |
| R2 | 2.993 | 2.993 | - | 2.993 | 2.993 |
| R3 | 5.9859 | 5.9859 | - | 5.986 | 5.986 |
| R4 | 11.9719 | 11.9719 | - | 11.972 | 11.972 |
| R5 | 23.9438 | 23.9438 | - | 23.944 | 23.944 |
| R6 | 47.8876 | 47.8876 | - | 47.888 | 47.888 |
| R7 | 95.7751 | 95.7751 | - | 95.775 | 95.775 |

DRC: rcosc_bias clean, rcosc_trim_bank clean, rcosc_comparator clean, rcosc_comparator_p clean, rcosc_top clean.

LVS: rcosc_bias match, rcosc_trim_bank match, rcosc_comparator match, rcosc_comparator_p match, rcosc_top match.

ERC: status violations, supply findings 0, floating-gate findings 62 (the disclosed Contact-omission artifact, graded absent by item 11).
