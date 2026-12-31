#!/data/data/com.termux/files/usr/bin/bash
set -eu
cd "$(dirname "$0")"
root=/sdcard/Movies/NewsReel
[ -f "$root/.ready" ] || { echo "Run termux/install.sh first."; exit 1; }
[ -f "$HOME/.newsreel/adaptive.py" ] || { echo "Run bash termux/update.sh first."; exit 1; }
if [ ! -f "$root/.creative_version" ]; then bash creative_setup.sh; fi
if backend=$(python "$HOME/.newsreel/adaptive.py" --probe); then
  if [ "${1:-}" = "--benchmark" ]; then
    if ! python "$HOME/.newsreel/creative.py" --benchmark "$root/adaptive_benchmark.mp4"; then rm -f "$root/.adaptive_version"; exit 3; fi
  fi
  printf '6.2.0 %s\n' "$backend" > "$root/.adaptive_version.new"
  mv -f "$root/.adaptive_version.new" "$root/.adaptive_version"
  echo "ADAPTIVE VISUAL STUDIO 6.2 READY: $backend"
else
  rm -f "$root/.adaptive_version"
  echo "Advanced SVG probe failed. Existing modes remain available."
  exit 2
fi
