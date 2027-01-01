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
MODEL_DIR = os.path.join(BASE_DIR, "_versus_cache", "models")
os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)

HEADERS = {"User-Agent": "TechWadhVersusStudio/4.4 (contact: local-render)"}
_LANCZOS = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
_U2NETP_SESSION = None
_U2NETP_FAILED = False

LANDMARK_KEYWORDS = (
    "taj mahal", "mount fuji", "fuji", "temple", "palace", "fort",
    "city", "skyline", "mountain", "beach", "bridge", "tower", "gate",
    "statue", "monument", "valley", "waterfall", "lake", "river",
    "gateway of india", "red fort", "qutub minar", "burj khalifa",
    "eiffel", "shibuya", "tokyo tower", "darwaza", "mahal",
)

WIDE_OBJECT_KEYWORDS = (
    "rupee", "yen", "dollar", "euro", "pound", "note", "banknote",
    "currency", "bill", "train", "shinkansen", "vande bharat", "express",
    "car", "sedan", "suv", "bike", "motorcycle", "scooter",
)

BAD_IMG_WORDS = (
    "flag_of_", "locator_map", "map_of_", "_map.", "_map_", "route_map",
    "railway_map", "line_map", "diagram", "chart", "coat_of_arms", "emblem",
    "seal_of_", "location_", ".svg", "network_map", "system_map",
    "blank_map", "atlas", "infographic", "wikimedia-logo", "commons-logo",
    "shinkansen_map", "kyushu_shinkansen", "route", "corridor", "network",
    "schematic", "plan_of_", "layout_of_",
)


def is_bad_thumbnail(url_or_name):
    s = str(url_or_name or "").lower()
    return any(k in s for k in BAD_IMG_WORDS)


def is_landmark_query(query):
    q = str(query or "").lower()
    return any(k in q for k in LANDMARK_KEYWORDS)


def is_wide_object_query(query):
    q = str(query or "").lower()
    return any(k in q for k in WIDE_OBJECT_KEYWORDS)


def looks_like_map_or_diagram(img_or_path):
    """
    Visual pixel heuristic to reject flat-colored route maps / diagrams
    (e.g. Kyushu Shinkansen map) even when filename has no 'map' word.
    Checks for flat pastel ocean-blue in BOTH top and bottom halves so real
    outdoor sky photos are never falsely rejected.
    """
    try:
        img = Image.open(img_or_path) if isinstance(img_or_path, str) else img_or_path
        small = img.convert("RGB").resize((96, 96), Image.Resampling.BILINEAR)
        px = small.load()

        top_ocean = 0
        bot_ocean = 0
        flat_land = 0
        total = 96 * 96
        half = total // 2

        for y in range(96):
            for x in range(96):
                r, g, b = px[x, y]
                # Flat cartographic ocean blue/cyan
                if 145 <= r <= 230 and 185 <= g <= 248 and 205 <= b <= 255 and (b - r) >= 14:
                    if y < 48:
                        top_ocean += 1
                    else:
                        bot_ocean += 1
                # Flat cartographic light gray / beige landmass
                elif 205 <= r <= 248 and 205 <= g <= 248 and 195 <= b <= 245 and max(r, g, b) - min(r, g, b) <= 22:
                    flat_land += 1

        top_ratio = top_ocean / float(half)
        bot_ratio = bot_ocean / float(half)
        ocean_ratio = (top_ocean + bot_ocean) / float(total)
        land_ratio = flat_land / float(total)

        # Route maps have flat ocean in both halves + flat gray/beige land
        if top_ratio > 0.14 and bot_ratio > 0.14 and (ocean_ratio + land_ratio) > 0.62:
            return True
        if ocean_ratio > 0.38 and bot_ratio > 0.25 and (ocean_ratio + land_ratio) > 0.72:
            return True
        return False
    except Exception:
        return False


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
    if sum(1 for c in corners if c < 35) < 3:
        return False
    hist = alpha.histogram()
    total = float(w * h)
    transparent = sum(hist[:35])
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
            r"\b(transparent|png|cutout|vector|icon|isolated|photo|image|modern|close\s*up)\b",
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


def _get_u2netp_session():
    """
    Lazy-load lightweight u2netp.onnx (~4.7MB) ONLY if onnxruntime + numpy
    are installed in Termux. Completely optional and gracefully skipped otherwise.
    """
    global _U2NETP_SESSION, _U2NETP_FAILED
    if _U2NETP_SESSION is not None:
        return _U2NETP_SESSION
    if _U2NETP_FAILED:
        return None
    try:
        import numpy as _np  # noqa: F401
        import onnxruntime as ort
    except Exception:
        _U2NETP_FAILED = True
        return None

    model_path = os.path.join(MODEL_DIR, "u2netp.onnx")
    if not os.path.exists(model_path) or os.path.getsize(model_path) < 1_000_000:
        url = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx"
        tmp_path = model_path + ".part"
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as resp, open(tmp_path, "wb") as f:
                f.write(resp.read())
            if os.path.getsize(tmp_path) > 1_000_000:
                os.replace(tmp_path, model_path)
            else:
                os.remove(tmp_path)
                _U2NETP_FAILED = True
                return None
        except Exception:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
            _U2NETP_FAILED = True
            return None

    try:
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.inter_op_num_threads = 1
        _U2NETP_SESSION = ort.InferenceSession(model_path, sess_options=opts, providers=["CPUExecutionProvider"])
        return _U2NETP_SESSION
    except Exception:
        _U2NETP_FAILED = True
        return None


