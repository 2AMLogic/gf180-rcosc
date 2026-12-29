#!/usr/bin/env bash
# lef-abstract.sh -- generate and verify layout/views/rcosc_top.lef, the LEF
# abstract an integrator places rcosc_top through (issue #656).
#
#   layout/views/lef-abstract.sh            regenerate into a scratch directory
#   layout/views/lef-abstract.sh check      and compare it with the committed
#                                           view: any drift fails (the default)
#   layout/views/lef-abstract.sh regen      rewrite the committed view and its
#                                           report, then run the same checks
#
# Needs `uv` and a gf180mcuC install (`klt pdk find` resolves it). Run from
# anywhere. layout/run_checks.sh calls the check mode after its LVS loop.
#
# The LEF is generated, never hand-edited: `klt lef-abstract` reads the
# committed GDS through the committed socket descriptor, so every PIN and OBS
# coordinate is drawn metal. layout/views/check_lef.py then re-reads the
# result against the GDS, the descriptor and layout/README.md without the
# PDK or klt, which is the half CI runs. It is also the one place the
# report's verdicts are read (issue #707): `check` compares the committed
# report with the regeneration first, so the committed report passing is the
# regeneration passing; `regen` runs the checker on the report just written.
set -euo pipefail

VIEWS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$VIEWS_DIR/../.."                     # every path below is repo-relative

MODE="${1:-check}"

GDS="layout/cells/rcosc_top.gds"
SOCKET="layout/views/rcosc_top.socket.json"
LEF="layout/views/rcosc_top.lef"
REPORT="layout/views/rcosc_top.lef-abstract.json"
MACRO=rcosc_top

# One pin per job, the convention layout/run_checks.sh keeps. `klt
# lef-abstract` needs a build that writes `FOREIGN` with the GDS frame shift
# (klayout-tools#9153); the geometry and ERC pins in run_checks.sh predate it
# and write `FOREIGN <macro> 0 0`, which lands a block drawn away from the
# origin off its SIZE box. Prose points at this declaration and never repeats
# its value (signoff/verify-pin-restatements.py).
LEF_KLT_VERSION="0.10.9"
LEF_KLT=(uv run --quiet --no-project --with "klayout-tools==${LEF_KLT_VERSION}" klt)
# check_lef.py needs only the klayout module; it rides on the same build.
LEF_PY=(uv run --quiet --no-project --with "klayout-tools==${LEF_KLT_VERSION}" python3)

# The tech LEF of this standard-cell library names the routing layers the
# abstract is written on (Metal1 through Metal5); the variant is the one every
# klt verb in this repo resolves.
LEF_CELL_LIBRARY=gf180mcu_fd_sc_mcu9t5v0
LEF_PDK=gf180mcuC
# Both mirrors are legal placements: layout/README.md, "Orientations".
LEF_SYMMETRY="X Y"

# Report fields that name where a file sat or which install produced it. The
# committed report keeps them as provenance; a regeneration elsewhere may
# differ there and nowhere else.
HOST_REPORT_FIELDS='"file", "socket", "output", "tech_lef", "provenance"'

usage() {
  echo "usage: layout/views/lef-abstract.sh [check|regen] (got: ${1:-})" >&2
  exit 2
}

# `klt lef-abstract` of the committed GDS through the committed descriptor.
# --require-power-pins turns a failing supply-pin verdict into exit 3.
generate() { # lef_out report_out
  local rc=0
  "${LEF_KLT[@]}" lef-abstract "$GDS" \
      --socket "$SOCKET" --macro-name "$MACRO" --class BLOCK \
      --cell-library "$LEF_CELL_LIBRARY" --symmetry "$LEF_SYMMETRY" \
      --pdk "$LEF_PDK" --require-power-pins --format json \
      -o "$1" > "$2" || rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "ERROR: klt lef-abstract exited $rc (its report is left in $2)" >&2
    exit 1
  fi
}

case "$MODE" in
  check)
    WORK="$(mktemp -d)"
    trap 'rm -rf "$WORK"' EXIT
    generate "$WORK/rcosc_top.lef" "$WORK/rcosc_top.lef-abstract.json"

    echo "== rcosc_top: LEF abstract (regenerated vs committed) =="
    if cmp -s "$WORK/rcosc_top.lef" "$LEF"; then
      echo "PASS: the LEF regenerated from $GDS and $SOCKET is byte-identical to $LEF"
    else
      echo "ERROR: $LEF is stale -- it differs from what klt lef-abstract writes for the" >&2
      echo "       committed GDS and socket (first differences below)." >&2
      echo "       Regenerate deliberately with: layout/views/lef-abstract.sh regen" >&2
      diff "$WORK/rcosc_top.lef" "$LEF" | head -40 >&2
      exit 1
    fi
    # A key one report has and the other lacks is drift too: a verdict that is
    # missing and the same verdict as JSON null must not compare equal. Every
    # verdict field is compared here, so the checker's verdict on the
    # committed report below is its verdict on the regeneration.
    if python3 - "$WORK/rcosc_top.lef-abstract.json" "$REPORT" "$HOST_REPORT_FIELDS" <<'EOF'
import json
import sys

fresh = json.load(open(sys.argv[1]))
committed = json.load(open(sys.argv[2]))
host = set(json.loads("[" + sys.argv[3] + "]"))
drift = sorted(k for k in set(fresh) | set(committed)
               if k not in host and (k not in fresh or k not in committed
                                     or fresh[k] != committed[k]))
for key in drift:
    how = ("is missing from a fresh regeneration" if key not in fresh else
           "is missing from the committed report" if key not in committed else
           "differs from a fresh regeneration")
    print(f"ERROR: {sys.argv[2]}: {key} {how}", file=sys.stderr)
sys.exit(1 if drift else 0)
EOF
    then
      echo "PASS: the committed report $REPORT matches the regeneration (its provenance aside)"
    else
      exit 1
    fi
    "${LEF_PY[@]}" "$VIEWS_DIR/check_lef.py"
    ;;
  regen)
    generate "$LEF" "$REPORT"
    "${LEF_PY[@]}" "$VIEWS_DIR/check_lef.py"
    echo "wrote $LEF and $REPORT"
    ;;
  *)
    usage "$MODE"
    ;;
esac
