# Supply electromigration check, rcosc_top (issue #658)

Source: the extraction of the committed GDS (`gds_sha256 2452839b6f43…`), probed per tap.
DR-0009 / DR-0044 `iq_run` window: 20 whole oscillation periods (clk rising edges 5 -> 25), charge integrated on 1 nF.

Limits: gf180mcu design manual section 14.2, Tables 14.3 and 14.4, unidirectional column (85 deg C: 2.09 mA/um, 0.58 mA per via; 125 deg C: 0.67 mA/um, 0.18 mA per via). Grade: 85 deg C, the top of the block's ratified range. A ratio above 1 is over the limit.

18 taps; riser width at its narrowest 0.42 um; Via2 cuts on a rail: 1; rail width 0.42, 0.42 um. A tap's contacts carry at most its own current, so its Via2 ratio bounds them.

## Checks

Sum check: the taps of each net reproduce the measured total `iq_run` within 2% at 12/12 cells; the largest residue is 0.003% (0x4D / tt / 27 C, vss)

## The graded corner: ff, 3.6 V, 85 deg C, by trim code (uA)

| element | size | 0x4D | 0x80 | 0xC0 | 0xF0 |
|---|---|---|---|---|---|
| vdd pin Via2 (block fed through the pin) | 1 cut(s) | 408.9 | 424.6 | 492.1 | 714.6 |
| vdd pin riser, Via2 up to the pin | 0.42 um | 486.8 | 502.4 | 569.6 | 790.6 |
| vdd pin riser, below the Via2 | 0.42 um | 77.9 | 77.8 | 77.5 | 76.0 |
| vdd rail x 0.21 to 418.56 | 0.42 um | 408.9 | 424.6 | 492.1 | 714.6 |
| vdd rail x 418.56 to 830.993 | 0.42 um | 369.1 | 370.0 | 390.5 | 433.9 |
| vdd rail x 830.993 to 868.573 | 0.42 um | 369.1 | 370.0 | 390.5 | 433.9 |
| vdd rail x 868.573 to 916.503 | 0.42 um | 162.3 | 163.2 | 179.8 | 216.4 |
| vdd rail x 916.503 to 988.323 | 0.42 um | 32.0 | 32.6 | 44.5 | 73.2 |
| vdd rail x 988.323 to 999.603 | 0.42 um | 18.9 | 19.4 | 26.8 | 44.7 |
| vdd rail x 999.603 to 1013.35 | 0.42 um | 0.0 | 0.0 | 0.0 | 0.0 |
| vdd_t00 (rcosc_bias; pin riser): Via2 | 1 cut(s) | 77.9 | 77.8 | 77.5 | 76.0 |
| vdd_t00 (rcosc_bias; pin riser): riser | 0.42 um | 77.9 | 77.8 | 77.5 | 76.0 |
| vdd_t00 (rcosc_bias; pin riser): Via1 per cut | 1 cut(s) | 15.6 | 15.6 | 15.5 | 15.2 |
| vdd_t01 (rcosc_trim_bank): Via2 | 1 cut(s) | 39.8 | 54.7 | 101.6 | 280.7 |
| vdd_t01 (rcosc_trim_bank): riser | 0.42 um | 39.8 | 54.7 | 101.6 | 280.7 |
| vdd_t01 (rcosc_trim_bank): Via1 per cut | 1 cut(s) | 19.9 | 27.3 | 50.8 | 140.3 |
| vdd_t02 (rcosc_trim_bank): Via2 | 1 cut(s) | 0.0 | 0.0 | 0.0 | 0.0 |
| vdd_t02 (rcosc_trim_bank): riser | 0.42 um | 0.0 | 0.0 | 0.0 | 0.0 |
| vdd_t02 (rcosc_trim_bank): Via1 per cut | 1 cut(s) | 0.0 | 0.0 | 0.0 | 0.0 |
| vdd_t03 (rcosc_comparator): Via2 | 1 cut(s) | 206.8 | 206.8 | 210.7 | 217.5 |
| vdd_t03 (rcosc_comparator): riser | 0.42 um | 206.8 | 206.8 | 210.7 | 217.5 |
| vdd_t03 (rcosc_comparator): Via1 per cut | 1 cut(s) | 41.4 | 41.4 | 42.1 | 43.5 |
| vdd_t04 (rcosc_comparator_p): Via2 | 1 cut(s) | 130.3 | 130.6 | 135.3 | 143.2 |
| vdd_t04 (rcosc_comparator_p): riser | 0.42 um | 130.3 | 130.6 | 135.3 | 143.2 |
| vdd_t04 (rcosc_comparator_p): Via1 per cut | 1 cut(s) | 26.1 | 26.1 | 27.1 | 28.6 |
| vdd_t05 (rcosc_top): Via2 | 1 cut(s) | 13.1 | 13.2 | 17.7 | 28.5 |
| vdd_t05 (rcosc_top): riser | 0.42 um | 13.1 | 13.2 | 17.7 | 28.5 |
| vdd_t05 (rcosc_top): Via1 per cut | 1 cut(s) | 13.1 | 13.2 | 17.7 | 28.5 |
| vdd_t06 (rcosc_top): Via2 | 1 cut(s) | 18.9 | 19.4 | 26.8 | 44.7 |
| vdd_t06 (rcosc_top): riser | 0.42 um | 18.9 | 19.4 | 26.8 | 44.7 |
| vdd_t06 (rcosc_top): Via1 per cut | 1 cut(s) | 18.9 | 19.4 | 26.8 | 44.7 |
| vdd_t07 (rcosc_top): Via2 | 1 cut(s) | 0.0 | 0.0 | 0.0 | 0.0 |
| vdd_t07 (rcosc_top): riser | 0.42 um | 0.0 | 0.0 | 0.0 | 0.0 |
| vdd_t07 (rcosc_top): Via1 per cut | 1 cut(s) | 0.0 | 0.0 | 0.0 | 0.0 |
| vss pin Via2 (block fed through the pin) | 1 cut(s) | 408.8 | 424.6 | 492.1 | 714.6 |
| vss pin riser, Via2 up to the pin | 0.42 um | 486.7 | 502.4 | 569.6 | 790.6 |
| vss pin riser, below the Via2 | 0.42 um | 77.9 | 77.8 | 77.5 | 76.0 |
| vss rail x 313.53 to 437.548 | 0.42 um | 408.8 | 424.6 | 492.1 | 714.6 |
| vss rail x 437.548 to 836.773 | 0.42 um | 408.8 | 424.6 | 492.1 | 714.5 |
| vss rail x 836.773 to 899.983 | 0.42 um | 202.0 | 217.8 | 281.4 | 497.1 |
| vss rail x 899.983 to 961.623 | 0.42 um | 71.7 | 87.3 | 146.2 | 353.9 |
| vss rail x 961.623 to 966.963 | 0.42 um | 31.9 | 32.6 | 44.5 | 73.1 |
| vss rail x 966.963 to 972.303 | 0.42 um | 19.2 | 19.6 | 26.9 | 44.1 |
| vss rail x 972.303 to 977.643 | 0.42 um | 18.9 | 19.4 | 26.8 | 44.7 |
| vss rail x 977.643 to 982.983 | 0.42 um | 0.8 | 1.0 | 1.6 | 3.5 |
| vss rail x 982.983 to 1018.63 | 0.42 um | 0.0 | 0.0 | 0.0 | 0.0 |
| vss_t00 (rcosc_bias; pin riser): Via2 | 1 cut(s) | 77.9 | 77.8 | 77.5 | 76.0 |
| vss_t00 (rcosc_bias; pin riser): riser | 0.42 um | 77.9 | 77.8 | 77.5 | 76.0 |
| vss_t00 (rcosc_bias; pin riser): Via1 per cut | 1 cut(s) | 15.6 | 15.6 | 15.5 | 15.2 |
| vss_t01 (rcosc_trim_bank): Via2 | 1 cut(s) | 0.0 | 0.0 | 0.0 | 0.0 |
| vss_t01 (rcosc_trim_bank): riser | 0.42 um | 0.0 | 0.0 | 0.0 | 0.0 |
| vss_t01 (rcosc_trim_bank): Via1 per cut | 1 cut(s) | 0.0 | 0.0 | 0.0 | 0.0 |
| vss_t02 (rcosc_comparator): Via2 | 1 cut(s) | 206.8 | 206.8 | 210.6 | 217.5 |
| vss_t02 (rcosc_comparator): riser | 0.42 um | 206.8 | 206.8 | 210.6 | 217.5 |
| vss_t02 (rcosc_comparator): Via1 per cut | 1 cut(s) | 68.9 | 68.9 | 70.2 | 72.5 |
| vss_t03 (rcosc_comparator_p): Via2 | 1 cut(s) | 130.3 | 130.5 | 135.2 | 143.2 |
| vss_t03 (rcosc_comparator_p): riser | 0.42 um | 130.3 | 130.5 | 135.2 | 143.2 |
| vss_t03 (rcosc_comparator_p): Via1 per cut | 1 cut(s) | 26.1 | 26.1 | 27.0 | 28.6 |
| vss_t04 (rcosc_top): Via2 | 1 cut(s) | 39.8 | 54.7 | 101.6 | 280.8 |
| vss_t04 (rcosc_top): riser | 0.42 um | 39.8 | 54.7 | 101.6 | 280.8 |
| vss_t04 (rcosc_top): Via1 per cut | 1 cut(s) | 39.8 | 54.7 | 101.6 | 280.8 |
| vss_t05 (rcosc_top): Via2 | 1 cut(s) | 12.7 | 12.9 | 17.6 | 29.0 |
| vss_t05 (rcosc_top): riser | 0.42 um | 12.7 | 12.9 | 17.6 | 29.0 |
| vss_t05 (rcosc_top): Via1 per cut | 1 cut(s) | 12.7 | 12.9 | 17.6 | 29.0 |
| vss_t06 (rcosc_top): Via2 | 1 cut(s) | 0.4 | 0.2 | 0.1 | -0.6 |
| vss_t06 (rcosc_top): riser | 0.42 um | 0.4 | 0.2 | 0.1 | -0.6 |
| vss_t06 (rcosc_top): Via1 per cut | 1 cut(s) | 0.4 | 0.2 | 0.1 | -0.6 |
| vss_t07 (rcosc_top): Via2 | 1 cut(s) | 18.1 | 18.4 | 25.2 | 41.1 |
| vss_t07 (rcosc_top): riser | 0.42 um | 18.1 | 18.4 | 25.2 | 41.1 |
| vss_t07 (rcosc_top): Via1 per cut | 1 cut(s) | 18.1 | 18.4 | 25.2 | 41.1 |
| vss_t08 (rcosc_top): Via2 | 1 cut(s) | 0.8 | 1.0 | 1.6 | 3.5 |
| vss_t08 (rcosc_top): riser | 0.42 um | 0.8 | 1.0 | 1.6 | 3.5 |
| vss_t08 (rcosc_top): Via1 per cut | 1 cut(s) | 0.8 | 1.0 | 1.6 | 3.5 |
| vss_t09 (timing capacitor): Via2 | 1 cut(s) | 0.0 | 0.0 | 0.0 | 0.0 |
| vss_t09 (timing capacitor): riser | 0.42 um | 0.0 | 0.0 | 0.0 | 0.0 |
| vss_t09 (timing capacitor): Via1 per cut | 1 cut(s) | 0.0 | 0.0 | 0.0 | 0.0 |

