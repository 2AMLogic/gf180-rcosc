# Guard scratch-protection regression suite

Offline regression coverage for the two scratch-work safety decisions of the
installed destructive-command guard (issue #150). This suite is repo-owned
(pinned in `.loom/resync-ignore`); it exercises the guard as installed in
this repository and changes no guard behavior.

## What it covers

| Case | Expected decision | Reason must name |
|---|---|---|
| `rm -rf "$UNKNOWN_RESULTS_ROOT/sim/iq/results"` (unassigned variable at the path root) | `deny` (`rm-scope-unresolved-var`) | a target the guard cannot resolve |
| `git stash -q` from a linked managed `issue-N` worktree (two `.loom-managed` worktrees active, real `worktree.sh` at the main checkout) | `deny` (`stash-scope:worktree-create`) | the shared `refs/stash` stack and `worktree.sh stash-push <N>` |
| `git stash -q` with cwd = main checkout (control) | allow (create-side deny is worktree-only by design) | — |
| `git status --short` with cwd = managed worktree (control) | allow | — |

For every invocation the suite also asserts: exit status 0 (the hook must
never exit non-zero), the Rust engine made the decision, and — via a
before/after digest plus a canary file — that fixture files, worktree state,
sentinels, and `refs/stash` are unchanged and the JSON command was never
executed. Denials must be valid JSON with `hookEventName == "PreToolUse"`.

## Guard engine and configuration

The default engine is the Rust guard (`loom-daemon guard bash`). It runs both
rules in `log` mode unless the repo raises them, which `.loom/config.json`
does (issue #710):

```json
"guards": {
  "modes": {
    "rm-scope-unresolved-var": "deny",
    "stash-scope:worktree-create": "deny"
  }
}
```

The fixture commits the repo's own `.loom/config.json`, so removing either
entry fails the suite.

The guard reads the config of the checkout the command runs in. A worktree on
a branch that predates this setting is **not** protected until it contains the
change. `pr-<N>` worktrees are not covered by the stash deny.

**Proof of engine:** the fixture's `guard-destructive-generic.sh` is a
tripwire. The dispatcher reaches it only when `loom-daemon` did not decide, and
the suite then fails.

**Telemetry:** the earlier `LOOM_GUARD_DECISION_LOG_FILE` assertions (the
deny records and the "no new record" checks on the allow controls) were
dropped, because the Rust engine does not write that file. The deny reason
assertions and the tripwire replace them; the suite checks no telemetry.

## Run

```bash
bash .loom/scripts/tests/test-guard-scratch-protection.sh
```

Works from any directory (all paths resolve from the suite's own location).
Exit status: `0` all assertions pass, `1` any assertion failed or a
prerequisite was missing.

## Prerequisites

- `bash`, `git`, `jq`, and coreutils `mktemp`, `find`, `sort`, `sha256sum` on
  `PATH`.
- A `loom-daemon` that provides `guard bash`, on `PATH` or named by
  `LOOM_DAEMON_SELF_BIN`. Without it the suite fails.
- From THIS checkout: `.loom/config.json`, `.loom/hooks/guard-destructive.sh`,
  `.loom/scripts/worktree.sh`, `.loom/scripts/lib/`.
- No network, no PDK, no Python, no circuit simulation.

Missing tools or subject files abort the suite with a clear `ERROR:` message
and exit status 1.

## Fixture requirements and isolation

- Everything runs inside ONE disposable `mktemp -d` root whose paths
  deliberately contain spaces (`loom scratch guard.XXXXXX`), removed by an
  `EXIT`/`INT`/`TERM` trap on both success and failure. Nothing touches the
  live repository, its worktrees, or its `refs/stash`.
- The fixture is a throwaway git repo staging copies of the real installed
  `guard-destructive.sh` dispatcher, `.loom/config.json`, `.loom/scripts/lib/`,
  and `worktree.sh` (plus the tripwire above), with two linked
  `.loom/worktrees/issue-<N>` worktrees carrying `.loom-managed` sentinels
  and a tracked-but-uncommitted WIP file (so an actually-executed stash would
  be observable).
- The hook is invoked under `env -i`, so ambient agent-session toggles
  (`LOOM_FORCE_SCOPE`, `LOOM_GUARD_ENGINE`, …) cannot skew verdicts. Only
  `LOOM_DAEMON_SELF_BIN` is passed through.
- The command strings inside the JSON are never passed to a shell by this
  suite; the hook only inspects inert text.

## Declared prerequisite deviation (worktree.sh)

The guard's create-side deny only checks that a real
`.loom/scripts/worktree.sh` exists at the main checkout — it never executes
it. Running that helper's full CREATE path, however, additionally requires
forge (`gh`) access: without it the helper rolls the worktree
back after `git worktree add` (verified while building this suite; with
`LOOM_DEFAULT_BRANCH=main` preset it still fails at the claim/lease step).
Because this suite must run offline, it stages the real helper file and
builds the identical managed-worktree filesystem contract — linked worktree
plus `.loom-managed` sentinel in `write_loom_sentinel()`'s exact format —
with plain `git worktree add`. The Rust guard under test is never mocked or
modified.
