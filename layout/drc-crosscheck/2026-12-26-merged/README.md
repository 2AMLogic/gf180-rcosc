# DRC after combining the body taps and the widened MiM jumper

The grid-snapped GDS with #674 and #678 hashes to
`aa52f585660bcb1b17ebc38ad5805b9dc3cb35ae332978be526bb9dcd7b2754d`.
From the repository root, reproduce the reports with
`layout/drc-crosscheck/2026-12-25/run.sh layout/drc-crosscheck/2026-12-26-merged`.

| Deck | Previous implant layout | Combined layout |
|---|---:|---:|
| Native PDK | 721 markers in 22 rules | 720 markers in 21 rules |
| Curated | 53 markers in 3 rules | 53 markers in 3 rules |

The native deck clears the previous jumper's single `MT.1` marker. All
other counts match the previous implant layout. Both implant checks
(`DF.12` and `comp.coverage.1`) and both well-tap enclosure checks
(`NP.5dii` and `nplus.enclosing.comp.1`) remain at zero.
The remaining markers belong to gate geometry (#675), resistor layers
(#676) and die-level density. The planted spacing defect adds exactly one
`M3.2a` marker to the native report and one `metal3.space.1` marker to the
curated report. See the [per-rule results](markers.md).
