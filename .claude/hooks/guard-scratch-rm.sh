#!/usr/bin/env bash
# PreToolUse(Bash) guard, repo-owned (issues #150, #710).
#
# Denies ONE shape: a recursive rm of a variable-rooted path into sim/, such as
# rm -rf "$UNKNOWN_RESULTS_ROOT/sim/iq/results". sim/ is append-only evidence,
# and the path cannot be checked before the variable is expanded.
#
# Everything else is allowed, including rm -f "$f", removals under $TMPDIR and
# removals under a `NAME=$(mktemp ...)` directory made by the same command.
# The Rust guard's broader rm-scope-unresolved-var rule stays in `log` mode.
#
# This catches an accident, it is not a security boundary: it reads the command
# text, so it does not see `find -exec rm`, `xargs rm` or `bash -c`, and it does
# match an rm line inside a heredoc body. Any error here means "no decision".

set -uf

command -v jq >/dev/null 2>&1 || exit 0
cmd=$(jq -r '.tool_input.command // empty' 2>/dev/null) || exit 0
[[ -n "$cmd" ]] || exit 0

# Join continuation lines, then put each simple command on its own line.
segments=${cmd//$'\\\n'/ }
segments=${segments//[;&|]/$'\n'}

rm_re='^[[:space:]({]*((do|then|else|sudo)[[:space:]]+)*rm[[:space:]]+(.*)$'
var_re='^\$\{?([A-Za-z_][A-Za-z0-9_]*)'

while IFS= read -r segment; do
    [[ "$segment" =~ $rm_re ]] || continue
    read -ra words <<< "${BASH_REMATCH[3]}"
    recursive=0
    target=""
    for word in ${words[@]+"${words[@]}"}; do
        case "$word" in
            --recursive) recursive=1 ;;
            --*) ;;
            -*[rR]*) recursive=1 ;;
            *)
                path=${word//\"/}
                path=${path%)}
                [[ "$path" == \$* && "$path/" == */sim/* ]] || continue
                if [[ "$path" =~ $var_re ]]; then
                    name=${BASH_REMATCH[1]}
                    [[ "$name" == TMPDIR ]] && continue
                    mktemp_re="(^|[^A-Za-z0-9_])${name}=\"?\\\$\\(mktemp[[:space:])]"
                    [[ "$cmd" =~ $mktemp_re ]] && continue
                fi
                target=$path
                ;;
        esac
    done
    if [[ $recursive == 1 && -n "$target" ]]; then
        jq -cn --arg reason "Blocked: recursive rm of the variable-rooted sim/ path '$target'. sim/ is append-only evidence and the guard cannot tell where this resolves. Spell the path out." \
            '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:$reason}}'
        exit 0
    fi
done <<< "$segments"

exit 0
