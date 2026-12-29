#!/usr/bin/env bash
# PreToolUse(Bash) guard, repo-owned (issues #150, #710). Claude Code only.
#
# Denies ONE shape: a recursive rm of a variable-rooted path into sim/, such as
# rm -rf "$UNKNOWN_RESULTS_ROOT/sim/iq/results". sim/ is append-only evidence,
# and the path cannot be checked before the variable is expanded.
#
# Everything else is allowed, including rm -f "$f", removals under $TMPDIR and
# removals under a directory the variable is known to hold from mktemp. "Known"
# means cleanup depends on a successful directory assignment in the same &&
# chain, and nothing has set NAME since.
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

# TMPDIR is trusted until reassigned. Other names can only be trusted within
# a success chain. A semicolon or newline lets cleanup run after mktemp fails.
trust_tmpdir=1
chain=" "

revoke() {
    [[ $1 == TMPDIR ]] && trust_tmpdir=0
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

    # Only the exit status of a standalone assignment can establish this fact.
    # Use the original spelling so literal quoted text cannot certify a value.
    local value=${raw_words[0]#*=}
    if [[ $value == \"*\" ]]; then value=${value:1:${#value}-2}; fi
    local invocation='^\$\(mktemp[[:blank:]]+(-d|--directory)'
    local template='([[:blank:]]+(/[-[:alnum:]_./]+|"/[-[:alnum:]_./ ]+"))?'
    local create_re="$invocation$template"'[[:blank:]]*\)$'
    if ((n == 1)) && [[ $after == '&&' && ($before == [\;^] || $before == '&&') &&
        $value =~ $create_re && ${raw_words[0]} =~ ^([a-zA-Z_][a-zA-Z0-9_]*)= ]]; then
        name=${BASH_REMATCH[1]}
        revoke "$name"
        chain+="$name "
        return 0
    fi

    while ((i < n)); do
        case "${raw_words[i]}" in
            if | while | until | do | then | else | elif | '{' | '!' | time | sudo | command) ;;
            *) break ;;
        esac
        ((i++))
    done
    ((i < n)) || return 0

    # Revoke known names when the command assigns them or reads new values.
    case "${words[i]}" in
        eval | source | .) trust_tmpdir=0 chain=" " ;;
        printf)
            # A format such as D=%s is data. Only -v and %n write variables.
            local format_index=$((i+1))
            name=""
            case "${words[format_index]-}" in
                -v) name=${words[i+2]-}; ((format_index += 2)) ;;
                -v?*) name=${words[i+1]#-v}; ((format_index++)) ;;
                --) ((format_index++)) ;;
            esac
            if [[ $name =~ ^([A-Za-z_][A-Za-z0-9_]*) ]]; then
                revoke "${BASH_REMATCH[1]}"
            elif [[ -n $name ]]; then
                # An expanded destination can name any of the tracked roots.
                trust_tmpdir=0 chain=" "
            fi
            # %n takes a destination from the arguments. Keep the conservative
            # name check for those formats, allowing a literal %%n.
            local format=${words[format_index]-}
            local count_conversion="%[-0-9.*+ #']*n"
            if [[ ${format//%%/} =~ $count_conversion ]]; then
                for w in "${words[@]:format_index+1}"; do
                    [[ $w =~ ^([A-Za-z_][A-Za-z0-9_]*) ]] && revoke "${BASH_REMATCH[1]}"
                done
            fi
            ;;
        read | unset | for | select | getopts | mapfile | readarray | export | local | declare | typeset | readonly)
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
                [[ $trust_tmpdir == 1 && $w == '${TMPDIR:-/tmp}/'* ]] && continue
                if [[ "$w" =~ ^\$([a-zA-Z_][a-zA-Z0-9_]*)/ || "$w" =~ ^\$\{([a-zA-Z_][a-zA-Z0-9_]*)\}/ ]]; then
                    name=${BASH_REMATCH[1]}
                    [[ $name == TMPDIR && $trust_tmpdir == 1 || $chain == *" $name "* ]] && continue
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
    local raw_start=0 redirect="" op
    local redirect_re='^(<<-|<<<|<<|<&|<>|&>>|&>|>>|>&|>\||<|>)'
    local -a words=() raw_words=() expands=() heredocs=() heredoc_ops=()

    end_word() {
        if ((have)); then
            if [[ -n $redirect ]]; then
                if [[ $redirect == '<<' || $redirect == '<<-' ]]; then
                    heredocs+=("$word") heredoc_ops+=("$redirect")
                fi
                redirect=""
            else
                words+=("$word") raw_words+=("${s:raw_start:i-raw_start}") expands+=("$live")
            fi
        fi
        word="" have=0 live=0
    }
    end_command() {
        end_word
        # Blank lines and comments after && continue the same chain.
        if ((${#words[@]} == 0)) && [[ $1 == ';' ]]; then return; fi
        simple_command "$before" "$1"
        [[ $1 == '&&' ]] || chain=" "
        before=$1
        words=() raw_words=() expands=()
    }

    while ((i < len)); do
        c=${s:i:1}
        ((have)) || raw_start=$i
        if [[ "$quote" == "'" ]]; then
            if [[ "$c" == "'" ]]; then quote=""; else word+=$c; fi
            ((i++))
            continue
        fi
        if [[ "$c" == \\ ]]; then
            if [[ $quote == '"' ]]; then
                case ${s:i+1:1} in
                    '$' | '`' | '"' | \\ | $'\n') ;;
                    *) word+=\\; ((i++)); continue ;;
                esac
            fi
            [[ "${s:i+1:1}" == $'\n' ]] || { word+=${s:i+1:1} && have=1; }
            ((i += 2))
            continue
        fi
        if [[ "${s:i:2}" == \$\( ]]; then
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
            if [[ $redirect != '<<' && $redirect != '<<-' ]]; then
                local saved_tmpdir=$trust_tmpdir saved_chain=$chain
                scan "${s:start+2:i-start-2}"
                trust_tmpdir=$saved_tmpdir chain=$saved_chain
            fi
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
        # A redirection consumes one word, even when the operator is attached
        # to it. An adjacent unquoted descriptor is part of the redirection.
        if [[ ${s:i:3} =~ $redirect_re ]]; then
            op=${BASH_REMATCH[0]}
            if [[ $op != '&>'* && ${s:raw_start:i-raw_start} =~ ^[0-9]+$ ]]; then
                have=0
            fi
            end_word
            redirect=$op
            ((i += ${#op}))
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
            $'\n')
                end_command ';'
                # Skip the bodies of the heredocs opened on the line just ended.
                local h line
                for h in "${!heredocs[@]}"; do
                    while IFS= read -r line; do
                        ((i += ${#line} + 1))
                        [[ ${heredoc_ops[h]} == '<<-' ]] && line=${line##+($'\t')}
                        [[ $line == "${heredocs[h]}" ]] && break
                    done <<< "${s:i+1}"
                done
                heredocs=() heredoc_ops=()
                ;;
            ';') end_command ';' ;;
            '&' | '|')
                if [[ "${s:i+1:1}" == "$c" ]]; then
                    end_command "$c$c"
                    ((i++))
                else
                    end_command "$c"
                fi
                ;;
            '(' | ')')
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
