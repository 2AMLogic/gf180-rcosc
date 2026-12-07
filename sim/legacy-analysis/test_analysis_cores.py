"""Offline tests for the pure analysis cores of the legacy sim drivers
(issue #121): sim/pvt/pvt_sweep.py (calibrate, pct, spread, the untrimmed
process-spread verdict and its summary row, issue #504),
sim/startup/startup_report.py (rising_edges, analyse) and
sim/iq/iq_sweep.py (verdict, _grab).

Every input here is a SYNTHETIC FIXTURE built in memory or in pytest's tmp_path,
except the read-only replay of committed sim/pvt results (issue #504): those
runs are append-only evidence and are only ever read, never rewritten.

Nothing is measured evidence; no ngspice, PDK, klt or network is used and
nothing is written under sim/*/results/.

Run:  python3 -I -m pytest -p no:cacheprovider sim/legacy-analysis/test_analysis_cores.py
"""
import csv
import json
import math
import re
import sys
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parents[1]


sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _module_loader import load_module  # noqa: E402


def _load(name, path):
    return load_module(name, path, reuse=False)


pvt = _load("pvt_sweep", SIM / "pvt" / "pvt_sweep.py")
startup = _load("startup_report_t", SIM / "startup" / "startup_report.py")
iq = _load("iq_sweep_t", SIM / "iq" / "iq_sweep.py")


# ---------------------------------------------------------------- pvt: pct

def test_pct_sign_and_reference():
    assert pvt.pct(110.0, 100.0) == pytest.approx(10.0)
    assert pvt.pct(90.0, 100.0) == pytest.approx(-10.0)
    assert pvt.pct(100.0, 100.0) == 0.0
    # the reference is the denominator, not the value
    assert pvt.pct(50.0, 100.0) == pytest.approx(-50.0)
    assert pvt.pct(100.0, 50.0) == pytest.approx(100.0)


# -------------------------------------------------------------- pvt: spread

def _res(f_hz, code=0x80):
    pt = pvt.Point("tt", 27.0, 3.3, code)
    return pvt.Result(pt, f_hz, None, "ok", "", 1200)


def _results(freqs):
    out = {}
    for i, f in enumerate(freqs):
        r = _res(f, code=i)
        out[r.point] = r
    return out


def test_spread_hand_computed():
    s = pvt.spread(_results([90e6, 100e6, 120e6]), 100e6)
    assert s["n"] == 3
    assert s["min_hz"] == 90e6 and s["max_hz"] == 120e6
    assert s["mean_hz"] == pytest.approx(310e6 / 3)
    assert s["ref_hz"] == 100e6
    assert s["lo_pct"] == pytest.approx(-10.0)
    assert s["hi_pct"] == pytest.approx(20.0)
    # half span is relative to (hi+lo), NOT to the reference
    assert s["half_span_pct"] == pytest.approx(30.0 / 210.0 * 100.0)


def test_spread_ignores_missing_and_zero_measurements():
    s = pvt.spread(_results([None, 100e6, 0.0, 110e6]), 100e6)
    assert s["n"] == 2
    assert s["min_hz"] == 100e6 and s["max_hz"] == 110e6


@pytest.mark.parametrize("freqs,ref", [([], 100e6), ([None, None], 100e6),
                                       ([100e6], None), ([100e6], 0.0)])
def test_spread_empty_or_no_reference_is_nan_not_error(freqs, ref):
    s = pvt.spread(_results(freqs), ref)
    assert s["n"] == 0
    assert s["min_hz"] is None and s["max_hz"] is None and s["mean_hz"] is None
    assert s["ref_hz"] == ref
    for k in ("lo_pct", "hi_pct", "half_span_pct"):
        assert math.isnan(s[k])


def test_spread_single_point_has_zero_half_span():
    s = pvt.spread(_results([100e6]), 100e6)
    assert s["half_span_pct"] == 0.0 and s["lo_pct"] == s["hi_pct"] == 0.0


# ------------- pvt: untrimmed process-spread verdict (issue #504)
#
# The free-running untrimmed process-spread row compares each measured
# endpoint with its own signed ratified limit (-27.7% / +47.6%, DR-0003),
# inclusively -- never against the larger of the two magnitudes: a low-side
# excursion must not borrow the high limit's magnitude.

SCH_RESULTS = SIM / "pvt" / "results"

_UNTRIMMED_ROW = re.compile(
    r"^\| Free-running untrimmed process spread \|.*"
    r"\| (within the ratified bound|\*\*exceeds the ratified bound\*\*) \|$",
    re.MULTILINE,
)


