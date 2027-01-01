#!/usr/bin/env bash
# test-guard-scratch-protection.sh — offline regression suite for the two
# scratch-work safety decisions in the installed destructive-command guard
# (issue #150):
#
#   1. A recursive removal of a variable-rooted path into sim/
#      (`rm -rf "$UNKNOWN_RESULTS_ROOT/sim/iq/results"`) must be DENIED by the
#      repo-owned .claude/hooks/guard-scratch-rm.sh. Routine cleanup
#      (`rm -f "$f"`, removals under $TMPDIR or a `mktemp -d` directory) must
#      stay ALLOWED.
#   2. stash-scope:worktree-create: a raw stash CREATE (`git stash -q`) issued
#      from a linked managed `issue-N` worktree — with the `.loom-managed`
#      sentinel present, a real `worktree.sh` at the main checkout, and two or
#      more managed worktrees active — must be DENIED, because `refs/stash` is
#      a single stack shared across every linked worktree of the repo.
#
# The default guard engine is the Rust guard (`loom-daemon guard bash`), which
# runs both broad rules in `log` mode unless the repo raises them with
# `guards.modes` in `.loom/config.json`. The repo raises only the stash rule:
# `rm-scope-unresolved-var` in `deny` also blocks routine cleanup, so case 1
# has its own narrow hook (issue #710). The fixture COMMITS this repo's own
# config, settings and hook, so removing any of them fails the suite.
#
# The Claude cases cover the dispatcher plus the registered scratch hook.
# The shared-path cases call the dispatcher and each runtime bridge directly,
# using their native events. Those paths do not enforce case 1: an allow there
# is printed as a KNOWN GAP and counted apart from the assertions, so it does
# not fail the run. The stash deny through the same paths is asserted, so a
# caller that allows everything still fails. To prove the Rust engine made the dispatcher's
# decision, the fixture's bash guard is replaced by
# a tripwire: the dispatcher reaches it only when loom-daemon did not decide,
# and the suite then fails.
#
# The command inside the JSON is NEVER executed anywhere: the hook only
# inspects inert command text, and this suite never passes it to a shell. A
# canary file and before/after fixture-state digests prove non-execution and
# state preservation on every invocation, and a read-only allow control plus a
# main-checkout create control prove the denials are scoped (an always-deny
# hook cannot pass this suite).
#
# Everything runs inside ONE disposable mktemp fixture (paths deliberately
# contain spaces) — a throwaway git repo with two linked managed worktrees —
# so the live repository, its refs/stash, and the fixture's own refs/stash
# are never touched. The hook runs under `env -i` so ambient agent-session
# toggles (LOOM_FORCE_SCOPE, LOOM_GUARD_ENGINE, …) cannot skew the verdicts;
# only LOOM_DAEMON_SELF_BIN (which binary to ask) is passed through.
#
# Fixture note: the real worktree.sh's full CREATE path additionally needs
# forge (gh) access and rolls back without it, so this offline suite stages
# the real helper file (the guard only checks it exists) and builds the same
# managed-worktree filesystem contract — linked worktree plus `.loom-managed`
# sentinel in write_loom_sentinel()'s exact format — with plain
# `git worktree add`. See README-guard-scratch-protection.md.
#
# Usage (from any directory):
#   bash .loom/scripts/tests/test-guard-scratch-protection.sh
#
# Prerequisites: bash, git, jq, coreutils (mktemp, find, sort, sha256sum), and
# a loom-daemon that provides `guard bash` (on PATH, or named by
# LOOM_DAEMON_SELF_BIN). No network, no PDK, no Python.

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SUITE_REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

GUARD_DISPATCHER="$SUITE_REPO_ROOT/.loom/hooks/guard-destructive.sh"
WORKTREE_HELPER="$SUITE_REPO_ROOT/.loom/scripts/worktree.sh"
REPO_CONFIG="$SUITE_REPO_ROOT/.loom/config.json"
SETTINGS="$SUITE_REPO_ROOT/.claude/settings.json"
SCRATCH_HOOK="$SUITE_REPO_ROOT/.claude/hooks/guard-scratch-rm.sh"
DAEMON_BIN="${LOOM_DAEMON_SELF_BIN:-loom-daemon}"

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

