"""Offline checks for the as-drawn row 1-4 campaign's own tools (issue #676): the one-job calibration sweep's bench
and request, the sweep-aware `tables.py calib`, and `summarize.py` on the committed run.

Every input is a committed file or a committed `klt sim` report set copied into pytest's temporary directory (the
table commands write `table.md` / `summary.md` beside the reports). Nothing is measured evidence; no ngspice, PDK, klt
or network is used and nothing is written under sim/*/results/.

Run:  python3 -I -m pytest -p no:cacheprovider sim/row4-hres/test_calib_sweep.py
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RUN = HERE / "results" / "20261227T171655Z-as-drawn"
DECK = RUN / "rcosc_top_as_drawn.spice"
SET_NAMES = ("calib", "calib-sweep", "stage", "stage-2", "stage-ss-E8", "item5", "item5-c00-2400n", "item5-c80")


def _run(script: Path, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(REPO / script), *args], capture_output=True, text=True,
                          check=False, cwd=cwd)


def _copy_run(tmp_path: Path, names=SET_NAMES) -> Path:
    """The run's deck and each named set's requests, benches and envelopes (`art/*/report.json` only: the per-corner
    decks and logs are not read offline), without its tables or summaries."""
    run = tmp_path / RUN.name
    run.mkdir()
    shutil.copyfile(DECK, run / DECK.name)
    for name in names:
        src = RUN / name
        for p in sorted(src.rglob("*")):
            rel = p.relative_to(src)
            if not p.is_file() or p.name in ("table.md", "summary.md"):
                continue
            if rel.parts[0] == "art" and p.name != "report.json":
                continue
            target = run / p.relative_to(RUN)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, target)
    return run


def test_sweep_bench_reads_the_as_drawn_deck_once(tmp_path):
    out = tmp_path / "sweep"
    r = _run(Path("sim/row4-hres/gen_calib_sweep.py"), "--dut", str(DECK), "--out", str(out))
    assert r.returncode == 0, r.stderr
    assert (out / DECK.name).read_bytes() == DECK.read_bytes()
    tb = (out / "tb_calib.spice").read_text()
    assert '.include "rcosc_top_as_drawn.spice"' in tb
    assert "XXDUT vdd 0 clk t0 t1 t2 t3 t4 t5 t6 t7 rcosc_top" in tb
    assert "Vsubstrate_return" not in tb and ".global vsubs" not in tb   # the deck already ties the substrate
    assert DECK.read_text().count("Vsubstrate_return vsubs 0 0") == 1    # ... exactly once
    assert [l for l in tb.splitlines() if l.startswith("VT")] == [f"VT{i} t{i} 0 DC {{3.3*b{i}}}" for i in range(8)]
    assert ".param b7=floor(code/128)-2*floor(code/256)" in tb
    req = json.loads((out / "request_calib.json").read_text())
    assert req["analysis"] == {"kind": "tran", "args": "200p 1200n"}
    assert req["corners"]["temperature_c"] == [27.0]
    assert [p["name"] for p in req["corners"]["process"]] == ["tt", "ff", "ss"]
    assert len(req["corners"]["params"]["code"]) == 20
    assert req["measurements"][2]["spice"] == ".meas tran fosc PARAM='20/(tb-ta)'"
    assert req["options"]["timeout_s"] * 60 + 120 <= 3600
    for name in ("tb_calib.spice", "request_calib.json"):   # the inputs the archived scan ran, byte for byte
        assert (out / name).read_bytes() == (RUN / "calib-sweep" / name).read_bytes(), name


def test_sweep_leaves_the_post_layout_generator_unloaded(tmp_path):
    """The deck comes from sim/harness/bench.py (issue #727), so a scan does not execute the #693 CLI module."""
    code = (
        "import runpy, sys\n"
        "from pathlib import Path\n"
        "other, script = Path(sys.argv[1]), sys.argv[2]\n"
        "sys.argv = sys.argv[2:]\n"
        "runpy.run_path(script, run_name='__main__')\n"
        "files = [getattr(m, '__file__', None) for m in list(sys.modules.values())]\n"
        "loaded = sorted(f for f in files if f and Path(f).resolve() == other)\n"
        "assert not loaded, loaded\n"
    )
    other = (REPO / "sim" / "pvt-postlayout" / "klt-trim" / "gen_requests.py").resolve()
    assert other.is_file()
    out = tmp_path / "sweep"
    r = subprocess.run([sys.executable, "-I", "-c", code, str(other), str(HERE / "gen_calib_sweep.py"),
                        "--dut", str(DECK), "--out", str(out)], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    assert (out / "tb_calib.spice").is_file()


def test_sweep_refuses_to_overwrite_and_takes_other_codes(tmp_path):
    out = tmp_path / "sweep"
    _run(Path("sim/row4-hres/gen_calib_sweep.py"), "--dut", str(DECK), "--out", str(out), "--codes", "0xD8,0xD9,0xDA")
    assert json.loads((out / "request_calib.json").read_text())["corners"]["params"]["code"] == [0xD8, 0xD9, 0xDA]
    assert (out / "tb_calib.spice").read_bytes() == (RUN / "calib-sweep" / "tb_calib.spice").read_bytes()
    again = _run(Path("sim/row4-hres/gen_calib_sweep.py"), "--dut", str(DECK), "--out", str(out))
    assert again.returncode != 0


def test_tables_calib_reads_the_sweep(tmp_path):
    run = _copy_run(tmp_path, ("calib-sweep",))
    r = _run(Path("sim/row4-layout-gap/tables.py"), "calib", str(run / "calib-sweep"))
    assert r.returncode == 0, r.stderr
    table = (run / "calib-sweep" / "table.md").read_text()
    assert "| tt | 0xA9 36.882" in table and "0xEC 62.843 | **0xD4 47.940 MHz** (-0.12 %) |" in table
    assert "**0xC0 47.951 MHz** (-0.10 %) |" in table and "**0xE9 47.938 MHz** (-0.13 %) |" in table


def test_tables_calib_lists_an_unmeasured_static_request(tmp_path):
    run = _copy_run(tmp_path, ("calib",))
    r = _run(Path("sim/row4-layout-gap/tables.py"), "calib", str(run / "calib"))
    assert r.returncode == 0, r.stderr
    table = (run / "calib" / "table.md").read_text()
    assert "| ff | 0xA9 - 0xAA - 0xAB - 0xAC 48.677" in table and "**0xAC 48.677 MHz** (+1.41 %) |" in table
    assert "| tt | 0xD2 - " in table


def test_summarize_reports_rows_1_to_4_and_the_misses(tmp_path):
    run = _copy_run(tmp_path)
    r = _run(Path("sim/row4-hres/summarize.py"), str(run))
    assert r.returncode == 0, r.stderr
    text = (run / "summary.md").read_text()
    assert "`fee9a23ca30a63305dbaed250cd2734407efa347718dd7dc330fcafc03e68920` | verified" in text
    assert "`71ec54c8daffc1820b1654e8e585f0ad5d8238979644305b3ddfafb860889b02` | verified" in text
    # row 1: every die bracketed by adjacent measured codes
    assert "0xD4 47.940 (-0.12 %) -> 0xD5 48.764 (+1.59 %)" in text
    assert "0xC0 47.951 (-0.10 %) -> 0xC1 48.589 (+1.23 %)" in text and "0xAA 47.811 (-0.39 %) -> 0xAB 48.298 (+0.62 %)" in text
    assert "0xE9 47.938 (-0.13 %) -> 0xEA 49.017 (+2.12 %)" in text
    # row 4: tt and ff pass; ss misses at 3.6 V and on the span
    ss = next(l for l in text.splitlines() if l.startswith("| ss | 0xE9 |"))
    assert "49.026, +2.14, +5.04 / -0.14" in ss and "4.93 vs 4.9 (-0.03 pt)" in ss and ss.endswith("| **FAIL** |")
    tt = next(l for l in text.splitlines() if l.startswith("| tt | 0xD4 |"))
    assert "3.07 vs 4.9 (+1.83 pt)" in tt and tt.endswith("| pass |")
    # rows 2 / 3 with the ratified numbers, quoted not relaxed
    assert "| 2 | `tt` f(0x00) | 19.869 MHz | <= 28.8 MHz | pass |" in text
    assert "| 2 | `tt` f(0xFF) | 96.559 MHz | >= 67.2 MHz | pass |" in text
    assert "+827.401 kHz/code (+1.724 % of 48 MHz) | <= 150.588 kHz/code (38.4 MHz / 255) | **FAIL** |" in text
    assert "`0x80` worst of 7 of 7 processes" in text
    # every job is listed once, the superseded first 0x00 attempt included
    assert "## Fleet jobs (30 distinct jobs with a report)" in text
    first = next(l for l in text.splitlines() if "klt-sim-092df4eee1e5" in l)
    assert first.endswith("| error | no |")
    assert "## Incomplete or inconsistent evidence" not in text


def test_summarize_rejects_a_code_that_disagrees_with_the_stage_bench(tmp_path):
    run = _copy_run(tmp_path)
    r = _run(Path("sim/row4-hres/summarize.py"), str(run), "--codes", "tt=0xD5")
    assert r.returncode != 0 and "disagrees with the stage bench (0xD4)" in r.stderr


def _summary(run: Path) -> str:
    r = _run(Path("sim/row4-hres/summarize.py"), str(run))
    assert r.returncode == 0, r.stderr
    return (run / "summary.md").read_text()


def _row(text: str, prefix: str) -> str:
    return next(l for l in text.splitlines() if l.startswith(prefix))


def _retry(run: Path, source: str, stem: str, target: str) -> None:
    """Copy one request of `source` (request, bench, deck and report) into a re-run directory `target`."""
    (run / target / "art" / stem).mkdir(parents=True)
    tb = stem.replace("request_", "tb_") + ".spice"
    for rel in (f"{stem}.json", tb, f"art/{stem}/report.json", "rcosc_top_p3_probed.spice"):
        shutil.copyfile(run / source / rel, run / target / rel)


def test_a_retry_at_another_code_cannot_turn_row_4_green(tmp_path):
    run = _copy_run(tmp_path)
    _retry(run, "stage-ss-E8", "request_ss_v36", "stage-3")
    text = _summary(run)
    ss = _row(text, "| ss | 0xE9 |")
    assert "49.026" in ss and "47.778" not in ss and ss.endswith("| **incomplete** |")
    assert "a stage bench holds 0xE8, not 0xE9" in text


def test_a_report_must_match_the_bench_it_sits_beside(tmp_path):
    run = _copy_run(tmp_path)
    shutil.copyfile(run / "stage-ss-E8" / "art" / "request_ss_v36" / "report.json",
                    run / "stage" / "art" / "request_ss_v36" / "report.json")
    shutil.rmtree(run / "stage-2" / "art" / "request_ss_v36")
    text = _summary(run)
    assert _row(text, "| ss | 0xE9 |").endswith("| **incomplete** |")
    assert "the executed bench is not `tb_ss_v36.spice`" in text


def test_row_4_without_calibration_is_incomplete(tmp_path):
    text = _summary(_copy_run(tmp_path, tuple(n for n in SET_NAMES if not n.startswith("calib"))))
    for die in ("tt | 0xD4", "ff | 0xC0", "ss | 0xE9"):
        assert _row(text, f"| {die} |").endswith("| **incomplete** |")


def test_an_extended_sweep_keeps_the_first_bracket(tmp_path):
    run = _copy_run(tmp_path)
    first, ext = run / "calib-sweep", run / "calib-sweep-2"
    shutil.copytree(first, ext)
    for d, keep in ((first, lambda c: c != 0xEC), (ext, lambda c: c == 0xEC)):
        path = d / "art" / "request_calib" / "report.json"
        rep = json.loads(path.read_text())
        rep["corners"] = [c for c in rep["corners"] if keep(c["params"]["code"])]
        if d == ext:   # a second job under a generator --tag that has an underscore
            rep["environment"]["remote"]["job_id"] = "klt-sim-extension"
        path.write_text(json.dumps(rep))
    (ext / "art" / "request_calib").rename(ext / "art" / "request_scan_ext")
    (ext / "request_calib.json").rename(ext / "request_scan_ext.json")
    text = _summary(run)
    tt = _row(text, "| tt | 0xA9")
    assert "0xD4 47.940 (-0.12 %) -> 0xD5 48.764 (+1.59 %)" in tt and "0xEC 62.843" in tt
    assert "klt-sim-extension" in text


def test_sweep_rejects_codes_outside_eight_bits(tmp_path):
    out = tmp_path / "sweep"
    r = _run(Path("sim/row4-hres/gen_calib_sweep.py"), "--dut", str(DECK), "--out", str(out), "--codes", "0,255,256")
    assert r.returncode != 0 and not out.exists()


def test_tables_calib_renders_reports_without_requests(tmp_path):
    run = _copy_run(tmp_path, ("calib",))
    for p in (run / "calib").glob("request_*.json"):
        if p.stem != "request_ff_cAC":
            p.unlink()
    r = _run(Path("sim/row4-layout-gap/tables.py"), "calib", str(run / "calib"))
    assert r.returncode == 0, r.stderr
    for p in (run / "calib").glob("request_*.json"):
        p.unlink()
    r = _run(Path("sim/row4-layout-gap/tables.py"), "calib", str(run / "calib"))
    assert r.returncode == 0, r.stderr
    assert "**0xAC 48.677 MHz**" in (run / "calib" / "table.md").read_text()
