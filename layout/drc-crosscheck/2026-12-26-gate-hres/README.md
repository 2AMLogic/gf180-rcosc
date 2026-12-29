# Combined gate and high-sheet resistor DRC

The GF180MCU C deck checked 771 categories on `layout/cells/rcosc_top.gds`
(SHA-256 `8c4f7a17107b916fbed4f9617dc23bbf1c31167ad50867903c707dfffbe26a50`). The rebuild combines the
gate geometry (#675), high-sheet resistors (#676), grid snap (#677) and
wider MiM jumper (#678). Reproduce both decks and the planted Metal3
spacing control from the repository root with a fresh output directory.

```sh
layout/drc-crosscheck/2026-12-25/run.sh /tmp/rcosc-gate-hres-drc
```

The [gate and jumper run](../2026-12-26-gate-top-metal/README.md) reported
254 native markers. The resistor redraw removes all 144 `HRES.*` and `SB.*`
markers. The other rule counts match, including zero `PL.4_LV`, `DF.6_LV`,
`CO.7`, `PL.5a_LV`, `PL.5b_LV`, `MT.1` and `*_OFFGRID` markers.
The [resistor and jumper run](../2026-12-26-hres-top-metal/README.md)
records the separate missing-implant control.

The remaining 110 native markers cover `DF.12` (62) and `NP.5dii` (40)
under #674 and eight density rules. The released curated deck reports
102 markers in two rules. The planted gap adds one marker to each deck.
See the [marker table](markers.md) for locations. Signoff item 3 cites
the decompressed `native.json.gz`.
