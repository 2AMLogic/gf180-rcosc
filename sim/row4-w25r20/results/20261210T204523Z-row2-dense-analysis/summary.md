# Dense 256-code trim analysis of the landed `w2.5r20` bank (issue #614)

**Analysis of simulator output; evidence status is set by the originating campaign record**

Method: DR-0049 (sim/trim-dense) corners, measurement and solver settings; trim code on the klt sim corners.params axis instead of one request per code. Step = 100*(f[c+1]/f[c]-1); nominal 0.313725 %/code, half-LSB 0.156863 % (DR-0003). Statistics are sim/trim-dense/analyze.py's (DR-0049).

## `tcode` axis against the per-code benches (DR-0055, tt / 27 C / 3.3 V)

21 committed points re-read from the dense curve; max |delta| 0 % against a 0.001 % tolerance: within.

## asd_tt_27C_3p3V: OK

- f[0x00] = 20.501707 MHz, f[0xFF] = 104.686125 MHz, span +410.6215 %
- worst positive step: 0xFE->0xFF +6.46863 %
- worst negative step: 0x7F->0x80 -21.28637 %
- smallest / largest signed step: 0x7F->0x80 -21.28637 % / 0xFE->0xFF +6.46863 %
- non-positive transitions: 9
  - 0x3F->0x40 -0.88425 %
  - 0x7F->0x80 -21.28637 %
  - 0x9F->0xA0 -0.51552 %
  - 0xBF->0xC0 -15.74017 %
  - 0xCF->0xD0 -0.10905 %
  - 0xDF->0xE0 -11.10641 %
  - 0xEF->0xF0 -7.23017 %
  - 0xF7->0xF8 -3.75284 %
  - 0xFB->0xFC -0.24710 %
- carry transitions:
  - 0x7F->0x80: -21.28637 %
  - 0xBF->0xC0: -15.74017 %
  - 0xDF->0xE0: -11.10641 %
  - 0xEF->0xF0: -7.23017 %
- mean step 1.61028 %/code (5.1328 x nominal); arithmetic mean of the 255 steps 0.66682 %
- steps outside nominal +/- half-LSB: 185; max |deviation| 21.60010 % (68.850 LSB) at 0x7F->0x80

## asd_ss_m40C_3p0V: OK

- f[0x00] = 15.292238 MHz, f[0xFF] = 82.463755 MHz, span +439.2524 %
- worst positive step: 0xFE->0xFF +6.78131 %
- worst negative step: 0x7F->0x80 -21.42871 %
- smallest / largest signed step: 0x7F->0x80 -21.42871 % / 0xFE->0xFF +6.78131 %
- non-positive transitions: 11
  - 0x3F->0x40 -1.15393 %
  - 0x5F->0x60 -0.04185 %
  - 0x7F->0x80 -21.42871 %
  - 0x9F->0xA0 -1.00732 %
  - 0xBF->0xC0 -16.72696 %
  - 0xCF->0xD0 -0.86817 %
  - 0xDF->0xE0 -12.66774 %
  - 0xE7->0xE8 -0.27064 %
  - 0xEF->0xF0 -9.14007 %
  - 0xF7->0xF8 -5.14936 %
  - 0xFB->0xFC -0.84693 %
- carry transitions:
  - 0x7F->0x80: -21.42871 %
  - 0xBF->0xC0: -16.72696 %
  - 0xDF->0xE0: -12.66774 %
  - 0xEF->0xF0: -9.14007 %
- mean step 1.72256 %/code (5.4907 x nominal); arithmetic mean of the 255 steps 0.69221 %
- steps outside nominal +/- half-LSB: 192; max |deviation| 21.74244 % (69.304 LSB) at 0x7F->0x80

## asd_ff_85C_3p6V: OK

- f[0x00] = 27.940454 MHz, f[0xFF] = 130.190167 MHz, span +365.9558 %
- worst positive step: 0xFE->0xFF +6.23295 %
- worst negative step: 0x7F->0x80 -21.42639 %
- smallest / largest signed step: 0x7F->0x80 -21.42639 % / 0xFE->0xFF +6.23295 %
- non-positive transitions: 7
  - 0x3F->0x40 -0.63359 %
  - 0x7F->0x80 -21.42639 %
  - 0x9F->0xA0 -0.17731 %
  - 0xBF->0xC0 -15.14556 %
  - 0xDF->0xE0 -10.03220 %
  - 0xEF->0xF0 -6.03361 %
  - 0xF7->0xF8 -2.98077 %
