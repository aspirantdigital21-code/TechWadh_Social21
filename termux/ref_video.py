#!/usr/bin/env python3
"""Reference clip from local/public video: process + optional --download."""
import json
import hashlib
import math
import os
import re
import subprocess
import sys
from pathlib import Path

CANVAS_W = 1080
CANVAS_H = 1920
MAX_REF_DURATION = 20.0
FPS = 25
TOP_SAFE_ZONE = 70
BOTTOM_SAFE_ZONE = 150
CAPTION_HEIGHT = 270
MIN_AI_HEIGHT = 480
MIN_REF_HEIGHT = 360
MAX_REF_HEIGHT = 1040

def make_even(n):
    n = int(round(n))
    return n if n % 2 == 0 else n - 1


def compute_option_b_layout(src_w, src_h, panel_scale=1.0):
    """
    Option B Dynamic Layout for 1080x1920 (9:16):
      TOP:    AI-generated visual panel (independent, non-overlapping)
      MIDDLE: Reference video panel (sized dynamically by orientation)
      BOTTOM: Independent Hindi caption panel (above Shorts/Reels UI safe zone)
    """
    if src_w <= 0 or src_h <= 0:
        src_w, src_h = 16, 9

    aspect = float(src_w) / float(src_h)
    if aspect > 1.15:
        orientation = "landscape"
        base_ref_h = int(CANVAS_W / aspect)
        ref_h = max(MIN_REF_HEIGHT, min(680, base_ref_h))
    elif aspect < 0.85:
        orientation = "portrait"
        ref_h = max(720, min(MAX_REF_HEIGHT, int(920 * panel_scale)))
    else:
        orientation = "square"
        ref_h = max(620, min(880, int(760 * panel_scale)))

    if orientation == "landscape":
        ref_h = max(MIN_REF_HEIGHT, min(720, int(ref_h * panel_scale)))
    elif orientation == "square":
        ref_h = max(560, min(900, int(ref_h * panel_scale)))

    caption_h = CAPTION_HEIGHT
    caption_y = CANVAS_H - BOTTOM_SAFE_ZONE - caption_h
    usable_top_h = caption_y - TOP_SAFE_ZONE

    if ref_h > usable_top_h - MIN_AI_HEIGHT:
        ref_h = usable_top_h - MIN_AI_HEIGHT

    ref_h = make_even(max(MIN_REF_HEIGHT, ref_h))
    ai_h = make_even(usable_top_h - ref_h)

    ai_panel = {
        "x": 0,
        "y": TOP_SAFE_ZONE,
        "width": CANVAS_W,
        "height": ai_h,
        "aspect_ratio": round(CANVAS_W / float(ai_h), 3),
        "recommended_ratio": _nearest_ai_ratio(CANVAS_W / float(ai_h)),
    }
    ref_panel = {
        "x": 0,
        "y": TOP_SAFE_ZONE + ai_h,
        "width": CANVAS_W,
        "height": ref_h,
        "aspect_ratio": round(CANVAS_W / float(ref_h), 3),
    }
    caption_panel = {
        "x": 40,
        "y": caption_y,
        "width": CANVAS_W - 80,
        "height": caption_h,
    }
    return {
        "canvas": {"width": CANVAS_W, "height": CANVAS_H},
        "orientation": orientation,
        "source_aspect": round(aspect, 3),
        "safe_zones": {"top": TOP_SAFE_ZONE, "bottom": BOTTOM_SAFE_ZONE},
        "ai_panel": ai_panel,
        "ref_panel": ref_panel,
        "caption_panel": caption_panel,
        "layout_mode": "option_b_dynamic",
    }


def _nearest_ai_ratio(ratio):
    choices = [
        ("16:9", 16 / 9),
        ("4:3", 4 / 3),
        ("1:1", 1.0),
        ("3:4", 3 / 4),
        ("9:16", 9 / 16),
    ]
    return min(choices, key=lambda c: abs(c[1] - ratio))[0]


