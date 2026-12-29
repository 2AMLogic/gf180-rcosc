#!/usr/bin/env bash
# PreToolUse(Bash) guard, repo-owned (issues #150, #710). Claude Code only.
#
# Denies ONE shape: a recursive rm of a variable-rooted path into sim/, such as
# rm -rf "$UNKNOWN_RESULTS_ROOT/sim/iq/results". sim/ is append-only evidence,
# and the path cannot be checked before the variable is expanded.
#
# Everything else is allowed, including rm -f "$f", removals under $TMPDIR and
# removals under a directory the variable is known to hold from mktemp. "Known"
# means `NAME=$(mktemp ...)` ran unconditionally earlier in the same command (or
# earlier in the same && chain) and nothing has set NAME since.
# The Rust guard's broader rm-scope-unresolved-var rule stays in `log` mode.
#
# This catches an accident, it is not a security boundary: it reads the command
# text, so it does not see `find -exec rm`, `xargs rm`, `bash -c`, backticks or
# the body of a heredoc. Any error here means "no decision".

set -uf
export LC_ALL=C

command -v jq >/dev/null 2>&1 || exit 0
cmd=$(jq -r '.tool_input.command // empty' 2>/dev/null) || exit 0
[[ "$cmd" == *rm* && "$cmd" == *sim* ]] || exit 0

# Space-delimited variable names. safe: holds a temporary directory from here
# on. chain: holds one only until the current && chain ends. TMPDIR starts safe.
safe=" TMPDIR "
chain=" "
blocks=0 # set once any compound command starts: later assignments may not run

