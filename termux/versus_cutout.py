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

HEADERS = {"User-Agent": "TechWadhVersusStudio/8.1 (contact: local-render)"}
_LANCZOS = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
_BICUBIC = getattr(getattr(Image, "Resampling", Image), "BICUBIC")
_U2NETP_SESSION = None
_U2NETP_FAILED = False

LANDMARK_KEYWORDS = (
    "taj mahal", "mount fuji", "fuji", "temple", "palace", "fort",
    "city", "skyline", "mountain", "beach", "beaches", "bridge", "tower", "gate",
    "statue", "monument", "valley", "waterfall", "lake", "river", "coast", "sunset",
    "gateway of india", "red fort", "qutub minar", "burj khalifa", "manali", "spiti",
    "baga", "palolem", "snow", "hill", "hills", "himalaya", "nightlife", "club",
    "eiffel", "shibuya", "tokyo tower", "n seoul tower", "darwaza", "mahal", "trek", "trekking",
    "market", "bazaar", "festival", "dance", "bhangra", "garba", "ghoomar", "lavani",
)

WIDE_OBJECT_KEYWORDS = (
    "rupee", "yen", "won", "dollar", "euro", "pound", "note", "banknote",
    "currency", "bill", "train", "shinkansen", "vande bharat", "express",
    "car", "sedan", "suv", "bike", "motorcycle", "scooter", "scooty",
)

TALL_OBJECT_KEYWORDS = (
    "glass", "lassi", "chaas", "buttermilk", "drink", "juice", "chai", "tea",
    "coffee", "cup", "bottle", "smartphone", "phone", "iphone", "galaxy",
    "saree", "lehenga", "ghagra", "attire", "woman", "dancer", "kahwa",
)

PRODUCT_QUERY_KEYWORDS = (
    "phone", "smartphone", "mobile", "iphone", "galaxy", "samsung", "lava",
    "xiaomi", "oneplus", "realme", "oppo", "vivo", "pixel", "laptop", "watch",
    "car", "suv", "sedan", "bike", "motorcycle", "scooter", "scooty", "train",
    "banknote", "note", "currency", "food", "dish", "drink", "chai", "coffee",
    "tea", "kahwa", "lassi", "chaas", "curry", "biryani", "pav", "thali",
)

PERSON_QUERY_KEYWORDS = (
    "actor", "actress", "cricketer", "singer", "leader", "pm", "president",
    "founder", "ceo", "king", "queen", "hero", "player", "star", "bollywood",
    "khan", "kohli", "dhoni", "modi", "sachin", "amitabh", "shah rukh",
    "woman", "girl", "dancer", "chori", "porgi", "saree", "ghagra", "bhangra",
    "garba", "ghoomar", "lavani",
)

BIO_REJECT_WORDS = (
    "born ", "politician", "actor", "actress", "cricketer", "singer", "minister",
    "member of", "player", "author", "journalist", "portrait", "headshot",
    "chief minister", "indian film", "film director", "businessman", "footballer",
    "musician", "comedian", "youtuber", "influencer", "legislator",
    "military", "general", "commander", "soldier", "officer", "qasem", "soleimani",
    "scholar", "writer", "poet", "sultan", "ruler", "governor", "senator",
    "mayor", "diplomat", "activist", "scientist", "professor", "judge", "lawyer",
)

FOOD_DRINK_KEYWORDS = (
    "tea", "chai", "kahwa", "sulaimani", "coffee", "lassi", "chaas", "drink",
    "juice", "food", "dish", "curry", "biryani", "pav", "kulcha", "thali",
    "litti", "chokha", "appam", "sadya", "rogan", "josh", "wazwan", "chaat",
    "samosa", "dosa", "idli", "paratha", "paneer", "sweets", "dessert", "kebab",
)

BUILDING_REJECT_WORDS = (
    "headquarters", "hq", "office", "building", "campus", "facade", "corporate",
    "exterior", "factory", "plant", "warehouse", "storefront", "shop_front",
    "noida", "gurgaon", "tower_building", "complex", "head_office",
)

BAD_IMG_WORDS = (
    "flag_of_", "locator_map", "map_of_", "_map.", "_map_", "route_map",
    "railway_map", "line_map", "diagram", "chart", "coat_of_arms", "emblem",
    "seal_of_", "location_", ".svg", "network_map", "system_map",
    "blank_map", "atlas", "infographic", "wikimedia-logo", "commons-logo",
    "shinkansen_map", "kyushu_shinkansen", "route", "corridor", "network",
    "schematic", "plan_of_", "layout_of_", "expo", "stall", "booth",
    "showroom_interior", "parking_lot", "office_building", "headquarters",
)

