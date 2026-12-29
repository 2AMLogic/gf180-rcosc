# Newer-deck DRC difference: committed bank vs the 0.70x-drawn ladder (klt 0.8.0 deck, `rcosc_trim_bank`)

Not a pass / fail of either layout: this deck also reports the `*.ongrid.1` class the pinned-toolchain drawing trips everywhere (#204), so it is read as a difference. The pinned deck's own verdict is in the build's `lengths.md`.

| | committed (control) | candidate |
|---|---|---|
| violations under this deck | 2344 | 722 |
| `*.ongrid.1` of them | 2268 | 646 |
| rules the candidate adds | - | none |
| rules the candidate drops | - | ['nplus.ongrid.1', 'nwell.ongrid.1'] |
| non-`ongrid` findings, per instance, identical | yes | |
| resistor-layer rules checked | 18 | same |
| resistor length / width rules in the deck | ['poly2.width.1', 'pplus.width.1', 'sab.width.1'] | |

Non-`ongrid` findings per instance (control; the candidate column is identical):

- `comp.coverage.1`: 32 finding(s) over 32 instance(s)
- `nplus.enclosing.comp.1`: 8 finding(s) over 1 instance(s)
- `poly2.enclosing.sab.1`: 18 finding(s) over 9 instance(s)
  - r0_4 2, r1_10 2, r2_16 2, r3_22 2, r4_28 2, r5_34 2, r6_40 2, r7_46 2, rfix_2 2
- `sab.separation.contact.1`: 18 finding(s) over 9 instance(s)
  - r0_4 2, r1_10 2, r2_16 2, r3_22 2, r4_28 2, r5_34 2, r6_40 2, r7_46 2, rfix_2 2

`*.ongrid.1` findings on the nine ladder resistor instances: control 220, candidate 160 (they scale with the row's shape count; present on the committed bank too).
