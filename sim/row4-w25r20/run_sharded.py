#!/usr/bin/env python3
"""Batch-fleet driver for this directory's sharded `klt sim` requests (issue #614).

Every SPICE unit is a `klt sim` batch submission (`--backend batch --wait-for-capacity 600`); this script never launches a
local solver loop. Each request's own `batch.max_units_per_job` / `batch.max_concurrent_jobs` shard it across fleet jobs, so
one 256-corner curve or one 500-die Monte Carlo leg is one submission. For a request `DIR/request.json` the report
(`--format json` on stdout) is saved as `DIR/report.json`, the collected trees under `DIR/art/`, and one line per finished
submission is appended to `DIR/ledger.jsonl` (exit code, job ids, report status, UTC time). klt also writes its own copy of
the report under `DIR/art/`; a byte-identical copy is removed there, so the run directory holds one report.

  python3 -I run_sharded.py REQUEST [REQUEST ...] [--workers N] [--resume]

Every request needs its own directory: `report.json`, `art/` and `ledger.jsonl` are written beside it, so two requests in one
directory are refused before anything is submitted.
`--workers` (default 2) bounds the client's concurrent `klt sim` processes; each holds its request's own job cap.
Without `--resume` a request whose `report.json` exists is refused (append-only). With `--resume` a request whose report
has status `pass` is skipped and any other is submitted again with `--resume`, which re-runs only its unfinished units.
Exit status: 0 when every request ended `pass`, else 1 (the failing tags are printed; nothing is re-run locally).
"""
import argparse
import json
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

WAIT_FOR_CAPACITY_S = 600


def status_of(report: Path) -> str | None:
    try:
        return str(json.loads(report.read_text()).get("status"))
    except (OSError, ValueError, AttributeError):
        return None


def run_one(req: Path, resume: bool, lock: threading.Lock) -> dict:
    d = req.parent
    report, ledger = d / "report.json", d / "ledger.jsonl"
    if report.exists() and not resume:
        return {"request": str(req), "skipped": "report exists (append-only; pass --resume to finish it)", "ok": False}
    if resume and status_of(report) == "pass":
        return {"request": str(req), "skipped": "already pass", "ok": True}
    cmd = ["klt", "sim", str(req), "--backend", "batch", "--wait-for-capacity", str(WAIT_FOR_CAPACITY_S),
           "--format", "json", "-o", str(d / "art")] + (["--resume"] if resume and (d / "art").exists() else [])
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.stdout.strip():
        report.write_text(p.stdout)
    dup = d / "art" / "report.json"  # klt's own copy of the same envelope; one report is kept beside the request
    if report.is_file() and dup.is_file() and dup.read_bytes() == report.read_bytes():
        dup.unlink()
    (d / f"stderr{'.resume' if resume else ''}.txt").write_text(p.stderr)
    rep = {}
    try:
        rep = json.loads(report.read_text()) if report.exists() else {}
    except ValueError:
        rep = {}
    remote = (rep.get("environment") or {}).get("remote") or {}
    row = {"request": req.name, "dir": d.name, "exit": p.returncode, "job_ids": remote.get("job_ids") or remote.get("job_id"),
           "status": rep.get("status"), "units": rep.get("corner_count", rep.get("unit_count")),
           "passed": rep.get("passed", rep.get("corner_count", 0) - rep.get("failed", 0) - rep.get("errored", 0)),
           "utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    with lock, ledger.open("a") as fh:
        fh.write(json.dumps(row) + "\n")
    return row | {"ok": p.returncode == 0 and row["status"] == "pass"}


def drive(reqs: list[Path], workers: int, resume: bool) -> list[dict]:
    lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(lambda r: run_one(r, resume, lock), reqs))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("requests", nargs="+", type=Path)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args(argv)
    if not 1 <= a.workers <= 4:
        sys.exit("run_sharded.py: --workers must be 1..4 (client-side politeness on a shared dispatch worker)")
    reqs = [r.resolve() for r in a.requests]
    if len({r.parent for r in reqs}) != len(reqs):
        sys.exit("run_sharded.py: every request needs its own directory (report.json, art/ and ledger.jsonl are written "
                 "beside the request); two requests share one")
    rows = drive([r.resolve() for r in a.requests], a.workers, a.resume)
    bad = [r for r in rows if not r.get("ok")]
    print(f"{len(rows) - len(bad)} of {len(rows)} request(s) pass"
          + ("" if not bad else "; not pass: " + ", ".join(str(r["request"]) + (f" (exit {r['exit']}, {r['status']})" if "exit" in r else f" ({r['skipped']})") for r in bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
