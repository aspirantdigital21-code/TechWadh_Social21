#!/data/data/com.termux/files/usr/bin/bash
set -eu
cd "$(dirname "$0")"

echo "[1/7] Checking Android storage access..."
if [ ! -w "/sdcard" ]; then
  echo "Storage not writable. Run 'termux-setup-storage' first, allow permission, then re-run install.sh."
  exit 1
fi

echo "[2/7] Updating & installing Termux packages..."
pkg update -y || true
pkg install -y python ffmpeg tesseract curl fontconfig

echo "[3/7] Installing Edge TTS + yt-dlp (public video downloader)..."
python -m pip install --upgrade pip >/dev/null 2>&1 || true
python -m pip install --upgrade edge-tts
# Supported public video downloader for reference footage (never used to bypass DRM/private)
if ! python -m pip install --upgrade yt-dlp; then
  echo "WARN: yt-dlp pip install failed — trying pkg..."
  pkg install -y yt-dlp || true
fi
if command -v yt-dlp >/dev/null 2>&1; then
  echo "yt-dlp OK: $(yt-dlp --version 2>/dev/null || echo installed)"
elif python -c "import yt_dlp" 2>/dev/null; then
  echo "yt-dlp Python module OK"
else
  echo "WARN: yt-dlp unavailable — only direct video URLs (mp4/webm) can be downloaded for reference."
fi

echo "[4/7] Setting up Hindi & English OCR models..."
mkdir -p "$HOME/.newsreel/tessdata"
for lang in hin eng; do
  dest="$HOME/.newsreel/tessdata/$lang.traineddata"
  if [ ! -s "$dest" ]; then
    curl -fL --retry 2 "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/$lang.traineddata" -o "$dest.part"
    mv "$dest.part" "$dest"
  fi
done

echo "[5/7] Verifying FFmpeg & setting up fonts (English Bold & Devanagari)..."
ffmpeg -filters > "$TMPDIR/reel-filters.txt" 2>&1
grep -q ' ass ' "$TMPDIR/reel-filters.txt" || { echo 'FFmpeg libass filter missing'; exit 1; }
ffmpeg -encoders > "$TMPDIR/reel-encoders.txt" 2>&1
grep -q 'libx264 ' "$TMPDIR/reel-encoders.txt" || { echo 'H.264 encoder missing'; exit 1; }

mkdir -p "$HOME/.newsreel" "$HOME/.termux" "$HOME/.local/share/fonts"

# Devanagari font (for word-by-word kinetic Hindi captions)
font=$(find /system/fonts /product/fonts -iname '*Devanagari*.ttf' 2>/dev/null | head -1 || true)
if [ -n "$font" ]; then
  cp -f "$font" "$HOME/.local/share/fonts/"
elif ! ls "$HOME/.local/share/fonts/"*Devanagari*.ttf >/dev/null 2>&1; then
  curl -fL --retry 2 \
    "https://github.com/google/fonts/raw/main/ofl/notosansdevanagari/NotoSansDevanagari%5Bwdth%2Cwght%5D.ttf" \
    -o "$HOME/.local/share/fonts/NotoSansDevanagari.ttf" || true
fi

# DejaVu Sans Bold for crisp English punch badges & title cards
pkg install -y ttf-dejavu || true
dejavu=$(find "$PREFIX/share/fonts" -name 'DejaVuSans-Bold.ttf' 2>/dev/null | head -1 || true)
[ -n "$dejavu" ] && cp -f "$dejavu" "$HOME/.local/share/fonts/" || echo "DejaVu font nahi mila"
A=/sdcard/Movies/NewsReel/assets; mkdir -p "$A"
[ -f "$A/sfx_alert.mp3" ] || ffmpeg -nostdin -v error -y -f lavfi -i "aevalsrc=sin(2*PI*(700*t+90*sin(2*PI*2*t))):d=1.2" -af "afade=t=out:st=0.8:d=0.4" "$A/sfx_alert.mp3" || true
[ -f "$A/sfx_cash.mp3" ] || ffmpeg -nostdin -v error -y -f lavfi -i "aevalsrc=(sin(2*PI*1900*t)+sin(2*PI*2500*t))*0.4*exp(-6*t):d=0.8" "$A/sfx_cash.mp3" || true
if command -v fc-cache >/dev/null 2>&1; then fc-cache -f "$HOME/.local/share/fonts" >/dev/null 2>&1 || true; fi

