#!/usr/bin/env bash
# Fetch Red Hat Display (SIL OFL 1.1) from the official repository into fonts/.
# The fonts are not committed; CI and new machines run this once.
set -euo pipefail
base="https://raw.githubusercontent.com/RedHatOfficial/RedHatFont/master"
dir="$(cd "$(dirname "$0")/.." && pwd)/fonts"
mkdir -p "$dir"
for w in Black Bold Regular; do
  curl -fsSL -o "$dir/RedHatDisplay-$w.ttf" "$base/fonts/Proportional/RedHatDisplay/ttf/RedHatDisplay-$w.ttf"
done
curl -fsSL -o "$dir/OFL.txt" "$base/OFL.txt"
echo "fonts in $dir"
