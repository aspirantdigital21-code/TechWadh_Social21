import hashlib
import io
import json
import os
import re
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageOps

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "_versus_cache", "cutouts")
os.makedirs(CACHE_DIR, exist_ok=True)

HEADERS = {"User-Agent": "TechWadhVersusStudio/4.3 (contact: local-render)"}
_LANCZOS = getattr(getattr(Image, "Resampling", Image), "LANCZOS")

LANDMARK_KEYWORDS = (
    "taj mahal", "mount fuji", "fuji", "temple", "palace", "fort",
    "city", "skyline", "mountain", "beach", "bridge", "tower", "gate",
    "statue", "monument", "valley", "waterfall", "lake", "river",
    "gateway of india", "red fort", "qutub minar", "burj khalifa",
    "eiffel", "shibuya", "tokyo tower", "darwaza", "mahal",
)

BAD_IMG_WORDS = (
    "flag_of_", "locator_map", "map_of_", "_map.", "_map_", "route_map",
    "railway_map", "line_map", "diagram", "chart", "coat_of_arms", "emblem",
    "seal_of_", "location_", ".svg", "network_map", "system_map",
    "blank_map", "atlas", "infographic", "wikimedia-logo", "commons-logo",
)


def is_bad_thumbnail(url_or_name):
    s = str(url_or_name or "").lower()
    return any(k in s for k in BAD_IMG_WORDS)


def is_landmark_query(query):
    q = str(query or "").lower()
    return any(k in q for k in LANDMARK_KEYWORDS)


def has_real_transparency(img):
    """Reject fake checkerboard JPGs; accept only true transparent RGBA cutouts."""
    if img is None:
        return False
    if img.mode not in ("RGBA", "LA") and "transparency" not in img.info:
        return False
    rgba = img.convert("RGBA")
    alpha = rgba.getchannel("A")
    w, h = alpha.size
    if w < 16 or h < 16:
        return False
    corners = [
        alpha.getpixel((0, 0)),
        alpha.getpixel((w - 1, 0)),
        alpha.getpixel((0, h - 1)),
        alpha.getpixel((w - 1, h - 1)),
    ]
    if sum(1 for c in corners if c < 30) < 3:
        return False
    hist = alpha.histogram()
    total = float(w * h)
    transparent = sum(hist[:30])
    ratio = transparent / max(total, 1.0)
    return 0.08 <= ratio <= 0.92


def fetch_transparent_wikimedia_png(query, out_path, fallback_query=None):
    """
    Search Wikimedia Commons directly for real transparent PNG cutouts
    (zero extra CPU on Termux). Returns out_path if a clean cutout PNG is found.
    """
    queries = []
    for raw_q in (query, fallback_query):
        cq = re.sub(
            r"\b(transparent|png|cutout|vector|icon|isolated|photo|image)\b",
            "",
            str(raw_q or ""),
            flags=re.IGNORECASE,
        ).strip()
        if cq and cq not in queries:
            queries.append(cq)

    for clean_q in queries:
        if is_landmark_query(clean_q):
            continue
        try:
            enc = urllib.parse.quote(f"{clean_q} png")
            url = (
                "https://commons.wikimedia.org/w/api.php?action=query&format=json"
                f"&generator=search&gsrnamespace=6&gsrsearch={enc}&gsrlimit=8"
                "&prop=imageinfo&iiprop=url|mime|size&iiurlwidth=720"
            )
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=9) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            pages = (data.get("query") or {}).get("pages") or {}
            sorted_pages = sorted(pages.values(), key=lambda p: p.get("index", 99))
            for p in sorted_pages:
                title = str(p.get("title") or "")
                if is_bad_thumbnail(title):
                    continue
                infos = p.get("imageinfo") or []
                if not infos:
                    continue
                info = infos[0]
                mime = str(info.get("mime") or "").lower()
                if "png" not in mime:
                    continue
                img_url = info.get("thumburl") or info.get("url")
                if not img_url or is_bad_thumbnail(img_url):
                    continue
                ireq = urllib.request.Request(img_url, headers=HEADERS)
                with urllib.request.urlopen(ireq, timeout=10) as ir:
                    raw = ir.read()
                if len(raw) < 2500:
                    continue
                img = Image.open(io.BytesIO(raw))
                if not has_real_transparency(img):
                    continue
                rgba = img.convert("RGBA")
                bbox = rgba.getbbox()
                if bbox:
                    rgba = rgba.crop(bbox)
                if rgba.width < 80 or rgba.height < 80:
                    continue
                rgba.save(out_path, "PNG")
                return out_path
        except Exception:
            continue
    return None


