#!/usr/bin/env bash
# Under the existing Air native ownership lock only, after both prior slots.
set -euo pipefail
if [[ "$#" != 2 ]]; then
    printf '%s\n' 'usage: native_binary_alpha275_hybrid_dispatch.sh EXISTING_OWNER VERIFIED_HYBRID_PANEL' >&2
    exit 2
fi
owner="$1"
panel="$2"
cd "$owner/oral-fused-m128-2789a3df/repo"
S=experiments/a1_fractional/budget_hull
py="$owner/calm-py312/bin/python"
out0="$owner/oral-calm-alpha275-hybrid-dev-v1"
out1="$owner/oral-calm-alpha275-hybrid-new24-v1"
(cd "$S" && sha256sum -c colab_pipeline/NATIVE_EXACT_WALL_SHA256SUMS &&
 sha256sum -c colab_pipeline/NATIVE_BINARY_ALPHA275_SHA256SUMS &&
 sha256sum -c colab_pipeline/NATIVE_BINARY_ALPHA275_THREE_SHA256SUMS &&
 sha256sum -c colab_pipeline/NATIVE_BINARY_ALPHA275_HYBRID_SHA256SUMS)
printf '%s  %s\n' 9187ca5564c63f9bb13af96713680fd5e62c2f2bd41b09eac1a9917c0ad5c846 "$panel" | sha256sum -c -
test ! -e "$out0" && test ! -e "$out1" || {
    echo "Do not restart sealed or partially attempted paths" >&2; exit 4;
}
runner=("$py" -B "$S/native_binary_275_hybrid_wall_trial.py")
fixed=(--manifest "$S/ORAL_BINARY_ALPHA275_HYBRID_PANEL.json" --panel "$panel")
live=(--native --reference --owner-root "$owner" --wall-receipt "$S/colab_pipeline/ORAL_NATIVE_WALL_HOLDOUT_RECEIPT.json")
summarize() {
    "${runner[@]}" --summary "$1" > "$1/compact-summary.json.partial"
    mv "$1/compact-summary.json.partial" "$1/compact-summary.json"
}
"${runner[@]}" "${fixed[@]}" --validate-only --stage preflight
"${runner[@]}" "${fixed[@]}" "${live[@]}" --stage preflight --out "$out0"
summarize "$out0"
if "$py" -B -c 'import json,sys;sys.exit(not json.load(open(sys.argv[1]))["preflight_pass"])' "$out0/compact-summary.json"; then
    "${runner[@]}" "${fixed[@]}" "${live[@]}" --stage holdout --preflight-dir "$out0" --out "$out1"
    summarize "$out1"
fi