def _committed_untrimmed_verdict(runid):
    m = _UNTRIMMED_ROW.search((SCH_RESULTS / runid / "summary.md").read_text())
    assert m, f"no untrimmed process-spread row in {runid}/summary.md"
    return m.group(1)


def _replay_pretrim_process_spread(runid):
    """spread() over a committed run's pretrim rows at 0x80 / 27 C / 3.3 V,
    referenced to that run's tt point: a read-only replay of exactly the
    rows the summary's process-only spread row reports."""
    with (SCH_RESULTS / runid / "results.csv").open() as fh:
        rows = list(csv.DictReader(fh))
    pre = {}
    for row in rows:
        if row["pass"] != "pretrim" or row["temp_c"] != "27" or row["vdd_v"] != "3.3":
            continue
        pt = pvt.Point(
            row["process"], pvt.REF_TEMP_C, pvt.REF_VDD_V, int(row["trim_code"])
        )
        pre[pt] = pvt.Result(pt, float(row["f_hz"]), None, row["status"], "", 1200)
    ref = pre[
        pvt.Point(pvt.REF_PROCESS, pvt.REF_TEMP_C, pvt.REF_VDD_V, pvt.MIDSCALE_CODE)
    ].f_hz
    return pvt.spread(pre, ref)


def test_untrimmed_verdict_low_side_breach_historical_run():
    # 20260906T030219Z: ss -> -28.73% (past the -27.7% low limit by ~1.03
    # points) while ff -> +46.53% stays inside +47.6%.  The committed summary
    # said "within" only because the old verdict compared each side against
    # the larger limit magnitude.
    s = _replay_pretrim_process_spread("20260906T030219Z")
    assert s["lo_pct"] == pytest.approx(-28.73, abs=0.01)
    assert s["hi_pct"] == pytest.approx(+46.53, abs=0.01)
    assert (
        pvt.untrimmed_process_verdict(s["lo_pct"], s["hi_pct"])
        == "**exceeds the ratified bound**"
    )


@pytest.mark.parametrize(
    "lo,hi",
    [
        (-20.0, +47.61),  # high side past its own limit, low side well within
        (-27.71, +46.0),  # low side past its own limit by a hundredth
    ],
)
def test_untrimmed_verdict_breaches_either_signed_limit(lo, hi):
    assert pvt.untrimmed_process_verdict(lo, hi) == "**exceeds the ratified bound**"


def test_untrimmed_verdict_exactly_at_both_limits_is_within():
    # inclusive comparisons: the endpoints themselves are inside the bounds
    assert pvt.untrimmed_process_verdict(-27.7, +47.6) == "within the ratified bound"


RETAINED_RUNS = (
    "20260905T211140Z",
    "20260906T060104Z",
    "20260907T090653Z",
    "20260921T065703Z",
    "20260921T075822Z",
    "20260921T164939Z",
    "20260921T173529Z",
    "20260922T010039Z",
    "20260923T030125Z",
)


@pytest.mark.parametrize("runid", RETAINED_RUNS)
def test_untrimmed_verdict_retains_committed_verdict_on_nine_runs(runid):
    # the other nine committed schematic PVT sweeps keep their current
    # verdicts under the signed comparison
    s = _replay_pretrim_process_spread(runid)
    assert pvt.untrimmed_process_verdict(s["lo_pct"], s["hi_pct"]) == (
        _committed_untrimmed_verdict(runid)
    )


# 20260906T030219Z pretrim, 27 C / 3.3 V (MHz): tt is the reference; ss/ff
# are that run's measured process-only extremes.
_HIST_PRETRIM_MHZ = {
    "tt": 42.06779,
    "ff": 61.64337,
    "ss": 29.98335,
    "fs": 50.83702,
    "sf": 37.29075,
    "rc_f": 56.00392,
    "rc_s": 32.71934,
}