def remove_plain_bg_offline(img, thresh=34):
    """
    Fast C-level Pillow floodfill from all 4 corners for studio/white-bg photos
    (currency notes, cars, bikes, products). Zero ML / zero RAM spike on Termux.
    """
    rgba = img.convert("RGBA")
    w, h = rgba.size
    if w < 32 or h < 32:
        return rgba

    # Work at reasonable resolution for speed on mobile
    work = rgba.copy()
    if max(w, h) > 720:
        work.thumbnail((720, 720), _LANCZOS)
    ww, wh = work.size

    corners = [
        work.getpixel((0, 0)),
        work.getpixel((ww - 1, 0)),
        work.getpixel((0, wh - 1)),
        work.getpixel((ww - 1, wh - 1)),
    ]
    r0, g0, b0, _ = corners[0]
    similar = sum(
        1
        for (r, g, b, _) in corners
        if abs(r - r0) < 30 and abs(g - g0) < 30 and abs(b - b0) < 30
    )
    # Require uniform studio/plain background (white, light gray, or solid backdrop)
    if similar < 3:
        return rgba

    for xy in ((0, 0), (ww - 1, 0), (0, wh - 1), (ww - 1, wh - 1)):
        try:
            ImageDraw.floodfill(work, xy, (0, 0, 0, 0), thresh=thresh)
        except Exception:
            pass

    if not has_real_transparency(work):
        return rgba

    # Soften jagged floodfill edges slightly
    alpha = work.getchannel("A").filter(ImageFilter.GaussianBlur(radius=1.0))
    work.putalpha(alpha)
    return work


def remove_bg_via_api(img_bytes):
    """Optional cloud cutout via remove.bg if REMOVE_BG_API_KEY env var is set."""
    api_key = os.environ.get("REMOVE_BG_API_KEY", "").strip()
    if not api_key:
        return None
    boundary = "----TechWadhCutoutBoundary"
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="image_file"; filename="input.png"\r\n'
        "Content-Type: image/png\r\n\r\n"
    ).encode("utf-8") + img_bytes + (
        f"\r\n--{boundary}\r\n"
        'Content-Disposition: form-data; name="size"\r\n\r\nauto\r\n'
        f"--{boundary}--\r\n"
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.remove.bg/v1/removebg",
        data=body,
        headers={
            "X-Api-Key": api_key,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return Image.open(io.BytesIO(resp.read())).convert("RGBA")
    except Exception:
        return None


def make_sticker_cutout(img, max_size=(540, 400), outline_px=9, shadow_blur=14):
    """
    Convert a transparent cutout into a viral Reels-style die-cut sticker:
    tight crop + crisp white sticker outline + deep soft 3D drop shadow.
    """
    rgba = img.convert("RGBA")
    bbox = rgba.getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    rgba = ImageOps.contain(rgba, max_size, _LANCZOS)

    pad = outline_px + shadow_blur + 18
    cw, ch = rgba.width + pad * 2, rgba.height + pad * 2
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    canvas.paste(rgba, (pad, pad), rgba)

    alpha = canvas.getchannel("A")
    # Crisp white die-cut sticker border
    k = max(3, outline_px * 2 + 1)
    dilated = alpha.filter(ImageFilter.MaxFilter(k))
    # Smooth outer rim slightly
    dilated = dilated.filter(ImageFilter.GaussianBlur(radius=1.2))
    dilated = dilated.point(lambda p: 255 if p > 110 else int(p * 2.2))

    outline = Image.new("RGBA", (cw, ch), (255, 255, 255, 255))
    outline.putalpha(dilated)

    # Soft 3D drop shadow underneath
    shadow = Image.new("RGBA", (cw, ch), (0, 0, 0, 175))
    shadow_alpha = dilated.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    shadow.putalpha(shadow_alpha)

    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, 12))
    out.alpha_composite(outline, (0, 0))
    out.alpha_composite(canvas, (0, 0))
    return out


