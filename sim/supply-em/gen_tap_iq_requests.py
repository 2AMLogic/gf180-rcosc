#!/usr/bin/env python3
"""Per-tap supply-current requests for the electromigration check (issue #658).

The tap map (``layout/power/rcosc_top.supply-taps.json``, from
``layout/power/supply_taps.py``) says which device terminals of a flat
extraction each supply tap feeds. This generator writes a PROBED COPY of that
extraction with one integrator per exclusive tap and one for the shared
substrate return. The latter measures all substrate bulks together, leaving
the split among their contacted risers unknown.

  - each star arm (``vdd__tK``, one arm per terminal copy) gets its own
    0 V source into its measurement group's integrator node, and the
    terminals on the arm are re-terminated onto the source. No two arms share
    a node, so every star resistor keeps its own current and the parasitic
    network is not perturbed: a 0 V source is an ideal short;
  - each group's charge is integrated on 1 nF inside the subckt (the #347
    scheme), on the same clk-edge 5 -> 25 window as the total, and exposed as
    pin ``pq_<group>``. The total is the DR-0044 ``iq_run`` integrator on
    ``-i(VDD)``;
  - one ``klt sim`` request per trim code and process (its units are the
    temperatures), on the batch backend with ``capacity_wait_s: 600``; or,
    with ``--units``, one request for the whole set (below).

Sign: the integrators accumulate the current delivered to devices on
``vdd`` and the current devices return on ``vss``, both positive.

Launches nothing. Usage:

    python3 -I gen_tap_iq_requests.py OUTDIR [--map M] [--deck D] [--codes 0x00,...]
    python3 -I gen_tap_iq_requests.py OUTDIR --units ff:0xFF,0x00 --units tt:0x00,...

``--units`` writes one SET request instead: every cell is one entry of
``corners.units`` (issue #658's remainder, when the fleet's vCPU budget admits
a launch only now and then), so the whole set is one batch job. A unit's trim
code is the ``supply_v`` it sets on the bench's ``VT0``..``VT7`` sources, which
``em_report.py`` decodes; the bench's own ``VT`` cards hold code ``0x00``.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "sim"))
sys.path.insert(0, str(REPO / "sim" / "pvt"))
sys.path.insert(0, str(REPO / "sim" / "pvt-postlayout"))
from _request_builder import build_request  # noqa: E402
from harness.bench import INTEG_LINES, STAT_PARAMS, fosc_meas, iq_run_measurements, trim_pin_sources  # noqa: E402
from pex_pvt_sweep import EXTRACT_PINS, reorder_extracted_header  # noqa: E402
from pvt_sweep import process_sections  # noqa: E402
from tap_model import probe_groups, substrate_model, substrate_probe  # noqa: E402

# The committed tap map pins this extraction and its source GDS by SHA-256.
DUT = REPO / "sim" / "pvt-postlayout" / "results" / "20261226T045955Z-extract" / "rcosc_top.pex.spice"
MAP = REPO / "layout" / "power" / "rcosc_top.supply-taps.json"
VDD = 3.6            # the worst supply the specification grades
CODES = (0x00, 0x4D, 0x80, 0xA3, 0xBC, 0xC0, 0xE0, 0xF0, 0xFF)
PROCS = ("ff", "tt")
TEMPS = (85.0, 27.0)
# 2 units x TIMEOUT_S + the fleet's 120 s overhead stays under its 3600 s whole-job ceiling
TIMEOUT_S = 1700
# a set request: the fleet's runner takes 8 units at a time and a cell ran 10 to 17 s, so the
# whole-job bound is stated (batch.job_timeout_s) in place of the serial one, unit timeout x
# units + 120, which 18 units would put over that ceiling
UNIT_TIMEOUT_S = 300
JOB_TIMEOUT_S = 900
TRIM_SOURCES = tuple(f"VT{i}" for i in range(8))
SET_NETLIST, SET_REQUEST = "tb_units_v36.spice", "request_units_v36.json"
DEV_COMMENT = re.compile(r"\* device instance (\S+) ")


def load_map(path=MAP):
    m = json.loads(Path(path).read_text())
    taps = [t for net in m["nets"].values() for t in probe_groups(net)]
    assert len({t["id"] for t in taps}) == len(taps), "tap ids repeat"
    arm_owner = {}
    terminals = set()
    for t in taps:
        for dev, idx, arm, _ in t["fed_terminals"]:
            assert arm_owner.setdefault(arm, t["id"]) == t["id"], f"{arm} is under two taps"
            if (dev, idx) in terminals:
                raise ValueError(f"{dev}[{idx}] is measured twice")
            terminals.add((dev, idx))
    return m


def probed_dut(text, m):
    """One 0 V source per arm and one integrator per measurement group."""
    rewrite, sources, pins = {}, {}, []
    substrate = substrate_probe(m)
    for net, n in m["nets"].items():
        for t in probe_groups(n):
            arms = sorted({arm for _, _, arm, _ in t["fed_terminals"]})
            if not arms:
                continue
            pins.append(f"pq_{t['id']}")
            sources[t["id"]] = [(f"V{t['id']}_{j}", arm) for j, arm in enumerate(arms)]
            for dev, idx, arm, _ in t["fed_terminals"]:
                node = f"V{t['id']}_{arms.index(arm)}_n"
                rewrite.setdefault(dev, []).append((idx, node))
    out, dev, inserted, nterm = [], None, False, 0
    for raw in text.splitlines():
        d = DEV_COMMENT.match(raw)
        if d:
            dev = d.group(1) if d.group(1).startswith("$") else None
            out.append(raw)
            continue
        if dev and raw.strip() and not raw.startswith("*") and re.match(r"^[XMRC]\S+\s", raw):
            toks = raw.split()
            for idx, node in rewrite.get(toks[0], []):
                toks[1 + idx] = node
                nterm += 1
            raw = " ".join(toks)
            dev = None
        if raw.startswith(".SUBCKT") and pins:
            raw += " " + " ".join(pins)
        if not inserted and raw.startswith(".ENDS") and sources:
            out += ["* supply probes (analysis only, issue #658): each star arm in a measurement group is",
                    "* re-terminated through its own 0 V source (an ideal short; no two arms share a node,",
                    "* so the parasitic star keeps every arm's own current). Each group's charge is integrated",
                    "* on 1 nF over the same edge-5-to-25 window as the total; v(pq_<group>) is the pin."]
            for net, n in m["nets"].items():
                sign = "-" if net == "vdd" else ""
                for t in probe_groups(n):
                    srcs = sources.get(t["id"], [])
                    if not srcs:
                        continue
                    out += [f"{name} {name}_n {arm} 0" for name, arm in srcs]
                    currents = [f"i({name})" for name, _ in srcs]
                    if t["id"] == substrate:
                        out += ["* Lump the drawn P+ ties into an ideal return from the parasitic substrate to VSS.",
                                "Vsubstrate_return vsubs vss 0"]
                        currents.append("i(Vsubstrate_return)")
                    out += [f"Bint_{t['id']} 0 pq_{t['id']} I={sign}(" + "+".join(currents) + ")",
                            f"Cint_{t['id']} pq_{t['id']} 0 1n", f"Rint_{t['id']} pq_{t['id']} 0 1e15",
                            f".ic v(pq_{t['id']})=0"]
            inserted = True
        out.append(raw)
    want = sum(len(t["fed_terminals"]) for n in m["nets"].values() for t in probe_groups(n))
    assert inserted and nterm == want, f"probed DUT: rewrote {nterm} terminals, the map wants {want}"
    return "\n".join(out) + "\n", pins


def bench_lines(code, pins, dut="rcosc_top_probed.spice", header=None):
    """The DR-0044 integrator bench for the total, plus the probed DUT's tap pins."""
    L = [header or f"* #658 per-tap supply current, code 0x{code:02X}, VDD={VDD:g} V (generated by gen_tap_iq_requests.py)",
         STAT_PARAMS,
         f'.include "{dut}"',
         "XXDUT vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7 " + " ".join(pins) + " rcosc_top",
         f"VDD vdd 0 DC {VDD:g}",
         *trim_pin_sources(code, VDD)]
    return "\n".join(L) + "\n" + INTEG_LINES + "* integrators are inside the probed DUT; pins pq_<group> expose v(pq_<group>)\n"