echo "[6/7] Installing InfoReel renderer, voice, fetch & reference helpers..."
cp -f render.py "$HOME/.newsreel/render.py"
cp -f tts.py "$HOME/.newsreel/tts.py"
cp -f imgsearch.py "$HOME/.newsreel/imgsearch.py"
cp -f fetch.py "$HOME/.newsreel/fetch.py"
cp -f ref_video.py "$HOME/.newsreel/ref_video.py"
cp -f studio.py "$HOME/.newsreel/studio.py"
cp -f image_frame.py "$HOME/.newsreel/image_frame.py"
cp -f commentary.py "$HOME/.newsreel/commentary.py"
cp -f creator.py "$HOME/.newsreel/creator.py"
cp -f premium.py "$HOME/.newsreel/premium.py"
cp -f motion.py "$HOME/.newsreel/motion.py"
cp -f creative.py "$HOME/.newsreel/creative.py"
cp -f creative_svg.py "$HOME/.newsreel/creative_svg.py"
cp -f creative_repair.py "$HOME/.newsreel/creative_repair.py"
cp -f adaptive.py "$HOME/.newsreel/adaptive.py"
cp -f intro_whoosh.wav "$HOME/.newsreel/intro_whoosh.wav"

echo "[7/7] Final checks..."
python3 -c "import json; print('python OK')" 2>/dev/null || python -c "import json; print('python OK')"

touch "$HOME/.termux/termux.properties"
sed -i '/^[[:space:]]*allow-external-apps[[:space:]]*=/d' "$HOME/.termux/termux.properties"
echo 'allow-external-apps=true' >> "$HOME/.termux/termux.properties"
termux-reload-settings || true

mkdir -p /sdcard/Movies/NewsReel/assets
touch /sdcard/Movies/NewsReel/assets/.nomedia
python -m py_compile "$HOME/.newsreel/"*.py
printf "5.1.8\n" > /sdcard/Movies/NewsReel/.studio_version.new
mv -f /sdcard/Movies/NewsReel/.studio_version.new /sdcard/Movies/NewsReel/.studio_version
touch /sdcard/Movies/NewsReel/.ready
if ! python -c "from PIL import Image, ImageDraw, ImageFont" 2>/dev/null; then
  pkg install -y python-pillow || python -m pip install Pillow || true
fi
if python -c "from PIL import Image, ImageDraw, ImageFont" 2>/dev/null; then
  printf "5.2.0\n" > /sdcard/Movies/NewsReel/.motion_version
else
  rm -f /sdcard/Movies/NewsReel/.motion_version
  echo "Motion Studio optional dependency Pillow missing; cinematic still ready."
fi

A=/sdcard/Movies/NewsReel/assets
ff() { ffmpeg -nostdin -v error -y "$@"; }
[ -s $A/boom.mp3 ] || ff -f lavfi -i "sine=f=55:d=0.7" -af "afade=t=out:st=0.05:d=0.65,volume=2" $A/boom.mp3
[ -s $A/whoosh.mp3 ] || ff -f lavfi -i "anoisesrc=color=pink:d=0.5:a=0.6" -af "highpass=f=600,lowpass=f=4000,afade=t=in:d=0.3,afade=t=out:st=0.3:d=0.2" $A/whoosh.mp3
[ -s $A/bgm.mp3 ] || ff -f lavfi -i "aevalsrc=0.12*(sin(2*PI*220*t)+sin(2*PI*277*t)+sin(2*PI*330*t))*(0.6+0.4*sin(2*PI*2*t)):d=16" -af "lowpass=f=900" $A/bgm.mp3

echo ""
echo "=========================================="
echo " InfoReel 5.1.8 Premium Studio is READY!"
echo "=========================================="
echo "- Voices: Sarvam AI / ElevenLabs / Edge TTS (broadened auto-fallback) / Native"
echo "- Optional BGM: /sdcard/Movies/NewsReel/assets/bgm.mp3 (or bgm_tense.mp3, bgm_tech.mp3, bgm_breaking.mp3, bgm_calm.mp3)"
echo "- Optional SFX: /sdcard/Movies/NewsReel/assets/boom.mp3 & whoosh.mp3"
echo "- Optional Logo: /sdcard/Movies/NewsReel/assets/logo.png (or set @handle in Hold menu)"
echo "- Next: Run InfoReel/main.js in AutoJs6. yt-dlp: public reference URLs; else direct mp4/webm only."

if be=$(python "$HOME/.newsreel/creative.py" --probe 2>/dev/null); then
  printf "6.0.0 %s\n" "$be" > /sdcard/Movies/NewsReel/.creative_version
  echo "Dynamic Creative Studio 6.0 READY: $be"
else
  rm -f /sdcard/Movies/NewsReel/.creative_version
  echo "Dynamic mode optional: run bash termux/creative_setup.sh from project. Legacy modes ready."
fi

if [ -f /sdcard/Movies/NewsReel/.creative_version ]; then
  bash adaptive_setup.sh || echo "Adaptive mode optional; existing modes ready. Retry bash termux/adaptive_setup.sh."
fi
