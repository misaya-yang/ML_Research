#!/usr/bin/env bash
# Air must own the existing outer dispatch lock for the whole sequence.
# A clean negative admission result is terminal; source/device failure is not.
set -euo pipefail
if [[ "$#" != 3 ]]; then
    printf '%s\n' 'usage: native_binary_alpha275_pair_sequence.sh EXISTING_OWNER PANEL_6H PANEL_6I' >&2
    exit 2
fi
owner="$1"; panel_h="$2"; panel_i="$3"
cd "$owner/oral-fused-m128-2789a3df/repo"
S=experiments/a1_fractional/budget_hull
(cd "$S" && sha256sum -c colab_pipeline/NATIVE_BINARY_ALPHA275_SHA256SUMS &&
 sha256sum -c colab_pipeline/NATIVE_BINARY_ALPHA275_THREE_SHA256SUMS)
printf '%s  %s\n' af44cf23f7f61375279378bc396108c592bd1ec441bab46427a957464440ad04 "$panel_h"  a863388dc812f94d00535753ea4b21469789921b9e914b2805fe31ad32f8d7bb "$panel_i" | sha256sum -c -
bash "$S/colab_pipeline/native_binary_alpha275_dispatch.sh" "$owner" "$panel_h"
# A nonzero exit in 6h above aborts this shell, with no new CUDA steps.
# If both meet their own admission rules, they score different panels.
bash "$S/colab_pipeline/native_binary_alpha275_three_dispatch.sh" "$owner" "$panel_i"
