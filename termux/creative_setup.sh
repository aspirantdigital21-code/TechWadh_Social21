#!/data/data/com.termux/files/usr/bin/bash
# Optional renderer preparation and *actual* rasterization test. No root/proot.
set -eu
cd "$(dirname "$0")"
root=/sdcard/Movies/NewsReel
[ -f "$root/.ready" ] || { echo 'Run install.sh first.'; exit 1; }
if command -v pgrep >/dev/null && pgrep -f '[/]\.newsreel/(render|commentary|creator|motion|creative)\.py' >/dev/null; then
  echo 'A render is active; finish it, stop AutoJs6, and retry.'; exit 1
fi
[ -f "$HOME/.newsreel/creative.py" ] || { echo 'Run bash update.sh first.'; exit 1; }
probe() { python "$HOME/.newsreel/creative.py" --probe 2>/dev/null; }
if ! backend=$(probe); then
  echo 'Trying optional SVG renderer package (if offered by your configured Termux repository)...'
  if apt-cache show librsvg >/dev/null 2>&1; then pkg install -y librsvg || true; fi
  if ! backend=$(probe); then
    rm -f "$root/.creative_version"
    echo 'SVG rendering could not be verified on this device. No existing mode has been disabled.'
    echo 'Send this output and ffmpeg -decoders | grep svg; do not reinstall everything.'
    exit 2
  fi
fi
if [ "${1:-}" = "--benchmark" ]; then
  if ! python "$HOME/.newsreel/creative.py" --benchmark "$root/creative_benchmark.mp4"; then
    rm -f "$root/.creative_version"
    echo 'Full-resolution benchmark failed; existing modes remain usable.'; exit 3
  fi
fi
printf '6.0.0 %s\n' "$backend" > "$root/.creative_version.new"
mv -f "$root/.creative_version.new" "$root/.creative_version"
echo "DYNAMIC CREATIVE 6.0 SVG PROBE PASSED: $backend"
echo 'Restart AutoJs6 main.js. A short probe does not guarantee long phone renders.'