def measurements(pins):
    """The total and every measurement group, on the same window for all."""
    m = VDD / 2

    def meas(name, expr, unit):
        return {"name": name, "spice": f".meas tran {expr}", "unit": unit}

    ms = fosc_meas(VDD) + iq_run_measurements(VDD)
    for pq in pins:
        t = pq[3:]
        ms += [meas(f"q_{t}_a", f"q_{t}_a FIND v({pq}) WHEN v(clk)={m:.4f} RISE=5", "V"),
               meas(f"q_{t}_b", f"q_{t}_b FIND v({pq}) WHEN v(clk)={m:.4f} RISE=25", "V"),
               meas(f"i_{t}", f"i_{t} PARAM='(q_{t}_b-q_{t}_a)*1n/(f_tb-f_ta)'", "A")]
    return ms


def make_request(tag, netlist, pins, proc, temps=TEMPS):
    """One request per (code, process): its units are the temperatures."""
    r = build_request(netlist, netlist_source="extracted",
                      corners={"process": [{"name": proc, "sections": process_sections(proc)}],
                               "temperature_c": list(temps)},
                      capacity_wait_s=600, timeout_s=TIMEOUT_S)
    r["measurements"] = measurements(pins)
    r["analysis"] = {"kind": "tran", "args": "200p 4000n"}
    return r


def trim_supply(code):
    """The bench's ``VT0``..``VT7`` DC levels for an 8-bit ``code`` at VDD, as a ``supply_v``."""
    return {s: VDD * ((code >> i) & 1) for i, s in enumerate(TRIM_SOURCES)}


