"""Offline regression tests for the row-5 screen and mirror-load mismatch generators (issue #581).

Verifies that importing gen_row5_mismatch does not mutate gen_screen.CODE or alter a subsequent default
gen_screen.bench(), that gen_screen.bench() / gen_screen.write_screen() accept an explicit trim code defaulting to
0x4E, and that both CLIs emit the full 185-file screen + mismatch suite with their calibrated trim codes."""
import importlib
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

HERE = Path(__file__).resolve().parent


@pytest.fixture
def gs(monkeypatch):
    # Other campaigns also have modules named gen_screen and variant.
    monkeypatch.syspath_prepend(str(HERE))
    with patch.dict(sys.modules):
        for name in ("gen_screen", "variant", "gen_row5_mismatch"):
            sys.modules.pop(name, None)
        yield importlib.import_module("gen_screen")


def test_importing_mismatch_generator_preserves_default_screen_bench(gs):
    code_before = gs.CODE
    bench_before = gs.bench("base", 3.3)
    assert code_before == 0x4E
    assert "* #321 row-5 screen base ff code 0x4E VDD=3.3" in bench_before
    assert "VT0 t0 0 DC 0" in bench_before

    importlib.import_module("gen_row5_mismatch")

    assert gs.CODE == 0x4E
    assert gs.bench("base", 3.3) == bench_before


def test_bench_accepts_explicit_code_without_mutating_default(gs):
    default_bench = gs.bench("base", 3.3)
    mismatch_bench = gs.bench("base", 3.3, 0x4F)
    mismatch_bench_kw = gs.bench("base", 3.3, code=0x4F)

    assert mismatch_bench == mismatch_bench_kw
    assert "* #321 row-5 screen base ff code 0x4F VDD=3.3" in mismatch_bench
    assert "VT0 t0 0 DC 3.3" in mismatch_bench
    assert gs.CODE == 0x4E
    assert gs.bench("base", 3.3) == default_bench


def test_write_screen_writes_dut_benches_and_requests_with_explicit_code(tmp_path, gs):
    duts = {"v1": "* dut v1\n", "v2": "* dut v2\n"}
    default_dir = tmp_path / "default"
    explicit_dir = tmp_path / "explicit"

    default_reqs = gs.write_screen(default_dir, duts)
    explicit_reqs = gs.write_screen(explicit_dir, duts, code=0x4F)

    assert [p.name for p in default_reqs] == [
        "request_v1_v33.json",
        "request_v1_v30.json",
        "request_v2_v33.json",
        "request_v2_v30.json",
    ]
    assert [p.name for p in explicit_reqs] == [p.name for p in default_reqs]
    assert gs.CODE == 0x4E

    for name, text in duts.items():
        assert (default_dir / f"dut_{name}.spice").read_text() == text
        assert (explicit_dir / f"dut_{name}.spice").read_text() == text
        assert (default_dir / f"tb_{name}_v33.spice").read_text() == gs.bench(name, 3.3)
        assert (explicit_dir / f"tb_{name}_v33.spice").read_text() == gs.bench(name, 3.3, 0x4F)
        assert (default_dir / f"tb_{name}_v30.spice").read_text() == gs.bench(name, 3.0)
        assert (explicit_dir / f"tb_{name}_v30.spice").read_text() == gs.bench(name, 3.0, 0x4F)
        assert (default_dir / f"request_{name}_v33.json").read_bytes() == (
            explicit_dir / f"request_{name}_v33.json"
        ).read_bytes()
        req30 = json.loads((explicit_dir / f"request_{name}_v30.json").read_text())
        assert req30["netlist"] == f"tb_{name}_v30.spice"
        assert req30["corners"]["temperature_c"] == [-40.0, 85.0]


@pytest.mark.parametrize(
    ("script", "extra_args", "expected_files", "expected_code", "expected_t0"),
    [
        ("gen_screen.py", [], 35, "0x4E", "VT0 t0 0 DC 0"),
        ("gen_screen.py", ["a"], 35, "0x4E", "VT0 t0 0 DC 0"),
        ("gen_screen.py", ["b"], 40, "0x4E", "VT0 t0 0 DC 0"),
        ("gen_screen.py", ["c"], 40, "0x4E", "VT0 t0 0 DC 0"),
        ("gen_screen.py", ["d"], 40, "0x4E", "VT0 t0 0 DC 0"),
        ("gen_row5_mismatch.py", [], 30, "0x4F", "VT0 t0 0 DC 3.3"),
    ],
)
def test_cli_file_counts_and_trim_codes(tmp_path, script, extra_args, expected_files, expected_code, expected_t0):
    out = tmp_path / "out"
    res = subprocess.run(
        [sys.executable, "-I", str(HERE / script), str(out), *extra_args],
        check=True,
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    files = sorted(out.iterdir())
    assert len(files) == expected_files
    benches_v33 = sorted(out.glob("tb_*_v33.spice"))
    assert len(benches_v33) == expected_files // 5
    for tb in benches_v33:
        text = tb.read_text()
        assert f"code {expected_code}" in text
        assert expected_t0 in text