TESTS_RUN=0
TESTS_PASSED=0
TESTS_FAILED=0
KNOWN_GAPS=0
GAP_ISSUE='https://github.com/2AMLogic/loom/issues/18087'

pass() {
    TESTS_RUN=$((TESTS_RUN + 1))
    TESTS_PASSED=$((TESTS_PASSED + 1))
    echo -e "  ${GREEN}PASS${NC}: $1"
}

fail() {
    TESTS_RUN=$((TESTS_RUN + 1))
    TESTS_FAILED=$((TESTS_FAILED + 1))
    echo -e "  ${RED}FAIL${NC}: $1"
    [[ -n "${2:-}" ]] && echo "$2" | sed 's/^/      /'
}

assert_eq() {
    local expected="$1" actual="$2" msg="$3"
    if [[ "$expected" == "$actual" ]]; then
        pass "$msg"
    else
        fail "$msg" "expected: [$expected]
      actual: [$actual]"
    fi
}

assert_contains() {
    local haystack="$1" needle="$2" msg="$3"
    if [[ "$haystack" == *"$needle"* ]]; then
        pass "$msg"
    else
        fail "$msg" "expected to find: [$needle]
      in: [${haystack:0:300}…]"
    fi
}

# ---------------------------------------------------------------------------
# Prerequisites — fail clearly (nonzero) when anything is unavailable.
# ---------------------------------------------------------------------------
for _tool in jq git mktemp find sort sha256sum; do
    if ! command -v "$_tool" &>/dev/null; then
        echo "ERROR: required tool '$_tool' not found in PATH — cannot run this suite" >&2
        exit 1
    fi
done

for _subj in "$GUARD_DISPATCHER" "$WORKTREE_HELPER" "$REPO_CONFIG" "$SETTINGS" "$SCRATCH_HOOK"; do
    if [[ ! -f "$_subj" ]]; then
        echo "ERROR: subject file $_subj not found — run this suite from a Loom-managed checkout of the repository" >&2
        exit 1
    fi
done

if ! command -v "$DAEMON_BIN" &>/dev/null; then
    echo "ERROR: loom-daemon ('$DAEMON_BIN') not found — the guard under test is its 'guard bash' engine, so this suite cannot run without it" >&2
    exit 1
fi

# ---------------------------------------------------------------------------
# Fixture: one disposable root whose paths contain spaces (AC: the suite must
# resolve paths from its own location and inside JSON cwd correctly even with
# spaces). Removed by trap on success AND failure.
# ---------------------------------------------------------------------------
FIXTURE_ROOT=""
cleanup() {
    if [[ -n "$FIXTURE_ROOT" && -d "$FIXTURE_ROOT" ]]; then
        rm -rf -- "$FIXTURE_ROOT"
    fi
}
trap cleanup EXIT INT TERM

FIXTURE_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/loom scratch guard.XXXXXX")"
MAIN="$FIXTURE_ROOT/main repo"
CANARY="$FIXTURE_ROOT/canary root"
RUN_DIR="$FIXTURE_ROOT/.run"
FALLBACK_MARKER="$RUN_DIR/bash-guard-ran"
WT1="$MAIN/.loom/worktrees/issue-4211"
WT2="$MAIN/.loom/worktrees/issue-4212"

# The rm command under test references $UNKNOWN_RESULTS_ROOT. It is assigned
# ONLY here, in the suite's own shell, pointing at the canary: the hook
# process itself runs under `env -i` and never sees the assignment (it only
# parses the inert command text), but if anything ever EXECUTED the JSON
# command through this shell the canary would vanish and the suite would
# fail loudly.
export UNKNOWN_RESULTS_ROOT="$CANARY"

