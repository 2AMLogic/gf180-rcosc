# Guard scratch-protection regression suite

Offline regression coverage for the two scratch-work safety decisions of the
installed destructive-command guard (issue #150). This suite is repo-owned
(pinned in `.loom/resync-ignore`); it exercises the guard as installed in
this repository and changes no guard behavior.

## What it covers

| Case | Expected decision | Reason must name |
|---|---|---|
| `rm -rf "$UNKNOWN_RESULTS_ROOT/sim/iq/results"` | `deny` through Claude; known gap (allow) through the shared dispatcher, Codex and Antigravity | the protected `sim/` path |
| Other recursive removals of a variable-rooted `sim/` path through the Claude hook | `deny` | the variable-rooted `sim/` path |
| Routine cleanup with `rm -f "$f"`, under `$TMPDIR`, or after successful temporary directory creation | allow | — |
| Quoted examples, comments and heredoc bodies that mention a removal | allow | — |
| `git stash -q` from a linked managed `issue-N` worktree (two `.loom-managed` worktrees active, real `worktree.sh` at the main checkout) | `deny` (`stash-scope:worktree-create`), also through the shared dispatcher, Codex and Antigravity | the shared `refs/stash` stack and `worktree.sh stash-push <N>` |
| `git stash -q` with cwd = main checkout (control) | allow (create-side deny is worktree-only by design) | — |
| `git status --short` with cwd = managed worktree (control) | allow | — |

The suite checks the hook exit status, the Rust fallback tripwire and the
before/after digest of fixture files, worktrees, sentinels and `refs/stash`.
The canary under the removal target must survive every invocation. Claude and
Codex denials use PreToolUse JSON. Antigravity returns a JSON `decision`.

## Guard engine and configuration

The default engine is the Rust guard (`loom-daemon guard bash`). It runs both
broad rules in `log` mode unless the repo raises them. `.loom/config.json`
raises only the stash rule:

```json
"guards": {
  "modes": {
    "stash-scope:worktree-create": "deny"
  }
}
```

`rm-scope-unresolved-var` stays in `log` mode: it can only be raised as a whole,
and in `deny` it blocks routine cleanup. The `rm` case is denied by the
repo-owned `.claude/hooks/guard-scratch-rm.sh`, registered in
`.claude/settings.json`. It reads command text and catches an accident, not an
evasion: `find -exec rm`, `xargs rm`, `bash -c`, backticks, heredoc bodies and
variable-rooted paths that do not name `sim/` are not denied by it. It does not
follow `cd` either: `cd "$ROOT" && rm -rf sim/iq` and
`cd "$ROOT/sim" && rm -rf iq` are both allowed.

The Claude hook allows `D=$(mktemp -d) && rm -rf "$D/sim"` because the
cleanup depends on successful directory creation. It recognizes a standalone
`mktemp -d` or `mktemp --directory` assignment, optionally with a simple
absolute template. A reassignment or the end of the `&&` chain clears that
evidence. After a semicolon or an ordinary newline, cleanup could run with
an empty root if creation failed. A later independent chain can establish its
own temporary directory, including after a completed conditional.

The hook checks the arguments to `rm` separately from redirections. Appending
diagnostics with `2>>"$ROOT/sim/iq/cleanup.log"` leaves the log out of the
removal targets. Printing the name with `printf 'D=%s\n' "$D"` preserves the
temporary directory assignment. Writing to `D` with `printf -v D` or `%n`
clears it.

The hook matches an ordinary heredoc delimiter against the entire line.
For `<<-` it removes leading tabs from the line before matching the delimiter.

**Known gap: shared guard path** ([2AMLogic/loom#18087](https://github.com/2AMLogic/loom/issues/18087)).
The Claude hook denies the deletion. The shared dispatcher and the Codex and
Antigravity bridges allow it. Loom exposes only whole-rule modes in the
dispatcher, and raising `rm-scope-unresolved-var` to `deny` also blocks routine
cleanup. The suite calls each installed entry point with its native event,
prints each such allow as `KNOWN GAP` and counts it apart from the assertions,
so it does not fail the run. An error or unreadable output there still fails.
Once the shared path denies the deletion, the same cases are asserted as
passes. The acceptance criterion of #710 for the `rm` case is deferred to the
issue above.

The fixture commits the repo's own config, settings and hook, so removing the
stash entry, the hook or its registration fails the suite.

Both protections come from the checkout in use: a worktree on a branch that
predates this change is **not** protected until it contains it. `pr-<N>`
worktrees are not covered by the stash deny.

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
Exit status: `0` all assertions pass (known gaps may be listed), `1` any
assertion failed or a prerequisite was missing.

## Prerequisites

- `bash`, `git`, `jq`, and coreutils `mktemp`, `find`, `sort`, `sha256sum` on
  `PATH`.
- A `loom-daemon` that provides `guard bash`, on `PATH` or named by
  `LOOM_DAEMON_SELF_BIN`. Without it the suite fails.
- From this checkout, the Loom config, destructive dispatcher, workflow guard,
  Codex and Antigravity bridges, `.loom/scripts/worktree.sh`, `.loom/scripts/lib/`,
  `.claude/settings.json` and `.claude/hooks/guard-scratch-rm.sh`.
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
