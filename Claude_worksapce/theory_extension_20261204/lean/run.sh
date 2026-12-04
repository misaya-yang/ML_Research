set -euo pipefail
cd "$(dirname "$0")"
LEAN="${LEAN:-lean}"
out="$(mktemp -d)"
"$LEAN" --version
for s in WaldFinite HardBudgetDegree MatchedLatencyBatch; do
  "$LEAN" -o "$out/$s.olean" "$s.lean" | tee "$out/$s.log"
  if grep -qF sorryAx "$out/$s.log"; then exit 1; fi
  printf '%s: exit 0; no sorryAx in dependency report\n' "$s"
done
if command -v shasum >/dev/null; then shasum -a 256 WaldFinite.lean HardBudgetDegree.lean MatchedLatencyBatch.lean; else sha256sum WaldFinite.lean HardBudgetDegree.lean MatchedLatencyBatch.lean; fi
