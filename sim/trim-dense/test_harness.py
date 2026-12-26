"""Offline tests for sim/trim-dense (issue #98).  Every frequency curve and
report here is a SYNTHETIC FIXTURE built in this file; nothing is measured
evidence and no simulator or cloud operation is invoked (subprocess/os.system
are monkeypatched to fail inside the generation tests).

Run:  python3 -I -m pytest -p no:cacheprovider sim/trim-dense/test_harness.py
"""
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze  # noqa: E402
import prepare  # noqa: E402

SCH = prepare.REPO / "sim" / "pvt-postlayout" / "klt-pex" / "rcosc_top_schematic.spice"
CORNER = (("tt", 27.0, 3.3),)
NOM = 80 / 255


def linear(f0=36e6, k=NOM / 100):
    """FIXTURE: arithmetic-ramp frequency curve, mean step exactly 80 %/255."""
    return [f0 * (1 + k * c) for c in range(256)]


def entries(freqs):
    return [{"code": c, "freq_hz": f} for c, f in enumerate(freqs)]


# ------------------------------------------------------------ analysis ----

def test_hand_calculated_steps_and_signs():
    assert analyze.step_pct(100.0, 101.0) == pytest.approx(1.0)
    assert analyze.step_pct(100.0, 99.5) == pytest.approx(-0.5)
    assert analyze.step_pct(50e6, 50e6) == 0.0
    # Ratio, not difference of percentages: 40 -> 40.1256 MHz is +0.314 %.
    assert analyze.step_pct(40e6, 40.1256e6) == pytest.approx(0.314, abs=1e-9)
    assert analyze.NOMINAL_STEP_PCT == pytest.approx(0.3137254901960784)
    assert analyze.HALF_LSB_PCT == pytest.approx(0.1568627450980392)


def test_monotone_curve_tables_extrema_carries_and_resolution():
    f = analyze.normalize_curve(entries(linear()))
    rows = analyze.step_table(f)
    assert [r["code"] for r in rows] == list(range(256))
    assert rows[255]["step_to_next_pct"] is None
    assert rows[0]["step_to_next_pct"] == pytest.approx(100 * (f[1] / f[0] - 1))
    s = analyze.summarize(f)
    assert s["strictly_increasing"] and s["non_positive_transitions"] == []
    assert s["worst_negative_step"] is None
    # An arithmetic ramp has the largest ratio-step at code 0 and the smallest at 0xFE.
    assert s["worst_positive_step"]["from_hex"] == "0x00"
    assert s["min_step"]["from_hex"] == "0xFE"
    assert [t["carry"] for t in s["carry_transitions"]] == [
        "0x7F->0x80", "0xBF->0xC0", "0xDF->0xE0", "0xEF->0xF0"]
    assert s["span_pct"] == pytest.approx(80.0)
    rc = s["ratified_comparison"]
    assert rc["mean_step_pct"] == pytest.approx(80 / 255)
    assert rc["mean_step_over_nominal"] == pytest.approx(1.0)
    # step[0] = k*100 = nominal exactly; step[254] = nominal/(1+254/255*0.8)... within half-LSB.
    assert rc["steps_outside_half_lsb_count"] == 0
    assert rc["max_abs_deviation_at"] == "0xFE->0xFF"


def test_known_negative_carry_steps_are_reported():
    freqs = linear()
    for lo in (0x7F, 0xBF):              # break two carry transitions
        freqs[lo + 1] = freqs[lo] * 0.998
        for c in range(lo + 2, 256):     # keep the rest ordered above the dip
            freqs[c] = max(freqs[c], freqs[lo + 1] * 1.001 ** (c - lo))
    f = analyze.normalize_curve(entries(freqs))
    s = analyze.summarize(f)
    nonpos = {t["from_hex"] for t in s["non_positive_transitions"]}
    assert {"0x7F", "0xBF"} <= nonpos
    assert not s["strictly_increasing"]
    assert s["worst_negative_step"]["step_pct"] == pytest.approx(-0.2)
    by = {t["carry"]: t for t in s["carry_transitions"]}
    assert by["0x7F->0x80"]["step_pct"] == pytest.approx(-0.2)
    assert by["0xBF->0xC0"]["step_pct"] == pytest.approx(-0.2)
    assert by["0xDF->0xE0"]["step_pct"] > 0
    # Outside-half-LSB accounting: -0.2 % deviates from 0.3137 by 0.5137 > 0.1569.
    assert "0x7F->0x80" in s["ratified_comparison"]["steps_outside_half_lsb_codes"]


def test_constant_frequencies_are_non_positive_not_monotone():
    s = analyze.summarize(analyze.normalize_curve(entries([48e6] * 256)))
    assert len(s["non_positive_transitions"]) == 255
    assert not s["strictly_increasing"]
    assert s["worst_positive_step"] is None and s["worst_negative_step"] is None
    assert s["span_pct"] == 0.0


def test_half_lsb_boundary_hand_check():
    f = [100.0] * 256
    for c in range(1, 256):              # every step exactly nominal + 0.2 pp -> outside
        f[c] = f[c - 1] * (1 + (NOM + 0.2) / 100)
    rc = analyze.summarize(f)["ratified_comparison"]
    assert rc["steps_outside_half_lsb_count"] == 255
    assert rc["max_abs_deviation_pct"] == pytest.approx(0.2)
    assert rc["max_abs_dnl_lsb"] == pytest.approx(0.2 / NOM)
    for c in range(1, 256):              # every step nominal + 0.1 pp -> inside
        f[c] = f[c - 1] * (1 + (NOM + 0.1) / 100)
    assert analyze.summarize(f)["ratified_comparison"]["steps_outside_half_lsb_count"] == 0


def test_shuffled_entries_are_normalized_by_code():
    import random
    es = entries(linear())
    random.Random(7).shuffle(es)
    assert analyze.normalize_curve(es) == analyze.normalize_curve(entries(linear()))


@pytest.mark.parametrize("mutate, kind, status", [
    (lambda es: es.pop(10), "missing", "INCOMPLETE"),
    (lambda es: es.append(dict(es[5])), "duplicate", "INVALID"),
    (lambda es: es[3].update(status="error", error="no convergence"), "failed", "INCOMPLETE"),
    (lambda es: es[3].update(freq_hz=math.nan), "non_finite", "INVALID"),
    (lambda es: es[3].update(freq_hz=math.inf), "non_finite", "INVALID"),
    (lambda es: es[3].update(freq_hz=None), "non_finite", "INVALID"),
    (lambda es: es[3].update(freq_hz="48e6"), "non_finite", "INVALID"),
    (lambda es: es[3].update(freq_hz=True), "non_finite", "INVALID"),
    (lambda es: es[3].update(freq_hz=0.0), "non_positive", "INVALID"),
    (lambda es: es[3].update(freq_hz=-1e6), "non_positive", "INVALID"),
    (lambda es: es[3].update(code=256), "bad_code", "INVALID"),
])
def test_invalid_entries_fail_validation(mutate, kind, status):
    es = entries(linear())
    mutate(es)
    with pytest.raises(analyze.CurveError) as ei:
        analyze.normalize_curve(es)
    kinds = {p["kind"] for p in ei.value.problems}
    assert kind in kinds
    assert analyze.curve_status(ei.value.problems) == status