def _fixture_summary():
    """build_summary() over a synthetic campaign whose pretrim process-only
    row carries the committed 20260906T030219Z measurements."""

    def f_pre(p, t, v):
        return (
            _HIST_PRETRIM_MHZ[p]
            * 1e6
            * (1.0 + 2e-4 * (t - 27.0))
            * (1.0 + 5e-3 * (v - 3.3))
        )

    def grid(f_fn):
        return {
            pt: pvt.Result(pt, f_fn(pt), None, "ok", "", 1200)
            for pt in (
                pvt.Point(p, t, v, pvt.MIDSCALE_CODE)
                for p in pvt.PROCESS_CORNERS
                for t in pvt.TEMPS_C
                for v in pvt.VDDS_V
            )
        }

    pre = grid(lambda pt: f_pre(pt.process, pt.temp_c, pt.vdd_v))
    post_spec = grid(lambda pt: f_pre(pt.process, pt.temp_c, pt.vdd_v) * 0.999)
    post_surr = grid(lambda pt: f_pre(pt.process, pt.temp_c, pt.vdd_v) * 1.001)

    def ref_curve_pt(c):
        return pvt.Point(pvt.REF_PROCESS, pvt.REF_TEMP_C, pvt.REF_VDD_V, c)

    curve_codes = [0x00, 0x40, 0x80, 0xC0, 0xFF]
    curve = {
        ref_curve_pt(c): pvt.Result(
            ref_curve_pt(c), 29.5e6 + 0.12e6 * c, None, "ok", "", 1200
        )
        for c in curve_codes
    }
    probe = {
        pvt.Point("ss", pvt.REF_TEMP_C, v, c): pvt.Result(
            pvt.Point("ss", pvt.REF_TEMP_C, v, c),
            30e6 * (1.0 + 5e-3 * (v - 3.3)),
            None,
            "ok",
            "",
            1200,
        )
        for c in (pvt.MIDSCALE_CODE, 0xEF)
        for v in pvt.VDDS_V
    }
    cal_spec = {p: (0x80, f_pre(p, 27.0, 3.3), False) for p in pvt.PROCESS_CORNERS}
    cal_surr = {p: (0x80, f_pre(p, 27.0, 3.3), False) for p in pvt.PROCESS_CORNERS}
    camp = pvt.Campaign("20260906T030219Z-fixture", Path("."), Path("."), Path("."), 1)
    manifest = {
        "git_sha": "fixture",
        "git_dirty": False,
        "ngspice": "fixture",
        "pdk": "gf180mcuD",
        "pdk_revision": "fixture",
        "pdk_revision_source": "fixture",
        "netlist": "design/netlist/pvt_tb.spice",
        "unique_points_simulated": 0,
        "rows_recorded": 0,
        "failed_points": [],
        "wall_clock_s": 0.0,
        "jobs": 1,
    }
    return pvt.build_summary(
        camp,
        manifest,
        curve,
        curve_codes,
        pre,
        post_spec,
        post_surr,
        None,
        probe,
        [pvt.MIDSCALE_CODE, 0xEF],
        cal_spec,
        cal_surr,
        f_pre("tt", 27.0, 3.3),
        curve[ref_curve_pt(curve_codes[0])].f_hz,
        curve[ref_curve_pt(curve_codes[-1])].f_hz,
        0x80,
    )


def test_build_summary_untrimmed_row_reports_the_low_side_breach():
    text = _fixture_summary()
    row = [
        line
        for line in text.splitlines()
        if line.startswith("| Free-running untrimmed process spread |")
    ]
    assert len(row) == 1
    assert "-28.73% / +46.53%" in row[0]
    assert row[0].endswith("**exceeds the ratified bound** |")


# ----------------------------------------------------------- pvt: calibrate

class FakeSim:
    """Stands in for pvt_sweep.simulate: f_hz = fn(code); counts calls."""

    def __init__(self, fn, none_codes=()):
        self.fn, self.none_codes, self.calls = fn, set(none_codes), []

    def __call__(self, camp, netlist_text, points):
        out = {}
        for pt in points:
            assert (pt.process, pt.temp_c, pt.vdd_v) == ("ss", pvt.REF_TEMP_C, pvt.REF_VDD_V)
            self.calls.append(pt.code)
            f = None if pt.code in self.none_codes else self.fn(pt.code)
            out[pt] = pvt.Result(pt, f, None, "ok" if f else "nomeas", "", 1200)
        return out


def _calibrate(monkeypatch, fake, target):
    monkeypatch.setattr(pvt, "simulate", fake)
    return pvt.calibrate(None, "", "ss", target)


def linear(code):  # 10 MHz .. 265 MHz, 1 MHz/code
    return 10e6 + code * 1e6


def test_calibrate_exact_hit(monkeypatch):
    code, f, sat = _calibrate(monkeypatch, FakeSim(linear), 100e6)
    assert (code, f, sat) == (90, 100e6, False)


def test_calibrate_lands_on_nearest_code_both_sides(monkeypatch):
    # 100.4 MHz is between code 90 (100) and 91 (101): nearer to 90
    assert _calibrate(monkeypatch, FakeSim(linear), 100.4e6)[0] == 90
    # 100.6 MHz: nearer to 91
    assert _calibrate(monkeypatch, FakeSim(linear), 100.6e6)[0] == 91
    # exact midpoint tie resolves to the lower code (<=)
    assert _calibrate(monkeypatch, FakeSim(linear), 100.5e6)[0] == 90


