# Extraction of the merged issue-#674 + #677 layout: no simulation result here

`rcosc_top.pex.spice` is the parasitic extraction of
`layout/cells/rcosc_top.gds` at sha256
`5db7b48de6dc79682a4d8de3f7a9f4324ba1474d13aa306b7cfd147783d4bc79` (grid
snapped, implants and body taps). **Nothing in this directory is a simulation
result.**

It was written by the client-side extraction step of the same `klt pex`
command as `../20261219T162816Z-klt-pex/COMMAND.txt`, with this directory's
paths and `--wait-for-capacity 600`. The first leg's launch
(`klt-sim-42d1ba8774de`, schematic side of `request_v30`) was refused with
`batch_no_capacity` after 6 launch attempts on 2026-12-25 (`stderr.txt`), so
no job ran. The post-layout re-simulation is still owed and T1 item 7 stays
withdrawn.

It is committed because `layout/power/rcosc_top.supply-taps.json` is built
from it.
