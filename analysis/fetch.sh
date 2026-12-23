#!/usr/bin/env bash
# Fill the corpus directory. Usage: analysis/fetch.sh [DIR] (default: data/)
# The USLM 2 samples of the Code come from a checkout of aih/uscode-redesign,
# whose samples/uslm2/USLM2 directory USCODE_SAMPLES names.
set -euo pipefail
dir=${1:-$(dirname "$0")/../data}
mkdir -p "$dir"
for v in 1 26 49 64 72 80 94 104 110 116 124 131 136 137; do
  f="$dir/STATUTE-$v.xml"
  [ -s "$f" ] || { curl -fsSL -o "$f" \
    "https://huggingface.co/datasets/dreamproit/us-statutes-at-large/resolve/main/xmls/STATUTE-$v.xml"; sleep 1; }
done
for t in 05 15 18 26 42; do
  f="$dir/usc$t.xml"
  [ -s "$f" ] || { curl -fsSL -o "$dir/usc$t.zip" \
    "https://uscode.house.gov/download/releasepoints/us/pl/119/154/xml_usc$t@119-154.zip"
    unzip -qo "$dir/usc$t.zip" -d "$dir"; rm "$dir/usc$t.zip"; sleep 1; }
done
samples=${USCODE_SAMPLES:-../uscode-redesign/samples/uslm2/USLM2}
for t in 01 16 49; do cp "$samples/usc$t.xml" "$dir/usc$t-v2.xml"; done
cp "${samples%/uslm2/USLM2}/uslm1/usc16.xml" "$dir/usc16.xml"  # title 16 in USLM 1, for text_elements.py
# Titles 5, 16, 18 and 42 at three release points, for versions.py. OLRC keeps recent release points only.
mkdir -p "$dir/releases"
for r in 99 121 154; do for t in 05 16 18 42; do
  f="$dir/releases/usc$t@119-$r.xml"
  [ -s "$f" ] || { curl -fsSL -o "$dir/release.zip" \
    "https://uscode.house.gov/download/releasepoints/us/pl/119/$r/xml_usc$t@119-$r.zip"
    unzip -p "$dir/release.zip" "usc$t.xml" > "$f"; rm "$dir/release.zip"; sleep 1; }
done; done