- carry transitions:
  - 0x7F->0x80: -21.42639 %
  - 0xBF->0xC0: -15.14556 %
  - 0xDF->0xE0: -10.03220 %
  - 0xEF->0xF0: -6.03361 %
- mean step 1.43512 %/code (4.5744 x nominal); arithmetic mean of the 255 steps 0.62871 %
- steps outside nominal +/- half-LSB: 175; max |deviation| 21.74011 % (69.297 LSB) at 0x7F->0x80

## asd_ff_27C_3p3V: OK

- f[0x00] = 26.878423 MHz, f[0xFF] = 129.618293 MHz, span +382.2392 %
- worst positive step: 0xFE->0xFF +6.80329 %
- worst negative step: 0x7F->0x80 -22.01592 %
- smallest / largest signed step: 0x7F->0x80 -22.01592 % / 0xFE->0xFF +6.80329 %
- non-positive transitions: 9
  - 0x3F->0x40 -0.89080 %
  - 0x7F->0x80 -22.01592 %
  - 0x9F->0xA0 -0.49207 %
  - 0xBF->0xC0 -15.97060 %
  - 0xCF->0xD0 -0.15722 %
  - 0xDF->0xE0 -11.10157 %
  - 0xEF->0xF0 -7.09904 %
  - 0xF7->0xF8 -3.85318 %
  - 0xFB->0xFC -0.45675 %
- carry transitions:
  - 0x7F->0x80: -22.01592 %
  - 0xBF->0xC0: -15.97060 %
  - 0xDF->0xE0: -11.10157 %
  - 0xEF->0xF0: -7.09904 %
- mean step 1.49898 %/code (4.7780 x nominal); arithmetic mean of the 255 steps 0.64527 %
- steps outside nominal +/- half-LSB: 178; max |deviation| 22.32965 % (71.176 LSB) at 0x7F->0x80

## asd_ss_27C_3p3V: OK

- f[0x00] = 16.225372 MHz, f[0xFF] = 84.886063 MHz, span +423.1687 %
- worst positive step: 0xFE->0xFF +5.94504 %
- worst negative step: 0x7F->0x80 -20.49050 %
- smallest / largest signed step: 0x7F->0x80 -20.49050 % / 0xFE->0xFF +5.94504 %
- non-positive transitions: 8
  - 0x3F->0x40 -0.83175 %
  - 0x7F->0x80 -20.49050 %
  - 0x9F->0xA0 -0.47501 %
  - 0xBF->0xC0 -15.39679 %
  - 0xCF->0xD0 -0.17563 %
  - 0xDF->0xE0 -11.02068 %
  - 0xEF->0xF0 -7.38225 %
  - 0xF7->0xF8 -3.73369 %
- carry transitions:
  - 0x7F->0x80: -20.49050 %
  - 0xBF->0xC0: -15.39679 %
  - 0xDF->0xE0: -11.02068 %
  - 0xEF->0xF0: -7.38225 %
- mean step 1.65948 %/code (5.2896 x nominal); arithmetic mean of the 255 steps 0.67508 %
- steps outside nominal +/- half-LSB: 186; max |deviation| 20.80423 % (66.313 LSB) at 0x7F->0x80

## p3_tt_27C_3p3V: OK

- f[0x00] = 27.733586 MHz, f[0xFF] = 116.959499 MHz, span +321.7251 %
- worst positive step: 0xFE->0xFF +5.34349 %
- worst negative step: 0x7F->0x80 -19.73779 %
- smallest / largest signed step: 0x7F->0x80 -19.73779 % / 0xFE->0xFF +5.34349 %
- non-positive transitions: 9
  - 0x3F->0x40 -1.06268 %
  - 0x7F->0x80 -19.73779 %
  - 0x9F->0xA0 -0.74768 %
  - 0xBF->0xC0 -14.29977 %
  - 0xCF->0xD0 -0.50009 %
  - 0xDF->0xE0 -9.81797 %
  - 0xEF->0xF0 -6.25512 %
  - 0xF7->0xF8 -3.23216 %
  - 0xFB->0xFC -0.06244 %
- carry transitions:
  - 0x7F->0x80: -19.73779 %
  - 0xBF->0xC0: -14.29977 %
  - 0xDF->0xE0: -9.81797 %
  - 0xEF->0xF0: -6.25512 %
