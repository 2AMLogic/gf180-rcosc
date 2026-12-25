# Extraction of the merged issue-#674 + #677 layout: no simulation result here

`rcosc_top.pex.spice` is the parasitic extraction of
`layout/cells/rcosc_top.gds` at sha256
`5db7b48de6dc79682a4d8de3f7a9f4324ba1474d13aa306b7cfd147783d4bc79` (grid
snapped, implants and body taps). **Nothing in this directory is a simulation
result.**

It was written by the client-side extraction step of the same `klt pex`
command as `../20261219T162816Z-klt-pex/COMMAND.txt`, with this directory's
paths. Its first batch job, `klt-sim-42d1ba8774de`, was accepted by the fleet
on 2026-12-25; no report had come back when this directory was committed, so
the post-layout re-simulation is still owed and T1 item 7 stays withdrawn.

It is committed because `layout/power/rcosc_top.supply-taps.json` is built
from it.
