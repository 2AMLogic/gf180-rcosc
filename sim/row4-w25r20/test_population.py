"""Offline tests for the population running-Iq campaign of the landed `w2.5r20` bank (issue #614):
sim/row4-w25r20/gen_population.py and population_tables.py.

Every die and report in here is a labeled SYNTHETIC FIXTURE built in memory or in tmp_path, never written under
sim/*/results/. Committed runs are replayed read-only: the landed extraction (the DUT) and DR-0052's `w2.5r75` campaign
(the baseline and its mismatch manifest). No simulator, PDK, klt or network is used; nothing here is measured evidence.

Run:  python3 -I -m pytest -p no:cacheprovider sim/row4-w25r20/test_population.py
"""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_population as G  # noqa: E402
import population_tables as T  # noqa: E402

PROCS, LABS, N = T.PROCS, T.LABS, T.N_DICE


# -------------------------------------------------------------- gen_population --

def test_bench_is_gen_py_s_own_on_the_landed_dut(tmp_path):
    """The bench text is sim/row4-calibrated-iq/gen.py's, with the landed extraction as the DUT and no text variant."""
    terms = G.generate(tmp_path / "run", 500)
    body, manifest = G.G.dut_body(G.DUT, None)
    for proc in PROCS:
        assert terms["benches"][proc] == G.G.tb_skeleton(proc, body, G.G.control_calib())
        assert (tmp_path / "run" / proc / f"tb_{proc}.spice").read_text() == terms["benches"][proc]
        assert sorted(x.name for x in (tmp_path / "run" / proc).iterdir()) == [f"request_{proc}.json", f"tb_{proc}.spice"]
    assert manifest == terms["terms"] and len(terms["terms"]) == 14  # DR-0022: the timing MiM + 13 poly resistors
    assert terms["variant"] is None and terms["source"] == "sim/row4-w25r20/results/20261210T080251Z-extract-w25r20/rcosc_top_p3_cmphfix.spice"
    with pytest.raises(FileExistsError):
        G.generate(tmp_path / "run", 500)


def test_rfix_mismatch_sigma_follows_the_shorter_resistor():
    """DR-0022's area-scaled sigma: RFIX is 2.408 um on the landed bank against 9.029 um on DR-0052's `w2.5r75`."""
    def rfix(path):
        return next(t for t in json.loads(Path(path).read_text())["terms"] if t["instance"] == "X$91")
    new = rfix(T.BASE / "mismatch-manifest.json")
    landed = next(t for t in G.G.dut_body(G.DUT, None)[1] if t["instance"] == "X$91")
    assert round(new["l_um"], 3) == 9.029 and round(landed["l_um"], 3) == 2.408
    assert landed["sigma_rel_at_unit_scale"] == pytest.approx(new["sigma_rel_at_unit_scale"] * (9.02895 / 2.408) ** 0.5, rel=1e-3)


@pytest.mark.parametrize("proc", PROCS)
def test_request(proc):
    r = G.request(proc, 500)
    assert r["monte_carlo"] == {"n": 500, "seed": 20261008, "vary": "mismatch"}  # DR-0032's population, never re-drawn
    assert r["backend"] == "batch" and r["netlist"] == f"tb_{proc}.spice" and r["netlist_source"] == "extracted"
    assert r["corners"]["process"][0]["name"] == proc and len(r["corners"]["process"][0]["sections"]) == 4
    assert r["corners"]["temperature_c"] == [27] and r["analysis"] == {"kind": "op", "args": ""}
    assert r["batch"] == {"capacity_wait_s": 600, "max_units_per_job": 40, "max_concurrent_jobs": 5}
    assert r["options"] == {"timeout_s": 85, "keep_artifacts": False}
    assert 40 * 85 + 120 <= 3600  # the fleet's whole-job ceiling for a full shard
    names = [m["name"] for m in r["measurements"]]
    assert names[:3] == ["code_sel", "code_clamped", "f_cal_hz"] and len(names) == 3 + 2 * len(LABS)
    assert G.request(proc, 2)["monte_carlo"]["n"] == 2


# ---------------------------------------------------------- population_tables --

def _corner(k, code, iq0, seeds, status="pass", proc="tt"):
    m = [{"name": "code_sel", "value": float(code)}, {"name": "code_clamped", "value": float(code)},
         {"name": "f_cal_hz", "value": 47.9e6 + 1e5 * (k % 7)}]
    for i, lab in enumerate(LABS):
        m += [{"name": f"f_{lab}_hz", "value": 48e6}, {"name": f"iq_{lab}_a", "value": (iq0 + 10.0 * i) * 1e-6}]
    for x in m:
        x["status"] = "pass"
    return {"status": status, "process": proc, "monte_carlo": {"sample_index": k} | seeds, "measurements": m}