def make_floating_sticker_card(img, side="left", target_size=(460, 320)):
    """
    Sleek floating die-cut sticker card for landmarks/scenery (Taj Mahal, Mt. Fuji)
    or complex photos where background is part of the scene.
    """
    accent = (56, 189, 248) if side == "right" else (250, 204, 21)
    cw, ch = target_size
    photo = ImageOps.fit(img.convert("RGB"), (cw, ch), _LANCZOS).convert("RGBA")

    radius = 26
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw, ch], radius=radius, fill=255)
    photo.putalpha(mask)

    pad = 36
    canvas = Image.new("RGBA", (cw + pad * 2, ch + pad * 2), (0, 0, 0, 0))

    sh = Image.new("L", (cw + pad * 2, ch + pad * 2), 0)
    ImageDraw.Draw(sh).rounded_rectangle(
        [pad, pad + 14, pad + cw, pad + ch + 14], radius=radius, fill=205
    )
    sh = sh.filter(ImageFilter.GaussianBlur(radius=16))
    sh_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 255))
    sh_layer.putalpha(sh)
    canvas.alpha_composite(sh_layer)

    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        [pad - 4, pad - 4, pad + cw + 4, pad + ch + 4],
        radius=radius + 4,
        outline=(*accent, 190),
        width=6,
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius=5))
    canvas.alpha_composite(glow)

    canvas.paste(photo, (pad, pad), photo)
    ImageDraw.Draw(canvas).rounded_rectangle(
        [pad, pad, pad + cw, pad + ch],
        radius=radius,
        outline=(255, 255, 255, 245),
        width=6,
    )
    return canvas


def prepare_versus_subject(image_path, query="", side="left", max_size=(540, 400)):
    """
    Main entry point returning (RGBA_Image, is_cutout_bool):
      1. Cache lookup
      2. Landmark check -> floating sticker card
      3. Real transparent PNG -> viral white-outline die-cut sticker
      4. Optional remove.bg API -> die-cut sticker
      5. Offline plain-bg floodfill -> die-cut sticker
      6. Fallback -> floating sticker card
    """
    if not image_path or not os.path.exists(image_path):
        return None, False

    try:
        mtime = int(os.path.getmtime(image_path))
    except Exception:
        mtime = 0
    key_raw = f"v1|{query}|{os.path.basename(image_path)}|{mtime}|{side}|{max_size}"
    key = hashlib.md5(key_raw.encode("utf-8")).hexdigest()
    cached_cut = os.path.join(CACHE_DIR, f"{key}_cut.png")
    cached_card = os.path.join(CACHE_DIR, f"{key}_card.png")

    if os.path.exists(cached_cut):
        try:
            return Image.open(cached_cut).convert("RGBA"), True
        except Exception:
            pass
    if os.path.exists(cached_card):
        try:
            return Image.open(cached_card).convert("RGBA"), False
        except Exception:
            pass

    try:
        img = Image.open(image_path)
    except Exception:
        return None, False

    is_cut = False
    if is_landmark_query(query):
        result = make_floating_sticker_card(img, side=side)
    elif has_real_transparency(img):
        result = make_sticker_cutout(img, max_size=max_size)
        is_cut = True
    else:
        api_cut = None
        if os.environ.get("REMOVE_BG_API_KEY", "").strip():
            try:
                with open(image_path, "rb") as f:
                    api_cut = remove_bg_via_api(f.read())
            except Exception:
                api_cut = None

        if api_cut and has_real_transparency(api_cut):
            result = make_sticker_cutout(api_cut, max_size=max_size)
            is_cut = True
        else:
            offline = remove_plain_bg_offline(img)
            if has_real_transparency(offline):
                result = make_sticker_cutout(offline, max_size=max_size)
                is_cut = True
            else:
                result = make_floating_sticker_card(img, side=side)

    try:
        result.save(cached_cut if is_cut else cached_card, "PNG")
    except Exception:
        pass
    return result, is_cut