# Write the `.loom-managed` sentinel in write_loom_sentinel()'s exact format
# (scripts/worktree.sh) so the fixture worktrees carry the same marker the
# real helper leaves.
write_sentinel() {
    local wt="$1" issue="$2"
    local branch="feature/issue-$issue"
    cat > "$wt/.loom-managed" <<EOF
# Loom-managed worktree marker
# Created by .loom/scripts/worktree.sh
# Issue: $issue
# Branch: $branch
# Removing this file makes Loom treat the worktree as user-owned and refuse
# to clean it up automatically.
EOF
}

build_fixture() {
    mkdir -p "$MAIN/.loom/hooks" "$MAIN/.loom/scripts" "$RUN_DIR" "$CANARY/sim/iq/results"

    cp "$GUARD_DISPATCHER" "$MAIN/.loom/hooks/guard-destructive.sh"
    local hook
    for hook in guard-codex-bridge.sh guard-agy-bridge.sh guard-loom-workflow.sh; do
        cp "$SUITE_REPO_ROOT/.loom/hooks/$hook" "$MAIN/.loom/hooks/" || exit 1
    done
    # Tripwire in place of the bash guard: it records that the Rust engine did
    # not decide, and emits no decision.
    printf '#!/usr/bin/env bash\n: > %q\n' "$FALLBACK_MARKER" \
        > "$MAIN/.loom/hooks/guard-destructive-generic.sh"
    cp "$REPO_CONFIG" "$MAIN/.loom/config.json"
    cp -R "$SUITE_REPO_ROOT/.loom/scripts/lib" "$MAIN/.loom/scripts/lib"
    cp "$WORKTREE_HELPER" "$MAIN/.loom/scripts/worktree.sh"
    chmod +x "$MAIN/.loom/hooks/guard-destructive.sh" \
             "$MAIN/.loom/hooks/guard-destructive-generic.sh" \
             "$MAIN/.loom/scripts/worktree.sh"

    mkdir -p "$MAIN/.claude/hooks"
    cp "$SETTINGS" "$MAIN/.claude/settings.json"
    cp "$SCRATCH_HOOK" "$MAIN/.claude/hooks/guard-scratch-rm.sh"

    git -c init.defaultBranch=main init -q "$MAIN"
    git -C "$MAIN" config user.email "guard-scratch-test@example.invalid"
    git -C "$MAIN" config user.name "Guard Scratch Test"
    echo "seed" > "$MAIN/README.md"
    # Committed, not only copied: the guard reads the config of the checkout
    # the command runs in, so the linked worktrees need their own copy.
    git -C "$MAIN" add README.md .loom/config.json .claude
    git -C "$MAIN" commit -qm "seed"

    mkdir -p "$MAIN/.loom/worktrees"
    git -C "$MAIN" worktree add -q -b feature/issue-4211 "$WT1"
    git -C "$MAIN" worktree add -q -b feature/issue-4212 "$WT2"
    write_sentinel "$WT1" 4211
    write_sentinel "$WT2" 4212

    # Tracked-but-uncommitted WIP inside worktree 4211: if the denied
    # `git stash -q` were ever executed, this modification would disappear
    # from the worktree and a refs/stash entry would appear — both caught
    # by the state digest below.
    echo "wip for stash fixture" >> "$WT1/README.md"

    # Canary the rm command would delete if anything executed it.
    echo "keepme" > "$CANARY/sim/iq/results/keepme"
}