- mean step 1.26167 %/code (4.0216 x nominal); arithmetic mean of the 255 steps 0.58646 %
- steps outside nominal +/- half-LSB: 172; max |deviation| 20.05152 % (63.914 LSB) at 0x7F->0x80

Against DR-0049's `ext` curve of the committed layout on this corner:

| | `w2.5r20` P3 model | committed layout (DR-0049 `ext`) |
|---|---|---|
| f[0x00], MHz | 27.7336 | 28.6516 |
| f[0xFF], MHz | 116.9595 | 76.4187 |
| endpoint-span step (x nominal) | 4.0216 | 2.0840 |
| worst positive step, % | 5.3435 | 1.0638 |
| non-positive transitions | 9.0000 | 5.0000 |
| steps outside half-LSB | 172.0000 | 119.0000 |
| carry 0x7F->0x80, % | -19.7378 | -9.3991 |
| carry 0xBF->0xC0, % | -14.2998 | -5.5994 |
| carry 0xDF->0xE0, % | -9.8180 | -3.6397 |
| carry 0xEF->0xF0, % | -6.2551 | -2.6441 |

Non-positive transitions: `w2.5r20` 0x3F->0x40 -1.06268 %; 0x7F->0x80 -19.73779 %; 0x9F->0xA0 -0.74768 %; 0xBF->0xC0 -14.29977 %; 0xCF->0xD0 -0.50009 %; 0xDF->0xE0 -9.81797 %; 0xEF->0xF0 -6.25512 %; 0xF7->0xF8 -3.23216 %; 0xFB->0xFC -0.06244 %. Committed layout: 0x7F->0x80 -9.39907 %; 0xBF->0xC0 -5.59941 %; 0xDF->0xE0 -3.63967 %; 0xEF->0xF0 -2.64412 %; 0xF7->0xF8 -0.78092 %.

## p3_ss_m40C_3p0V: OK

- f[0x00] = 20.823267 MHz, f[0xFF] = 92.207729 MHz, span +342.8111 %
- worst positive step: 0xFE->0xFF +5.58413 %
- worst negative step: 0x7F->0x80 -20.23323 %
- smallest / largest signed step: 0x7F->0x80 -20.23323 % / 0xFE->0xFF +5.58413 %
- non-positive transitions: 12
  - 0x3F->0x40 -1.44532 %
  - 0x5F->0x60 -0.21282 %
  - 0x7F->0x80 -20.23323 %
  - 0x9F->0xA0 -1.42040 %
  - 0xAF->0xB0 -0.22104 %
  - 0xBF->0xC0 -15.67838 %
  - 0xCF->0xD0 -1.42825 %
  - 0xDF->0xE0 -11.87453 %
  - 0xE7->0xE8 -0.88183 %
  - 0xEF->0xF0 -8.44911 %
  - 0xF7->0xF8 -4.85509 %
  - 0xFB->0xFC -0.72660 %
- carry transitions:
  - 0x7F->0x80: -20.23323 %
  - 0xBF->0xC0: -15.67838 %
  - 0xDF->0xE0: -11.87453 %
  - 0xEF->0xF0: -8.44911 %
- mean step 1.34436 %/code (4.2851 x nominal); arithmetic mean of the 255 steps 0.61042 %
- steps outside nominal +/- half-LSB: 192; max |deviation| 20.54696 % (65.493 LSB) at 0x7F->0x80

Against DR-0049's `ext` curve of the committed layout on this corner:

| | `w2.5r20` P3 model | committed layout (DR-0049 `ext`) |
|---|---|---|
| f[0x00], MHz | 20.8233 | 21.3189 |
| f[0xFF], MHz | 92.2077 | 58.7192 |
| endpoint-span step (x nominal) | 4.2851 | 2.1929 |
| worst positive step, % | 5.5841 | 1.0935 |
| non-positive transitions | 12.0000 | 8.0000 |
| steps outside half-LSB | 192.0000 | 133.0000 |
| carry 0x7F->0x80, % | -20.2332 | -10.4833 |
| carry 0xBF->0xC0, % | -15.6784 | -7.1279 |
| carry 0xDF->0xE0, % | -11.8745 | -4.3370 |
| carry 0xEF->0xF0, % | -8.4491 | -3.1681 |