def test_too_few_entries_lists_every_missing_code():
    with pytest.raises(analyze.CurveError) as ei:
        analyze.normalize_curve(entries(linear())[:200])
    assert [p["code"] for p in ei.value.problems] == list(range(200, 256))


# ----------------------------------------------------------- generation ----

@pytest.fixture
def no_exec(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("generation must not launch any process")
    for name in ("run", "Popen", "call", "check_call", "check_output"):
        monkeypatch.setattr(subprocess, name, boom)
    monkeypatch.setattr(os, "system", boom)


def ext_fixture(tmp_path):
    p = tmp_path / "ext_fixture.spice"
    p.write_text("* FIXTURE extracted netlist stand-in\n"
                 ".subckt rcosc_top clk t0 t1 t2 t3 t4 t5 t6 t7 vdd vss\n.ends rcosc_top\n")
    return p


def test_generation_default_grid_coverage_and_batch_only(tmp_path, no_exec):
    ext = ext_fixture(tmp_path)
    out = tmp_path / "bench"
    prov = prepare.generate(out, SCH, ext)
    assert len(prov["requests"]) == 2 * 3 * 256
    groups = {}
    for e in prov["requests"]:
        groups.setdefault((e["variant"], e["corner"]), []).append(e["code"])
    assert set(groups) == {(v, c) for v in ("sch", "ext")
                           for c in ("tt_27C_3p3V", "ss_m40C_3p0V", "ff_85C_3p6V")}
    for codes in groups.values():
        assert sorted(codes) == list(range(256))     # exactly 256 unique codes
    assert len({e["tag"] for e in prov["requests"]}) == len(prov["requests"])
    for e in prov["requests"][::97]:
        req = json.loads((out / e["request"]).read_text())
        assert req["backend"] == "batch"
        assert len(req["corners"]["process"]) == 1 and len(req["corners"]["temperature_c"]) == 1
        assert req["netlist_source"] == ("schematic" if e["variant"] == "sch" else "extracted")
        assert req["corners"]["temperature_c"] == [e["temperature_c"]]
        vmid = f"{e['vdd_v'] / 2:.4f}"
        assert all(f"v(clk)={vmid}" in m["spice"] for m in req["measurements"] if m["name"] in ("ta", "tb"))
        assert hashlib.sha256((out / e["request"]).read_bytes()).hexdigest() == e["sha256"]["request"]
        tb = (out / e["netlist"]).read_text()
        for i in range(8):
            want = e["vdd_v"] * ((e["code"] >> i) & 1)
            assert f"VT{i} t{i} 0 DC {want:g}\n" in tb
        assert ".options reltol=0.001 abstol=1e-12 vntol=1e-06" in tb
    s = prov["corners"]
    assert [(c["process"], c["temperature_c"], c["vdd_v"]) for c in s] == [
        ("tt", 27.0, 3.3), ("ss", -40.0, 3.0), ("ff", 85.0, 3.6)]
    assert "NOT EVIDENCE" in prov["evidence"]


def test_generation_records_hashes_solver_and_manifest_template(tmp_path):
    ext = ext_fixture(tmp_path)
    out = tmp_path / "bench"
    prov = prepare.generate(out, SCH, ext, CORNER, {"reltol": 1e-4, "engine_version_expected": "46"})
    assert prov["inputs"]["sch"]["sha256"] == hashlib.sha256(SCH.read_bytes()).hexdigest()
    assert prov["inputs"]["ext"]["sha256"] == hashlib.sha256(ext.read_bytes()).hexdigest()
    assert prov["settings"]["reltol"] == 1e-4 and prov["settings"]["engine_version_expected"] == "46"
    assert "reltol=0.0001" in (out / prov["requests"][0]["netlist"]).read_text()
    tmpl = json.loads((out / "manifest.template.json").read_text())
    assert tmpl["_template"] is True and tmpl["solver"]["reltol"] == 1e-4
    for k in prepare.MANIFEST_REQUIRED:
        if k not in ("backend", "engine"):
            assert tmpl[k] is None
    assert tmpl["backend"] == "batch"
    assert prov["execution"]["local_grid_fallback"].startswith("forbidden")


def test_configured_measurement_window_reaches_every_request(tmp_path, no_exec):
    """``skip_edges`` / ``periods`` are passed through harness.bench.fosc_meas
    (#698): edges 7 and 20, 13 cycles over their difference, at half VDD."""
    ext = ext_fixture(tmp_path)
    out = tmp_path / "bench"
    prov = prepare.generate(out, SCH, ext, CORNER, {"skip_edges": 7, "periods": 13})
    assert prov["settings"]["skip_edges"] == 7 and prov["settings"]["periods"] == 13
    for e in prov["requests"][::17]:
        req = json.loads((out / e["request"]).read_text())
        vmid = f"{e['vdd_v'] / 2:.4f}"
        assert req["measurements"] == [
            {"name": "ta", "spice": f".meas tran ta WHEN v(clk)={vmid} RISE=7", "unit": "s"},
            {"name": "tb", "spice": f".meas tran tb WHEN v(clk)={vmid} RISE=20", "unit": "s"},
            {"name": "fosc", "spice": ".meas tran fosc PARAM='13/(tb-ta)'", "unit": "Hz"},
        ]


# ------------------------------------------- pvt_sweep helper, executed once (#527) ----
# prepare.py takes its grid, models dict and section lists from ONE fresh
# execution of sim/pvt/pvt_sweep.py inside grid_definition(); importing
# prepare.py executes it not at all, and `reuse=False` stays in force.

def test_import_executes_no_pvt_sweep():
    probe = subprocess.run(
        [sys.executable, "-I", "-c",
         f"import sys; sys.path.insert(0, {str(HERE)!r}); import prepare; "
         "assert 'trim_dense_pvt_sweep' not in sys.modules"],
        capture_output=True, text=True)
    assert probe.returncode == 0, probe.stderr


def test_generate_executes_pvt_sweep_exactly_once(tmp_path, no_exec, monkeypatch):
    calls = []
    real = prepare.load_module

    def counting(name, path, *, reuse):
        calls.append((name, Path(path), reuse))
        return real(name, path, reuse=reuse)

    monkeypatch.setattr(prepare, "load_module", counting)
    prov = prepare.generate(tmp_path / "bench", SCH, None, CORNER)
    assert calls == [("trim_dense_pvt_sweep", prepare.REPO / "sim" / "pvt" / "pvt_sweep.py", False)]
    # that one execution fed every request's sections; the models dict is the
    # shared builder's (sim/_request_builder.py, #542), the same pvt_sweep definition
    for e in prov["requests"][::53]:
        req = json.loads((tmp_path / "bench" / e["request"]).read_text())
        assert req["models"] == prov["models"]
        assert req["corners"]["process"] == [{"name": "tt", "sections": prov["corners"][0]["sections"]}]


def test_generation_rejects_bad_inputs(tmp_path):
    bad = tmp_path / "bad.spice"
    bad.write_text(".subckt rcosc_top vdd vss clk t0 t1 t2 t3 t4 t5 t6\n.ends\n")
    with pytest.raises(prepare.PrepareError, match="pins"):
        prepare.generate(tmp_path / "a", bad, None, CORNER)
    bad.write_text("* nothing\n")
    with pytest.raises(prepare.PrepareError, match="no `.subckt rcosc_top`"):
        prepare.generate(tmp_path / "b", bad, None, CORNER)
    with pytest.raises(prepare.PrepareError, match="at least one"):
        prepare.generate(tmp_path / "c", None, None, CORNER)
    with pytest.raises(prepare.PrepareError, match="unreadable"):
        prepare.generate(tmp_path / "d", tmp_path / "missing.spice", None, CORNER)
    with pytest.raises(prepare.PrepareError, match="supply"):
        prepare.generate(tmp_path / "e", SCH, None, (("tt", 27.0, 3.1),))
    with pytest.raises(prepare.PrepareError, match="temperature"):
        prepare.generate(tmp_path / "f", SCH, None, (("tt", 30.0, 3.3),))
    with pytest.raises(prepare.PrepareError, match="unknown process"):
        prepare.generate(tmp_path / "g", SCH, None, (("xx", 27.0, 3.3),))
    with pytest.raises(prepare.PrepareError, match="duplicate"):
        prepare.generate(tmp_path / "h", SCH, None, CORNER * 2)
    with pytest.raises(prepare.PrepareError, match="positive"):
        prepare.generate(tmp_path / "i", SCH, None, CORNER, {"reltol": 0})
    full = tmp_path / "full"
    full.mkdir()
    (full / "x").write_text("x")
    with pytest.raises(prepare.PrepareError, match="not empty"):
        prepare.generate(full, SCH, None, CORNER)


# -------------------------------------------------------- report flow ------

_ENGINE_KEY_OMITTED = object()   # write_report sentinel: omit environment.engine_version entirely (#470)


def write_report(rdir, entry, freq, synthetic=True, remote=None, status="pass", cstatus="pass",
                 process=None, temp=None, mstatus="pass", engine="46", sha=None):
    c = {"process": process or entry["process"], "temperature_c": entry["temperature_c"] if temp is None else temp,
         "status": cstatus,
         "measurements": [{"name": "fosc", "value": freq, "unit": "Hz", "status": mstatus}]}
    env = {**({} if engine is _ENGINE_KEY_OMITTED else {"engine_version": engine}),
           **({"remote": remote} if remote else {}),
           **({"netlist_sha256": sha} if sha else {})}
    rep = {"schema_version": 3, "status": status, "corner_count": 1, "corners": [c],
           "environment": env}
    if synthetic:
        rep["synthetic"] = True
    (rdir / f"report_{entry['tag']}.json").write_text(json.dumps(rep))


@pytest.fixture(scope="module")
def bench(tmp_path_factory):
    d = tmp_path_factory.mktemp("b")
    ext = d / "ext_fixture.spice"
    ext.write_text(ext_fixture(d).read_text())
    out = d / "bench"
    prov = prepare.generate(out, SCH, ext, CORNER)
    return out, prov


def fill(bench, tmp_path, rdir, freqs_by_variant=None, **kw):
    out, prov = bench
    for e in prov["requests"]:
        f = (freqs_by_variant or {}).get(e["variant"], linear())[e["code"]]
        write_report(rdir, e, f, **kw)


def _filled_manifest(out):
    """The passing manifest of test_non_synthetic_requires_provenance_and_batch."""
    m = {k: v for k, v in json.loads((out / "manifest.template.json").read_text()).items()
         if not k.startswith("_")}
    return m | {"git_sha": "a" * 40, "git_dirty": False, "klt_version": "0.0.0-fixture",
                "engine_version": "46", "pdk": "gf180mcuC", "pdk_revision": "unknown",
                "pdk_revision_reason": "fixture", "executed_utc": "2000-01-01T00:00:00+00:00",
                "provenance_sha256": hashlib.sha256((out / "provenance.json").read_bytes()).hexdigest()}


def test_synthetic_campaign_ok_is_labelled_fixture(tmp_path, bench):
    out, prov = bench
    r = tmp_path / "r"
    r.mkdir()
    fill(bench, tmp_path, r)
    res = analyze.analyse_campaign(out, r)
    assert res["synthetic"] and res["banner"] == analyze.SYN_BANNER
    assert res["all_curves_valid"] and len(res["curves"]) == 2
    c = res["curves"][0]
    assert c["status"] == "OK" and len(c["table"]) == 256
    analyze.write_run(tmp_path / "res", res)
    assert analyze.SYN_BANNER in (tmp_path / "res" / "summary.md").read_text()
    assert analyze.SYN_BANNER in (tmp_path / "res" / "steps.csv").read_text()
    with pytest.raises(FileExistsError):
        analyze.write_run(tmp_path / "res", res)


def test_report_level_failures_are_incomplete_not_passing(tmp_path, bench):
    out, prov = bench
    r = tmp_path / "r"
    r.mkdir()
    fill(bench, tmp_path, r)
    ents = [e for e in prov["requests"] if e["variant"] == "sch"]
    (r / f"report_{ents[4]['tag']}.json").unlink()                             # missing
    write_report(r, ents[5], 1.0, status="error")                              # refused/errored report
    write_report(r, ents[6], None, cstatus="error")                            # corner error
    write_report(r, ents[7], 1.0, mstatus="fail")                              # failed measurement
    write_report(r, ents[8], 1.0, process="ss")                                # wrong corner
    write_report(r, ents[9], 1.0, sha="0" * 64)                                # wrong testbench hash
    (r / f"report_{ents[10]['tag']}.json").write_text("{not json")             # unreadable
    write_report(r, ents[11], math.nan)                                        # non-finite
    res = analyze.analyse_campaign(out, r)
    sch = next(c for c in res["curves"] if c["variant"] == "sch")
    assert sch["status"] == "INVALID" and "table" not in sch and "summary" not in sch
    kinds = {}
    for p in sch["problems"]:
        kinds.setdefault(p["kind"], []).append(p["code"])
    assert kinds["missing"] == [4]
    assert kinds["failed"] == [5, 6, 7, 8, 9, 10]
    assert kinds["non_finite"] == [11] or 11 in kinds["non_finite"]
    assert not res["all_curves_valid"]
    ext = next(c for c in res["curves"] if c["variant"] == "ext")
    assert ext["status"] == "OK"                                               # failures stay local to one curve


def test_incomplete_only_when_all_problems_are_missing_or_failed(tmp_path, bench):
    out, prov = bench
    r = tmp_path / "r"
    r.mkdir()
    fill(bench, tmp_path, r)
    e = next(e for e in prov["requests"] if e["variant"] == "sch")
    (r / f"report_{e['tag']}.json").unlink()
    res = analyze.analyse_campaign(out, r)
    assert next(c for c in res["curves"] if c["variant"] == "sch")["status"] == "INCOMPLETE"


def test_non_synthetic_requires_provenance_and_batch(tmp_path, bench):
    out, prov = bench
    r = tmp_path / "r"
    r.mkdir()
    fill(bench, tmp_path, r, synthetic=False, remote="job-1")
    res = analyze.analyse_campaign(out, r)                                     # no manifest
    assert not res["synthetic"] and not res["all_curves_valid"]
    assert res["banner"] == analyze.NOPROV_BANNER
    assert any("no --manifest" in e for e in res["run_errors"])
    # unfilled template
    tmpl = out / "manifest.template.json"
    res = analyze.analyse_campaign(out, r, tmpl)
    assert any("unfilled template" in e for e in res["run_errors"])
    assert any("'git_sha' missing" in e for e in res["run_errors"])
    # filled manifest passes
    man = tmp_path / "man.json"
    m = json.loads(tmpl.read_text())
    m = {k: v for k, v in m.items() if not k.startswith("_")}
    m |= {"git_sha": "a" * 40, "git_dirty": False, "klt_version": "0.0.0-fixture", "engine_version": "46",
          "pdk": "gf180mcuC", "pdk_revision": "unknown", "pdk_revision_reason": "fixture",
          "executed_utc": "2000-01-01T00:00:00+00:00",
          "provenance_sha256": hashlib.sha256((out / "provenance.json").read_bytes()).hexdigest()}
    man.write_text(json.dumps(m))
    res = analyze.analyse_campaign(out, r, man)
    assert res["run_errors"] == [] and res["all_curves_valid"] and not res["synthetic"]
    assert "SYNTHETIC" not in res["banner"]
    # wrong provenance hash, solver drift, mixed engines
    m2 = m | {"provenance_sha256": "0" * 64, "solver": m["solver"] | {"reltol": 1e-4}}
    man.write_text(json.dumps(m2))
    errs = analyze.analyse_campaign(out, r, man)["run_errors"]
    assert any("provenance_sha256" in e for e in errs) and any("solver.reltol" in e for e in errs)
    man.write_text(json.dumps(m | {"engine_version": "42"}))
    assert any("engine_version" in e for e in analyze.analyse_campaign(out, r, man)["run_errors"])
    # local (non-remote) report in a non-synthetic run fails that curve
    fill(bench, tmp_path, r, synthetic=False, remote=None)
    man.write_text(json.dumps(m))
    res = analyze.analyse_campaign(out, r, man)
    assert not res["all_curves_valid"]
    assert any("batch fleet" in p["detail"] for c in res["curves"] for p in c["problems"])


@pytest.mark.parametrize("bad", [_ENGINE_KEY_OMITTED, None, "", "   ", "ngspice-46", "46.0.1", 46])
def test_non_synthetic_report_with_unidentifiable_engine_version_fails(tmp_path, bench, bad):
    """#470: a present report whose environment.engine_version is absent, null, blank
    or unparseable must fail the campaign's provenance even when every identified
    version agrees with the manifest -- the report used to silently vanish from the
    engine set and pass the mixed-version gate."""
    out, prov = bench
    r = tmp_path / "r"
    r.mkdir()
    fill(bench, tmp_path, r, synthetic=False, remote="job-1")
    man = tmp_path / "man.json"
    man.write_text(json.dumps(_filled_manifest(out)))
    tgt = next(e for e in prov["requests"] if e["variant"] == "sch")
    write_report(r, tgt, linear()[tgt["code"]], synthetic=False, remote="job-1", engine=bad)
    res = analyze.analyse_campaign(out, r, man)
    assert not res["all_curves_valid"] and res["banner"] == analyze.NOPROV_BANNER
    assert len(res["run_errors"]) == 1, res["run_errors"]
    assert res["run_errors"][0].startswith(f"report {tgt['tag']}: environment.engine_version")
    assert res["engine_versions_in_reports"] == ["46"]      # only identified versions are listed


def test_cli_synthetic_end_to_end(tmp_path, bench):
    out, prov = bench
    r = tmp_path / "r"
    r.mkdir()
    fill(bench, tmp_path, r, synthetic=False, remote="job-1")
    cmd = [sys.executable, "-I", str(HERE / "analyze.py"), "--bench-dir", str(out), "--reports-dir", str(r),
           "--outdir", str(tmp_path / "o")]
    p = subprocess.run(cmd, capture_output=True, text=True)       # non-synthetic, no manifest
    assert p.returncode == 1 and analyze.NOPROV_BANNER in p.stdout
    sr = tmp_path / "sr"
    sr.mkdir()
    fill(bench, tmp_path, sr)
    p = subprocess.run(cmd[:6] + [str(sr), "--outdir", str(tmp_path / "o2")], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    assert analyze.SYN_BANNER in p.stdout
    assert (tmp_path / "o2" / "results.json").exists()


def test_cli_prepare_end_to_end(tmp_path):
    ext = ext_fixture(tmp_path)
    cmd = [sys.executable, "-I", str(HERE / "prepare.py"), "--schematic-netlist", str(SCH),
           "--extracted-netlist", str(ext), "--out", str(tmp_path / "o"), "--corner", "tt:27:3.3",
           "--reltol", "0.0003"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    assert "512 request(s)" in p.stdout and "NOT submitted" in p.stdout
    p = subprocess.run(cmd, capture_output=True, text=True)
    assert p.returncode != 0 and "not empty" in p.stderr


# ------------------------------------------------- engine_version pin (#378) ----
# `engine_version_expected` set to a real version ("MAJOR" / "MAJOR.MINOR")
# also emits a request-level `engine_version` pin (klayout-tools#3041), which
# `klt sim` checks against the runner's report after the run.  The default
# "unspecified" must leave every request byte unchanged: #87's frozen campaign
# (manifest provenance_sha256 d1d24253...) is regenerated from prepare.py every
# slice, so any pin-unset byte drift would refuse the remaining slices.

CAMPAIGN_PROV = (prepare.REPO / "sim" / "trim-dense" / "results"
                 / "20261106T1115Z-campaign" / "provenance.json")


def _pin_strip(raw: bytes, key: str = "engine_version") -> bytes:
    req = json.loads(raw)
    req.pop(key, None)
    return (json.dumps(req, indent=2) + "\n").encode()


def test_engine_pin_unset_is_byte_stable_with_the_frozen_campaign(tmp_path, no_exec):
    ext = ext_fixture(tmp_path)
    out = tmp_path / "bench"
    prov = prepare.generate(out, SCH, ext, CORNER)
    committed = json.loads(CAMPAIGN_PROV.read_text())
    # Every input-independent block and every request hash must equal the
    # committed pre-#378 artifact (same tt corner, default settings).
    for k in ("kind", "evidence", "issue", "parent", "pvt_grid_source",
              "models", "codes", "settings", "units", "manifest_template",
              "manifest_required_at_execution", "execution"):
        assert prov[k] == committed[k], k
    frozen = {e["tag"]: e["sha256"]["request"] for e in committed["requests"]}
    for e in prov["requests"]:
        raw = (out / e["request"]).read_bytes()
        assert b"engine_version" not in raw, e["tag"]
        assert hashlib.sha256(raw).hexdigest() == e["sha256"]["request"]
        assert e["tag"] in frozen and e["sha256"]["request"] == frozen[e["tag"]], e["tag"]


def test_engine_pin_set_emits_key_and_strip_restores_bytes(tmp_path, no_exec):
    ext = ext_fixture(tmp_path)
    base = tmp_path / "base"
    prov0 = prepare.generate(base, SCH, ext, CORNER)
    assert prov0["settings"]["engine_version_expected"] == "unspecified"
    for pin in ("47", "47.1"):
        out = tmp_path / f"pinned_{pin.replace('.', '_')}"
        prov = prepare.generate(out, SCH, ext, CORNER, {"engine_version_expected": pin})
        assert prov["settings"]["engine_version_expected"] == pin
        for e in prov["requests"]:
            raw = (out / e["request"]).read_bytes()
            assert json.loads(raw)["engine_version"] == pin
            assert e["sha256"]["request"] == hashlib.sha256(raw).hexdigest()
            # Removing the pin key restores the pin-less request bytes exactly:
            # the simulator pin is the ONLY difference between the two benches.
            assert _pin_strip(raw) == (base / e["request"]).read_bytes()


def test_engine_pin_validation(tmp_path, no_exec):
    ext_fixture(tmp_path)
    for unset in ("unspecified", ""):
        out = tmp_path / f"u_{unset or 'empty'}"
        prov = prepare.generate(out, SCH, None, CORNER, {"engine_version_expected": unset})
        assert b'"engine_version"' not in (out / prov["requests"][0]["request"]).read_bytes()
    for bad in ("v47", "4.7.1", "ngspice-46", "forty-seven"):
        with pytest.raises(prepare.PrepareError, match="engine_version_expected"):
            prepare.generate(tmp_path / f"bad_{bad[:4]}", SCH, None, CORNER,
                             {"engine_version_expected": bad})


VERDICT_DIR = "20261120T2330Z-verdict"   # the one place analyzer outputs may live (#459)
ANALYSIS_FILES = {"results.json", "steps.csv", "summary.md"}


def check_artifact_tree(res: Path) -> list[str]:
    """Return the violations of the results/ tree rules (empty = clean).

    Analyzer outputs are allowed only as the three direct files of the exactly named
    verdict directory, whose README must state COMPLETE and the reproduction command.
    Elsewhere they are forbidden; manifest-bearing directories (campaign, A/B) must state
    PARTIAL or COMPLETE; every other directory is a Step 0 gate record."""
    bad = []
    for p in res.rglob("*"):
        if p.is_file() and p.name in ANALYSIS_FILES and p.parent != res / VERDICT_DIR:
            bad.append(f"analyzer output outside the verdict directory: {p.relative_to(res)}")
    for run in (d for d in res.iterdir() if d.is_dir()):
        readme = (run / "README.md").read_text() if (run / "README.md").is_file() else ""
        if run.name == VERDICT_DIR:
            if "COMPLETE" not in readme or "analyze.py" not in readme:
                bad.append(f"{run.name}: README must state COMPLETE and the analyze.py command")
            for f in sorted(ANALYSIS_FILES):
                if not (run / f).is_file():
                    bad.append(f"{run.name}: missing direct output file {f}")
            if (run / "manifest.json").exists():
                bad.append(f"{run.name}: must not carry a manifest.json")
            continue
        if (run / "manifest.json").is_file():
            if "PARTIAL" not in readme and "COMPLETE" not in readme:
                bad.append(f"{run.name}: README must state PARTIAL or COMPLETE")
            continue
        if "Step 0 fleet gate only" not in readme or "NOT run" not in readme:
            bad.append(f"{run.name}: not a Step 0 gate record")
        extra = [d.name for d in run.iterdir() if d.is_dir() and d.name != "step0"]
        if extra:
            bad.append(f"non-gate directories in {run.name}: {extra}")
    return bad


def test_no_measured_artifacts_in_tree():
    res = HERE / "results"
    if res.exists():
        assert check_artifact_tree(res) == []


def _tree(tmp_path, verdict_name=VERDICT_DIR, nested=False):
    res = tmp_path / "results"
    v = res / verdict_name
    v.mkdir(parents=True)
    (v / "README.md").write_text("COMPLETE\n\npython3 -I sim/trim-dense/analyze.py ...\n")
    for f in ANALYSIS_FILES:
        (v / f).write_text("x")
    if nested:
        (v / "sub").mkdir()
        (v / "sub" / "results.json").write_text("x")
    return res


def test_artifact_guard_accepts_only_the_named_verdict_directory(tmp_path):
    assert check_artifact_tree(_tree(tmp_path)) == []
    other = _tree(tmp_path / "o", verdict_name="20261120T2330Z-verdict-copy")
    assert any("outside the verdict directory" in b for b in check_artifact_tree(other))
    nested = _tree(tmp_path / "n", nested=True)
    assert any("sub/results.json" in b for b in check_artifact_tree(nested))
    res = _tree(tmp_path / "m")
    (res / VERDICT_DIR / "steps.csv").unlink()
    assert any("missing direct output file steps.csv" in b for b in check_artifact_tree(res))
    res = _tree(tmp_path / "r")
    (res / VERDICT_DIR / "README.md").write_text("PARTIAL\n")
    assert any("README must state COMPLETE" in b for b in check_artifact_tree(res))
    res = _tree(tmp_path / "s")
    (res / "20260101-step0").mkdir()
    (res / "20260101-step0" / "summary.md").write_text("x")
    assert any("outside the verdict directory" in b for b in check_artifact_tree(res))


# ------------------------------------------------- engine A/B opt-in (#459) --

def _ab_setup(tmp_path, bench, delta_pct=0.05):
    """Version-mixed non-synthetic campaign: sch all engine 46; ext split 46 (codes<128) / 47."""
    out, prov = bench
    r = tmp_path / "r"
    r.mkdir()
    freq = {e["tag"]: linear()[e["code"]] for e in prov["requests"]}
    pairs = {}
    for e in prov["requests"]:
        ver = "47" if e["variant"] == "ext" and e["code"] >= 128 else "46"
        f = freq[e["tag"]]
        write_report(r, e, f, synthetic=False, remote="job-1", engine=ver)
        if e["variant"] == "ext" and e["code"] in (10, 200):      # sampled by the A/B
            fb = f if ver == "47" else f * (1 + delta_pct / 100)
            fa = f if ver == "46" else f / (1 + delta_pct / 100)
            pairs.setdefault(f"{e['variant']}_{e['corner']}", []).append(
                {"code": e["code"], "f_a_hz": fa, "f_b_hz": fb})
    ab = {"kind": analyze.AB_KIND, "label_a": "ngspice-46", "label_b": "ngspice-47", "problems": [],
          "curves": [{"curve": k, "pairs": v} for k, v in pairs.items()]}
    abp = tmp_path / "comparison.json"
    abp.write_text(json.dumps(ab))
    man = tmp_path / "man.json"
    m = {k: v for k, v in json.loads((out / "manifest.template.json").read_text()).items() if not k.startswith("_")}
    m |= {"git_sha": "a" * 40, "git_dirty": False, "klt_version": "0.0.0-fixture", "engine_version": "46",
          "pdk": "gf180mcuC", "pdk_revision": "unknown", "pdk_revision_reason": "fixture",
          "executed_utc": "2000-01-01T00:00:00+00:00",
          "provenance_sha256": hashlib.sha256((out / "provenance.json").read_bytes()).hexdigest()}
    man.write_text(json.dumps(m))
    return out, r, man, abp, ab


def test_mixed_engines_fail_by_default_but_pass_with_a_valid_ab(tmp_path, bench):
    out, r, man, abp, ab = _ab_setup(tmp_path, bench)
    res = analyze.analyse_campaign(out, r, man)
    assert not res["all_curves_valid"] and res["banner"] == analyze.NOPROV_BANNER
    assert any("mixed simulator versions" in e for e in res["run_errors"])
    res = analyze.analyse_campaign(out, r, man, engine_ab=abp)
    assert res["run_errors"] == [] and res["all_curves_valid"]
    sp = res["engine_split"]
    assert sp["internally_split_curves"] == ["ext_tt_27C_3p3V"]
    assert sp["engine_tally_by_curve"]["sch_tt_27C_3p3V"] == {"46": 256}
    assert sp["engine_tally_by_curve"]["ext_tt_27C_3p3V"] == {"46": 128, "47": 128}
    assert sp["ab"]["n_pairs"] == 2 and sp["ab"]["pairs_over_half_lsb"] == 0
    analyze.write_run(tmp_path / "res", res)
    txt = (tmp_path / "res" / "summary.md").read_text()
    assert "Simulator-version split" in txt and "internally split" in txt


def test_ab_refused_when_a_pair_exceeds_half_lsb_even_with_a_stale_zero_count(tmp_path, bench):
    out, r, man, abp, ab = _ab_setup(tmp_path, bench, delta_pct=analyze.HALF_LSB_PCT * 1.5)
    ab["overall"] = {"abs_over_half_lsb_count": 0}
    abp.write_text(json.dumps(ab))
    res = analyze.analyse_campaign(out, r, man, engine_ab=abp)
    assert not res["all_curves_valid"] and res["banner"] == analyze.NOPROV_BANNER
    assert any("exceeds half-LSB" in e for e in res["run_errors"])


def test_ab_refused_when_comparison_is_unusable_or_does_not_match_the_campaign(tmp_path, bench):
    out, r, man, abp, ab = _ab_setup(tmp_path, bench)
    for mutate, needle in [
        (lambda d: d.update(problems=["x"]), "reports problems"),
        (lambda d: d.update(kind="other"), "not a"),
        (lambda d: d.update(label_b="ngspice-46"), "distinct"),
        (lambda d: d["curves"][0]["pairs"][0].update(f_a_hz=1.0, f_b_hz=1.0), "campaign f="),
        (lambda d: d["curves"][0].update(curve="ext_zz_1C_1p0V"), "not a curve of this campaign"),
        (lambda d: d.update(label_a="ngspice-45", label_b="ngspice-48"), "not all covered"),
    ]:
        d = json.loads(json.dumps(ab))
        mutate(d)
        abp.write_text(json.dumps(d))
        res = analyze.analyse_campaign(out, r, man, engine_ab=abp)
        assert not res["all_curves_valid"], needle
        assert any(needle in e for e in res["run_errors"]), (needle, res["run_errors"])
    abp.write_text("not json")
    assert not analyze.analyse_campaign(out, r, man, engine_ab=abp)["all_curves_valid"]


def test_valid_ab_does_not_excuse_an_independent_provenance_failure(tmp_path, bench):
    out, r, man, abp, ab = _ab_setup(tmp_path, bench)
    m = json.loads(man.read_text()) | {"provenance_sha256": "0" * 64}
    man.write_text(json.dumps(m))
    res = analyze.analyse_campaign(out, r, man, engine_ab=abp)
    assert not res["all_curves_valid"]
    assert any("provenance_sha256" in e for e in res["run_errors"])
    man.write_text(json.dumps(m | {"provenance_sha256": hashlib.sha256((out / "provenance.json").read_bytes()).hexdigest(),
                                   "engine_version": "42"}))
    assert any("manifest engine_version" in e for e in analyze.analyse_campaign(out, r, man, engine_ab=abp)["run_errors"])


def test_valid_ab_does_not_excuse_an_unidentified_engine_version_on_an_unsampled_report(tmp_path, bench):
    """#470: a paired A/B covers versions, not ignorance -- a report outside the
    paired sample whose version is unknown still fails the campaign, the engine
    list keeps only identified versions, and the tally can no longer count a
    report as ngspice-None."""
    out, r, man, abp, ab = _ab_setup(tmp_path, bench)
    assert analyze.analyse_campaign(out, r, man, engine_ab=abp)["run_errors"] == []   # untouched control
    prov = json.loads((out / "provenance.json").read_text())
    tgt = next(e for e in prov["requests"] if e["variant"] == "sch" and e["code"] == 5)
    write_report(r, tgt, linear()[5], synthetic=False, remote="job-1", engine=None)
    res = analyze.analyse_campaign(out, r, man, engine_ab=abp)
    assert not res["all_curves_valid"] and res["banner"] == analyze.NOPROV_BANNER
    assert len(res["run_errors"]) == 1, res["run_errors"]
    assert res["run_errors"][0].startswith(f"report {tgt['tag']}: environment.engine_version")
    assert res["engine_versions_in_reports"] == ["46", "47"]
    sp = res["engine_split"]
    assert sp["engine_tally_by_curve"]["sch_tt_27C_3p3V"] == {"46": 255}
    assert "None" not in json.dumps(sp)


def test_permuted_pin_order_is_followed(tmp_path):
    p3 = tmp_path / "p3.spice"
    p3.write_text(".SUBCKT rcosc_top vdd vss clk t0 t1 t2 t3 t4 t5 t6 t7\n.ends\n")
    out = tmp_path / "o"
    prepare.generate(out, p3, None, CORNER)
    tb = next(out.rglob("tb_c00.spice")).read_text()
    assert "XXDUT vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7 rcosc_top" in tb


# ------------------------------------------------------------ run_batch ----

FAKE_KLT = '''#!/usr/bin/env python3
import json, sys
from pathlib import Path
a = sys.argv[1:]
assert a[0] == "sim" and "--backend" in a and a[a.index("--backend") + 1] == "batch", a
out = Path(a[a.index("-o") + 1]); out.mkdir(parents=True, exist_ok=True)
tag = Path(a[1]).stem
fail = "c03" in tag
Path(sys.argv[0] + ".log").open("a").write(tag + "\\n")
(out / "batch-receipt.json").write_text(json.dumps({"job_id": "fake-" + tag, "state": "failed" if fail else "done"}))
print(json.dumps({"status": "fail" if fail else "pass", "environment": {"remote": {"job_id": "fake-" + tag}}}))
sys.exit(1 if fail else 0)
'''


def test_run_batch_resumes_without_resubmitting_done_jobs(tmp_path):
    """FIXTURE: a fake klt stands in for the fleet; nothing real is submitted."""
    import run_batch
    bench = tmp_path / "bench"
    for c in range(5):
        d = bench / "sch" / "tt_27C_3p3V"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"request_c{c:02x}.json").write_text("{}")
    fake = tmp_path / "fake_klt.py"
    fake.write_text(FAKE_KLT)
    fake.chmod(0o755)
    klt = [sys.executable, str(fake)]
    out = tmp_path / "res"
    rows = run_batch.drive(bench, out, klt, limit=2)
    assert [r["tag"] for r in rows] == ["sch_tt_27C_3p3V_c00", "sch_tt_27C_3p3V_c01"]
    rows = run_batch.drive(bench, out, klt)  # resume: c00/c01 are not resubmitted
    assert [r["tag"] for r in rows] == ["sch_tt_27C_3p3V_c02", "sch_tt_27C_3p3V_c03", "sch_tt_27C_3p3V_c04"]
    log = Path(str(fake) + ".log").read_text().split()
    assert len(log) == 5 and len(set(log)) == 5
    failed = [r for r in rows if r["state"] != "done"]
    assert [r["tag"] for r in failed] == ["sch_tt_27C_3p3V_c03"]  # reported, not dropped
    assert run_batch.drive(bench, out, klt) == []  # failed one is not silently retried
    assert [r["tag"] for r in run_batch.drive(bench, out, klt, retry_failed=True)] == ["sch_tt_27C_3p3V_c03"]
    ledger = [json.loads(l) for l in (out / "ledger.jsonl").read_text().splitlines()]
    assert len(ledger) == 6 and all(r["job_id"].startswith("fake-") for r in ledger)
    assert (out / "reports" / "report_sch_tt_27C_3p3V_c00.json").is_file()


def test_run_batch_refuses_concurrency_above_two(tmp_path):
    import run_batch
    with pytest.raises(SystemExit):
        run_batch.drive(tmp_path, tmp_path / "o", ["klt"], workers=3)


# ------------------------------------------- run_batch frozen-manifest gate ----
# A netlist can move on `main` while a multi-session campaign is still running
# (#87: sim/pvt-postlayout/klt-pex/rcosc_top_schematic.spice changed under
# DR-0039 after this campaign's manifest froze).  The driver must refuse such a
# bench instead of appending jobs measured on a different design to one curve.

def _gated_bench(tmp_path, netlist="* sch netlist v1\n", provenance='{"fixture": true}'):
    """FIXTURE: a 3-request bench with a DUT netlist copy and a provenance file."""
    bench = tmp_path / "bench"
    d = bench / "sch" / "tt_27C_3p3V"
    d.mkdir(parents=True, exist_ok=True)
    for c in range(3):
        (d / f"request_c{c:02x}.json").write_text("{}")
    (d / "rcosc_top_sch.spice").write_text(netlist)
    (bench / "provenance.json").write_text(provenance)
    return bench


def _frozen_manifest(out, netlist="* sch netlist v1\n", provenance='{"fixture": true}'):
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(json.dumps({
        "provenance_sha256": hashlib.sha256(provenance.encode()).hexdigest(),
        "netlists": {"sch": {"path": "fixture/sch.spice",
                             "sha256": hashlib.sha256(netlist.encode()).hexdigest()}},
    }))


def _fake_klt(tmp_path):
    fake = tmp_path / "fake_klt.py"
    fake.write_text(FAKE_KLT)
    fake.chmod(0o755)
    return [sys.executable, str(fake)], Path(str(fake) + ".log")


def _drive_refused(bench, out, klt):
    """FIXTURE: drive() refuses this bench before any submission; its reasons, in order."""
    import run_batch
    with pytest.raises(SystemExit) as e:
        run_batch.drive(bench, out, klt)
    assert "nothing was submitted" in str(e.value)
    return str(e.value).split("\nRegenerate the bench")[0].split("\n  - ")[1:]


def test_run_batch_submits_when_the_bench_reproduces_the_frozen_manifest(tmp_path):
    """FIXTURE: a fake klt stands in for the fleet; nothing real is submitted."""
    import run_batch
    bench, out = _gated_bench(tmp_path), tmp_path / "res"
    _frozen_manifest(out)
    klt, log = _fake_klt(tmp_path)
    rows = run_batch.drive(bench, out, klt)
    assert [r["tag"] for r in rows] == [f"sch_tt_27C_3p3V_c{c:02x}" for c in range(3)]
    assert len(log.read_text().split()) == 3


def test_run_batch_preflight_reads_the_manifest_once_and_hashes_each_dut_copy_once(tmp_path, monkeypatch, capsys):
    """#702: the OK line reports the manifest and DUT hashes the gate actually compared."""
    import run_batch
    bench, out = _gated_bench(tmp_path), tmp_path / "res"
    d = bench / "ext" / "tt_27C_3p3V"
    d.mkdir(parents=True)
    (d / "request_c00.json").write_text("{}")
    (d / "rcosc_top_ext.spice").write_text("* ext netlist v1\n")
    shas = {v: hashlib.sha256(n.encode()).hexdigest() for v, n in
            (("sch", "* sch netlist v1\n"), ("ext", "* ext netlist v1\n"))}
    prov_sha = hashlib.sha256(b'{"fixture": true}').hexdigest()
    out.mkdir()
    (out / "manifest.json").write_text(json.dumps({
        "provenance_sha256": prov_sha, "netlists": {v: {"sha256": s} for v, s in shas.items()}}))
    klt, _ = _fake_klt(tmp_path)
    reads, hashes = [], []

    def counted(names, fn):
        return lambda p: names.append(Path(p).name) or fn(p)

    monkeypatch.setattr(run_batch, "read_json", counted(reads, run_batch.read_json))
    monkeypatch.setattr(run_batch.evidence_common, "sha256_file",
                        counted(hashes, run_batch.evidence_common.sha256_file))
    assert len(run_batch.drive(bench, out, klt)) == 4
    assert reads.count("manifest.json") == 1
    assert sorted(hashes) == ["provenance.json", "rcosc_top_ext.spice", "rcosc_top_sch.spice"]
    assert capsys.readouterr().out == (
        f"manifest preflight: OK (provenance_sha256 {prov_sha}, "
        f"netlists {{ext={shas['ext']}, sch={shas['sch']}}})\n")


def test_run_batch_refuses_a_netlist_that_moved_after_the_freeze(tmp_path):
    """A sizing change landing mid-campaign stops the run; nothing is submitted."""
    out = tmp_path / "res"
    _frozen_manifest(out)                                     # froze netlist v1
    bench = _gated_bench(tmp_path, netlist="* sch netlist v2\n")  # main moved to v2
    klt, log = _fake_klt(tmp_path)
    problems = _drive_refused(bench, out, klt)
    assert len(problems) == 1 and "'sch' netlist sha256" in problems[0]
    assert not log.exists()                                   # no submission attempted
    assert not (out / "ledger.jsonl").exists()


def test_run_batch_refuses_a_bench_whose_provenance_does_not_match(tmp_path):
    """Any other frozen setting (corners, solver) drifting shows up as the provenance hash."""
    out = tmp_path / "res"
    _frozen_manifest(out)
    bench = _gated_bench(tmp_path, provenance='{"fixture": true, "reltol": 0.01}')
    klt, log = _fake_klt(tmp_path)
    problems = _drive_refused(bench, out, klt)
    assert len(problems) == 1 and "provenance.json sha256" in problems[0]
    assert not log.exists()


def test_run_batch_skips_the_gate_on_a_campaign_with_no_manifest_yet(tmp_path):
    """First slice of a fresh campaign: no manifest to check against."""
    import run_batch
    bench, out = _gated_bench(tmp_path), tmp_path / "res"
    klt, log = _fake_klt(tmp_path)
    assert len(run_batch.drive(bench, out, klt)) == 3
    assert len(log.read_text().split()) == 3


@pytest.mark.parametrize("body", ['{"provenance_sha256": "ab', "null", "[]", ""])
def test_run_batch_refuses_a_manifest_that_exists_but_does_not_parse(tmp_path, body):
    """#369: a present-but-unreadable manifest is "could not check", not a pass."""
    bench, out = _gated_bench(tmp_path), tmp_path / "res"
    out.mkdir(parents=True)
    (out / "manifest.json").write_text(body)
    klt, log = _fake_klt(tmp_path)
    problems = _drive_refused(bench, out, klt)
    assert len(problems) == 1 and "manifest.json exists but" in problems[0]
    assert "git history" in problems[0]                       # recovery path is named
    assert not log.exists()                                   # no submission attempted
    assert not (out / "ledger.jsonl").exists()


def test_run_batch_refuses_a_bench_missing_the_netlist_copy_the_manifest_names(tmp_path):
    """#369: an empty netlist glob must not read as a passing check."""
    out = tmp_path / "res"
    _frozen_manifest(out)                                     # names variant 'sch'
    bench = _gated_bench(tmp_path)                            # requests + matching provenance...
    for p in bench.glob("sch/*/rcosc_top_*.spice"):
        p.unlink()                                            # ...but no netlist copy at all
    klt, log = _fake_klt(tmp_path)
    problems = _drive_refused(bench, out, klt)
    assert len(problems) == 1 and "no rcosc_top_*.spice copy" in problems[0]
    assert not log.exists()


def test_run_batch_refuses_a_manifest_with_an_empty_netlists_key(tmp_path):
    """A manifest that freezes no netlists still refuses a bench that has one."""
    bench, out = _gated_bench(tmp_path), tmp_path / "res"
    out.mkdir(parents=True)
    (out / "manifest.json").write_text(json.dumps({
        "provenance_sha256": hashlib.sha256(b'{"fixture": true}').hexdigest(),
        "netlists": {}}))
    klt, log = _fake_klt(tmp_path)
    problems = _drive_refused(bench, out, klt)
    assert len(problems) == 1 and "not in manifest netlists" in problems[0]
    assert not log.exists()


def test_run_batch_preflight_print_covers_all_three_manifest_states(tmp_path, capsys):
    """Absent keeps the #378-quoted first-slice line; a present manifest never prints it."""
    import run_batch
    bench, out = _gated_bench(tmp_path), tmp_path / "res"
    klt, log = _fake_klt(tmp_path)
    run_batch.drive(bench, out, klt)                          # absent: first slice
    assert "no manifest.json in the campaign dir yet (first slice); not checked" \
        in capsys.readouterr().out
    _frozen_manifest(tmp_path / "res2")                       # present and parses
    run_batch.drive(bench, tmp_path / "res2", klt)
    out_text = capsys.readouterr().out
    assert "manifest preflight: OK" in out_text and "first slice" not in out_text
    res3 = tmp_path / "res3"                                  # present, unparseable: refused
    res3.mkdir()
    (res3 / "manifest.json").write_text("null")
    assert len(_drive_refused(bench, res3, klt)) == 1
    assert capsys.readouterr().out == ""                      # the refusal is the exit, not a print
    assert len(log.read_text().split()) == 6


def test_committed_campaign_reports_carry_the_manifest_netlist_hashes():
    """Every committed #87 campaign report was measured on a manifest netlist."""
    camp = prepare.REPO / "sim" / "trim-dense" / "results" / "20261106T1115Z-campaign"
    man = json.loads((camp / "manifest.json").read_text())
    frozen = {v: d["sha256"] for v, d in man["netlists"].items()}
    reports = sorted((camp / "reports").glob("report_*.json"))
    assert reports, "campaign reports missing"
    for r in reports:
        env = json.loads(r.read_text())["environment"]
        variant = r.name[len("report_"):].split("_")[0]
        dut = {c["sha256"] for c in env["netlist_closure"]} - {env["netlist_sha256"]}
        assert dut == {frozen[variant]}, f"{r.name}: DUT netlist {dut} != frozen {frozen[variant]}"