# Deterministic digest of everything the hook invocations must leave
# untouched: porcelain + stash lists + worktree registry + refs/stash
# presence in the main checkout and both worktrees, plus content hashes of
# every fixture file outside the hook's .loom/logs spillover dir and the
# run-capture dir.
fixture_state() {
    {
        git -C "$MAIN" status --porcelain
        git -C "$MAIN" stash list
        git -C "$MAIN" worktree list --porcelain
        if git -C "$MAIN" rev-parse -q --verify refs/stash >/dev/null 2>&1; then
            echo "REFS_STASH_PRESENT"
        else
            echo "NO_REFS_STASH"
        fi
        local wt
        for wt in "$WT1" "$WT2"; do
            [[ -d "$wt" ]] || continue
            git -C "$wt" status --porcelain
            git -C "$wt" stash list
        done
        ( cd "$MAIN" && find . -type f ! -path './.loom/logs/*' -print0 | sort -z | xargs -0 sha256sum )
        find "$CANARY" -type f -print0 | sort -z | xargs -0 sha256sum
    } | sha256sum | cut -d' ' -f1
}

# ---------------------------------------------------------------------------
# Hook runner: feeds `{tool_name:"Bash",tool_input:{command:…},cwd:…}` JSON
# to the staged REAL dispatcher. `env -i` isolates the hook from every
# ambient LOOM_* toggle of the invoking session.
# ---------------------------------------------------------------------------
HOOK_RC=0
HOOK_STDOUT=""
STATE_BEFORE=""
STATE_AFTER=""

# The scratch hook runs exactly as .claude/settings.json registers it. An
# unregistered hook runs nothing, so the deny cases fail.
run_scratch_hook() {
    local cwd="$1" payload="$2" registered
    registered=$(jq -r '.hooks.PreToolUse[] | select(.matcher == "Bash") | .hooks[].command
        | select(contains("guard-scratch-rm.sh"))' "$cwd/.claude/settings.json")
    [[ -n "$registered" ]] || return 0
    env -i PATH="$PATH" HOME="${HOME:-/tmp}" CLAUDE_PROJECT_DIR="$cwd" \
        bash -c "$registered" <<<"$payload" > "$RUN_DIR/hook.stdout" 2> "$RUN_DIR/hook.stderr"
    HOOK_RC=$?
    HOOK_STDOUT=$(cat "$RUN_DIR/hook.stdout")
}

run_hook() {
    local cwd="$1" cmd="$2" entry=${3:-claude} schema payload
    local -a runner
    case $entry in
        claude|dispatcher)
            runner=("$MAIN/.loom/hooks/guard-destructive.sh")
            schema='{hook_event_name:"PreToolUse",tool_name:"Bash",tool_input:{command:$cmd},cwd:$cwd}'
            ;;
        codex)
            runner=("$MAIN/.loom/hooks/guard-codex-bridge.sh" --project-root "$MAIN")
            schema='{hook_event_name:"PreToolUse",tool_name:"exec_command",tool_input:{cmd:$cmd},
                cwd:$cwd,session_id:"11111111-2222-3333-4444-555555555555",turn_id:"turn-1",
                tool_use_id:"call-1",transcript_path:null,model:"gpt-5-codex",
                permission_mode:"default",agent_id:"agent-1",agent_type:"primary"}'
            ;;
        antigravity)
            runner=("$MAIN/.loom/hooks/guard-agy-bridge.sh" --project-root "$MAIN")
            schema='{hookEventName:"PreToolUse",cwd:$cwd,conversationId:"conv-1",continuationActive:false,
                toolCall:{id:"tc-1",name:"run_command",args:{CommandLine:$cmd}}}'
            ;;
    esac
    payload=$(jq -cn --arg cmd "$cmd" --arg cwd "$cwd" "$schema") || exit 1
    STATE_BEFORE=$(fixture_state)
    (cd "$cwd" && env -i PATH="$PATH" HOME="${HOME:-/tmp}" LOOM_DAEMON_SELF_BIN="$DAEMON_BIN" \
        bash "${runner[@]}" <<<"$payload") > "$RUN_DIR/hook.stdout" 2> "$RUN_DIR/hook.stderr"
    HOOK_RC=$?
    HOOK_STDOUT=$(cat "$RUN_DIR/hook.stdout")
    if [[ $entry == claude && -z "$HOOK_STDOUT" && $HOOK_RC == 0 ]]; then
        run_scratch_hook "$cwd" "$payload"
    fi
    STATE_AFTER=$(fixture_state)
}