def ffprobe_info(video_path):
    cmd = [
        "ffprobe", "-v", "quiet", "-print_format", "json",
        "-show_format", "-show_streams", str(video_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {proc.stderr[:200]}")
    data = json.loads(proc.stdout or "{}")
    vstream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if not vstream:
        raise RuntimeError("No video stream found")
    w = int(vstream.get("width", 0))
    h = int(vstream.get("height", 0))
    # Handle rotation metadata
    rot = 0
    tags = vstream.get("tags") or {}
    if "rotate" in tags:
        try:
            rot = int(tags["rotate"])
        except Exception:
            rot = 0
    for sd in vstream.get("side_data_list") or []:
        if "rotation" in sd:
            try:
                rot = int(sd["rotation"])
            except Exception:
                pass
    if abs(rot) % 180 == 90:
        w, h = h, w
    dur = float((data.get("format") or {}).get("duration") or vstream.get("duration") or 0.0)
    return {"width": w, "height": h, "duration": round(dur, 3), "rotation": rot}


def run(args):
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", *map(str, args)], check=True, capture_output=True, text=True, timeout=300)


def file_hash(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()


def process(job, cfg):
    src = Path(cfg["input"])
    info = ffprobe_info(src)
    start = max(0.0, float(cfg.get("start_time", 0)))
    end = min(info["duration"], float(cfg.get("end_time") or start + MAX_REF_DURATION), start + MAX_REF_DURATION)
    if end - start < 1 / FPS - 1e-6:
        raise ValueError("Clip must contain at least one output frame")
    x, y, w, h = [float(v) / 100 for v in cfg.get("crop") or (0, 0, 100, 100)]
    if not (0 <= x < 1 and 0 <= y < 1 and 0.1 <= w <= 1 - x + 1e-6 and 0.1 <= h <= 1 - y + 1e-6):
        raise ValueError("Crop galat hai (x,y,width,height percent)")
    cw, ch = make_even(info["width"] * w), make_even(info["height"] * h)
    layout = compute_option_b_layout(cw, ch, float(cfg.get("panel_scale", 1)))
    pw, ph = layout["ref_panel"]["width"], layout["ref_panel"]["height"]
    fit = cfg.get("fit_mode", "fill")
    if fit not in ("fit", "fill"):
        raise ValueError("Invalid fit mode")
    scale = (f"scale={pw}:{ph}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
             f"pad={pw}:{ph}:(ow-iw)/2:(oh-ih)/2:color=0x0B1020" if fit == "fit" else
             f"scale={pw}:{ph}:force_original_aspect_ratio=increase,crop={pw}:{ph}")
    vf = (f"crop={cw}:{ch}:{int(info['width'] * x)}:{int(info['height'] * y)}," + scale + f",setsar=1,fps={FPS}")
    strength = max(6, min(50, int(cfg.get("blur_strength", 28))))
    if cfg.get("blur", True):
        vf += f",boxblur={strength}:2"
    out = job / "ref_processed.mp4"
    tmp = job / "ref_processed.tmp.mp4"
    run(["-ss", f"{start:.3f}", "-i", src, "-t", f"{end - start:.3f}", "-an", "-vf", vf,
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", tmp])
    tmp.replace(out)
    duration = ffprobe_info(out)["duration"]
    preview = make_preview(job, out, layout)
    source_hash = file_hash(src)
    return {
        "status": "OK",
        "source_hash": source_hash,
        "processed_hash": file_hash(out),
        "panel_scale": float(cfg.get("panel_scale", 1)),
        "fit_mode": fit,
        "blur_strength": strength,
        "description": str(cfg.get("description", "")),
        "source_title": cfg.get("source_title"),
        "source_publisher": cfg.get("source_publisher"),
        "processed_path": str(out),
        "preview_video": str(preview),
        "layout": layout,
        "orientation": layout["orientation"],
        "selected_duration": duration,
        "start_time": start,
        "end_time": end,
        "source_width": info["width"],
        "source_height": info["height"],
        "source_duration": info["duration"],
        "crop": cfg.get("crop") or [0, 0, 100, 100],
        "blur": bool(cfg.get("blur", True)),
        "audio_muted": True,
        "source_url": cfg.get("source_url"),
        "input_path": str(src),
    }


def make_preview(job, clip, layout):
    """Playable 1080x1920: sample visual on top, moving clip in the middle, sample Hindi caption below."""
    ai, ref, cap = layout["ai_panel"], layout["ref_panel"], layout["caption_panel"]
    ass = job / "ref_sample.ass"
    ass.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,Outline,Alignment
Style: S,Noto Sans Devanagari,72,&H00FFFFFF,&H00000000,4,5
[Events]
Format: Layer,Start,End,Style,Text
Dialogue: 0,0:00:00.00,0:00:30.00,S,{{\\pos(540,{ai['y'] + ai['height'] // 2})}}SAMPLE AI VISUAL
Dialogue: 0,0:00:00.00,0:00:30.00,S,{{\\pos(540,{cap['y'] + cap['height'] // 2})}}यह हिंदी कैप्शन का नमूना है
""", encoding="utf-8")
    out = job / "ref_preview.mp4"
    dur = ffprobe_info(clip)["duration"]
    # Representative upper-panel sample (gradient + label) instead of blank
    fc = (
        f"color=c=0x0B1020:s=1080x1920:r=25,"
        f"drawbox=x=0:y={ai['y']}:w=1080:h={ai['height']}:color=0x1E3A5F:t=fill,"
        f"drawbox=x=40:y={ai['y'] + 20}:w=1000:h={max(40, ai['height'] - 40)}:color=0x2A5080:t=fill[bg];"
        f"[bg][0:v]overlay=0:{ref['y']},ass='{ass}'[v]"
    )
    run(["-i", clip, "-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.3f}",
         "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", out])
    return out


def download_reference(job, cfg):
    """Download authorized/public video URL to job/ref_raw.mp4. Never bypass DRM/private."""
    url = str(cfg.get("url") or "").strip()
    if not url.startswith("http"):
        raise ValueError("URL required")
    dest = job / ("ref_raw_" + hashlib.sha256(url.encode()).hexdigest()[:12] + ".mp4")
    tmp = dest.with_suffix(".download.mp4")
    tmp.unlink(missing_ok=True)
    # Block obvious private/DRM patterns
    blocked = ("drm", "widevine", "fairplay", "login", "subscribe", "paywall")
    low = url.lower()
    if any(b in low for b in ("widevine", "fairplay", "/private/", "/paywall/")):
        raise ValueError("Restricted source; use an authorized local file")
    # Prefer yt-dlp when available (public social / publisher pages)
    ytdlp = None
    for cand in ("yt-dlp", "youtube-dl"):
        try:
            subprocess.run([cand, "--version"], capture_output=True, check=True, timeout=10)
            ytdlp = cand
            break
        except Exception:
            continue
    if ytdlp:
        cmd = [
            ytdlp, "--no-playlist", "-f", "mp4/best[ext=mp4]/best",
            "--max-filesize", "120M", "--no-overwrites", "-o", str(tmp), "--", url,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
        if proc.returncode != 0 or not tmp.exists():
            err = (proc.stderr or proc.stdout or "download failed")[-400:]
            if any(b in err.lower() for b in blocked) or "private" in err.lower() or "sign in" in err.lower():
                raise ValueError("Private/DRM/restricted source — not downloaded: " + err[:200])
            raise ValueError("Unsupported or failed download: " + err[:200])
    else:
        # yt-dlp missing: only direct video file URLs
        if not re.search(r"\.(mp4|webm|mov)(\?|$)", url, re.I):
            raise ValueError(
                "yt-dlp unavailable — only direct video URLs (.mp4/.webm/.mov) supported. "
                "Run install.sh to install yt-dlp, or use a direct file URL / local path."
            )
        import urllib.request
        req = urllib.request.Request(url, headers={"User-Agent": "InfoReel/4.4"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if "video" not in ctype and "octet" not in ctype and not url.lower().endswith((".mp4", ".webm", ".mov")):
                raise ValueError(f"Not a direct video URL (Content-Type={ctype})")
            with tmp.open("wb") as out_file:
                size = 0
                while True:
                    data = resp.read(1024*1024)
                    if not data: break
                    size += len(data)
                    if size > 120*1024*1024: raise ValueError("Video exceeds 120 MB limit")
                    out_file.write(data)
    if not tmp.exists() or tmp.stat().st_size < 1000:
        raise ValueError("Downloaded file empty or too small")
    info = ffprobe_info(tmp)
    tmp.replace(dest)
    return {
        "status": "OK",
        "local_path": str(dest),
        "source_url": url,
        "width": info["width"],
        "height": info["height"],
        "duration": info["duration"],
    }


if __name__ == "__main__":
    # Modes:
    #   ref_video.py <job> <cfg.json> <out.json>
    #   ref_video.py --download <job> <cfg.json> <out.json>
    args = sys.argv[1:]
    try:
        if args and args[0] == "--verify":
            job,cfg_path,out_path=map(Path,args[1:4])
            meta=json.loads(cfg_path.read_text())
            result={"status":"OK","match":meta.get("processed_hash")==file_hash(job/"ref_processed.mp4")}
        elif args and args[0] == "--probe":
            job, cfg_path, out_path = Path(args[1]), Path(args[2]), Path(args[3])
            result = dict(ffprobe_info(json.loads(cfg_path.read_text())["input"]), status="OK")
        elif args and args[0] == "--download":
            job, cfg_path, out_path = Path(args[1]), Path(args[2]), Path(args[3])
            result = download_reference(job, json.loads(cfg_path.read_text(encoding="utf-8")))
        else:
            job, cfg_path, out_path = Path(args[0]), Path(args[1]), Path(args[2])
            result = process(job, json.loads(cfg_path.read_text(encoding="utf-8")))
    except Exception as err:
        result = {"status": "ERROR", "error": (getattr(err, "stderr", "") or str(err))[-400:]}
    tmp = out_path.with_suffix(".part")
    tmp.write_text(json.dumps(result), encoding="utf-8")
    tmp.replace(out_path)