def remove_bg_local_onnx(img):
    """Run local 4.7MB u2netp.onnx cutout if onnxruntime + numpy are available."""
    sess = _get_u2netp_session()
    if sess is None:
        return None
    try:
        import numpy as np

        rgb = img.convert("RGB")
        orig_w, orig_h = rgb.size
        inp = rgb.resize((320, 320), _LANCZOS)
        arr = np.asarray(inp, dtype=np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        arr = (arr - mean) / std
        tensor = np.transpose(arr, (2, 0, 1))[None, :, :, :]

        inp_name = sess.get_inputs()[0].name
        out = sess.run(None, {inp_name: tensor})[0]
        pred = out[0, 0]
        p_min, p_max = float(pred.min()), float(pred.max())
        if p_max - p_min < 1e-4:
            return None
        norm = (pred - p_min) / (p_max - p_min)
        mask_arr = (norm * 255.0).clip(0, 255).astype(np.uint8)
        mask = Image.fromarray(mask_arr, mode="L").resize((orig_w, orig_h), _LANCZOS)
        # Clean crisp foreground matte
        mask = mask.point(lambda p: 0 if p < 45 else (255 if p > 185 else int((p - 45) * 255 / 140)))

        rgba = rgb.convert("RGBA")
        rgba.putalpha(mask)
        return rgba if has_real_transparency(rgba) else None
    except Exception:
        return None


def remove_bg_via_hf_space(img_bytes):
    """
    Free cloud AI background removal via public Gradio HuggingFace Spaces
    (zero API key, zero phone CPU). Gracefully returns None on timeout/rate-limit.
    """
    if os.environ.get("VERSUS_DISABLE_CLOUD_CUTOUT", "").strip() == "1":
        return None

    spaces = [
        ("https://briaai-bria-rmbg-1-4.hf.space", "predict"),
        ("https://not-lain-background-removal.hf.space", "image"),
    ]
    boundary = "----TechWadhHFCutout"

    for base_url, api_name in spaces:
        try:
            # 1. Upload image to Gradio /gradio_api/upload (or /upload)
            body = (
                f"--{boundary}\r\n"
                'Content-Disposition: form-data; name="files"; filename="subject.png"\r\n'
                "Content-Type: image/png\r\n\r\n"
            ).encode("utf-8") + img_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

            uploaded_path = None
            api_prefix = "/gradio_api"
            for prefix in ("/gradio_api", ""):
                try:
                    req = urllib.request.Request(
                        f"{base_url}{prefix}/upload",
                        data=body,
                        headers={
                            **HEADERS,
                            "Content-Type": f"multipart/form-data; boundary={boundary}",
                        },
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        up = json.loads(resp.read().decode("utf-8"))
                    if isinstance(up, list) and up:
                        uploaded_path = up[0]
                        api_prefix = prefix
                        break
                except Exception:
                    continue

            if not uploaded_path:
                continue

            # 2. Trigger Gradio call endpoint
            payload = json.dumps({
                "data": [{"path": uploaded_path, "meta": {"_type": "gradio.FileData"}}]
            }).encode("utf-8")
            call_req = urllib.request.Request(
                f"{base_url}{api_prefix}/call/{api_name}",
                data=payload,
                headers={**HEADERS, "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(call_req, timeout=10) as resp:
                call_res = json.loads(resp.read().decode("utf-8"))
            event_id = call_res.get("event_id")
            if not event_id:
                continue

            # 3. Read SSE result stream for output PNG URL
            sse_req = urllib.request.Request(
                f"{base_url}{api_prefix}/call/{api_name}/{event_id}",
                headers=HEADERS,
            )
            out_url = None
            with urllib.request.urlopen(sse_req, timeout=16) as resp:
                raw_sse = resp.read().decode("utf-8", errors="ignore")
            for line in raw_sse.splitlines():
                if not line.startswith("data:"):
                    continue
                chunk = line[5:].strip()
                if not chunk or chunk == "null":
                    continue
                try:
                    parsed = json.loads(chunk)
                except Exception:
                    continue
                if isinstance(parsed, list) and parsed:
                    item = parsed[0]
                    if isinstance(item, dict):
                        out_url = item.get("url")
                        if not out_url and item.get("path"):
                            out_url = f"{base_url}{api_prefix}/file={item['path']}"
                    elif isinstance(item, list) and item and isinstance(item[0], dict):
                        out_url = item[0].get("url")
                if out_url:
                    break

            if not out_url:
                continue

            dl_req = urllib.request.Request(out_url, headers=HEADERS)
            with urllib.request.urlopen(dl_req, timeout=12) as ir:
                out_img = Image.open(io.BytesIO(ir.read())).convert("RGBA")
            if has_real_transparency(out_img):
                return out_img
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
    if similar < 3:
        return rgba

    for xy in ((0, 0), (ww - 1, 0), (0, wh - 1), (ww - 1, wh - 1)):
        try:
            ImageDraw.floodfill(work, xy, (0, 0, 0, 0), thresh=thresh)
        except Exception:
            pass

    if not has_real_transparency(work):
        return rgba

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
    k = max(3, outline_px * 2 + 1)
    dilated = alpha.filter(ImageFilter.MaxFilter(k))
    dilated = dilated.filter(ImageFilter.GaussianBlur(radius=1.2))
    dilated = dilated.point(lambda p: 255 if p > 110 else int(p * 2.2))

    outline = Image.new("RGBA", (cw, ch), (255, 255, 255, 255))
    outline.putalpha(dilated)

    shadow = Image.new("RGBA", (cw, ch), (0, 0, 0, 175))
    shadow_alpha = dilated.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    shadow.putalpha(shadow_alpha)

    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, 12))
    out.alpha_composite(outline, (0, 0))
    out.alpha_composite(canvas, (0, 0))
    return out


def make_floating_sticker_card(img, side="left", query="", target_size=(460, 320)):
    """
    Aspect-safe floating sticker card:
      - Wide objects / banknotes (aspect >= 1.72 or currency/train/car queries)
        use ImageOps.contain so edges (e.g. 500 Rupee / 10000 Yen notes) NEVER crop.
      - Standard photos / landmarks use sleek rounded editorial framing.
    """
    accent = (56, 189, 248) if side == "right" else (250, 204, 21)
    rgb = img.convert("RGB")
    aspect = rgb.width / float(max(1, rgb.height))

    if aspect >= 1.72 or is_wide_object_query(query):
        photo = ImageOps.contain(rgb, (540, 320), _LANCZOS).convert("RGBA")
        cw, ch = photo.size
        radius = 18
    else:
        cw, ch = target_size
        photo = ImageOps.fit(rgb, (cw, ch), _LANCZOS).convert("RGBA")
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
      2. Landmark check -> aspect-safe floating sticker card
      3. Real transparent PNG -> viral white-outline die-cut sticker
      4. Optional remove.bg API -> die-cut sticker
      5. Local lightweight u2netp.onnx (if onnxruntime installed) -> die-cut sticker
      6. Free cloud HuggingFace Space AI cutout -> die-cut sticker
      7. Offline plain-bg floodfill -> die-cut sticker
      8. Fallback -> aspect-safe floating sticker card (zero banknote/object crop)
    """
    if not image_path or not os.path.exists(image_path):
        return None, False

    try:
        mtime = int(os.path.getmtime(image_path))
    except Exception:
        mtime = 0
    key_raw = f"v2|{query}|{os.path.basename(image_path)}|{mtime}|{side}|{max_size}"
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
        result = make_floating_sticker_card(img, side=side, query=query)
    elif has_real_transparency(img):
        result = make_sticker_cutout(img, max_size=max_size)
        is_cut = True
    else:
        cut_img = None
        # Prepare compact PNG bytes once for any cloud AI step
        raw_bytes = None
        try:
            tmp_rgb = img.convert("RGB")
            tmp_rgb.thumbnail((720, 720), _LANCZOS)
            buf = io.BytesIO()
            tmp_rgb.save(buf, format="PNG")
            raw_bytes = buf.getvalue()
        except Exception:
            raw_bytes = None

        if raw_bytes and os.environ.get("REMOVE_BG_API_KEY", "").strip():
            cut_img = remove_bg_via_api(raw_bytes)

        if cut_img is None:
            cut_img = remove_bg_local_onnx(img)

        if cut_img is None and raw_bytes:
            cut_img = remove_bg_via_hf_space(raw_bytes)

        if cut_img is not None and has_real_transparency(cut_img):
            result = make_sticker_cutout(cut_img, max_size=max_size)
            is_cut = True
        else:
            offline = remove_plain_bg_offline(img)
            if has_real_transparency(offline):
                result = make_sticker_cutout(offline, max_size=max_size)
                is_cut = True
            else:
                result = make_floating_sticker_card(img, side=side, query=query)

    try:
        result.save(cached_cut if is_cut else cached_card, "PNG")
    except Exception:
        pass
    return result, is_cut