@pytest.mark.parametrize("target", [1e6, 10e6])
def test_calibrate_below_range_reports_saturation_at_0x00(monkeypatch, target):
    code, f, sat = _calibrate(monkeypatch, FakeSim(linear), target)
    assert (code, f, sat) == (0x00, 10e6, True)


@pytest.mark.parametrize("target", [265e6, 900e6])
def test_calibrate_above_range_reports_saturation_at_0xFF(monkeypatch, target):
    code, f, sat = _calibrate(monkeypatch, FakeSim(linear), target)
    assert (code, f, sat) == (0xFF, 265e6, True)


def test_calibrate_in_range_is_not_saturated_at_extremes(monkeypatch):
    code, _, sat = _calibrate(monkeypatch, FakeSim(linear), 11e6)
    assert (code, sat) == (1, False)
    code, _, sat = _calibrate(monkeypatch, FakeSim(linear), 264e6)
    assert (code, sat) == (254, False)


def test_calibrate_terminates_in_bounded_simulations(monkeypatch):
    fake = FakeSim(linear)
    _calibrate(monkeypatch, fake, 123.4e6)
    # 2 endpoints + <=8 bisection steps + 2 final reads
    assert len(fake.calls) <= 12


def test_calibrate_non_monotone_terminates_and_reports_own_f(monkeypatch):
    # a local dip at the 0x0F -> 0x10 block boundary (the documented case)
    def dippy(code):
        return linear(code) - (3e6 if code >= 0x10 and code < 0x20 else 0.0)

    fake = FakeSim(dippy)
    target = 30e6
    code, f, sat = _calibrate(monkeypatch, fake, target)
    assert sat is False
    assert f == dippy(code)  # the returned f is the returned code's own f
    assert len(fake.calls) <= 12
    # locally suboptimal at most by the dip magnitude
    best = min(abs(dippy(c) - target) for c in range(256))
    assert abs(f - target) <= best + 3e6


def test_calibrate_fully_non_monotone_still_terminates(monkeypatch):
    # f descending in the middle: endpoints define the range, search must stop
    def wild(code):
        return 10e6 + (code % 7) * 30e6 + (255 if code == 255 else 0)

    fake = FakeSim(wild)
    code, f, sat = _calibrate(monkeypatch, fake, 100e6)
    assert 0 <= code <= 0xFF and f == wild(code)
    assert len(fake.calls) <= 12


def test_calibrate_exits_when_a_point_has_no_measurement(monkeypatch):
    with pytest.raises(SystemExit) as e:
        _calibrate(monkeypatch, FakeSim(linear, none_codes={0x00}), 100e6)
    assert "no measurement" in str(e.value)


# ---------------------------------- pvt: bisect_trim_code (issue #462)
#
# The numerical search itself, shared with the post-layout guardrail's
# calibration (sim/pvt-postlayout/pex_pvt_sweep.py) so the schematic and
# extracted trim decisions can never drift apart.

def test_bisect_trim_code_returns_the_endpoint_frequencies():
    code, f, sat, f00, f0ff = pvt.bisect_trim_code(100.4e6, linear)
    assert (code, f, sat) == (90, 100e6, False)
    assert f00 == 10e6 and f0ff == 265e6


@pytest.mark.parametrize(
    "target,code,f,sat",
    [
        (1e6, 0x00, 10e6, True),     # below range clamps at 0x00
        (10e6, 0x00, 10e6, True),    # endpoint equality clamps too (<=)
        (265e6, 0xFF, 265e6, True),  # endpoint equality clamps too (>=)
        (900e6, 0xFF, 265e6, True),  # above range clamps at 0xFF
        (100.5e6, 90, 100e6, False),  # exact midpoint tie resolves lower
        (100.6e6, 91, 101e6, False),  # nearer to the upper code
    ],
)
def test_bisect_trim_code_clamps_and_ties_like_calibrate(target, code, f, sat):
    assert pvt.bisect_trim_code(target, linear) == (code, f, sat, 10e6, 265e6)


def test_bisect_trim_code_preserves_code_request_order():
    calls = []

    def f_at(code):
        calls.append(code)
        return linear(code)

    pvt.bisect_trim_code(123.4e6, f_at)
    # endpoints first, then bisection mids, then the final adjacent-bracket
    # read -- the same order the pre-#462 inlined loops requested (caching
    # makes repeats free, but the request order is part of the contract)
    assert calls[0] == 0x00 and calls[1] == 0xFF
    assert calls[-1] == calls[-2] + 1
    assert len(calls) <= 12