FILLER_QUERY_WORDS = (
    "transparent", "png", "cutout", "vector", "icon", "isolated", "photo",
    "image", "modern", "close", "up", "famous", "popular", "best", "top",
    "rented", "rental", "local", "traditional", "authentic", "indian", "japanese",
    "korean", "south", "goan", "himachali", "street", "style", "vibe", "vibes", "dream",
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


def is_tall_object_query(query):
    q = str(query or "").lower()
    return any(k in q for k in TALL_OBJECT_KEYWORDS)


def is_product_query(query):
    q = str(query or "").lower()
    return any(k in q for k in PRODUCT_QUERY_KEYWORDS)


def is_person_query(query):
    q = str(query or "").lower()
    return any(k in q for k in PERSON_QUERY_KEYWORDS)


def is_food_drink_query(query):
    q = str(query or "").lower()
    return any(k in q for k in FOOD_DRINK_KEYWORDS)


def is_rejected_biography(title, description, query):
    if is_person_query(query):
        return False
    blob = f"{title or ''} {description or ''}".lower()
    if any(k in blob for k in BIO_REJECT_WORDS):
        return True
    # Extra guard: food/drink queries (like "Sulaimani tea") must NEVER return human portraits
    if is_food_drink_query(query):
        if any(p in blob for p in ("man ", "woman ", "person", "people", "smiling", "face", "selfie", "celebrity", "leader", "president", "king")):
            return True
        # Reject Wikipedia biography pages whose description contains birth/death years e.g. "(1957-2020)"
        if re.search(r"\b(18|19|20)\d{2}\s*[-–]\s*((19|20)\d{2})?\b", str(description or "")):
            return True
    return False


def is_rejected_corporate_building(title, url_or_name, description, query):
    if is_landmark_query(query):
        return False
    if not is_product_query(query):
        return False
    url_blob = f"{title or ''} {url_or_name or ''}".lower()
    if any(k in url_blob for k in BUILDING_REJECT_WORDS):
        return True
    desc_low = str(description or "").lower()
    if any(c in desc_low for c in ("company", "corporation", "manufacturer", "conglomerate", "multinational")):
        if any(b in url_blob for b in ("hq", "office", "building", "campus", "tower", "noida", "seoul", "head")):
            return True
    return False


def is_mismatched_market_photo(title, url_or_name, query):
    """Prevent market/bazaar queries from returning empty daytime bridges/riverfronts."""
    q = str(query or "").lower()
    if not any(w in q for w in ("market", "bazaar", "shopping")):
        return False
    blob = f"{title or ''} {url_or_name or ''}".lower()
    return any(b in blob for b in ("riverfront", "bridge", "dam", "highway", "flyover", "canal"))


def strip_to_object_nouns(query, strip_places=None):
    q = str(query or "")
    if strip_places:
        for pl in strip_places:
            pl_s = str(pl or "").strip()
            if pl_s:
                q = re.sub(re.escape(pl_s), " ", q, flags=re.IGNORECASE)
    for w in FILLER_QUERY_WORDS:
        q = re.sub(rf"\b{re.escape(w)}\b", " ", q, flags=re.IGNORECASE)
    q = re.sub(r"[^A-Za-z0-9\s\-]", " ", q)
    return re.sub(r"\s+", " ", q).strip()


def looks_like_map_or_diagram(img_or_path):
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
                if 145 <= r <= 230 and 185 <= g <= 248 and 205 <= b <= 255 and (b - r) >= 14:
                    if y < 48:
                        top_ocean += 1
                    else:
                        bot_ocean += 1
                elif 205 <= r <= 248 and 205 <= g <= 248 and 195 <= b <= 245 and max(r, g, b) - min(r, g, b) <= 22:
                    flat_land += 1

        top_ratio = top_ocean / float(half)
        bot_ratio = bot_ocean / float(half)
        ocean_ratio = (top_ocean + bot_ocean) / float(total)
        land_ratio = flat_land / float(total)

        if top_ratio > 0.14 and bot_ratio > 0.14 and (ocean_ratio + land_ratio) > 0.62:
            return True
        if ocean_ratio > 0.38 and bot_ratio > 0.25 and (ocean_ratio + land_ratio) > 0.72:
            return True
        return False
    except Exception:
        return False


def has_real_transparency(img):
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


def fetch_transparent_wikimedia_png(query, out_path, fallback_query=None, strip_places=None):
    candidates = []
    for raw_q in (query, fallback_query):
        if not raw_q:
            continue
        nouns = strip_to_object_nouns(raw_q, strip_places=strip_places)
        if nouns and nouns not in candidates:
            candidates.append(nouns)
        parts = nouns.split()
        if len(parts) > 2:
            short_q = " ".join(parts[-2:])
            if short_q not in candidates:
                candidates.append(short_q)

    for clean_q in candidates:
        if is_landmark_query(clean_q):
            continue
        try:
            enc = urllib.parse.quote(f"{clean_q} filetype:bitmap")
            url = (
                "https://commons.wikimedia.org/w/api.php?action=query&format=json"
                f"&generator=search&gsrnamespace=6&gsrsearch={enc}&gsrlimit=10"
                "&prop=imageinfo&iiprop=url|mime|size&iiurlwidth=720"
            )
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            pages = (data.get("query") or {}).get("pages") or {}
            sorted_pages = sorted(pages.values(), key=lambda p: p.get("index", 99))
            for p in sorted_pages:
                title = str(p.get("title") or "")
                if is_bad_thumbnail(title) or is_rejected_biography(title, "", query):
                    continue
                if is_rejected_corporate_building(title, title, "", query):
                    continue
                if is_mismatched_market_photo(title, title, query):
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
                if is_rejected_corporate_building(title, img_url, "", query):
                    continue
                ireq = urllib.request.Request(img_url, headers=HEADERS)
                with urllib.request.urlopen(ireq, timeout=9) as ir:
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


def fetch_commons_scored_photo(query, out_path, fallback_query=None):
    queries = []
    for raw_q in (query, fallback_query):
        cq = re.sub(
            r"\b(transparent|png|cutout|vector|icon|isolated)\b",
            "",
            str(raw_q or ""),
            flags=re.IGNORECASE,
        ).strip()
        if cq and cq not in queries:
            queries.append(cq)

    for clean_q in queries:
        q_tokens = {w for w in re.findall(r"[a-z0-9]+", clean_q.lower()) if len(w) >= 3}
        try:
            enc = urllib.parse.quote(clean_q)
            url = (
                "https://commons.wikimedia.org/w/api.php?action=query&format=json"
                f"&generator=search&gsrnamespace=6&gsrsearch={enc}&gsrlimit=10"
                "&prop=imageinfo&iiprop=url|mime|size&iiurlwidth=800"
            )
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=9) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            pages = (data.get("query") or {}).get("pages") or {}
            scored = []
            for p in pages.values():
                title = str(p.get("title") or "")
                if is_bad_thumbnail(title) or is_rejected_biography(title, "", clean_q):
                    continue
                if is_rejected_corporate_building(title, title, "", clean_q):
                    continue
                if is_mismatched_market_photo(title, title, clean_q):
                    continue
                infos = p.get("imageinfo") or []
                if not infos:
                    continue
                info = infos[0]
                mime = str(info.get("mime") or "").lower()
                if not ("jpeg" in mime or "jpg" in mime or "png" in mime or "webp" in mime):
                    continue
                t_low = title.lower()
                hits = sum(1 for tok in q_tokens if tok in t_low)
                w = int(info.get("width") or 0)
                h = int(info.get("height") or 0)
                if w < 300 or h < 200:
                    continue
                score = hits * 10 - int(p.get("index", 10))
                if "png" in mime:
                    score += 2
                scored.append((score, info, title))

            scored.sort(key=lambda x: x[0], reverse=True)
            for _score, info, title in scored[:5]:
                img_url = info.get("thumburl") or info.get("url")
                if not img_url or is_bad_thumbnail(img_url):
                    continue
                if is_rejected_corporate_building(title, img_url, "", clean_q):
                    continue
                try:
                    ireq = urllib.request.Request(img_url, headers=HEADERS)
                    with urllib.request.urlopen(ireq, timeout=10) as ir:
                        raw = ir.read()
                    if len(raw) < 3500:
                        continue
                    img = Image.open(io.BytesIO(raw)).convert("RGBA")
                    if looks_like_map_or_diagram(img):
                        continue
                    img.save(out_path, "PNG")
                    return out_path
                except Exception:
                    continue
        except Exception:
            continue
    return None


