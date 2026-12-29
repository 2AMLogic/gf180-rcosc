# DRC of the gate redraw with body taps

Top GDS SHA-256 `3fe9f78271de6b275f203abc53381a4169dc9d5adabfbaec9ae36eaa70594eef`. This layout combines
the gate redraw (#675), implants and body taps (#674), grid snap (#677)
and widened MiM jumper (#678). From the repository root, reproduce the
reports with `layout/drc-crosscheck/2026-12-25/run.sh layout/drc-crosscheck/2026-12-26-gates-and-taps`.

| Deck | Gate redraw before body taps | With body taps |
|---|---:|---:|
| Native PDK | 254 markers in 18 rules | 152 markers in 16 rules |
| Curated | 155 markers in 5 rules | 53 markers in 3 rules |

Both decks clear the 62 uncovered COMP shapes and 40 well-tap enclosure
markers. No new rule fires. The remaining device-level markers belong to
#676 (native `HRES.*` and `SB.*`, curated SAB rules). Eight native markers
are die-level density checks on the unfilled macro. The planted defect
adds one Metal3 spacing marker in each deck. [Per-rule results](markers.md).

Two placement controls exercised the south edge against the native deck.
Abutting the existing `res_array$4` cell at x = 315.600 µm added two
`PP.2` markers. A flush Nplus rectangle facing the leftmost top-level N+
tap added one `NP.2` marker. Moving either neighbour 0.060 µm farther
south restored the baseline counts.

A separate control removed the Nplus overlay from the well tap in
`rcosc_bias` and shrank its leftmost substrate tap's Pplus to the COMP
outline. The native deck added eight `NP.5dii` and four `PP.5di` markers.
The curated deck added eight `nplus.enclosing.comp.1` and four
`pplus.enclosing.comp.far.1` markers.