def test_calibrate_delegates_to_bisect_trim_code(monkeypatch):
    seen = []
    real = pvt.bisect_trim_code

    def spy(target, f_at):
        seen.append(target)
        return real(target, f_at)

    monkeypatch.setattr(pvt, "bisect_trim_code", spy)
    assert _calibrate(monkeypatch, FakeSim(linear), 100e6) == (90, 100e6, False)
    assert seen == [100e6]


# ----------------------------------------------------- startup: rising_edges

def test_rising_edges_interpolates_linearly():
    t = [0.0, 1.0, 2.0, 3.0]
    v = [0.0, 0.0, 2.0, 2.0]
    assert startup.rising_edges(t, v, 1.0) == [pytest.approx(1.5)]


def test_rising_edges_ignores_falling_and_flat():
    t = [0, 1, 2, 3, 4]
    v = [2.0, 0.0, 0.0, 2.0, 0.0]
    e = startup.rising_edges(t, v, 1.0)
    assert e == [pytest.approx(2.5)]


def test_rising_edges_threshold_touch_counts_once():
    # v[i] == vmid exactly counts as a crossing at that sample (<=)
    assert startup.rising_edges([0, 1, 2], [0.0, 1.0, 2.0], 1.0) == [pytest.approx(1.0)]
    # starting exactly at vmid and staying there is not a rising edge
    assert startup.rising_edges([0, 1, 2], [1.0, 1.0, 1.0], 1.0) == []


def test_rising_edges_no_edges_and_short_input():
    assert startup.rising_edges([], [], 1.0) == []
    assert startup.rising_edges([0.0], [0.0], 1.0) == []
    assert startup.rising_edges([0, 1], [0.0, 0.5], 1.0) == []


# ------------------------------------------------------------ startup: analyse

VDD = 3.3


def _write_wf(tmp_path, t, clk, vdd):
    w = {"variables": [{"name": "time"}, {"name": "v(clk)"}, {"name": "v(vdd)"}],
         "points": [[a, b, c] for a, b, c in zip(t, clk, vdd)]}
    p = tmp_path / "wf.json"
    p.write_text(json.dumps(w))
    return str(p)


def _square(tmp_path, edge_times, tstop, vdd_fn=None, dt=0.1e-9):
    """Clock that rises through VDD/2 at each edge_times entry (1 ns rise,
    returns low half way to the next edge). Sampled at dt."""
    n = int(round(tstop / dt)) + 1
    t = [i * dt for i in range(n)]
    clk = []
    for x in t:
        level = 0.0
        for k, e in enumerate(edge_times):
            nxt = edge_times[k + 1] if k + 1 < len(edge_times) else e + 1e-6
            if e - 0.5e-9 <= x < e + 0.5e-9:
                level = VDD * (x - (e - 0.5e-9)) / 1e-9
                break
            if e + 0.5e-9 <= x < (e + nxt) / 2:
                level = VDD
                break
        clk.append(level)
    vdd = [vdd_fn(x) if vdd_fn else VDD for x in t]
    return _write_wf(tmp_path, t, clk, vdd)


PER = 40e-9


def test_analyse_steady_clock_starts_and_settles_immediately(tmp_path):
    edges = [100e-9 + k * PER for k in range(120)]  # to 4.9 us
    wf = _square(tmp_path, edges, 5.0e-6, dt=0.5e-9)
    r, e = startup.analyse(wf, VDD)
    assert r["status"] == "STARTED"
    assert len(e) == r["n_edges"] == 120
    assert r["f_settled_mhz"] == pytest.approx(25.0, rel=1e-3)
    assert r["tail_dev_pct"] < 0.5
    for lab, _ in startup.BANDS:
        assert r[f"t_settle_{lab}_ns"] == pytest.approx(e[0] * 1e9)
    assert r["tstop_ns"] == pytest.approx(5000.0)


def test_analyse_late_first_edge_reports_late_settle_time(tmp_path):
    # no clk activity until 6 us; steady afterwards. Run to 8.5 us so the tail
    # (last 2 us) is all steady. Settle time == first edge, i.e. 6 us.
    edges = [6.0e-6 + k * PER for k in range(60)]  # to 8.4 us
    wf = _square(tmp_path, edges, 8.5e-6, dt=0.5e-9)
    r, e = startup.analyse(wf, VDD)
    assert r["n_edges"] == 60 and r["status"] == "STARTED"
    assert r["t_settle_1.1%_ns"] == pytest.approx(6000.0, abs=1.0)
    assert r["t_settle_1.1%_ns"] / 1e3 <= startup.SPEC_US  # still within 10 us