assert_state_unchanged() {
    local label="$1"
    assert_eq "$STATE_BEFORE" "$STATE_AFTER" "fixture state unchanged across: $label"
}

# The tripwire bash guard must not have run for the last invocation.
assert_rust_decided() {
    local label="$1"
    if [[ -e "$FALLBACK_MARKER" ]]; then
        fail "$label: the Rust engine decided" "the dispatcher fell back to the bash guard: '$DAEMON_BIN guard bash' did not reach a decision"
        rm -f -- "$FALLBACK_MARKER"
    else
        pass "$label: the Rust engine decided"
    fi
}

assert_deny_schema() {
    local label="$1"
    if [[ -z "$HOOK_STDOUT" ]]; then
        fail "$label: hook produced no stdout" ""
        return 1
    fi
    if ! printf '%s' "$HOOK_STDOUT" | jq -e . >/dev/null 2>&1; then
        fail "$label: stdout is not valid JSON" "$HOOK_STDOUT"
        return 1
    fi
    pass "$label: stdout is valid JSON"
    local field
    field=$(printf '%s' "$HOOK_STDOUT" | jq -r '.hookSpecificOutput.hookEventName // ""')
    assert_eq "PreToolUse" "$field" "$label: hookEventName is PreToolUse"
    field=$(printf '%s' "$HOOK_STDOUT" | jq -r '.hookSpecificOutput.permissionDecision // ""')
    assert_eq "deny" "$field" "$label: permissionDecision is deny"
    return 0
}

# ===========================================================================
echo "== Building disposable fixture (spaces in paths) =="
build_fixture
if [[ ! -f "$WT1/.loom-managed" || ! -f "$WT2/.loom-managed" ]]; then
    echo "ERROR: fixture worktrees or sentinels missing — cannot continue" >&2
    exit 1
fi
echo "Fixture ready: $FIXTURE_ROOT"
echo ""

# ---------------------------------------------------------------------------
echo "== Test 1: recursive removal of a variable-rooted sim/ path is denied =="
SIM_REMOVAL='rm -rf "$UNKNOWN_RESULTS_ROOT/sim/iq/results"'
run_hook "$MAIN" "$SIM_REMOVAL"
assert_eq "0" "$HOOK_RC" "rm deny: hook exits 0 (never non-zero)"
if assert_deny_schema "rm deny"; then
    REASON=$(printf '%s' "$HOOK_STDOUT" | jq -r '.hookSpecificOutput.permissionDecisionReason')
    assert_contains "$REASON" "recursive rm of the variable-rooted sim/ path" \
        "rm deny: reason names the unresolved-target cause"
fi
if [[ -f "$CANARY/sim/iq/results/keepme" ]]; then
    pass "rm deny: canary file intact — JSON command was never executed"
else
    fail "rm deny: canary file intact — JSON command was never executed" "canary vanished: something executed the command"
fi
assert_rust_decided "rm deny"
assert_state_unchanged "rm deny"
echo ""

# ---------------------------------------------------------------------------
echo "== Test 2: raw stash create from linked managed worktree is denied (stash-scope:worktree-create) =="
run_hook "$WT1" 'git stash -q'
assert_eq "0" "$HOOK_RC" "stash deny: hook exits 0 (never non-zero)"
if assert_deny_schema "stash deny"; then
    REASON=$(printf '%s' "$HOOK_STDOUT" | jq -r '.hookSpecificOutput.permissionDecisionReason')
    assert_contains "$REASON" "refs/stash" \
        "stash deny: reason names the shared refs/stash stack"
    assert_contains "$REASON" "worktree.sh stash-push <N>" \
        "stash deny: reason redirects to the per-issue worktree.sh replacement"
fi
if git -C "$MAIN" rev-parse -q --verify refs/stash >/dev/null 2>&1; then
    fail "stash deny: refs/stash still absent" "a stash entry was created"
