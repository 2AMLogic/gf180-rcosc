#!/usr/bin/env bash
# run.sh -- DRC cross-check of the committed layout/cells/rcosc_top.gds (issue #672):
# the PDK's own gf180mcu.drc and a released curated klt deck, each on the file
# as committed and on a scratch copy with one planted Metal3 spacing violation.
# Reads the layout; never writes layout/cells/ or layout/reports/.
#
#   layout/drc-crosscheck/2026-12-25/run.sh [OUTDIR]     (default: this directory)
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE/../../.."
OUT="${1:-$HERE}"
mkdir -p "$OUT"
SCRATCH="$(mktemp -d)"
trap 'rm -rf "$SCRATCH"' EXIT

KLT_VERSION=0.10.10
KLAYOUT_VERSION=0.30.12
PDK_REVISION=f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7
KLT=(uvx --from "klayout-tools==$KLT_VERSION" --with "klayout==$KLAYOUT_VERSION" klt)
PY=(uv run --quiet --no-project --with "klayout==$KLAYOUT_VERSION" python3 -I)
GDS=layout/cells/rcosc_top.gds
NATIVE_OPTS=(--engine klayout --pdk gf180mcuC
  --deck-var metal_top=9K --deck-var metal_level=5LM --deck-var mim_option=B
  --deck-var variant=C --deck-var run_mode=deep --deck-var threads=2)

"${KLT[@]}" pdk find --pdk gf180mcuC | grep -q "$PDK_REVISION" ||
  { echo "ERROR: gf180mcuC does not resolve to open_pdks $PDK_REVISION" >&2; exit 1; }

# The expected category set, built independently of the layout: what the deck
# declares on an EMPTY layout, plus the categories that rule_decks/density.rb
# declares only inside an `if ratio < limit` branch (read from that source).
"${KLT[@]}" drc --list-rule-categories "${NATIVE_OPTS[@]}" --format text > "$SCRATCH/empty.txt"
{ cat "$SCRATCH/empty.txt"; printf '%s\n' DCF.1b PL.8 M1.4 M2.4 M3.4 M4.4 M5.4 MT.3; } |
  LC_ALL=C sort > "$OUT/native.expected-categories.txt"

"${PY[@]}" "$HERE/plant.py" "$GDS" "$SCRATCH/rcosc_top_planted.gds"

# Baselines can be clean (0) or have violations (3). The planted layout must fail DRC.
drc() {
  local layout="$1" report="$2" rc=0
  shift 2
  "${KLT[@]}" drc "$layout" --top rcosc_top "$@" --portable-paths --format json \
    -o "$report" > /dev/null || rc=$?
  if [ "$layout" = "$GDS" ] && [ "$rc" -eq 0 ]; then return 0; fi
  [ "$rc" -eq 3 ] || { echo "ERROR: klt drc exited $rc for $report" >&2; exit 1; }
}

drc "$GDS" "$OUT/native.json.gz" "${NATIVE_OPTS[@]}" \
  --expect-rule-categories-file "$OUT/native.expected-categories.txt"
drc "$GDS" "$OUT/curated.json.gz" --deck gf180mcu
drc "$SCRATCH/rcosc_top_planted.gds" "$OUT/negctl-native.json.gz" "${NATIVE_OPTS[@]}" \
  --expect-rule-categories-file "$OUT/native.expected-categories.txt"
drc "$SCRATCH/rcosc_top_planted.gds" "$OUT/negctl-curated.json.gz" --deck gf180mcu

"${PY[@]}" "$HERE/summarize.py" "$GDS" "$OUT" > "$OUT/markers.md"
cat "$OUT/markers.md"