def test_analyse_slow_initial_cycles_set_band_dependent_settle(tmp_path):
    # first 10 cycles are 20% slow, then steady: settles after the slow cycles
    # in the 1.1% and 2.9% bands, but the +/-10.8% band sees them as bad too.
    edges, t = [], 100e-9
    for k in range(130):
        edges.append(t)
        t += PER * (1.2 if k < 10 else 1.0)
    wf = _square(tmp_path, edges, edges[-1] + 20e-9, dt=0.5e-9)
    r, e = startup.analyse(wf, VDD)
    assert r["status"] == "STARTED"
    for lab, _ in startup.BANDS:
        ts = r[f"t_settle_{lab}_ns"]
        assert ts is not None and ts > e[0] * 1e9
    # the wider the band, no later the settle time
    s = [r[f"t_settle_{lab}_ns"] for lab, _ in startup.BANDS]
    assert s == sorted(s, reverse=True)


def test_analyse_no_edges_is_non_start_not_missing_number(tmp_path):
    t = [i * 1e-9 for i in range(5001)]
    wf = _write_wf(tmp_path, t, [0.0] * len(t), [VDD] * len(t))
    r, e = startup.analyse(wf, VDD)
    assert e == []
    assert r["status"] == "NON-START"
    assert r["n_edges"] == 0 and r["n_tail_edges"] == 0
    assert "t_settle_1.1%_ns" not in r


def test_analyse_glitch_edges_are_non_start(tmp_path):
    # a handful of early glitches then silence: < MIN_EDGES overall
    edges = [50e-9 + k * 5e-9 for k in range(5)]
    wf = _square(tmp_path, edges, 5.0e-6, dt=0.5e-9)
    r, _ = startup.analyse(wf, VDD)
    assert r["n_edges"] == 5 and r["status"] == "NON-START"


def test_analyse_enough_edges_but_dead_tail_is_non_start(tmp_path):
    # 40 edges all in the first 2 us, nothing in the last 2 us of a 5 us run
    edges = [100e-9 + k * PER for k in range(40)]
    wf = _square(tmp_path, edges, 5.0e-6, dt=0.5e-9)
    r, _ = startup.analyse(wf, VDD)
    assert r["n_edges"] >= startup.MIN_EDGES
    assert r["n_tail_edges"] < startup.MIN_TAIL_EDGES
    assert r["status"] == "NON-START"


def test_analyse_unsteady_tail_is_not_settled(tmp_path):
    # drift the period slowly (a pure 2-cycle alternation would be averaged
    # away by the WIN=8 window)
    edges, t = [], 100e-9
    for k in range(120):
        edges.append(t)
        t += 40e-9 * (1.0 + 0.002 * k)
    wf = _square(tmp_path, edges, edges[-1] + 20e-9, dt=0.5e-9)
    r, _ = startup.analyse(wf, VDD)
    assert r["status"].startswith("NOT-SETTLED")
    assert r["tail_dev_pct"] > startup.TAIL_TOL * 100


def test_analyse_t_vdd90_and_clk_extrema(tmp_path):
    edges = [100e-9 + k * PER for k in range(120)]
    ramp = lambda x: min(VDD, VDD * x / 1000e-9)
    wf = _square(tmp_path, edges, 5.0e-6, vdd_fn=ramp, dt=0.5e-9)
    r, _ = startup.analyse(wf, VDD)
    assert r["t_vdd90_ns"] == pytest.approx(900.0, abs=1.0)
    assert r["clk_min_v"] == 0.0 and r["clk_max_v"] == pytest.approx(VDD)


# --------------------------------------------------------------- iq: verdict

def test_verdict_boundary_at_exactly_the_limit():
    assert iq.TARGET_UA == 500.0
    assert iq.verdict(499.999) == "met"
    assert iq.verdict(500.0) == "**exceeds**"  # strict <, the limit itself fails
    assert iq.verdict(500.001) == "**exceeds**"


def test_verdict_none_and_extremes():
    assert iq.verdict(None) == "no measurement"
    assert iq.verdict(0.0) == "met"  # zero is a measurement, not "missing"
    assert iq.verdict(1e9) == "**exceeds**"


# ----------------------------------------------------------------- iq: _grab

def test_grab_parses_ngspice_style_values():
    out = "iq_ua = 4.123456e+02\nother = 1\n"
    assert iq._grab(r"iq_ua\s*=\s*" + iq.NUM, out) == pytest.approx(412.3456)