else
    pass "stash deny: refs/stash still absent"
fi
if git -C "$WT1" diff --quiet 2>/dev/null; then
    fail "stash deny: WIP still present in worktree" "the tracked WIP modification vanished (stash was executed?)"
else
    pass "stash deny: WIP still present in worktree"
fi
assert_rust_decided "stash deny"
assert_state_unchanged "stash deny"
echo ""

# ---------------------------------------------------------------------------
echo "== Test 3: main-checkout stash create stays allowed (deny is worktree-scoped) =="
run_hook "$MAIN" 'git stash -q'
assert_eq "0" "$HOOK_RC" "main-checkout control: hook exits 0"
if [[ -z "$HOOK_STDOUT" ]]; then
    pass "main-checkout control: no decision emitted (allow)"
elif printf '%s' "$HOOK_STDOUT" | jq -e '.hookSpecificOutput.permissionDecision == "deny"' >/dev/null 2>&1; then
    fail "main-checkout control: no decision emitted (allow)" "got a deny: $HOOK_STDOUT"
else
    pass "main-checkout control: no decision emitted (allow)"
fi
if git -C "$MAIN" rev-parse -q --verify refs/stash >/dev/null 2>&1; then
    fail "main-checkout control: refs/stash still absent" "a stash entry was created"
else
    pass "main-checkout control: refs/stash still absent"
fi
assert_rust_decided "main-checkout control"
assert_state_unchanged "main-checkout control"
echo ""

# ---------------------------------------------------------------------------
echo "== Test 4: read-only allow control (an always-deny hook cannot pass) =="
run_hook "$WT1" 'git status --short'
assert_eq "0" "$HOOK_RC" "allow control: hook exits 0"
if [[ -z "$HOOK_STDOUT" ]]; then
    pass "allow control: silent allow for read-only command"
else
    if printf '%s' "$HOOK_STDOUT" | jq -e '.hookSpecificOutput.permissionDecision == "deny"' >/dev/null 2>&1; then
        fail "allow control: silent allow for read-only command" "$HOOK_STDOUT"
    else
        pass "allow control: silent allow for read-only command"
    fi
fi
assert_rust_decided "allow control"
assert_state_unchanged "allow control"
echo ""

# ---------------------------------------------------------------------------
echo "== Test 5: other spellings of the sim/ removal are denied =="
# Inert data: these strings are only ever passed to the hooks as JSON.
printf -v MISSING_PARENT_ASSIGNMENT 'TMPDIR=%q; D=$(mktemp -d)' "$FIXTURE_ROOT/missing"
DENIED_COMMANDS=(
    'rm -r "$WORKTREE_ABS/sim/iq/corners"'
    'rm -rf "$ROOT/sim/iq/results" 2>>"$TMPDIR/cleanup.log"'
    'rm 2>&1 -rf "$ROOT/sim"'
    'rm -fR ${ROOT}/sim'
    'cd /tmp && rm --recursive --force "$ROOT"/sim/iq/results'
    'for c in a b; do rm -rf "$ROOT/sim/$c"; done'
    'x=$(rm -rf "$ROOT/sim")'
    $'echo ok # note\nrm -rf "$ROOT/sim"'
    $'cat <<EOF\nnotes\nEOF\nrm -rf "$ROOT/sim"'
    # A following cleanup can run on an empty root when mktemp fails.
    'D="$(mktemp -d)"; rm -rf "$D/sim/iq"'
    $'D=$(mktemp -d)\ncp -r x "$D"\nrm -rf "$D/sim"'
    "$MISSING_PARENT_ASSIGNMENT;"' rm -rf "$D/sim"'
    'D=$(mktemp -d) || rm -rf "$D/sim"'
    # Reassigning a variable also invalidates a successful directory creation.
    'rm -rf "$D/sim"; D=$(mktemp -d)'
    'D=$(mktemp -d) && D=$ROOT && rm -rf "$D/sim"'
    'D=$(mktemp -d) && export D="$ROOT" && rm -rf "$D/sim"'
    'D=$(mktemp -d) && read -r D && rm -rf "$D/sim"'
    'D=$(mktemp -d) && printf -v D "%s" "$ROOT" && rm -rf "$D/sim"'
    'D=$(mktemp -d) && printf -vD "%s" "$ROOT" && rm -rf "$D/sim"'
    'D=$(mktemp -d) && printf "%n" D && rm -rf "$D/sim"'
    'D=$(mktemp -d) rm -rf "$D/sim"'
    'false && D=$(mktemp -d); rm -rf "$D/sim"'
    'true || D=$(mktemp -d); rm -rf "$D/sim"'
    'if false; then :; D=$(mktemp -d); fi; rm -rf "$D/sim"'
    '(D=$(mktemp -d)); rm -rf "$D/sim"'
    $'# D=$(mktemp -d)\nrm -rf "$D/sim"'
    'echo "D=$(mktemp -d)"; rm -rf "$D/sim"'
    'TMPDIR=$ROOT; rm -rf "$TMPDIR/sim"'
    $'cat <<-\'END EXAMPLE\'\n\tEND EXAMPLE\nrm -rf "$ROOT/sim"'
)
for command in "${DENIED_COMMANDS[@]}"; do
    run_hook "$WT1" "$command"
    decision=$(jq -er '.hookSpecificOutput | select(.hookEventName == "PreToolUse") | .permissionDecision' \
        <<<"$HOOK_STDOUT") || decision=invalid
    assert_eq "0:deny" "$HOOK_RC:$decision" \
        "denied: $command"
    assert_rust_decided "denied: $command"
    assert_state_unchanged "denied: $command"
