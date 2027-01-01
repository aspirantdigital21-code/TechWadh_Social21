#!/data/data/com.termux/files/usr/bin/bash
# For an already working InfoReel Termux installation; no package reinstall.
set -eu
cd "$(dirname "$0")"
root="/sdcard/Movies/NewsReel"
[ -f "$root/.ready" ] || { echo "First installation: bash install.sh"; exit 1; }
command -v python >/dev/null; command -v ffmpeg >/dev/null; command -v ffprobe >/dev/null
# If a helper is still running, leave files untouched.
if command -v pgrep >/dev/null && pgrep -f '[/]\.newsreel/(render|commentary|creator|ref_video|tts|image_frame|imgsearch|fetch|studio|motion|creative|adaptive|ui_studio|doc_studio|sketch_studio)\.py' >/dev/null; then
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
# Motion Studio, Viral UI Studio, Documentary Studio & Minimal Sketch Studio use Pillow.
if ! python -c "from PIL import Image, ImageDraw, ImageFont" 2>/dev/null; then
  echo "Installing optional Pillow for Motion, Viral UI, Documentary & Sketch Studio..."
  pkg install -y python-pillow || python -m pip install Pillow || true
fi
if python -c "from PIL import Image, ImageDraw, ImageFont" 2>/dev/null; then
  printf "5.2.0\n" > "$root/.motion_version.new"
  mv -f "$root/.motion_version.new" "$root/.motion_version"
  echo "INFOREEL 5.2.0 MOTION GRAPHICS READY"
  if uiv=$(python "$dest/ui_studio.py" --probe 2>/dev/null); then
    printf "%s\n" "$uiv" > "$root/.ui_studio_version.new"
    mv -f "$root/.ui_studio_version.new" "$root/.ui_studio_version"
    echo "VIRAL UI STUDIO READY: $uiv"
  fi
  if docv=$(python "$dest/doc_studio.py" --probe 2>/dev/null); then
    printf "%s\n" "$docv" > "$root/.doc_studio_version.new"
    mv -f "$root/.doc_studio_version.new" "$root/.doc_studio_version"
    echo "DOCUMENTARY EVIDENCE BOARD READY: $docv"
  fi
  if skv=$(python "$dest/sketch_studio.py" --probe 2>/dev/null); then
    printf "%s\n" "$skv" > "$root/.sketch_studio_version.new"
    mv -f "$root/.sketch_studio_version.new" "$root/.sketch_studio_version"
    echo "MINIMAL SKETCH STUDIO READY: $skv"
  fi
else
  rm -f "$root/.motion_version" "$root/.ui_studio_version" "$root/.doc_studio_version" "$root/.sketch_studio_version"
  echo "Motion / UI / Documentary / Sketch Studio not ready: Pillow missing. Existing 5.1.8 workflows remain ready."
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

# Dual-Voice Debate / Podcast Studio 1.0
if [ -f "$HOME/TechWadh_Social21/termux/debate_studio.py" ]; then
  cp -f "$HOME/TechWadh_Social21/termux/debate_themes.py" "$HOME/.newsreel/debate_themes.py" 2>/dev/null || true
  cp -f "$HOME/TechWadh_Social21/termux/debate_studio.py" "$HOME/.newsreel/debate_studio.py" 2>/dev/null || true
  echo "1.0.0" > "$HOME/.newsreel/.debate_studio_version"
  python3 "$HOME/.newsreel/debate_studio.py" || true
fi
