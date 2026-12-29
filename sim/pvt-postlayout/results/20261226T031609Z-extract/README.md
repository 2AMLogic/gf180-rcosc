# Parasitic extraction of the combined gate and body-tap layout

The raw extraction binds the supply-tap map and its measurement deck to
`layout/cells/rcosc_top.gds`, SHA-256
`3fe9f78271de6b275f203abc53381a4169dc9d5adabfbaec9ae36eaa70594eef`.
It contains 99 devices, 45 nets and 11 pins. The SPICE file hashes to
`ce6530aacc6197b7b7816ff3a112a8cd95701ce4e0317bdc359f535f0375371f`.

Run from the repository root with gf180mcuC open_pdks
`f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`:

```sh
uv run --no-project --with 'klayout-tools==0.10.0' --with 'klayout==0.30.13' \
  klt extract layout/cells/rcosc_top.gds --deck gf180mcu --top rcosc_top \
  --pdk gf180mcuC --deck-option poly_res=1k \
  --deck-option mim_cap=cap_mim_1f0_m4m5_noshield \
  --pins vdd,vss,clk,t0,t1,t2,t3,t4,t5,t6,t7 --parasitics --format json \
  -o sim/pvt-postlayout/results/20261226T031609Z-extract/rcosc_top.pex.spice
```

The raw deck retains the extractor's 1 TΩ DC shunt on global `vsubs`.
The EM and PVT benches apply the ideal return to the contacted `vss`
substrate. The final-layout PVT and trim campaign is tracked in #693.