revoke() {
    safe=${safe// $1 / }
    chain=${chain// $1 / }
}

deny() {
    jq -cn --arg reason "Blocked: recursive rm of the variable-rooted sim/ path '$1'. sim/ is append-only evidence and the guard cannot tell where this resolves. Spell the path out." \
        '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:$reason}}'
    exit 0
}

# One simple command. $1/$2: the operators before and after it. The words are in
# the caller's `words`; `expands` holds 1 for a word that starts with a live $.
simple_command() {
    local before=$1 after=$2 i=0 n=${#words[@]} w name recursive=0 target=""
    ((n)) || return 0

    while ((i < n)); do
        case "${words[i]}" in
            if | while | until | for | case | select | function | '{') blocks=1 ;;
            do | then | else | elif | '!' | time | sudo | command) ;;
            *) break ;;
        esac
        ((i++))
    done
    ((i < n)) || return 0

    # The only form that makes a variable safe: the assignment is the whole command.
    w=${words[i]}
    if ((n == 1 && !blocks)) && [[ "$w" =~ ^([A-Za-z_][A-Za-z0-9_]*)=\$\(mktemp([[:space:]\)]|$) ]]; then
        name=${BASH_REMATCH[1]}
        revoke "$name"
        case "$before:$after" in
            [\;^]:[\;^] | [\;^]:'&&') safe+="$name " ;;
            '&&':[\;^] | '&&':'&&') chain+="$name " ;;
        esac
        return 0
    fi

    # Anything else that can set a variable takes its safety away.
    case "${words[i]}" in
        eval | source | .) safe=" " chain=" " ;;
        read | unset | for | select | getopts | mapfile | readarray | printf | export | local | declare | typeset | readonly)
            for w in "${words[@]:i+1}"; do
                [[ "$w" =~ ^([A-Za-z_][A-Za-z0-9_]*) ]] && revoke "${BASH_REMATCH[1]}"
            done
            ;;
    esac
    while ((i < n)) && [[ "${words[i]}" =~ ^([A-Za-z_][A-Za-z0-9_]*)\+?= ]]; do
        revoke "${BASH_REMATCH[1]}"
        ((i++))
    done

    ((i < n)) && [[ "${words[i]}" == rm ]] || return 0
    for ((i++; i < n; i++)); do
        w=${words[i]}
        case "$w" in
            --recursive) recursive=1 ;;
            --*) ;;
            -*[rR]*) recursive=1 ;;
            *)
                [[ "${expands[i]}" == 1 && "$w/" == */sim/* ]] || continue
                if [[ "$w" =~ ^\$\{?([A-Za-z_][A-Za-z0-9_]*) ]]; then
                    name=${BASH_REMATCH[1]}
                    [[ "$safe$chain" == *" $name "* ]] && continue
                fi
                target=$w
                ;;
        esac
    done
    [[ $recursive == 1 && -n "$target" ]] && deny "$target"
    return 0
}

# Walk shell text, honouring quotes, comments and heredocs, and hand each simple
# command to simple_command. $(...) is scanned too, as the subshell it is.
scan() {
    local s=$1 len=${#1} i=0 c quote="" word="" have=0 live=0 before='^'
    local -a words=() expands=() heredocs=()

    end_word() {
        ((have)) && words+=("$word") expands+=("$live")
        word="" have=0 live=0
    }
    end_command() {
        end_word
        simple_command "$before" "$1"
        [[ "$1" == [\;^] ]] && chain=" "
        # A newline right after && or | continues that operator.
        if ((${#words[@]})) || [[ "$1" != ';' ]]; then before=$1; fi
        words=() expands=()
    }

    while ((i < len)); do
        c=${s:i:1}
        if [[ "$quote" == "'" ]]; then
            if [[ "$c" == "'" ]]; then quote=""; else word+=$c; fi
            ((i++))
            continue
        fi
        if [[ "$c" == '\' ]]; then
            [[ "${s:i+1:1}" == $'\n' ]] || { word+=${s:i+1:1} && have=1; }
            ((i += 2))
            continue
        fi
        if [[ "${s:i:2}" == '$(' ]]; then
            local start=$i depth=0 q="" d
            for ((i++; i < len; i++)); do
                d=${s:i:1}
                if [[ -n "$q" ]]; then
                    [[ "$d" == "$q" ]] && q=""
                    continue
                fi
                case "$d" in
                    \\) ((i++)) ;;
                    \' | \") q=$d ;;
                    '(') ((depth++)) ;;
                    ')') ((--depth)) || break ;;
                esac
            done
            [[ -n "$word" ]] || live=1
            word+=${s:start:i-start+1} have=1
            local saved_safe=$safe saved_chain=$chain saved_blocks=$blocks
            blocks=1
            scan "${s:start+2:i-start-2}"
            safe=$saved_safe chain=$saved_chain blocks=$saved_blocks
            ((i++))
            continue
        fi
        if [[ "$c" == '$' ]]; then
            [[ -n "$word" ]] || live=1
        fi
        if [[ "$quote" == '"' ]]; then
            if [[ "$c" == '"' ]]; then quote=""; else word+=$c have=1; fi
            ((i++))
            continue
        fi
        case "$c" in
            \' | \") quote=$c have=1 ;;
            ' ' | $'\t') end_word ;;
            '#')
                if ((have)); then
                    word+=$c
                else
                    while ((i + 1 < len)) && [[ "${s:i+1:1}" != $'\n' ]]; do ((i++)); done
                fi
                ;;
            '<')
                end_word
                if [[ "${s:i:3}" == '<<<' ]]; then
                    ((i += 2))
                elif [[ "${s:i:120}" =~ ^\<\<-?[[:space:]]*[\'\"\\]?([A-Za-z_][A-Za-z0-9_]*)[\'\"]? ]]; then
                    heredocs+=("${BASH_REMATCH[1]}")
                    ((i += ${#BASH_REMATCH[0]} - 1))
                fi
                ;;
            '>')
                end_word
                [[ "${s:i+1:1}" == '&' || "${s:i+1:1}" == '|' ]] && ((i++))
                ;;
            $'\n')
                end_command ';'
                # Skip the bodies of the heredocs opened on the line just ended.
                local delim line rest
                for delim in ${heredocs[@]+"${heredocs[@]}"}; do
                    while ((i + 1 < len)); do
                        rest=${s:i+1}
                        line=${rest%%$'\n'*}
                        ((i += ${#line} + 1))
                        [[ "${line##+([[:blank:]])}" == "$delim" ]] && break
                    done
                done
                heredocs=()
                ;;
            ';') end_command ';' ;;
            '&' | '|')
                if [[ "${s:i+1:1}" == "$c" ]]; then
                    end_command "$c$c"
                    ((i++))
                elif [[ "${s:i:2}" == '&>' ]]; then
                    end_word
                else
                    end_command "$c"
                fi
                ;;
            '(' | ')')
                blocks=1
                end_command "$c"
                ;;
            *) word+=$c have=1 ;;
        esac
        ((i++))
    done
    end_command '^'
}

shopt -s extglob
scan "$cmd"
exit 0