## Ratio to the limit at the graded corner

`85` is the grade; `125` is reported, not graded. `max` is over the codes and the other corners (tt, 27 deg C) too, with the cell it occurred in.

| element | 0x4D 85 / 125 | 0x80 85 / 125 | 0xC0 85 / 125 | 0xF0 85 / 125 | max 85 (cell) |
|---|---|---|---|---|---|
| vdd pin Via2 (block fed through the pin) | 0.70 / 2.27 | 0.73 / 2.36 | 0.85 / 2.73 | 1.23 / 3.97 | 1.23 (0xF0 ff 85 C) |
| vdd pin riser, Via2 up to the pin | 0.55 / 1.73 | 0.57 / 1.79 | 0.65 / 2.02 | 0.90 / 2.81 | 0.90 (0xF0 ff 85 C) |
| vdd pin riser, below the Via2 | 0.09 / 0.28 | 0.09 / 0.28 | 0.09 / 0.28 | 0.09 / 0.27 | 0.09 (0x4D ff 85 C) |
| vdd rail x 0.21 to 418.56 | 0.47 / 1.45 | 0.48 / 1.51 | 0.56 / 1.75 | 0.81 / 2.54 | 0.81 (0xF0 ff 85 C) |
| vdd rail x 418.56 to 830.993 | 0.42 / 1.31 | 0.42 / 1.31 | 0.44 / 1.39 | 0.49 / 1.54 | 0.49 (0xF0 ff 85 C) |
| vdd rail x 830.993 to 868.573 | 0.42 / 1.31 | 0.42 / 1.31 | 0.44 / 1.39 | 0.49 / 1.54 | 0.49 (0xF0 ff 85 C) |
| vdd rail x 868.573 to 916.503 | 0.18 / 0.58 | 0.19 / 0.58 | 0.20 / 0.64 | 0.25 / 0.77 | 0.25 (0xF0 ff 85 C) |
| vdd rail x 916.503 to 988.323 | 0.04 / 0.11 | 0.04 / 0.12 | 0.05 / 0.16 | 0.08 / 0.26 | 0.08 (0xF0 ff 27 C) |
| vdd rail x 988.323 to 999.603 | 0.02 / 0.07 | 0.02 / 0.07 | 0.03 / 0.10 | 0.05 / 0.16 | 0.05 (0xF0 ff 85 C) |
| vdd rail x 999.603 to 1013.35 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 (0xF0 ff 85 C) |
| vdd_t00 (rcosc_bias; pin riser): Via2 | 0.13 / 0.43 | 0.13 / 0.43 | 0.13 / 0.43 | 0.13 / 0.42 | 0.13 (0x4D ff 85 C) |
| vdd_t00 (rcosc_bias; pin riser): riser | 0.09 / 0.28 | 0.09 / 0.28 | 0.09 / 0.28 | 0.09 / 0.27 | 0.09 (0x4D ff 85 C) |
| vdd_t00 (rcosc_bias; pin riser): Via1 per cut | 0.03 / 0.09 | 0.03 / 0.09 | 0.03 / 0.09 | 0.03 / 0.08 | 0.03 (0x4D ff 85 C) |
| vdd_t01 (rcosc_trim_bank): Via2 | 0.07 / 0.22 | 0.09 / 0.30 | 0.18 / 0.56 | 0.48 / 1.56 | 0.48 (0xF0 ff 85 C) |
| vdd_t01 (rcosc_trim_bank): riser | 0.05 / 0.14 | 0.06 / 0.19 | 0.12 / 0.36 | 0.32 / 1.00 | 0.32 (0xF0 ff 85 C) |
| vdd_t01 (rcosc_trim_bank): Via1 per cut | 0.03 / 0.11 | 0.05 / 0.15 | 0.09 / 0.28 | 0.24 / 0.78 | 0.24 (0xF0 ff 85 C) |
| vdd_t02 (rcosc_trim_bank): Via2 | 0.00 / 0.00 | 0.00 / 0.00 | -0.00 / -0.00 | 0.00 / 0.00 | 0.00 (0xF0 ff 27 C) |
| vdd_t02 (rcosc_trim_bank): riser | 0.00 / 0.00 | 0.00 / 0.00 | -0.00 / -0.00 | 0.00 / 0.00 | 0.00 (0xF0 ff 27 C) |
| vdd_t02 (rcosc_trim_bank): Via1 per cut | 0.00 / 0.00 | 0.00 / 0.00 | -0.00 / -0.00 | 0.00 / 0.00 | 0.00 (0xF0 ff 27 C) |
| vdd_t03 (rcosc_comparator): Via2 | 0.36 / 1.15 | 0.36 / 1.15 | 0.36 / 1.17 | 0.37 / 1.21 | 0.37 (0xF0 ff 85 C) |
| vdd_t03 (rcosc_comparator): riser | 0.24 / 0.73 | 0.24 / 0.73 | 0.24 / 0.75 | 0.25 / 0.77 | 0.25 (0xF0 ff 85 C) |
| vdd_t03 (rcosc_comparator): Via1 per cut | 0.07 / 0.23 | 0.07 / 0.23 | 0.07 / 0.23 | 0.07 / 0.24 | 0.07 (0xF0 ff 85 C) |
| vdd_t04 (rcosc_comparator_p): Via2 | 0.22 / 0.72 | 0.23 / 0.73 | 0.23 / 0.75 | 0.25 / 0.80 | 0.25 (0xF0 ff 85 C) |
| vdd_t04 (rcosc_comparator_p): riser | 0.15 / 0.46 | 0.15 / 0.46 | 0.15 / 0.48 | 0.16 / 0.51 | 0.16 (0xF0 ff 85 C) |
| vdd_t04 (rcosc_comparator_p): Via1 per cut | 0.04 / 0.14 | 0.05 / 0.15 | 0.05 / 0.15 | 0.05 / 0.16 | 0.05 (0xF0 ff 85 C) |
| vdd_t05 (rcosc_top): Via2 | 0.02 / 0.07 | 0.02 / 0.07 | 0.03 / 0.10 | 0.05 / 0.16 | 0.05 (0xF0 ff 27 C) |
| vdd_t05 (rcosc_top): riser | 0.01 / 0.05 | 0.02 / 0.05 | 0.02 / 0.06 | 0.03 / 0.10 | 0.03 (0xF0 ff 27 C) |
| vdd_t05 (rcosc_top): Via1 per cut | 0.02 / 0.07 | 0.02 / 0.07 | 0.03 / 0.10 | 0.05 / 0.16 | 0.05 (0xF0 ff 27 C) |
| vdd_t06 (rcosc_top): Via2 | 0.03 / 0.10 | 0.03 / 0.11 | 0.05 / 0.15 | 0.08 / 0.25 | 0.08 (0xF0 ff 85 C) |
| vdd_t06 (rcosc_top): riser | 0.02 / 0.07 | 0.02 / 0.07 | 0.03 / 0.10 | 0.05 / 0.16 | 0.05 (0xF0 ff 85 C) |
| vdd_t06 (rcosc_top): Via1 per cut | 0.03 / 0.10 | 0.03 / 0.11 | 0.05 / 0.15 | 0.08 / 0.25 | 0.08 (0xF0 ff 85 C) |
| vdd_t07 (rcosc_top): Via2 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 (0xF0 ff 85 C) |
| vdd_t07 (rcosc_top): riser | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 (0xF0 ff 85 C) |
| vdd_t07 (rcosc_top): Via1 per cut | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 (0xF0 ff 85 C) |
| vss pin Via2 (block fed through the pin) | 0.70 / 2.27 | 0.73 / 2.36 | 0.85 / 2.73 | 1.23 / 3.97 | 1.23 (0xF0 ff 85 C) |
| vss pin riser, Via2 up to the pin | 0.55 / 1.73 | 0.57 / 1.79 | 0.65 / 2.02 | 0.90 / 2.81 | 0.90 (0xF0 ff 85 C) |
| vss pin riser, below the Via2 | 0.09 / 0.28 | 0.09 / 0.28 | 0.09 / 0.28 | 0.09 / 0.27 | 0.09 (0x4D ff 85 C) |
| vss rail x 313.53 to 437.548 | 0.47 / 1.45 | 0.48 / 1.51 | 0.56 / 1.75 | 0.81 / 2.54 | 0.81 (0xF0 ff 85 C) |
| vss rail x 437.548 to 836.773 | 0.47 / 1.45 | 0.48 / 1.51 | 0.56 / 1.75 | 0.81 / 2.54 | 0.81 (0xF0 ff 85 C) |
| vss rail x 836.773 to 899.983 | 0.23 / 0.72 | 0.25 / 0.77 | 0.32 / 1.00 | 0.57 / 1.77 | 0.57 (0xF0 ff 85 C) |
| vss rail x 899.983 to 961.623 | 0.08 / 0.25 | 0.10 / 0.31 | 0.17 / 0.52 | 0.40 / 1.26 | 0.40 (0xF0 ff 85 C) |
| vss rail x 961.623 to 966.963 | 0.04 / 0.11 | 0.04 / 0.12 | 0.05 / 0.16 | 0.08 / 0.26 | 0.08 (0xF0 ff 27 C) |
| vss rail x 966.963 to 972.303 | 0.02 / 0.07 | 0.02 / 0.07 | 0.03 / 0.10 | 0.05 / 0.16 | 0.05 (0xF0 ff 85 C) |
| vss rail x 972.303 to 977.643 | 0.02 / 0.07 | 0.02 / 0.07 | 0.03 / 0.10 | 0.05 / 0.16 | 0.05 (0xF0 ff 85 C) |
| vss rail x 977.643 to 982.983 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.01 | 0.00 / 0.01 | 0.00 (0xF0 ff 85 C) |
| vss rail x 982.983 to 1018.63 | -0.00 / -0.00 | -0.00 / -0.00 | -0.00 / -0.00 | -0.00 / -0.00 | 0.00 (0x4D tt 27 C) |
| vss_t00 (rcosc_bias; pin riser): Via2 | 0.13 / 0.43 | 0.13 / 0.43 | 0.13 / 0.43 | 0.13 / 0.42 | 0.13 (0x4D ff 85 C) |
| vss_t00 (rcosc_bias; pin riser): riser | 0.09 / 0.28 | 0.09 / 0.28 | 0.09 / 0.28 | 0.09 / 0.27 | 0.09 (0x4D ff 85 C) |
| vss_t00 (rcosc_bias; pin riser): Via1 per cut | 0.03 / 0.09 | 0.03 / 0.09 | 0.03 / 0.09 | 0.03 / 0.08 | 0.03 (0x4D ff 85 C) |
| vss_t01 (rcosc_trim_bank): Via2 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 (0xF0 ff 27 C) |
| vss_t01 (rcosc_trim_bank): riser | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 (0xF0 ff 27 C) |
| vss_t01 (rcosc_trim_bank): Via1 per cut | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 (0xF0 ff 27 C) |
| vss_t02 (rcosc_comparator): Via2 | 0.36 / 1.15 | 0.36 / 1.15 | 0.36 / 1.17 | 0.37 / 1.21 | 0.37 (0xF0 ff 85 C) |
| vss_t02 (rcosc_comparator): riser | 0.24 / 0.73 | 0.24 / 0.73 | 0.24 / 0.75 | 0.25 / 0.77 | 0.25 (0xF0 ff 85 C) |
| vss_t02 (rcosc_comparator): Via1 per cut | 0.12 / 0.38 | 0.12 / 0.38 | 0.12 / 0.39 | 0.12 / 0.40 | 0.12 (0xF0 ff 85 C) |
| vss_t03 (rcosc_comparator_p): Via2 | 0.22 / 0.72 | 0.23 / 0.73 | 0.23 / 0.75 | 0.25 / 0.80 | 0.25 (0xF0 ff 85 C) |
| vss_t03 (rcosc_comparator_p): riser | 0.15 / 0.46 | 0.15 / 0.46 | 0.15 / 0.48 | 0.16 / 0.51 | 0.16 (0xF0 ff 85 C) |
| vss_t03 (rcosc_comparator_p): Via1 per cut | 0.04 / 0.14 | 0.05 / 0.15 | 0.05 / 0.15 | 0.05 / 0.16 | 0.05 (0xF0 ff 85 C) |
| vss_t04 (rcosc_top): Via2 | 0.07 / 0.22 | 0.09 / 0.30 | 0.18 / 0.56 | 0.48 / 1.56 | 0.48 (0xF0 ff 85 C) |
| vss_t04 (rcosc_top): riser | 0.05 / 0.14 | 0.06 / 0.19 | 0.12 / 0.36 | 0.32 / 1.00 | 0.32 (0xF0 ff 85 C) |
| vss_t04 (rcosc_top): Via1 per cut | 0.07 / 0.22 | 0.09 / 0.30 | 0.18 / 0.56 | 0.48 / 1.56 | 0.48 (0xF0 ff 85 C) |
| vss_t05 (rcosc_top): Via2 | 0.02 / 0.07 | 0.02 / 0.07 | 0.03 / 0.10 | 0.05 / 0.16 | 0.05 (0xF0 ff 27 C) |
| vss_t05 (rcosc_top): riser | 0.01 / 0.05 | 0.01 / 0.05 | 0.02 / 0.06 | 0.03 / 0.10 | 0.03 (0xF0 ff 27 C) |
| vss_t05 (rcosc_top): Via1 per cut | 0.02 / 0.07 | 0.02 / 0.07 | 0.03 / 0.10 | 0.05 / 0.16 | 0.05 (0xF0 ff 27 C) |
| vss_t06 (rcosc_top): Via2 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | -0.00 / -0.00 | 0.00 (0x4D ff 85 C) |
| vss_t06 (rcosc_top): riser | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | -0.00 / -0.00 | 0.00 (0x4D ff 85 C) |
| vss_t06 (rcosc_top): Via1 per cut | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | -0.00 / -0.00 | 0.00 (0x4D ff 85 C) |
| vss_t07 (rcosc_top): Via2 | 0.03 / 0.10 | 0.03 / 0.10 | 0.04 / 0.14 | 0.07 / 0.23 | 0.07 (0xF0 ff 85 C) |
| vss_t07 (rcosc_top): riser | 0.02 / 0.06 | 0.02 / 0.07 | 0.03 / 0.09 | 0.05 / 0.15 | 0.05 (0xF0 ff 85 C) |
| vss_t07 (rcosc_top): Via1 per cut | 0.03 / 0.10 | 0.03 / 0.10 | 0.04 / 0.14 | 0.07 / 0.23 | 0.07 (0xF0 ff 85 C) |
| vss_t08 (rcosc_top): Via2 | 0.00 / 0.00 | 0.00 / 0.01 | 0.00 / 0.01 | 0.01 / 0.02 | 0.01 (0xF0 ff 85 C) |
| vss_t08 (rcosc_top): riser | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.01 | 0.00 / 0.01 | 0.00 (0xF0 ff 85 C) |
| vss_t08 (rcosc_top): Via1 per cut | 0.00 / 0.00 | 0.00 / 0.01 | 0.00 / 0.01 | 0.01 / 0.02 | 0.01 (0xF0 ff 85 C) |
| vss_t09 (timing capacitor): Via2 | -0.00 / -0.00 | -0.00 / -0.00 | -0.00 / -0.00 | -0.00 / -0.00 | 0.00 (0x4D tt 27 C) |
| vss_t09 (timing capacitor): riser | -0.00 / -0.00 | -0.00 / -0.00 | -0.00 / -0.00 | -0.00 / -0.00 | 0.00 (0x4D tt 27 C) |
| vss_t09 (timing capacitor): Via1 per cut | -0.00 / -0.00 | -0.00 / -0.00 | -0.00 / -0.00 | -0.00 / -0.00 | 0.00 (0x4D tt 27 C) |

