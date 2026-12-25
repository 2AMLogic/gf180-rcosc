# Extraction of the issue-#674 layout: no simulation

`rcosc_top.pex.spice` is the parasitic extraction of
`layout/cells/rcosc_top.gds` at sha256
`bfde9f32b8c9721e03bc19f842c575161e6cb43ef52d0711d4a41cba64f15ba2` (implants
and body taps added). **Nothing in this directory is a simulation result.**

It was written by the client-side extraction step of

```
uvx --from "klayout-tools==0.10.0" --with "klayout==0.30.13" klt pex layout/cells/rcosc_top.gds \
  sim/pvt-postlayout/klt-pex/request_v30.json sim/pvt-postlayout/klt-pex/request_v33.json \
  sim/pvt-postlayout/klt-pex/request_v36.json --deck gf180mcu --top rcosc_top --pdk gf180mcuC \
  --deck-option poly_res=1k --deck-option mim_cap=cap_mim_1f0_m4m5_noshield \
  --pins vdd,vss,clk,t0,t1,t2,t3,t4,t5,t6,t7 --backend batch --wait-for-capacity 600 \
  -o <dir>/rcosc_top.pex.spice --outdir <dir>/artifacts --format json
```

whose batch submissions were all refused for lack of fleet capacity
(`batch_no_capacity` / `batch_concurrency_cap`) on 2026-12-25, between 18:08
and 20:18 UTC. The post-layout re-simulation is still owed: rerun that
command into a new results directory.

It is committed because `layout/power/rcosc_top.supply-taps.json` is built
from it.