def _iq(scale, k, i):
    """A SYNTHETIC FIXTURE die's Iq in uA on grid point `i`."""
    return scale * (300.0 + 0.2 * k) + 10.0 * i


def _delta(scale, k, i):
    return 100.0 * (_iq(scale, k, i) / _iq(1.0, k, i) - 1.0)


def _over(scale):
    """(cells >= 500 uA, dice with at least one such cell) of the fixture at `scale`."""
    per_die = [sum(1 for i in range(9) if _iq(scale, k, i) >= 500.0) for k in range(N)]
    return sum(per_die), sum(1 for x in per_die if x)


#: SYNTHETIC FIXTURE bench hashes: one per (bench name, process).
SHA = {(b, p): f"{i:02x}{j:02x}" * 16 for i, b in enumerate(("base", "cand", "other")) for j, p in enumerate(PROCS)}
EXPECT = {b: {p: SHA[(b, p)] for p in PROCS} for b in ("base", "cand", "other")}


def _run(root, path, scale=1.0, seeds=None, n=N, status="pass", remote=True, fail_die=None, engine="47", flat=False,
         bench=None):
    """A SYNTHETIC FIXTURE campaign: `n` dice per process, Iq = (scale * (300 uA + 0.2 uA * k)) + 10 uA per grid point.
    `flat` writes DR-0052's layout (`report_<proc>.json` in the run root), else this directory's (`<proc>/report.json`)."""
    d = root / path
    d.mkdir(parents=True)
    seeds = seeds or (lambda k: {"seed": 1000 + k, "process_seed": 7, "mismatch_seed": 9})
    for proc in PROCS:
        corners = [_corner(k, 0x80 + (k % 3), scale * (300.0 + 0.2 * k), seeds(k),
                           status="fail" if k == fail_die else status, proc=proc) for k in range(n)]
        ((d / f"report_{proc}.json") if flat else (d / proc / "report.json")).parent.mkdir(parents=True, exist_ok=True)
        ((d / f"report_{proc}.json") if flat else (d / proc / "report.json")).write_text(json.dumps({
            "status": status, "corners": corners,
            "environment": {"engine_version": engine, "netlist_sha256": SHA[(bench or path, proc)],
                            "monte_carlo": {"n": N, "seed": 20261008, "vary": "mismatch"},
                            "netlist_closure": [{"sha256": SHA[(bench or path, proc)]}], "remote": {"provider": "aws-batch-fleet"} if remote else None}}))
    return d


def tbl(cand, out, base, cand_sha=None, base_sha=None):
    return T.tables(cand, out, base, cand_sha=cand_sha or EXPECT["cand"], base_sha=base_sha or EXPECT["base"])


def test_tables_on_a_matched_synthetic_pair(tmp_path):
    base = _run(tmp_path, "base", flat=True)  # DR-0052's layout for the baseline, this directory's for the candidate
    cand = _run(tmp_path, "cand", scale=1.5)
    s = tbl(cand, tmp_path / "out", base)
    for proc in PROCS:
        p = s["procs"][proc]
        assert p["problems"] == [] and p["dice"] == N and p["seed_parity_with_baseline"] == N
        assert p["dice_at_0xFF"] == 0 and p["dice_at_0x00"] == 0
        assert set(p["code_occupancy"]) == {"0x80", "0x81", "0x82"}
        assert p["delta_pct"]["max"] == pytest.approx(50.0)
        assert p["delta_pct"]["min"] == pytest.approx(min(_delta(1.5, k, i) for k in range(N) for i in range(9)))
        assert p["iq_ua"]["min"] == pytest.approx(_iq(1.5, 0, 0)) and p["iq_ua"]["max"] == pytest.approx(_iq(1.5, N - 1, 8))
        assert p["baseline_iq_ua"]["min"] == pytest.approx(_iq(1.0, 0, 0))
        assert (p["cells_ge_limit"], p["dice_with_a_cell_ge_limit"]) == _over(1.5)
        assert (p["baseline_cells_ge_limit"], p["baseline_dice_with_a_cell_ge_limit"]) == _over(1.0)
        w = p["worst_cell"]
        assert (w["die"], w["code"], w["iq_ua"]) == (N - 1, 0x81, pytest.approx(_iq(1.5, N - 1, 8)))
        assert w["baseline_iq_ua"] == pytest.approx(_iq(1.0, N - 1, 8)) and w["delta_pct"] == pytest.approx(_delta(1.5, N - 1, 8))
    assert "## ff" in (tmp_path / "out" / "table_vs_w25r75.md").read_text()
    with pytest.raises(FileExistsError):
        tbl(cand, tmp_path / "out", base)


