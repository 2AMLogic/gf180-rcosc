#!/usr/bin/env python3
"""Run gen.py's one-request-per-cell sets as a few `klt sim` set requests (issue #675).

The batch fleet admits one job far more readily than eighty, so cells that share a bench become entries of one
`corners.units` list: each unit carries its process, temperature and trim/supply source levels (`supply_v`).

  set_request.py merge SRCDIR OUTDIR     SRCDIR holds gen.py's request_*.json + tb_*.spice; writes one set_*.json request per
                                         distinct bench into OUTDIR (as request_set<N>.json, so run.sh submits it), with the
                                         netlist gen.py copied and units.json (which unit is which source request)
  set_request.py split OUTDIR SCRATCH    split OUTDIR's set reports back into SCRATCH/<source stem>/report.json, the layout
                                         tables.py reads. SCRATCH must be new or empty. The evidence is OUTDIR's set reports.

Launches nothing.
"""
import json
import re
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

#: A DC source card of the benches; its level moves from the bench into the unit's `supply_v`.
SOURCE = re.compile(r"^(VDD|VT[0-7]) (\S+) (\S+) DC (\S+)$", re.M)
UNIT_TIMEOUT_S = 900
JOB_TIMEOUT_S = 3000


def merge(src: Path, out: Path) -> None:
    groups: dict[str, dict] = {}
    for path in sorted(src.glob("request_*.json")):
        req = json.loads(path.read_text())
        text = (src / req["netlist"]).read_text()
        levels = {name: float(value) for name, _, _, value in SOURCE.findall(text)}
        # Benches differ only in their source levels and header line.
        bench = SOURCE.sub(lambda m: f"{m[1]} {m[2]} {m[3]} DC 0", text.split("\n", 1)[1])
        key = json.dumps([bench, req["analysis"], req["measurements"]])
        group = groups.setdefault(key, {"req": req, "bench": bench, "units": [], "cells": []})
        for proc in req["corners"]["process"]:
            for temp in req["corners"]["temperature_c"]:
                group["units"].append({"process": proc, "temperature_c": temp, "supply_v": levels})
                group["cells"].append(path.stem)
    out.mkdir(parents=True, exist_ok=False)
    for netlist in src.glob("rcosc_top*.spice"):
        shutil.copy(netlist, out / netlist.name)
    index = {}
    for i, group in enumerate(groups.values()):
        name, req = f"request_set{i}", group["req"]
        (out / f"tb_set{i}.spice").write_text(f"* #675 set bench {i} (set_request.py)\n{group['bench']}")
        req["netlist"] = f"tb_set{i}.spice"
        req["corners"] = {"units": group["units"]}
        req["options"]["timeout_s"] = UNIT_TIMEOUT_S
        req["batch"]["job_timeout_s"] = JOB_TIMEOUT_S
        (out / f"{name}.json").write_text(json.dumps(req, indent=2) + "\n")
        index[name] = group["cells"]
        print(f"{name}: {len(group['units'])} units")
    (out / "units.json").write_text(json.dumps(index, indent=2) + "\n")


def split(run: Path, scratch: Path) -> None:
    if scratch.exists() and any(scratch.iterdir()):
        raise FileExistsError(f"split destination {scratch} is populated. Choose a new or empty directory.")
    index = json.loads((run / "units.json").read_text())
    cells: dict[str, list] = {}
    for name, stems in index.items():
        units = json.loads((run / f"{name}.json").read_text())["corners"]["units"]
        corners = json.loads((run / "art" / name / "report.json").read_text())["corners"]
        assert len(corners) == len(units) == len(stems), f"{name}: {len(corners)} corners for {len(units)} units"
        for stem, unit, corner in zip(stems, units, corners):
            got = (corner["process"], corner["temperature_c"], corner["supply_v"])
            want = (unit["process"]["name"], unit["temperature_c"], unit["supply_v"])
            assert got == want, f"{name}: report order differs from the request: {got} != {want}"
            cells.setdefault(stem, []).append(corner)
    # Publish the request names and reports together. A competing split into the
    # same destination cannot replace a populated directory with its own result.
    scratch.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=scratch.parent) as tmp:
        output = Path(tmp)
        for stem, corners in cells.items():
            (output / stem).mkdir()
            (output / stem / "report.json").write_text(json.dumps({"corners": corners}))
            (output / f"{stem}.json").write_text("{}")  # names of the requests for tables.py
        output.rename(scratch)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("merge", "split"):
        sys.exit(__doc__)
    {"merge": merge, "split": split}[sys.argv[1]](Path(sys.argv[2]), Path(sys.argv[3]))