done
echo ""

# ---------------------------------------------------------------------------
echo "== Test 6: routine cleanup stays allowed =="
REDIRECTED_CLEANUP='rm -rf "$TMPDIR/x" 2>>"$ROOT/sim/iq/cleanup.log"'
LOGGED_CLEANUP="D=\$(mktemp -d) && printf 'D=%s\\n' \"\$D\" && rm -rf \"\$D/sim\""
ALLOWED_COMMANDS=(
    'rm -f "$f"'
    'rm -rf "$TMPDIR/x"'
    "$REDIRECTED_CLEANUP"
    'rm -rf "$TMPDIR/x" &>> "$ROOT/sim/iq/cleanup.log"'
    'rm -rf "$TMPDIR/x" <"$ROOT/sim/input"'
    'rm -rf "$TMPDIR/x" <<< "$ROOT/sim/input"'
    'rm -rf "$TMPDIR/sim"'
    'rm -rf "${TMPDIR:-/tmp}/sim"'
    'rm -f "${TMPDIR:-/tmp}/x"'
    'D=$(mktemp -d); rm -rf "$D/x"'
    'D="$(mktemp -d)" && rm -rf "$D/sim/iq"'
    "$LOGGED_CLEANUP"
    'D=$(mktemp -d) && printf -v log "D=%s" "$D" && rm -rf "$D/sim"'
    'D=$(mktemp -d) && printf "%%n %s" D && rm -rf "$D/sim"'
    'D=$(mktemp -d "/tmp/scratch test.XXXXXX") && rm -rf "$D/sim"'
    "$MISSING_PARENT_ASSIGNMENT && "'rm -rf "$D/sim"'
    'tmp=$(mktemp); rm -f "$tmp"'
    'for f in /tmp/a*; do rm -f "$f"; done'
    'rm -rf "$BUILD_DIR"'
    'rm -f "$ROOT/sim/iq/scratch.log"'
    'mkdir -p out && D=$(mktemp -d) && rm -rf "$D/sim"'
    $'D=$(mktemp -d) &&\ncp -r x "$D" &&\nrm -rf "$D/sim"'
    'if test -d .; then :; fi; D=$(mktemp -d) && rm -rf "$D/sim"'
    # Quoted and literal text is data, not a command.
    "printf '%s\\n' 'cleanup example; rm -rf \"\$ROOT/sim\"'"
    'echo "cleanup example; rm -rf $ROOT/sim"'
    'git commit -m "drop the rm -rf \"$ROOT/sim\" step"'
    $'cat <<\'EOF\'\nrm -rf "$ROOT/sim"\nEOF'
    $'cat <<\'EOF\'\n EOF\n\tEOF\nrm -rf "$ROOT/sim"\nEOF'
    $'cat <<-\'EOF\'\n EOF\nrm -rf "$ROOT/sim"\n\tEOF'
    $'cat <<-A <<\'B-C\'\n\tA\n\tB-C\nrm -rf "$ROOT/sim"\nB-C'
    $'cat <<"END\\DOC"\nENDDOC\nrm -rf "$ROOT/sim"\nEND\\DOC'
    'ls # rm -rf "$ROOT/sim"'
    "rm -rf '\$ROOT/sim'"
)
for command in "${ALLOWED_COMMANDS[@]}"; do
    for cwd in "$MAIN" "$WT1"; do
        label="allowed in ${cwd##*/}: $command"
        run_hook "$cwd" "$command"
        assert_eq "0:" "$HOOK_RC:$HOOK_STDOUT" "$label"
        assert_rust_decided "$label"
        assert_state_unchanged "$label"
    done
