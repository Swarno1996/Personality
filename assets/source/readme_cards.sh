#!/bin/sh
# Redraws the README images from persona.py (example numbers). Needs rsvg-convert, ImageMagick and the IM Fell fonts.
set -e
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
for spec in "panda 0" "panda 3" "panda 5" "owl 1" "owl 4"; do
  set -- $spec
  python3 scripts/persona.py card --persona "$1" --demo-tier "$2" --out "$tmp/$1$2.svg" >/dev/null
  rsvg-convert -w 900 "$tmp/$1$2.svg" -o "$tmp/$1$2.png"
done
convert "$tmp/panda0.png" "$tmp/panda3.png" "$tmp/panda5.png" +append -quality 86 assets/panda-growth.jpg
convert "$tmp/owl1.png" "$tmp/owl4.png" +append -quality 86 assets/owl-growth.jpg
rm -r "$tmp"