def test_grab_negative_and_signed_exponent():
    assert iq._grab(r"x\s*=\s*" + iq.NUM, "x = -1.5e-09\n") == pytest.approx(-1.5e-9)
    assert iq._grab(r"x\s*=\s*" + iq.NUM, "x = +2E+3\n") == 2000.0


def test_grab_missing_returns_none():
    assert iq._grab(r"iq_ua\s*=\s*" + iq.NUM, "nothing here\n") is None


def test_grab_does_not_confuse_iq_ua_with_iq_run_ua():
    out = "iq_run_ua = 111.0\niq_ua = 222.0\n"
    assert iq._grab(r"iq_ua\s*=\s*" + iq.NUM, out) == 222.0
    assert iq._grab(r"iq_run_ua\s*=\s*" + iq.NUM, out) == 111.0


def test_grab_first_match_wins_and_is_line_anchored_search():
    out = "t_avg_start = 1e-9\nt_avg_start = 2e-9\n"
    assert iq._grab(r"t_avg_start\s*=\s*" + iq.NUM, out) == pytest.approx(1e-9)


# --------------------------------------------------- pvt: run_ngspice_deck

def test_run_ngspice_deck_writes_deck_runs_in_rundir_and_merges_output(
    tmp_path, monkeypatch
):
    """Issue #361: the shared local single-corner ngspice invocation.

    A fake ``ngspice`` on PATH stands in for the simulator: it echoes its cwd
    (proving cwd=rundir) and argv[2] (proving ``ngspice -b run.spice``), and
    exits 3 so the returned returncode is observable.
    """
    rundir = tmp_path / "run"
    rundir.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "ngspice"
    fake.write_text(
        "#!/bin/sh\n"
        'echo "fosc = 4.8e7 on stdout from $PWD"\n'
        'echo "stderr line, deck=$2" >&2\n'
        "exit 3\n"
    )
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))

    deck = "* synthetic deck, not evidence\n.end\n"
    out, elapsed, returncode = pvt.run_ngspice_deck(rundir, deck)

    assert (rundir / "run.spice").read_text() == deck
    assert returncode == 3
    assert isinstance(elapsed, float) and elapsed >= 0.0
    assert "fosc = 4.8e7 on stdout from " + str(rundir) in out
    assert "stderr line, deck=run.spice" in out


def test_run_ngspice_deck_stdout_stderr_merge_order(tmp_path, monkeypatch):
    """Merged output is stdout + '\\n' + stderr: stdout first, one newline."""
    rundir = tmp_path / "run"
    rundir.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "ngspice"
    fake.write_text("#!/bin/sh\necho A\necho B >&2\necho C\n")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))

    out, _elapsed, returncode = pvt.run_ngspice_deck(rundir, ".end\n")
    assert returncode == 0
    assert out == "A\nC\n\nB\n"


# --------------------------------------------------- pvt: run_point (#516)
#
# run_point delegates to simulate_point -- the single home of the
# single-point measurement, TSTOP_NS_RETRY retry loop and corner-log
# formatter that pex_pvt_sweep.run_point also wraps (issue #516). A scripted
# stand-in for run_ngspice_deck hands each attempt its own merged output, so
# the per-attempt rundir/deck, the Result fields and the written corner log
# are all observable; the log is compared byte-for-byte against the format
# the pre-#516 driver wrote (the literal golden below), so sharing the loop
# cannot drift a committed log's bytes. Synthetic, no ngspice, no PDK; not
# evidence.

_RP_RUNID = "20260101T000000Z"
_RP_PT = pvt.Point("ss", -40.0, 3.0, 0x80)
_RP_KEY = "ss_T-040C_V3p0_code0x80"
_RP_NETLIST = (
    "* synthetic netlist, not evidence\n"
    ".include pvt_corner.spice\n"
    ".include pvt_control.spice\n"
    ".end\n"
)
_RP_OK_OUT = "fosc = 4.8e7\nperiod = 2.0833333e-08\n"
_RP_TAIL_OUT = "".join(f"ngspice noise line {i}\n" for i in range(8))

# id, per-attempt (merged out, elapsed s, returncode), then the expected
# Result: status, (f_hz, period_s), tstop_ns
_RP_SCENARIOS = [
    ("first-attempt-ok", [(_RP_OK_OUT, 1.5, 0)], "ok", (4.8e7, 2.0833333e-08), 1200),
    (
        "retry-to-ok",
        [("no fosc here\n", 0.2, 1), (_RP_OK_OUT, 2.5, 0)],
        "ok",
        (4.8e7, 2.0833333e-08),
        4000,
    ),
    (
        "nonpositive",
        [("fosc = 0\nperiod = 2e-08\n", 0.3, 0), ("fosc = 4e7\nperiod = 0\n", 0.4, 0)],
        "nonpositive",
        (4e7, 0.0),
        4000,
    ),
    (
        "no-measurement",
        [("no fosc here\n", 0.1, 1), (_RP_TAIL_OUT, 0.1, 1)],
        "no-measurement",
        (None, None),
        4000,
    ),
]