def make_set_request(cells, pins, netlist=SET_NETLIST):
    """One request for several cells: each ``(code, process, T)`` is one entry of
    ``corners.units``, run as given, with its code on the trim sources, so the set is one job."""
    units = [{"process": {"name": proc, "sections": process_sections(proc)},
              "temperature_c": temp, "supply_v": trim_supply(code)} for code, proc, temp in cells]
    r = build_request(netlist, netlist_source="extracted", corners={"units": units},
                      capacity_wait_s=600, timeout_s=UNIT_TIMEOUT_S)
    r["batch"]["job_timeout_s"] = JOB_TIMEOUT_S
    r["measurements"] = measurements(pins)
    r["analysis"] = {"kind": "tran", "args": "200p 4000n"}
    return r


def write_deck(out: Path, m, deck, map_path):
    """The probed deck and its record; the probed deck's tap pins."""
    source = Path(deck).read_bytes()
    assert hashlib.sha256(source).hexdigest() == m["deck_sha256"], \
        "the tap map was not built from this deck; rerun layout/power/supply_taps.py"
    # The extractor can emit alphabetical pins. Our XXDUT uses schematic order.
    ordered = reorder_extracted_header(source.decode(), EXTRACT_PINS.split(","))
    probed, pins = probed_dut(ordered, m)
    provenance = (
        f"source_dut: {Path(deck).relative_to(REPO)}\nsource_dut_sha256: {m['deck_sha256']}\n"
        f"gds_sha256: {m['gds_sha256']}\n"
        f"probed_dut: rcosc_top_probed.spice\nprobed_dut_sha256: {hashlib.sha256(probed.encode()).hexdigest()}\n"
        f"tap_map: {Path(map_path).relative_to(REPO)}\ntap_map_sha256: {hashlib.sha256(Path(map_path).read_bytes()).hexdigest()}\n"
        f"substrate_model: {substrate_model(m)}\n")
    out.mkdir(parents=True, exist_ok=True)
    record = out / "dut.txt"
    if not record.exists() and any(out.iterdir()):
        raise ValueError(f"{out} contains files without DUT provenance. Use a fresh run directory.")
    try:
        with record.open("x") as stream:
            stream.write(provenance)
    except FileExistsError:
        if record.read_text() != provenance:
            raise ValueError(f"{record} records different DUT provenance. Use a new run directory.") from None
    (out / "rcosc_top_probed.spice").write_text(probed)
    return pins


def generate(out: Path, map_path=MAP, deck=DUT, codes=CODES, procs=PROCS, temps=TEMPS):
    """Write the probed deck, its record and one request and bench per (code, process)."""
    pins = write_deck(out, load_map(map_path), deck, map_path)
    names = []
    for code in codes:
        netlist = f"tb_c{code:02X}_v36.spice"
        (out / netlist).write_text(bench_lines(code, pins))
        for proc in procs:
            tag = f"c{code:02X}_v36_{proc}"
            (out / f"request_{tag}.json").write_text(json.dumps(make_request(tag, netlist, pins, proc, temps), indent=2) + "\n")
            names.append(f"request_{tag}.json")
    return names


def generate_set(out: Path, cells, map_path=MAP, deck=DUT):
    """The probed deck and one request whose ``corners.units`` are ``cells``
    ((code, process, T), each once); the bench holds code ``0x00`` and every
    other code is its unit's ``supply_v``."""
    assert len(set(cells)) == len(cells), "a cell is listed twice"
    pins = write_deck(out, load_map(map_path), deck, map_path)
    header = (f"* #658 per-tap supply current, one unit per (trim code, process, temperature), VDD={VDD:g} V "
              "(generated by gen_tap_iq_requests.py --units)")
    (out / SET_NETLIST).write_text(bench_lines(0x00, pins, header=header))
    (out / SET_REQUEST).write_text(json.dumps(make_set_request(cells, pins), indent=2) + "\n")
    return [SET_REQUEST]


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("outdir")
    ap.add_argument("--map", default=str(MAP))
    ap.add_argument("--deck", default=str(DUT))
    ap.add_argument("--codes", default=",".join(f"0x{c:02X}" for c in CODES))
    ap.add_argument("--units", action="append", default=[], metavar="PROC:0x00,...",
                    help="one set request whose cells are every listed code at that process and each "
                         "temperature, instead of one request per code and process (repeatable)")
    a = ap.parse_args()
    if a.units:
        cells = [(int(c, 16), proc, t) for proc, codes in (u.split(":", 1) for u in a.units) for c in codes.split(",") for t in TEMPS]
        names = generate_set(Path(a.outdir), cells, Path(a.map), Path(a.deck))
    else:
        names = generate(Path(a.outdir), Path(a.map), Path(a.deck), [int(c, 16) for c in a.codes.split(",")])
    for n in names:
        print(n)
