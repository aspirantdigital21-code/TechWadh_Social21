#!/data/data/com.termux/files/usr/bin/bash
# For an already working InfoReel Termux installation; no package reinstall.
set -eu
cd "$(dirname "$0")"
root="/sdcard/Movies/NewsReel"
[ -f "$root/.ready" ] || { echo "First installation: bash install.sh"; exit 1; }
command -v python >/dev/null; command -v ffmpeg >/dev/null; command -v ffprobe >/dev/null
# If a helper is still running, leave files untouched.
if command -v pgrep >/dev/null && pgrep -f '[/]\.newsreel/(render|commentary|creator|ref_video|tts|image_frame|imgsearch|fetch|studio|motion|creative|adaptive)\.py' >/dev/null; then
  echo "InfoReel helper still running. Let export finish, stop AutoJs6 and retry."
  exit 1
fi
dest="$HOME/.newsreel"
mkdir -p "$dest"
backup="$HOME/.newsreel-backup-$(date +%Y%m%d_%H%M%S)"
mkdir -p "$backup"
for f in *.py intro_whoosh.wav; do
  [ ! -e "$dest/$f" ] || cp -p "$dest/$f" "$backup/$f"
done
for f in *.py intro_whoosh.wav; do
  cp -f "$f" "$dest/$f.new"
  mv -f "$dest/$f.new" "$dest/$f"
done
python -m py_compile "$dest"/*.py
printf "5.1.8\n" > "$root/.studio_version.new"
mv -f "$root/.studio_version.new" "$root/.studio_version"
# Motion Studio is optional; do not break existing modes if Pillow is absent.
if ! python -c "from PIL import Image, ImageDraw, ImageFont" 2>/dev/null; then
  echo "Installing optional Pillow for Motion Graphics Studio..."
  pkg install -y python-pillow || python -m pip install Pillow || true
fi
if python -c "from PIL import Image, ImageDraw, ImageFont" 2>/dev/null; then
  printf "5.2.0\n" > "$root/.motion_version.new"
  mv -f "$root/.motion_version.new" "$root/.motion_version"
  echo "INFOREEL 5.2.0 MOTION GRAPHICS READY"
else
  rm -f "$root/.motion_version"
  echo "Motion Studio not ready: Pillow missing. Existing 5.1.8 workflows remain ready."
fi
echo "INFOREEL 5.1.8 PREMIUM STUDIO 3.0 READY (compatibility renderer)"
echo "Previous helpers backed up to $backup"
echo "Jobs, settings, audio assets and API keys unchanged. Restart main.js in AutoJs6."

if be=$(python "$dest/creative.py" --probe 2>/dev/null); then
  printf "6.0.0 %s\n" "$be" > "$root/.creative_version.new"
  mv -f "$root/.creative_version.new" "$root/.creative_version"
  echo "Dynamic Creative Studio 6.0 READY: $be"
else
  rm -f "$root/.creative_version"
  echo "Dynamic mode optional: run bash termux/creative_setup.sh. Existing modes ready."
fi

if [ -f /sdcard/Movies/NewsReel/.creative_version ]; then
  bash adaptive_setup.sh || echo "Adaptive mode optional; existing modes ready. Retry bash termux/adaptive_setup.sh."
fi
