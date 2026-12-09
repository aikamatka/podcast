#!/usr/bin/env bash
# Fetch Red Hat Display (SIL OFL 1.1) from the official repository into fonts/.
# The fonts are not committed; CI and new machines run this once. Pinned to a commit and
# checked against sha256 sums, so the rendered assets and the site never change silently.
# To update: change REV, run this, and replace the sums with the new `sha256sum fonts/*`.
set -euo pipefail
REV=6bb1048a6402b0076ea04f42951ec66263cd1437
base="https://raw.githubusercontent.com/RedHatOfficial/RedHatFont/$REV"
dir="$(cd "$(dirname "$0")/.." && pwd)/fonts"
mkdir -p "$dir"
for w in Black Bold Regular; do
  [ -s "$dir/RedHatDisplay-$w.ttf" ] || curl -fsSL --retry 3 -o "$dir/RedHatDisplay-$w.ttf" \
    "$base/fonts/Proportional/RedHatDisplay/ttf/RedHatDisplay-$w.ttf"
done
[ -s "$dir/OFL.txt" ] || curl -fsSL --retry 3 -o "$dir/OFL.txt" "$base/OFL.txt"
(cd "$dir" && sha256sum -c --quiet - <<'SUMS'
4f1417e27511207cd217656c964f1b0d8b0c4a30156a1a699cf16dc5eba0dff6  OFL.txt
0f94e0ccdccb88673b9a04830ca7d7bc64d82a3b90912c51ed5841f5a2ec571b  RedHatDisplay-Black.ttf
bac4990e2845c796ad0cfc47c3121b09df9285858ba841f7eab8bcdea87b74f1  RedHatDisplay-Bold.ttf
ab007b2a5b1590027cb049c3946de67870f6de9fa2420f8ef6e968392219aecd  RedHatDisplay-Regular.ttf
SUMS
)
echo "fonts in $dir"
