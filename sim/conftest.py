"""Shared offline guards for the sim/ pytest suites (issue #519).

One definition of "offline" for every suite that must not reach a simulator,
klt, the PDK or the cloud, in place of the `no_sim` fixture each suite used to
carry locally.  A test requests the guard it needs by name:

  no_sim         strict: subprocess.run and subprocess.Popen both raise
  no_run         strict: subprocess.run raises, Popen is left unguarded
  git_only       only `git <any subcommand>` may run
  read_only_git  only `git ls-files|log|rev-parse` may run; the fixture value
                 is the list of commands it let through

Nothing here is autouse, so a test that legitimately shells out (the analyze.py
CLI tests) runs unguarded unless it asks for a guard.  Each named guard keeps
the strictness of the local copy it replaces.

Run:  python3 -I -m pytest -p no:cacheprovider sim/<suite>
"""
import subprocess

import pytest

READ_ONLY_GIT = ("ls-files", "log", "rev-parse")


def _refuse(cmd, *a, **k):
    raise AssertionError(f"offline test must not run subprocesses: {cmd}")


def _git_guard(allowed):
    """A subprocess.run stand-in: `git <sub>` passes when `sub` is in `allowed`
    (any subcommand when None) and everything else raises.  Returns the stand-in
    and the list it records every call in."""
    real = subprocess.run
    calls = []

    def guard(cmd, *a, **k):
        calls.append(cmd)
        if not (isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "git"):
            raise AssertionError(f"offline test must not run subprocesses: {cmd}")
        if allowed is not None and cmd[1] not in allowed:
            raise AssertionError(f"offline test must not run subprocesses: {cmd}")
        return real(cmd, *a, **k)
    return guard, calls


@pytest.fixture
def no_run(monkeypatch):
    """Strict guard: any subprocess.run raises.  Popen is left unguarded."""
    monkeypatch.setattr(subprocess, "run", _refuse)


@pytest.fixture
def no_sim(no_run, monkeypatch):
    """Strict guard: no subprocess of any kind may be spawned (no_run, plus Popen)."""
    monkeypatch.setattr(subprocess, "Popen", _refuse)


@pytest.fixture
def git_only(monkeypatch):
    """Only `git` may be spawned, with any subcommand."""
    guard, calls = _git_guard(None)
    monkeypatch.setattr(subprocess, "run", guard)
    return calls


@pytest.fixture
def read_only_git(monkeypatch):
    """Only read-only `git` may be spawned; the fixture value lists every
    command it let through."""
    guard, calls = _git_guard(READ_ONLY_GIT)
    monkeypatch.setattr(subprocess, "run", guard)
    return calls
