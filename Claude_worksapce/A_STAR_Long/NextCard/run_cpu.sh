#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../../.." && pwd)
source_data="${1:-$repo/results/local_runs/a1-fractional-confirm-20261203/populations}"
dest="${2:-$(mktemp -d)}"
mkdir -p "$dest"
cd "$here"
python3 -B cap_screen.py --populations "$source_data" --out "$dest/cap_screen.json" > "$dest/cap_screen_summary.json"
python3 -B binary_baseline.py > "$dest/binary_baseline.txt"
python3 -B reference_bounds.py > "$dest/reference_bounds.txt"
python3 -B ref_screen.py "$source_data" > "$dest/reference_screen.json"
python3 -B cftp_cap_witness.py > "$dest/cftp_cap_witness.txt"
python3 -B cftp_cap_headtail.py > "$dest/cftp_cap_headtail.txt"
python3 -B packing.py > "$dest/packing.txt"
python3 -B selective_frontier.py > "$dest/selective_frontier.txt"
python3 -B joint_cap.py > "$dest/joint_cap.txt"
printf '%s\n' "$dest"