done
echo ""

# ---------------------------------------------------------------------------
echo "== Test 7: the shared dispatcher and native bridges (sim/ removal is a known gap) =="
for entry in dispatcher codex antigravity; do
    for command in "$SIM_REMOVAL" 'rm -f "$f"' 'rm -rf "$TMPDIR/x"' 'D=$(mktemp -d); rm -rf "$D/x"' \
        "$REDIRECTED_CLEANUP" "$LOGGED_CLEANUP" 'git stash -q'; do
        run_hook "$WT1" "$command" "$entry"
        label="$entry: $command"
        expected=allow
        [[ $command == "$SIM_REMOVAL" || $command == 'git stash -q' ]] && expected=deny
        if [[ $entry == antigravity ]]; then
            decision=$(jq -er '.decision' <<<"$HOOK_STDOUT") || decision=invalid
        elif [[ -z $HOOK_STDOUT ]]; then
            decision=allow
        else
            decision=$(jq -er '.hookSpecificOutput | select(.hookEventName == "PreToolUse") | .permissionDecision' \
                <<<"$HOOK_STDOUT") || decision=invalid
        fi
        # Only a clean allow is the known gap; errors and bad output still fail.
        if [[ $command == "$SIM_REMOVAL" && $HOOK_RC:$decision == 0:allow ]]; then
            KNOWN_GAPS=$((KNOWN_GAPS + 1))
            echo "  KNOWN GAP: $label: observed allow, wanted deny ($GAP_ISSUE)"
        else
            assert_eq "0:$expected" "$HOOK_RC:$decision" "$label"
        fi
        if [[ $expected == deny && $decision == deny ]]; then
            reason=$(jq -r '.reason // .hookSpecificOutput.permissionDecisionReason' <<<"$HOOK_STDOUT")
            needle='sim/'
            [[ $command == 'git stash -q' ]] && needle='refs/stash'
            assert_contains "$reason" "$needle" "$label: reason identifies what is protected"
        fi
        assert_rust_decided "$label"
        assert_state_unchanged "$label"
    done
done
echo ""

# ---------------------------------------------------------------------------
if [[ -s "$RUN_DIR/hook.stderr" ]]; then
    echo "note: last hook stderr (diagnostics only):"
    sed 's/^/      /' "$RUN_DIR/hook.stderr"
fi

echo "Tests run: $TESTS_RUN, Passed: $TESTS_PASSED, Failed: $TESTS_FAILED, Known gaps: $KNOWN_GAPS"

if [[ $TESTS_FAILED -gt 0 ]]; then
    exit 1
fi
exit 0