def test_reads_dr0052s_committed_campaign():
    """Read-only replay: DR-0052's `w2.5r75` campaign is the baseline, in its own flat layout."""
    for proc in PROCS:
        dice, problems = T.read_process(T.BASE, proc)
        assert problems == [] and [d["k"] for d in dice] == list(range(N))
        assert all(set(d["iq"]) == set(LABS) and len(d["seeds"]) == 3 for d in dice)


def test_tables_name_every_gap_that_stops_a_reading(tmp_path):
    base = _run(tmp_path, "base")
    ok = tbl(_run(tmp_path, "cand"), tmp_path / "out0", base)
    assert T.main([str(tmp_path / "cand"), str(tmp_path / "out1")]) == 1  # the real baseline: no such reports in the fixture
    off = tbl(_run(tmp_path / "b", "base", seeds=lambda k: {"seed": 2000 + k, "process_seed": 7, "mismatch_seed": 9}, bench="cand"),
                   tmp_path / "out2", base)
    assert [x for p in off["procs"].values() for x in p["problems"] if "seed parity" in x] == [
        "seed parity with the baseline: 0 of 500 dice"] * 3
    short = tbl(_run(tmp_path / "c", "cand", n=499), tmp_path / "out3", base)
    assert all(any("499 dice" in x for x in p["problems"]) for p in short["procs"].values())
    dead = tbl(_run(tmp_path / "d", "cand", fail_die=3), tmp_path / "out4", base)
    assert all(any("die 3: klt corner status" in x for x in p["problems"]) for p in dead["procs"].values())
    local = tbl(_run(tmp_path / "e", "cand", remote=False), tmp_path / "out5", base)
    assert all(any("batch fleet" in x for x in p["problems"]) for p in local["procs"].values())
    old = tbl(_run(tmp_path / "f", "cand", engine="46"), tmp_path / "out6", base)
    assert all(p["problems"] == [] for p in old["procs"].values())  # another identified engine is recorded, not refused
    missing = tbl(tmp_path / "nowhere", tmp_path / "out7", base)
    assert all(any("no report" in x for x in p["problems"]) for p in missing["procs"].values())
    assert ok["procs"]["tt"]["problems"] == [] and missing["procs"]["tt"]["dice"] == 0


def _problems(s):
    return {proc: " | ".join(p["problems"]) for proc, p in s["procs"].items()}


def test_reports_are_bound_to_the_expected_bank_and_process(tmp_path):
    """Regression: the old bank fed as the candidate, or tt/ff reports in each other's slots, is refused, not published."""
    base = _run(tmp_path, "base")
    # the baseline's own run offered as the candidate: right layout, wrong bench for the landed bank
    old = tbl(_run(tmp_path / "a", "base"), tmp_path / "o1", base)
    assert all("expected" in x and "bench hash" in x for x in _problems(old).values())
    assert all(p["dice"] == 0 or p["problems"] for p in old["procs"].values())
    # tt and ff reports swapped between slots: the bench hash and every corner's process disagree
    cand = _run(tmp_path / "b", "cand")
    (cand / "tt" / "report.json").rename(cand / "tmp.json")
    (cand / "ff" / "report.json").rename(cand / "tt" / "report.json")
    (cand / "tmp.json").rename(cand / "ff" / "report.json")
    sw = tbl(cand, tmp_path / "o2", base)
    assert sw["procs"]["ss"]["problems"] == []
    for proc in ("tt", "ff"):
        assert any("bench hash" in x for x in sw["procs"][proc]["problems"])