def _get_u2netp_session():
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
        mask = mask.point(lambda p: 0 if p < 45 else (255 if p > 185 else int((p - 45) * 255 / 140)))

        rgba = rgb.convert("RGBA")
        rgba.putalpha(mask)
        return rgba if has_real_transparency(rgba) else None
    except Exception:
        return None


def remove_bg_local_grabcut(img):
    try:
        import cv2
        import numpy as np
    except Exception:
        return None

    try:
        rgb = img.convert("RGB")
        orig_w, orig_h = rgb.size
        work = rgb.copy()
        work.thumbnail((420, 420), _LANCZOS)
        w, h = work.size
        if w < 64 or h < 64:
            return None

        bgr = cv2.cvtColor(np.asarray(work), cv2.COLOR_RGB2BGR)
        mask = np.zeros((h, w), np.uint8)
        bgd_model = np.zeros((1, 65), np.float64)
        fgd_model = np.zeros((1, 65), np.float64)
        rect = (int(w * 0.08), int(h * 0.08), int(w * 0.84), int(h * 0.84))
        cv2.grabCut(bgr, mask, rect, bgd_model, fgd_model, 3, cv2.GC_INIT_WITH_RECT)

        fg_mask = np.where((mask == 2) | (mask == 0), 0, 255).astype("uint8")
        fg_ratio = float(np.count_nonzero(fg_mask)) / float(w * h)
        if not (0.18 <= fg_ratio <= 0.78):
            return None

        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
        fg_mask = cv2.GaussianBlur(fg_mask, (5, 5), 0)

        alpha = Image.fromarray(fg_mask, mode="L").resize((orig_w, orig_h), _LANCZOS)
        rgba = rgb.convert("RGBA")
        rgba.putalpha(alpha)
        return rgba if has_real_transparency(rgba) else None
    except Exception:
        return None