def _scripted_deck_runner(attempts):
    """Stand-in for run_ngspice_deck: hands back one (out, elapsed,
    returncode) per attempt and records (rundir, deck), so the retry window
    and the composed deck are observable."""

    def fake(rundir, deck):
        fake.calls.append((rundir, deck))
        return attempts[len(fake.calls) - 1]

    fake.calls = []
    return fake


def _golden_corner_log(tstop, elapsed, returncode, out):
    """The corner log the pre-#516 schematic driver wrote for _RP_PT under
    _RP_RUNID, byte-for-byte."""
    header = (
        "====================================================================\n"
        f"gf180-rcosc PVT corner run: {_RP_KEY}\n"
        f"run id      : {_RP_RUNID}\n"
        "process     : ss (fets=ss res=res_ss mimcap=mimcap_ss)\n"
        "temperature : -40 C\n"
        "supply      : 3 V\n"
        "trim code   : 0x80 (128)\n"
        f"transient   : tran 200p {tstop}n, f = 20 periods / "
        "(t[rise=25] - t[rise=5])\n"
        f"wall clock  : {elapsed:.1f} s\n"
        f"exit status : {returncode}\n"
        "====================================================================\n"
    )
    return (header + out).encode()


def _campaign(tmp_path):
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    return pvt.Campaign(_RP_RUNID, tmp_path / "models", log_dir, tmp_path / "build", 1)


@pytest.mark.parametrize("scenario", _RP_SCENARIOS, ids=[s[0] for s in _RP_SCENARIOS])
def test_run_point_retry_status_and_corner_log_bytes(tmp_path, monkeypatch, scenario):
    _id, attempts, status, (f_hz, per), tstop = scenario
    runner = _scripted_deck_runner(attempts)
    monkeypatch.setattr(pvt, "run_ngspice_deck", runner)
    camp = _campaign(tmp_path)

    res = pvt.run_point(camp, _RP_NETLIST, _RP_PT)

    tstops = [pvt.TSTOP_NS_DEFAULT, pvt.TSTOP_NS_RETRY][: len(attempts)]
    assert [r for r, _ in runner.calls] == [
        camp.build_dir / _RP_KEY / f"t{t}" for t in tstops
    ]
    assert all(r.is_dir() for r, _ in runner.calls)
    for (_r, deck), t in zip(runner.calls, tstops):
        assert f"tran {pvt.TSTEP} {t}n" in deck
        assert f".lib {camp.model_dir / 'sm141064.ngspice'} ss" in deck
    out, elapsed, returncode = attempts[-1]
    assert res.point == _RP_PT
    assert res.status == status
    assert (res.f_hz, res.period_s) == (f_hz, per)
    assert (res.tstop_ns, res.seconds) == (tstop, elapsed)
    assert res.log_path == f"sim/pvt/corners/{_RP_RUNID}/{_RP_KEY}.log"
    expected_tail = (
        "\n".join(out.strip().splitlines()[-6:]) if status == "no-measurement" else ""
    )
    assert res.stderr_tail == expected_tail
    assert [p.name for p in camp.log_dir.iterdir()] == [f"{_RP_KEY}.log"]
    assert (camp.log_dir / f"{_RP_KEY}.log").read_bytes() == _golden_corner_log(
        tstop, elapsed, returncode, out
    )


def test_run_point_delegates_to_the_shared_simulate_point(tmp_path, monkeypatch):
    """Issue #516: the schematic run_point adds only the schematic stem;
    the path and banner strings are simulate_point's own schematic defaults."""
    seen = {}

    def fake(*args, **kwargs):
        seen["call"] = (args, kwargs)
        return pvt.Result(_RP_PT, 48.0e6, 2.08e-8, "ok", "log", 1200, 1.0)

    monkeypatch.setattr(pvt, "simulate_point", fake)
    camp = _campaign(tmp_path)

    res = pvt.run_point(camp, _RP_NETLIST, _RP_PT)

    assert seen["call"] == (
        (_RP_NETLIST, camp.model_dir, _RP_PT, camp.build_dir, camp.log_dir, _RP_RUNID),
        {"stem": _RP_KEY},
    )
    assert res is not None and res.f_hz == 48.0e6
