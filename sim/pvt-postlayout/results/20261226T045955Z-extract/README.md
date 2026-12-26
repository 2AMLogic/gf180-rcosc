# Parasitic extraction of the high-sheet resistors and body taps

The combined GDS hashes to
`fee9a23ca30a63305dbaed250cd2734407efa347718dd7dc330fcafc03e68920`.
The raw SPICE hashes to
`71ec54c8daffc1820b1654e8e585f0ad5d8238979644305b3ddfafb860889b02`.
The extraction report identifies 99 devices, 45 nets and 11 pins. The
supply-tap map and as-drawn trim bench use this extraction.

Reproduce from the repository root with gf180mcuC open_pdks
`f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` and a fresh output directory.

```sh
uv run --no-project --with 'klayout-tools==0.10.0' --with 'klayout==0.30.13' \
  klt extract layout/cells/rcosc_top.gds --deck gf180mcu --top rcosc_top \
  --pdk gf180mcuC --deck-option poly_res=1k \
  --deck-option mim_cap=cap_mim_1f0_m4m5_noshield \
  --pins vdd,vss,clk,t0,t1,t2,t3,t4,t5,t6,t7 --parasitics --format json \
  -o "$out/rcosc_top.pex.spice" > "$out/rcosc_top.pex.extract.json"
```

The local PVT driver and the 3.3 V `klt pex` template both measured
35.00176 MHz at TT, 27 °C and trim `0xA3` with the substrate connected.
Removing the 0 V return from the local harness gave 35.69450 MHz. These
single-corner diagnostics leave item 7 withdrawn pending #693.