Non-positive transitions: `w2.5r20` 0x3F->0x40 -1.44532 %; 0x5F->0x60 -0.21282 %; 0x7F->0x80 -20.23323 %; 0x9F->0xA0 -1.42040 %; 0xAF->0xB0 -0.22104 %; 0xBF->0xC0 -15.67838 %; 0xCF->0xD0 -1.42825 %; 0xDF->0xE0 -11.87453 %; 0xE7->0xE8 -0.88183 %; 0xEF->0xF0 -8.44911 %; 0xF7->0xF8 -4.85509 %; 0xFB->0xFC -0.72660 %. Committed layout: 0x3F->0x40 -0.46314 %; 0x7F->0x80 -10.48333 %; 0x9F->0xA0 -0.32461 %; 0xBF->0xC0 -7.12790 %; 0xCF->0xD0 -0.05721 %; 0xDF->0xE0 -4.33701 %; 0xEF->0xF0 -3.16812 %; 0xF7->0xF8 -1.21210 %.

## p3_ff_85C_3p6V: OK

- f[0x00] = 37.478957 MHz, f[0xFF] = 143.918228 MHz, span +283.9974 %
- worst positive step: 0xFE->0xFF +4.91190 %
- worst negative step: 0x7F->0x80 -19.57585 %
- smallest / largest signed step: 0x7F->0x80 -19.57585 % / 0xFE->0xFF +4.91190 %
- non-positive transitions: 8
  - 0x3F->0x40 -0.77239 %
  - 0x7F->0x80 -19.57585 %
  - 0x9F->0xA0 -0.35453 %
  - 0xBF->0xC0 -13.43552 %
  - 0xCF->0xD0 -0.05467 %
  - 0xDF->0xE0 -8.58407 %
  - 0xEF->0xF0 -4.97377 %
  - 0xF7->0xF8 -2.39021 %
- carry transitions:
  - 0x7F->0x80: -19.57585 %
  - 0xBF->0xC0: -13.43552 %
  - 0xDF->0xE0: -8.58407 %
  - 0xEF->0xF0: -4.97377 %
- mean step 1.11372 %/code (3.5500 x nominal); arithmetic mean of the 255 steps 0.54717 %
- steps outside nominal +/- half-LSB: 153; max |deviation| 19.88958 % (63.398 LSB) at 0x7F->0x80

Against DR-0049's `ext` curve of the committed layout on this corner:

| | `w2.5r20` P3 model | committed layout (DR-0049 `ext`) |
|---|---|---|
| f[0x00], MHz | 37.4790 | 39.6101 |
| f[0xFF], MHz | 143.9182 | 103.3884 |
| endpoint-span step (x nominal) | 3.5500 | 2.0127 |
| worst positive step, % | 4.9119 | 1.2741 |
| non-positive transitions | 8.0000 | 5.0000 |
| steps outside half-LSB | 153.0000 | 95.0000 |
| carry 0x7F->0x80, % | -19.5759 | -8.6932 |
| carry 0xBF->0xC0, % | -13.4355 | -4.9839 |
| carry 0xDF->0xE0, % | -8.5841 | -3.3461 |
| carry 0xEF->0xF0, % | -4.9738 | -1.9529 |

Non-positive transitions: `w2.5r20` 0x3F->0x40 -0.77239 %; 0x7F->0x80 -19.57585 %; 0x9F->0xA0 -0.35453 %; 0xBF->0xC0 -13.43552 %; 0xCF->0xD0 -0.05467 %; 0xDF->0xE0 -8.58407 %; 0xEF->0xF0 -4.97377 %; 0xF7->0xF8 -2.39021 %. Committed layout: 0x7F->0x80 -8.69320 %; 0xBF->0xC0 -4.98386 %; 0xDF->0xE0 -3.34608 %; 0xEF->0xF0 -1.95292 %; 0xF7->0xF8 -0.32187 %.

## As-drawn model: code nearest 48.000 MHz at 27 C / 3.3 V

| die | code | f (MHz) | error | f[0x00], MHz | f[0xFF], MHz |
|---|---|---|---|---|---|
| tt | 0xBF | 47.799 | -0.42 % | 20.502 | 104.686 |
| ff | 0xA5 | 47.846 | -0.32 % | 26.878 | 129.618 |
| ss | 0xDD | 47.949 | -0.11 % | 16.225 | 84.886 |

