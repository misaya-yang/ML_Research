#!/usr/bin/env bash
# One existing Air slot (same owner and same pinned mask), never allocate.
set -euo pipefail
if [[ "$#" != 2 ]]; then
    printf '%s\n' 'usage: native_binary_alpha275_three_dispatch.sh EXISTING_OWNER VERIFIED_PUBLIC_PANEL' >&2
    exit 2
fi
owner="$1"
panel="$2"
cd "$owner/oral-fused-m128-2789a3df/repo"
S=experiments/a1_fractional/budget_hull
py="$owner/calm-py312/bin/python"
out0="$owner/oral-calm-binary-alpha275-three-dev-v1"
out1="$owner/oral-calm-binary-alpha275-three-new32-v1"
(cd "$S" && sha256sum -c colab_pipeline/NATIVE_EXACT_WALL_SHA256SUMS &&
 sha256sum -c colab_pipeline/NATIVE_BINARY_ALPHA275_SHA256SUMS &&
 sha256sum -c colab_pipeline/NATIVE_BINARY_ALPHA275_THREE_SHA256SUMS)
printf '%s  %s\n' a863388dc812f94d00535753ea4b21469789921b9e914b2805fe31ad32f8d7bb "$panel" | sha256sum -c -
test ! -e "$out0" && test ! -e "$out1" || {
    echo "Do not restart sealed or partially attempted paths" >&2; exit 4;
}
runner=("$py" -B "$S/native_binary_275_three_wall_trial.py")
fixed=(--manifest "$S/ORAL_BINARY_ALPHA275_THREE_PANEL.json" --panel "$panel")
live=(--native --owner-root "$owner" --wall-receipt "$S/colab_pipeline/ORAL_NATIVE_WALL_HOLDOUT_RECEIPT.json")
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