def test_failed_measurement_and_synthetic_reports_are_refused(tmp_path):
    base = _run(tmp_path, "base")
    cand = _run(tmp_path / "a", "cand")
    f = cand / "tt" / "report.json"
    r = json.loads(f.read_text())
    r["corners"][7]["measurements"][4]["status"] = "fail"  # value kept, measurement failed
    f.write_text(json.dumps(r))
    s = tbl(cand, tmp_path / "o1", base)
    assert any("die 7" in x and "not passing" in x for x in s["procs"]["tt"]["problems"])
    cand2 = _run(tmp_path / "b", "cand")
    g = cand2 / "ff" / "report.json"
    r = json.loads(g.read_text())
    r["synthetic"] = True
    g.write_text(json.dumps(r))
    s = tbl(cand2, tmp_path / "o2", base)
    assert any("synthetic" in x for x in s["procs"]["ff"]["problems"]) and s["procs"]["tt"]["problems"] == []
    # the corner's process must be the slot's
    cand3 = _run(tmp_path / "c", "cand")
    h = cand3 / "ss" / "report.json"
    r = json.loads(h.read_text())
    r["corners"][0]["process"] = "tt"
    h.write_text(json.dumps(r))
    assert any("corner process" in x for x in tbl(cand3, tmp_path / "o3", base)["procs"]["ss"]["problems"])


def test_committed_population_run_is_bound_to_the_landed_bench():
    """Read-only replay of the committed runs against the real expected benches."""
    run = HERE / "results" / "20261210T204503Z-population-iq-w25r20"
    want = T.landed_bench_sha()
    for proc in PROCS:
        assert T.read_process(run, proc, want[proc])[1] == []
        assert T.read_process(T.BASE, proc, T.BASE_BENCH_SHA[proc])[1] == []
        assert T.read_process(T.BASE, proc, want[proc])[1]  # the old bank is not the landed one


@pytest.mark.parametrize("bank", ["cand", "base"])
@pytest.mark.parametrize("field, value, expected", [
    ("status", None, "report status"),
    ("status", "inconclusive", "report status"),
    ("monte_carlo", None, "monte_carlo"),
    ("vary", "process", "monte_carlo.vary"),
    ("n", 499, "monte_carlo.n"),
    ("seed", 20261009, "monte_carlo.seed"),
])
def test_population_requires_passing_reports_from_the_mismatch_campaign(tmp_path, bank, field, value, expected):
    cand = _run(tmp_path, "cand")
    base = _run(tmp_path, "base", flat=True)
    path = cand / "ff" / "report.json" if bank == "cand" else base / "report_ff.json"
    report = json.loads(path.read_text())
    if field == "status":
        settings = report
    elif field == "monte_carlo":
        settings = report["environment"]
    else:
        settings = report["environment"]["monte_carlo"]
    if value is None:
        del settings[field]
    else:
        settings[field] = value
    path.write_text(json.dumps(report))

    processes = tbl(cand, tmp_path / "out", base)["procs"]
    assert any(expected in problem for problem in processes["ff"]["problems"])
    assert processes["ff"]["seed_parity_with_baseline"] is None
    assert "cells_ge_limit" not in processes["ff"]
    assert processes["tt"]["problems"] == processes["ss"]["problems"] == []


@pytest.mark.parametrize("banks, field, value", [
    (("cand", "base"), "seed", None),
    (("cand", "base"), "process_seed", None),
    (("cand", "base"), "mismatch_seed", None),
    (("base",), "seed", "1000"),
    (("cand",), "seed", 1000.0),
    (("cand", "base"), "process_seed", True),
    (("cand", "base"), "mismatch_seed", -1),
    (("cand", "base"), "mismatch_seed", T.SEED_MODULUS),
])
def test_population_requires_valid_per_die_seeds_on_both_sides(tmp_path, banks, field, value):
    cand = _run(tmp_path, "cand")
    base = _run(tmp_path, "base", flat=True)
    reports = {"cand": cand / "ff" / "report.json", "base": base / "report_ff.json"}
    for bank in banks:
        path = reports[bank]
        report = json.loads(path.read_text())
        mc = report["corners"][0]["monte_carlo"]
        if value is None:
            del mc[field]
        else:
            mc[field] = value
        path.write_text(json.dumps(report))

    out = tmp_path / "out"
    processes = tbl(cand, out, base)["procs"]
    ff = processes["ff"]
    assert ff["seed_parity_with_baseline"] is None and "delta_pct" not in ff
    for bank in banks:
        prefix = "baseline " if bank == "base" else ""
        assert any(problem.startswith(f"{prefix}die 0: monte_carlo.{field}") for problem in ff["problems"])
    fast_table = (out / "table_vs_w25r75.md").read_text().split("## ff\n", 1)[1].split("## ss\n", 1)[0]
    assert "delta vs the matched" not in fast_table
    assert processes["tt"]["seed_parity_with_baseline"] == processes["ss"]["seed_parity_with_baseline"] == N
