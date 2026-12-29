# DRC of the high-sheet resistors and body taps

The native PDK deck checked 771 rule categories on the combined GDS
(`fee9a23ca30a63305dbaed250cd2734407efa347718dd7dc330fcafc03e68920`).
Its eight markers are die-level density checks. The released curated deck
reports zero markers. The planted Metal3 gap adds one spacing marker in
each deck. [Per-rule counts and locations](markers.md)

The [gate and resistor layout](../2026-12-26-gate-hres/README.md) had 62
uncovered COMP and 40 well-tap enclosure markers in the native deck. Adding
the body taps clears all 102. The combined layout also clears the 144
resistor markers on the [gate and body-tap layout](../2026-12-26-gates-and-taps/README.md).

To reproduce both baselines and controls from the repository root, run
`layout/drc-crosscheck/2026-12-25/run.sh /tmp/rcosc-hres-and-taps-drc`.
