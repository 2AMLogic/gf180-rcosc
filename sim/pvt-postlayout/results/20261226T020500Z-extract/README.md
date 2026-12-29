# Parasitic extraction of the combined #674 and #678 layout

The raw extraction binds the supply-tap map and its measurement deck to
`layout/cells/rcosc_top.gds`, SHA-256
`aa52f585660bcb1b17ebc38ad5805b9dc3cb35ae332978be526bb9dcd7b2754d`.
It contains 99 devices, 45 nets and 11 pins. The SPICE file hashes to
`0a016db8492dda06aca926cb4ce5206d4c039823ea9f362e4e752c224567953e`.

Run from the repository root with gf180mcuC open_pdks
`f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`:

```sh
uv run --no-project --with 'klayout-tools==0.10.0' --with 'klayout==0.30.13' \
  klt extract layout/cells/rcosc_top.gds --deck gf180mcu --top rcosc_top \
  --pdk gf180mcuC --deck-option poly_res=1k \
  --deck-option mim_cap=cap_mim_1f0_m4m5_noshield \
  --pins vdd,vss,clk,t0,t1,t2,t3,t4,t5,t6,t7 --parasitics --format json \
  -o sim/pvt-postlayout/results/20261226T020500Z-extract/rcosc_top.pex.spice
```

The raw deck retains the extractor's 1 TΩ DC shunt on global `vsubs`.
The EM and PVT benches apply the ideal return to the contacted `vss`
substrate. The final-layout PVT and trim campaign is tracked in #693.