## Verdict

- **Over the 85 deg C limit**: vdd pin Via2 (block fed through the pin): at 0xF0.
- **Over the 85 deg C limit**: vss pin Via2 (block fed through the pin): at 0xF0.
- Worst 85 deg C ratio: 1.23 on vss pin Via2 (block fed through the pin) at 0xF0 / ff / 85 C.
- Worst 125 deg C ratio at the graded corner: 3.97.

## Tap currents, every cell (uA)

| code | die | T (C) | vdd_t00 | vdd_t01 | vdd_t02 | vdd_t03 | vdd_t04 | vdd_t05 | vdd_t06 | vdd_t07 | sum vdd | vss_t00 | vss_t01 | vss_t02 | vss_t03 | vss_t04 | vss_t05 | vss_t06 | vss_t07 | vss_t08 | vss_t09 | sum vss | total `iq_run` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0x4D | ff | 27 | 69.8 | 37.8 | 0.0 | 180.7 | 115.3 | 12.8 | 18.5 | 0.0 | 435.0 | 69.8 | 0.0 | 180.7 | 115.3 | 37.9 | 12.5 | 0.3 | 17.7 | 0.8 | 0.0 | 435.0 | 435.0 |
| 0x80 | ff | 27 | 69.6 | 51.8 | 0.0 | 180.3 | 115.1 | 12.9 | 18.9 | 0.0 | 448.6 | 69.6 | 0.0 | 180.3 | 115.0 | 51.9 | 12.7 | 0.1 | 18.0 | 1.0 | 0.0 | 448.6 | 448.6 |
| 0xC0 | ff | 27 | 69.2 | 96.2 | 0.0 | 184.0 | 119.7 | 17.5 | 26.4 | 0.0 | 513.0 | 69.2 | 0.0 | 184.0 | 119.6 | 96.3 | 17.5 | 0.0 | 24.7 | 1.6 | 0.0 | 513.0 | 513.0 |
| 0xF0 | ff | 27 | 67.2 | 267.5 | 0.0 | 189.5 | 127.1 | 29.0 | 44.6 | 0.0 | 724.9 | 67.2 | 0.1 | 189.5 | 127.1 | 267.6 | 29.7 | -0.7 | 41.1 | 3.5 | 0.0 | 724.9 | 724.9 |
| 0x4D | ff | 85 | 77.9 | 39.8 | 0.0 | 206.8 | 130.3 | 13.1 | 18.9 | 0.0 | 486.8 | 77.9 | 0.0 | 206.8 | 130.3 | 39.8 | 12.7 | 0.4 | 18.1 | 0.8 | 0.0 | 486.7 | 486.7 |
| 0x80 | ff | 85 | 77.8 | 54.7 | 0.0 | 206.8 | 130.6 | 13.2 | 19.4 | 0.0 | 502.4 | 77.8 | 0.0 | 206.8 | 130.5 | 54.7 | 12.9 | 0.2 | 18.4 | 1.0 | 0.0 | 502.4 | 502.4 |
| 0xC0 | ff | 85 | 77.5 | 101.6 | 0.0 | 210.7 | 135.3 | 17.7 | 26.8 | 0.0 | 569.6 | 77.5 | 0.0 | 210.6 | 135.2 | 101.6 | 17.6 | 0.1 | 25.2 | 1.6 | 0.0 | 569.6 | 569.6 |
| 0xF0 | ff | 85 | 76.0 | 280.7 | 0.0 | 217.5 | 143.2 | 28.5 | 44.7 | 0.0 | 790.6 | 76.0 | 0.0 | 217.5 | 143.2 | 280.8 | 29.0 | -0.6 | 41.1 | 3.5 | 0.0 | 790.6 | 790.6 |
| 0x4D | tt | 27 | 52.2 | 30.3 | 0.0 | 127.6 | 76.2 | 9.0 | 14.0 | 0.0 | 309.3 | 52.2 | 0.0 | 127.6 | 76.2 | 30.3 | 9.0 | 0.0 | 13.6 | 0.4 | 0.0 | 309.3 | 309.3 |
| 0x80 | tt | 27 | 52.0 | 41.6 | 0.0 | 127.1 | 76.0 | 9.2 | 14.5 | 0.0 | 320.4 | 52.0 | 0.0 | 127.1 | 76.0 | 41.6 | 9.3 | -0.1 | 14.0 | 0.5 | 0.0 | 320.4 | 320.4 |
| 0x4D | tt | 85 | 57.5 | 31.8 | 0.0 | 143.8 | 86.0 | 9.3 | 14.3 | 0.0 | 342.6 | 57.5 | 0.0 | 143.8 | 85.9 | 31.8 | 9.2 | 0.1 | 13.9 | 0.4 | 0.0 | 342.6 | 342.6 |
| 0x80 | tt | 85 | 57.4 | 43.8 | 0.0 | 143.7 | 86.1 | 9.5 | 14.9 | 0.0 | 355.2 | 57.4 | 0.0 | 143.7 | 86.1 | 43.8 | 9.5 | -0.1 | 14.3 | 0.6 | 0.0 | 355.2 | 355.2 |