def remove_bg_via_hf_space(img_bytes):
    if os.environ.get("VERSUS_DISABLE_CLOUD_CUTOUT", "").strip() == "1":
        return None

    spaces = [
        ("https://briaai-bria-rmbg-1-4.hf.space", "predict"),
        ("https://not-lain-background-removal.hf.space", "image"),
    ]
    boundary = "----TechWadhHFCutout"

    for base_url, api_name in spaces:
        try:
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
                    with urllib.request.urlopen(req, timeout=6) as resp:
                        up = json.loads(resp.read().decode("utf-8"))
                    if isinstance(up, list) and up:
                        uploaded_path = up[0]
                        api_prefix = prefix
                        break
                except Exception:
                    continue

            if not uploaded_path:
                continue

            payload = json.dumps({
                "data": [{"path": uploaded_path, "meta": {"_type": "gradio.FileData"}}]
            }).encode("utf-8")
            call_req = urllib.request.Request(
                f"{base_url}{api_prefix}/call/{api_name}",
                data=payload,
                headers={**HEADERS, "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(call_req, timeout=6) as resp:
                call_res = json.loads(resp.read().decode("utf-8"))
            event_id = call_res.get("event_id")
            if not event_id:
                continue

            sse_req = urllib.request.Request(
                f"{base_url}{api_prefix}/call/{api_name}/{event_id}",
                headers=HEADERS,
            )
            out_url = None
            with urllib.request.urlopen(sse_req, timeout=10) as resp:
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
            with urllib.request.urlopen(dl_req, timeout=8) as ir:
                out_img = Image.open(io.BytesIO(ir.read())).convert("RGBA")
            if has_real_transparency(out_img):
                return out_img
        except Exception:
            continue
    return None


def remove_plain_bg_offline(img, thresh=30):
    """
    Strict clean-studio background removal: ONLY strips genuinely uniform solid
    backgrounds (all 4 corners + edge midpoints nearly identical) so textured
    tabletops/napkins never turn into jagged white-square cutout artifacts!
    """
    rgba = img.convert("RGBA")
    w, h = rgba.size
    if w < 32 or h < 32:
        return rgba

    work = rgba.copy()
    if max(w, h) > 720:
        work.thumbnail((720, 720), _LANCZOS)
    ww, wh = work.size

    border_pts = [
        (0, 0), (ww - 1, 0), (0, wh - 1), (ww - 1, wh - 1),
        (ww // 2, 0), (ww // 2, wh - 1), (0, wh // 2), (ww - 1, wh // 2),
    ]
    samples = [work.getpixel(pt) for pt in border_pts]
    r0, g0, b0, _ = samples[0]
    uniform = sum(
        1
        for (r, g, b, _) in samples
        if abs(r - r0) < 20 and abs(g - g0) < 20 and abs(b - b0) < 20
    )
    if uniform < 6:
        return rgba

    for xy in ((0, 0), (ww - 1, 0), (0, wh - 1), (ww - 1, wh - 1)):
        try:
            ImageDraw.floodfill(work, xy, (0, 0, 0, 0), thresh=thresh)
        except Exception:
            pass

    if not has_real_transparency(work):
        return rgba

    # Verify outer perimeter is cleanly cleared (reject messy partial flood-fills)
    alpha = work.getchannel("A")
    edge_cleared = sum(1 for pt in border_pts if alpha.getpixel(pt) < 25)
    if edge_cleared < 6:
        return rgba

    alpha = alpha.filter(ImageFilter.GaussianBlur(radius=1.0))
    work.putalpha(alpha)
    return work


def remove_bg_via_api(img_bytes):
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


def _apply_collage_tilt(rgba, side="left"):
    angle = -2.4 if side == "left" else 2.4
    return rgba.rotate(angle, resample=_BICUBIC, expand=True)


def make_sticker_cutout(img, side="left", max_size=(620, 440), outline_px=10, shadow_blur=14):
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

    shadow = Image.new("RGBA", (cw, ch), (0, 0, 0, 180))
    shadow_alpha = dilated.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    shadow.putalpha(shadow_alpha)

    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, 14))
    out.alpha_composite(outline, (0, 0))
    out.alpha_composite(canvas, (0, 0))
    return _apply_collage_tilt(out, side=side)


def make_floating_sticker_card(img, side="left", query="", target_size=(540, 360)):
    """
    Aspect-safe floating sticker card:
      - Wide objects (banknotes, trains, cars): contain within 580x340 (never crop edges)
      - Tall objects (glasses of lassi/chaas, smartphones, portraits/attire): contain within
        440x410 so glass rims / heads / full attire NEVER get brutally cropped!
      - Standard landscape photos: clean 540x360 rounded editorial frame.
    """
    accent = (56, 189, 248) if side == "right" else (250, 204, 21)
    rgb = img.convert("RGB")
    aspect = rgb.width / float(max(1, rgb.height))

    if aspect >= 1.72 or is_wide_object_query(query):
        photo = ImageOps.contain(rgb, (580, 340), _LANCZOS).convert("RGBA")
        cw, ch = photo.size
        radius = 18
    elif aspect <= 0.85 or is_tall_object_query(query):
        photo = ImageOps.contain(rgb, (440, 410), _LANCZOS).convert("RGBA")
        cw, ch = photo.size
        radius = 24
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
        [pad, pad + 14, pad + cw, pad + ch + 14], radius=radius, fill=210
    )
    sh = sh.filter(ImageFilter.GaussianBlur(radius=16))
    sh_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 255))
    sh_layer.putalpha(sh)
    canvas.alpha_composite(sh_layer)

    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        [pad - 4, pad - 4, pad + cw + 4, pad + ch + 4],
        radius=radius + 4,
        outline=(*accent, 195),
        width=6,
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius=5))
    canvas.alpha_composite(glow)

    canvas.paste(photo, (pad, pad), photo)
    ImageDraw.Draw(canvas).rounded_rectangle(
        [pad, pad, pad + cw, pad + ch],
        radius=radius,
        outline=(255, 255, 255, 248),
        width=6,
    )
    return _apply_collage_tilt(canvas, side=side)


def prepare_versus_subject(image_path, query="", side="left", max_size=(620, 440)):
    if not image_path or not os.path.exists(image_path):
        return None, False

    try:
        mtime = int(os.path.getmtime(image_path))
    except Exception:
        mtime = 0
    key_raw = f"v4_1|{query}|{os.path.basename(image_path)}|{mtime}|{side}|{max_size}"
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
        result = make_sticker_cutout(img, side=side, max_size=max_size)
        is_cut = True
    else:
        cut_img = None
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

        if cut_img is None:
            offline = remove_plain_bg_offline(img)
            if has_real_transparency(offline):
                cut_img = offline

        if cut_img is None:
            cut_img = remove_bg_local_grabcut(img)

        if cut_img is not None and has_real_transparency(cut_img):
            result = make_sticker_cutout(cut_img, side=side, max_size=max_size)
            is_cut = True
        else:
            result = make_floating_sticker_card(img, side=side, query=query)

    try:
        result.save(cached_cut if is_cut else cached_card, "PNG")
    except Exception:
        pass
    return result, is_cut
