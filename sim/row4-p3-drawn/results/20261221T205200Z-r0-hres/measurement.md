# R0 against the GF180MCU PHRES rules

Both trim banks use cell `r0_4`. Coordinates below are in its local frame. One database unit is 0.001 µm.

| Layer | Landed control, boxes (dbu) | Drawn candidate, boxes (dbu) |
|---|---|---|
| Contact (33/0) | `(100,890;320,1110)`, `(1268,890;1488,1110)` | `(100,890;320,1110)`, `(1044,890;1264,1110)` |
| Poly2 (30/0) | `(0,0;1588,2000)` | `(0,0;1364,2000)` |
| SAB (49/0) | `(420,0;1168,2000)` | `(420,0;944,2000)` |
| Pplus (31/0) | `(420,0;1168,2000)` | `(420,0;944,2000)` |
| Resistor (62/0) | `(420,0;1168,2000)` | `(420,0;944,2000)` |

| Measurement (µm) | Control | Candidate | Required |
|---|---:|---:|---:|
| HRES.8, contact to SAB at left / right end | 0.100 / 0.100 | 0.100 / 0.100 | ≥0.220 |
| HRES.9, SAB beyond Poly2 at lower / upper width edge | 0 / 0 | 0 / 0 | ≥0.280 |
| Resistor marker length | 0.748 | 0.524 | |

On the candidate, the two HRES.8 gaps are (420 − 320) and (1044 − 944) dbu. SAB and Poly2 both span y = 0…2000 dbu. Pplus is one central rectangle coincident with the marker. Neither contact has Pplus coverage, and there is no pair of contacted Pplus heads whose separation could establish the PHRES body length. The extraction uses the marker length. The drawing fails the end rules on both banks, irrespective of the 0.70× scale. The published definition and thresholds are in the [GF180MCU design manual, §10.3](https://gf180mcu-pdk.readthedocs.io/en/latest/physical_verification/design_manual/drm_10_03.html).

## Inputs

- [20261221T195505Z-build-control](../20261221T195505Z-build-control/rcosc_trim_bank.gds) — SHA-256 `fdc0722dcd08c48586a1128b2dd350efbc67b4b3d5f501ad1dc821a1cacfccf1`.
- [20261221T195517Z-build-p3drawn](../20261221T195517Z-build-p3drawn/rcosc_trim_bank.gds) — SHA-256 `3bab028969955d3b7a8f5c934fe2a9427dddda4dffdbf6146c04ac9933156c9c`.

## Replay

Run from the repository root with the KLayout Python package installed.

```python
from pathlib import Path
import klayout.db as db

for path in sorted(Path("sim/row4-p3-drawn/results").glob("*-build-*/rcosc_trim_bank.gds")):
    layout = db.Layout()
    layout.read(str(path))
    r0 = layout.cell("r0_4")
    print(path.parent.name, layout.dbu)
    for layer in (33, 30, 49, 31, 62):
        shapes = db.Region(r0.begin_shapes_rec(layout.layer(layer, 0))).merged()
        print(layer, sorted(str(p.bbox()) for p in shapes.each() if p.is_box()))
```
