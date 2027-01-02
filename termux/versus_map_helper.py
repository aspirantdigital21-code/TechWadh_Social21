import io
import json
import math
import os
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAP_CACHE_DIR = os.path.join(BASE_DIR, "_versus_cache", "maps")
os.makedirs(MAP_CACHE_DIR, exist_ok=True)

HEADERS = {"User-Agent": "TechWadhVersusStudio/8.0 (contact: local-render)"}
TILE_SZ = 512
RIG_VERSION = "v8_clean"

VALID_MAP_STYLES = ("dark_vector", "clean_editorial", "dof_satellite")
MAP_STYLE_ALIASES = {
    "dark": "dark_vector",
    "dark_matte": "dark_vector",
    "dark_vector": "dark_vector",
    "vox": "dark_vector",
    "light": "clean_editorial",
    "editorial": "clean_editorial",
    "clean_editorial": "clean_editorial",
    "paper": "clean_editorial",
    "voyager": "clean_editorial",
    "dof": "dof_satellite",
    "satellite": "dof_satellite",
    "dof_satellite": "dof_satellite",
    "3d_satellite": "dof_satellite",
}

# Clean macro-only gazetteer: ONLY Countries, Indian States/UTs & Major Seas (ZERO small towns/cities!)
MACRO_GEO_LABELS = (
    # --- Indian States & Major UTs ---
    ("JAMMU & KASHMIR", 75.10, 33.65, "state"),
    ("LADAKH", 77.60, 34.15, "state"),
    ("HIMACHAL PRADESH", 77.10, 31.95, "state"),
    ("PUNJAB", 75.45, 30.85, "state"),
    ("UTTARAKHAND", 79.15, 30.15, "state"),
    ("HARYANA", 76.10, 29.15, "state"),
    ("DELHI", 77.20, 28.62, "state"),
    ("RAJASTHAN", 73.85, 26.85, "state"),
    ("UTTAR PRADESH", 80.75, 26.95, "state"),
    ("BIHAR", 85.75, 25.65, "state"),
    ("SIKKIM", 88.55, 27.55, "state"),
    ("ARUNACHAL PRADESH", 94.75, 28.15, "state"),
    ("ASSAM", 92.85, 26.25, "state"),
    ("NAGALAND", 94.55, 26.15, "state"),
    ("MANIPUR", 93.90, 24.75, "state"),
    ("MIZORAM", 92.90, 23.30, "state"),
    ("TRIPURA", 91.75, 23.85, "state"),
    ("MEGHALAYA", 91.35, 25.55, "state"),
    ("WEST BENGAL", 87.85, 23.65, "state"),
    ("JHARKHAND", 85.45, 23.60, "state"),
    ("ODISHA", 84.85, 20.45, "state"),
    ("CHHATTISGARH", 82.05, 21.35, "state"),
    ("MADHYA PRADESH", 78.25, 23.45, "state"),
    ("GUJARAT", 71.65, 22.35, "state"),
    ("MAHARASHTRA", 75.85, 19.35, "state"),
    ("GOA", 74.05, 15.35, "state"),
    ("TELANGANA", 79.15, 17.85, "state"),
    ("ANDHRA PRADESH", 79.85, 15.65, "state"),
    ("KARNATAKA", 75.85, 14.85, "state"),
    ("KERALA", 76.45, 10.45, "state"),
    ("TAMIL NADU", 78.55, 11.15, "state"),
    # --- Countries (South Asia + Global) ---
    ("INDIA", 79.00, 22.50, "country"),
    ("PAKISTAN", 69.80, 30.20, "country"),
    ("CHINA", 103.50, 35.50, "country"),
    ("NEPAL", 84.10, 28.35, "country"),
    ("BHUTAN", 90.40, 27.45, "country"),
    ("BANGLADESH", 90.35, 23.85, "country"),
    ("SRI LANKA", 80.75, 7.85, "country"),
    ("MYANMAR", 96.60, 21.50, "country"),
    ("AFGHANISTAN", 66.20, 33.90, "country"),
    ("IRAN", 53.80, 32.40, "country"),
    ("OMAN", 56.80, 21.00, "country"),
    ("UAE", 54.30, 24.10, "country"),
    ("SAUDI ARABIA", 45.00, 24.00, "country"),
    ("JAPAN", 138.25, 36.50, "country"),
    ("SOUTH KOREA", 127.80, 36.30, "country"),
    ("NORTH KOREA", 127.20, 40.10, "country"),
    ("TAIWAN", 121.00, 23.70, "country"),
    ("THAILAND", 101.00, 15.50, "country"),
    ("VIETNAM", 106.30, 16.50, "country"),
    ("INDONESIA", 113.90, -1.50, "country"),
    ("MALAYSIA", 102.20, 4.20, "country"),
    ("PHILIPPINES", 122.00, 12.80, "country"),
    ("AUSTRALIA", 134.00, -25.00, "country"),
    ("RUSSIA", 95.00, 61.50, "country"),
    ("KAZAKHSTAN", 67.00, 48.00, "country"),
    ("TURKEY", 35.20, 39.00, "country"),
    ("UNITED KINGDOM", -2.00, 54.00, "country"),
    ("FRANCE", 2.20, 46.60, "country"),
    ("GERMANY", 10.40, 51.10, "country"),
    ("ITALY", 12.60, 42.80, "country"),
    ("SPAIN", -3.70, 40.40, "country"),
    ("USA", -98.50, 39.50, "country"),
    ("CANADA", -106.00, 56.50, "country"),
    ("MEXICO", -102.50, 23.60, "country"),
    ("BRAZIL", -51.90, -14.20, "country"),
    ("ARGENTINA", -64.00, -34.00, "country"),
    ("EGYPT", 30.80, 26.80, "country"),
    ("SOUTH AFRICA", 24.50, -29.00, "country"),
    # --- Major Seas / Oceans ---
    ("ARABIAN SEA", 68.50, 19.20, "water"),
    ("BAY OF BENGAL", 88.00, 15.00, "water"),
    ("INDIAN OCEAN", 78.00, 2.00, "water"),
    ("SEA OF JAPAN", 134.50, 39.50, "water"),
)


def normalize_map_style(style):
    key = re.sub(r"[^a-z0-9_]+", "_", str(style or "").strip().lower()).strip("_")
    return MAP_STYLE_ALIASES.get(key, "dark_vector")


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_") or "unknown"


def _get_map_font(size):
    candidates = [
        "/system/fonts/Roboto-Bold.ttf",
        "/system/fonts/Roboto-Medium.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def _fetch_bytes(url, timeout=10):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _lonlat_to_mercator(lon, lat):
    lat = max(-85.0511, min(85.0511, float(lat)))
    x = (float(lon) + 180.0) / 360.0
    sin_lat = math.sin(math.radians(lat))
    y = 0.5 - math.log((1.0 + sin_lat) / (1.0 - sin_lat)) / (4.0 * math.pi)
    return x, y


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def _extract_polygons(geojson):
    if not geojson:
        return []
    gtype = geojson.get("type")
    coords = geojson.get("coordinates") or []
    polys = []
    if gtype == "Polygon":
        if coords and coords[0]:
            polys.append(coords[0])
    elif gtype == "MultiPolygon":
        for p in coords:
            if p and p[0]:
                polys.append(p[0])
    return polys


def _filter_main_cluster(polys):
    if len(polys) <= 1:
        return polys

    def poly_span(ring):
        xs = [pt[0] for pt in ring]
        ys = [pt[1] for pt in ring]
        return (max(xs) - min(xs)) * (max(ys) - min(ys)) + len(ring) * 0.001

    main = max(polys, key=poly_span)
    m_lons = [pt[0] for pt in main]
    m_lats = [pt[1] for pt in main]
    cx = (min(m_lons) + max(m_lons)) / 2.0
    cy = (min(m_lats) + max(m_lats)) / 2.0

    kept = []
    for ring in polys:
        rlons = [pt[0] for pt in ring]
        rlats = [pt[1] for pt in ring]
        rcx = (min(rlons) + max(rlons)) / 2.0
        rcy = (min(rlats) + max(rlats)) / 2.0
        if abs(rcx - cx) <= 65.0 and abs(rcy - cy) <= 45.0:
            kept.append(ring)
    return kept or [main]


def _query_nominatim(place_name):
    q = urllib.parse.quote(place_name.strip())
    url = (
        f"https://nominatim.openstreetmap.org/search?q={q}"
        "&format=jsonv2&polygon_geojson=1&polygon_threshold=0.003"
        "&addressdetails=1&limit=4"
    )
    raw = _fetch_bytes(url, timeout=12)
    items = json.loads(raw.decode("utf-8"))
    if not items:
        return None
    for it in items:
        gj = it.get("geojson") or {}
        if gj.get("type") in ("Polygon", "MultiPolygon"):
            return it
    return items[0]


def _render_fallback_grid(width, height, map_style="dark_vector"):
    if map_style == "clean_editorial":
        bg_c, line_c = (232, 236, 242), (214, 220, 230)
    else:
        bg_c, line_c = (13, 21, 36), (24, 36, 58)
    img = Image.new("RGB", (width, height), bg_c)
    d = ImageDraw.Draw(img)
    for x in range(0, width, 60):
        d.line([(x, 0), (x, height)], fill=line_c, width=1)
    for y in range(0, height, 60):
        d.line([(0, y), (width, y)], fill=line_c, width=1)
    return img


def _apply_cinematic_vignette(img_rgba, strength=65, color_rgb=(4, 8, 18)):
    w, h = img_rgba.size
    sw, sh = 180, 180
    vig = Image.new("L", (sw, sh), 0)
    px = vig.load()
    cx, cy = sw / 2.0, sh / 2.0
    for y in range(sh):
        ny = (y - cy) / (sh * 0.56)
        for x in range(sw):
            nx = (x - cx) / (sw * 0.56)
            dist = math.hypot(nx, ny)
            val = max(0.0, min(1.0, (dist - 0.64) / 0.66))
            px[x, y] = int((val * val) * strength)
    vig = vig.resize((w, h), Image.Resampling.BILINEAR)
    tint = Image.new("RGBA", (w, h), (*color_rgb, 255))
    tint.putalpha(vig)
    return Image.alpha_composite(img_rgba, tint)


def _fetch_styled_map_canvas(cx, cy, zoom, width, height, map_style="dark_vector"):
    """
    Fetch 100% free, NO-API-KEY, LABEL-FREE base map tiles (ZERO small-town spam!).
    Borders & coastlines come cleanly from Esri Base tiles; State & Country names are
    drawn natively in razor-sharp typography by _draw_macro_geo_labels().
    """
    map_style = normalize_map_style(map_style)

    while zoom > 2:
        n_test = 2 ** zoom
        cpx = cx * n_test * TILE_SZ
        cpy = cy * n_test * TILE_SZ
        tx0_t = int(math.floor((cpx - width / 2.0) / TILE_SZ))
        tx1_t = int(math.floor((cpx + width / 2.0) / TILE_SZ))
        ty0_t = int(math.floor((cpy - height / 2.0) / TILE_SZ))
        ty1_t = int(math.floor((cpy + height / 2.0) / TILE_SZ))
        if (tx1_t - tx0_t + 1) * (ty1_t - ty0_t + 1) <= 64:
            break
        zoom -= 1

    n = 2 ** zoom
    center_px = cx * n * TILE_SZ
    center_py = cy * n * TILE_SZ

    left_px = center_px - width / 2.0
    top_px = center_py - height / 2.0
    right_px = center_px + width / 2.0
    bottom_px = center_py + height / 2.0

    tx0 = int(math.floor(left_px / TILE_SZ))
    tx1 = int(math.floor(right_px / TILE_SZ))
    ty0 = int(math.floor(top_px / TILE_SZ))
    ty1 = int(math.floor(bottom_px / TILE_SZ))

    canvas = _render_fallback_grid(width, height, map_style=map_style)
    coords = [(tx, ty) for tx in range(tx0, tx1 + 1) for ty in range(ty0, ty1 + 1) if 0 <= ty < n]

    def _load_tile(pair):
        tx, ty = pair
        tx_wrap = tx % n

        if map_style == "dark_vector":
            base_urls = [
                f"https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{zoom}/{ty}/{tx_wrap}",
            ]
        elif map_style == "clean_editorial":
            base_urls = [
                f"https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{zoom}/{ty}/{tx_wrap}",
            ]
        else:  # dof_satellite
            base_urls = [
                f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{zoom}/{ty}/{tx_wrap}",
                f"https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{zoom}/{ty}/{tx_wrap}",
            ]

        tile = None
        for url in base_urls:
            try:
                tile = Image.open(io.BytesIO(_fetch_bytes(url, timeout=9))).convert("RGB")
                break
            except Exception:
                continue
        if tile is None:
            return None

        if tile.size != (TILE_SZ, TILE_SZ):
            tile = tile.resize((TILE_SZ, TILE_SZ), Image.Resampling.LANCZOS)
        return tx, ty, tile

    with ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(_load_tile, coords):
            if res:
                tx, ty, tile = res
                px = int(round(tx * TILE_SZ - left_px))
                py = int(round(ty * TILE_SZ - top_px))
                canvas.paste(tile, (px, py))

    if map_style == "dark_vector":
        canvas = ImageEnhance.Brightness(canvas).enhance(0.96)
        canvas = ImageEnhance.Contrast(canvas).enhance(1.24)
        navy = Image.new("RGB", canvas.size, (12, 24, 46))
        canvas = Image.blend(canvas, navy, 0.20)
    elif map_style == "clean_editorial":
        canvas = ImageEnhance.Contrast(canvas).enhance(1.14)
        warm = Image.new("RGB", canvas.size, (248, 245, 238))
        canvas = Image.blend(canvas, warm, 0.14)
    else:  # dof_satellite
        canvas = ImageEnhance.Brightness(canvas).enhance(0.70)
        canvas = ImageEnhance.Contrast(canvas).enhance(1.12)
        canvas = ImageEnhance.Color(canvas).enhance(0.68)
        cool = Image.new("RGB", canvas.size, (10, 22, 46))
        canvas = Image.blend(canvas, cool, 0.24)
        canvas = canvas.filter(ImageFilter.GaussianBlur(radius=3.0))

    return canvas, center_px, center_py, n


def _draw_macro_geo_labels(
    base_rgba, center_px, center_py, n, width, height,
    map_style="dark_vector", exclude_names=None, blocked_boxes=None,
    is_hi_res=False,
):
    """
    Draw ONLY clean, editorial-grade State, Country & Ocean names natively via Pillow.
    ZERO small towns/cities!
    For zoomed-in hi_res views, clamps nearby surrounding states/countries/seas smoothly
    into the visible safe perimeter along their true compass direction so there is NEVER
    an empty dark void around a zoomed-in city (like Ahmedabad or Amritsar).
    """
    d = ImageDraw.Draw(base_rgba)
    is_light = map_style == "clean_editorial"

    excluded = {str(x or "").strip().upper() for x in (exclude_names or []) if x}
    occupied = []
    for bb in (blocked_boxes or []):
        if bb:
            occupied.append((bb[0] - 46, bb[1] - 46, bb[2] + 46, bb[3] + 68))

    # On hi_res vertical canvases (1240x2204), keep labels clear of:
    # - top HUD + hero sticker (y < 860)
    # - bottom title + caption safe zone (y > height - 660)
    if is_hi_res:
        safe_x0, safe_x1 = 110, width - 110
        safe_y0, safe_y1 = 860, height - 680
    else:
        safe_x0, safe_x1 = 80, width - 80
        safe_y0, safe_y1 = 120, height - 120

    def _try_place(name, px, py, kind, directional=False):
        if kind == "country":
            font_sz = 34 if not is_hi_res else 28
            fill_col = (30, 41, 59, 215) if is_light else (226, 232, 240, 210)
            stroke_col = (248, 250, 252, 200) if is_light else (8, 14, 26, 230)
            stroke_w = 4
            display_txt = " ".join(list(name)) if (len(name) <= 8 and not directional) else name
        elif kind == "state":
            font_sz = 26 if not is_hi_res else 24
            fill_col = (51, 65, 85, 200) if is_light else (196, 214, 234, 205)
            stroke_col = (248, 250, 252, 185) if is_light else (8, 14, 26, 220)
            stroke_w = 3
            display_txt = name
        else:  # water
            font_sz = 24
            fill_col = (56, 114, 168, 175) if is_light else (125, 175, 225, 175)
            stroke_col = (248, 250, 252, 140) if is_light else (6, 12, 24, 190)
            stroke_w = 2
            display_txt = name

        font = _get_map_font(font_sz)
        bb = d.textbbox((0, 0), display_txt, font=font, stroke_width=stroke_w)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]

        # Keep fully inside canvas horizontally so words never slice off edge (no half-cut 'UTTAR' / 'IND')
        cx_clamped = max(safe_x0 + tw / 2.0, min(safe_x1 - tw / 2.0, px))
        cy_clamped = max(safe_y0 + th / 2.0, min(safe_y1 - th / 2.0, py))
        x0 = cx_clamped - tw / 2.0
        y0 = cy_clamped - th / 2.0
        box = (x0 - 18, y0 - 12, x0 + tw + 18, y0 + th + 12)

        for ob in occupied:
            if not (box[2] < ob[0] or box[0] > ob[2] or box[3] < ob[1] or box[1] > ob[3]):
                return False

        d.text(
            (x0 - bb[0], y0 - bb[1]),
            display_txt,
            font=font,
            fill=fill_col,
            stroke_width=stroke_w,
            stroke_fill=stroke_col,
        )
        occupied.append(box)
        return True

    drawn_names = set()
    # Pass 1: Labels whose true coordinates lie inside the visible safe frame
    order_rank = {"country": 0, "state": 1, "water": 2}
    ordered = sorted(MACRO_GEO_LABELS, key=lambda item: order_rank.get(item[3], 9))

    nearby_outside = []
    frame_cx, frame_cy = width / 2.0, height / 2.0

    for name, lon, lat, kind in ordered:
        if name in excluded or name in drawn_names:
            continue
        mx, my = _lonlat_to_mercator(lon, lat)
        px = (mx * n * TILE_SZ - center_px) + width / 2.0
        py = (my * n * TILE_SZ - center_py) + height / 2.0

        if safe_x0 <= px <= safe_x1 and safe_y0 <= py <= safe_y1:
            if _try_place(name, px, py, kind, directional=False):
                drawn_names.add(name)
        elif is_hi_res:
            dist = math.hypot(px - frame_cx, py - frame_cy)
            if dist <= max(width, height) * 2.4:
                nearby_outside.append((dist, name, px, py, kind))

    # Pass 2 (hi_res only): If fewer than 3 surrounding state/country labels are visible,
    # project the closest neighboring states/countries/seas onto the perimeter in their true direction!
    if is_hi_res and len(drawn_names) < 3 and nearby_outside:
        nearby_outside.sort(key=lambda item: item[0])
        mid_y = (safe_y0 + safe_y1) / 2.0
        for _dist, name, px, py, kind in nearby_outside:
            if len(drawn_names) >= 4:
                break
            if name in drawn_names:
                continue
            dx = px - frame_cx
            dy = py - mid_y
            norm = max(1.0, math.hypot(dx, dy))
            ux, uy = dx / norm, dy / norm
            # Project onto an ellipse around the safe map band
            proj_x = frame_cx + ux * (width * 0.34)
            proj_y = mid_y + uy * ((safe_y1 - safe_y0) * 0.42)
            if _try_place(name, proj_x, proj_y, kind, directional=True):
                drawn_names.add(name)


def _fetch_flag(country_code):
    if not country_code:
        return None
    cc = str(country_code).strip().lower()
    cache_path = os.path.join(MAP_CACHE_DIR, f"flag_{cc}.png")
    if os.path.exists(cache_path) and os.path.getsize(cache_path) > 500:
        try:
            return Image.open(cache_path).convert("RGBA")
        except Exception:
            pass
    try:
        url = f"https://flagcdn.com/w640/{cc}.png"
        img = Image.open(io.BytesIO(_fetch_bytes(url, timeout=8))).convert("RGBA")
        try:
            img.save(cache_path, "PNG")
        except Exception:
            pass
        return img
    except Exception:
        return None


def _is_country_info(info):
    if not info:
        return False, ""
    addr = info.get("address") or {}
    cc = str(addr.get("country_code") or "").strip().lower()
    is_c = info.get("addresstype") == "country" or (
        info.get("class") == "boundary"
        and str(info.get("type")) == "administrative"
        and int(info.get("place_rank") or 99) <= 4
    )
    return is_c, cc


def _make_vibrant_gradient(width, height, side="left"):
    sw, sh = 128, 128
    grad = Image.new("RGB", (sw, sh))
    px = grad.load()
    if side == "right":
        c1, c2 = (14, 165, 233), (37, 99, 235)
    else:
        c1, c2 = (249, 115, 22), (250, 204, 21)
    for y in range(sh):
        for x in range(sw):
            t = (x / (sw - 1) * 0.45) + (y / (sh - 1) * 0.55)
            px[x, y] = (
                int(c1[0] + (c2[0] - c1[0]) * t),
                int(c1[1] + (c2[1] - c1[1]) * t),
                int(c1[2] + (c2[2] - c1[2]) * t),
            )
    return grad.resize((width, height), Image.Resampling.BILINEAR).convert("RGBA")


def _draw_map_label_pill(base_rgba, cx, cy, text, accent_rgb=(250, 204, 21), font_size=34):
    clean = str(text or "").strip().upper()
    if not clean:
        return
    font = _get_map_font(font_size)
    d = ImageDraw.Draw(base_rgba)
    bb = d.textbbox((0, 0), clean, font=font)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    pad_x, pad_y = 22, 11
    dot_r = 6
    dot_gap = 12
    total_w = tw + pad_x * 2 + dot_r * 2 + dot_gap
    total_h = th + pad_y * 2

    x0 = max(16, min(base_rgba.width - total_w - 16, int(cx - total_w // 2)))
    y0 = max(16, min(base_rgba.height - total_h - 16, int(cy - total_h // 2)))
    x1 = x0 + total_w
    y1 = y0 + total_h

    d.rounded_rectangle([x0 + 2, y0 + 5, x1 + 2, y1 + 5], radius=total_h // 2, fill=(0, 0, 0, 155))
    d.rounded_rectangle(
        [x0, y0, x1, y1],
        radius=total_h // 2,
        fill=(10, 15, 28, 235),
        outline=(255, 255, 255, 225),
        width=2,
    )
    dx = x0 + pad_x + dot_r
    dy = (y0 + y1) // 2
    d.ellipse([dx - dot_r, dy - dot_r, dx + dot_r, dy + dot_r], fill=(*accent_rgb, 255))
    tx = dx + dot_r + dot_gap - bb[0]
    ty = y0 + pad_y - bb[1]
    d.text((tx, ty), clean, font=font, fill=(255, 255, 255, 255))


def _draw_flight_arc(base_rgba, p1, p2, map_style="dark_vector", distance_km=None):
    x1, y1 = p1
    x2, y2 = p2
    dist = math.hypot(x2 - x1, y2 - y1)
    if dist < 80:
        return

    mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    lift = min(220.0, dist * 0.22)
    cx, cy = mx, my - lift

    steps = max(28, int(dist / 22))
    pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        inv = 1.0 - t
        px = inv * inv * x1 + 2.0 * inv * t * cx + t * t * x2
        py = inv * inv * y1 + 2.0 * inv * t * cy + t * t * y2
        pts.append((px, py))

    is_light = map_style == "clean_editorial"
    glow_col = (249, 115, 22, 130) if is_light else (250, 204, 21, 165)
    dash_col = (15, 23, 42, 225) if is_light else (255, 255, 255, 240)

    glow = Image.new("RGBA", base_rgba.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(0, len(pts) - 1, 2):
        gd.line([pts[i], pts[i + 1]], fill=glow_col, width=9)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=5))
    base_rgba.alpha_composite(glow)

    d = ImageDraw.Draw(base_rgba)
    for i in range(0, len(pts) - 1, 2):
        d.line([pts[i], pts[i + 1]], fill=dash_col, width=4)

    if distance_km and distance_km >= 10:
        mid_pt = pts[len(pts) // 2]
        km_str = f"~{int(round(distance_km / 10.0) * 10):,} KM"
        font = _get_map_font(26)
        bb = d.textbbox((0, 0), km_str, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        px_p, py_p = 18, 8
        pw, ph = tw + px_p * 2, th + py_p * 2
        bx0 = int(mid_pt[0] - pw // 2)
        by0 = int(mid_pt[1] - ph // 2)
        d.rounded_rectangle([bx0 + 2, by0 + 4, bx0 + pw + 2, by0 + ph + 4], radius=ph // 2, fill=(0, 0, 0, 145))
        d.rounded_rectangle(
            [bx0, by0, bx0 + pw, by0 + ph],
            radius=ph // 2,
            fill=(15, 23, 42, 232),
            outline=(250, 204, 21, 235),
            width=2,
        )
        d.text((bx0 + px_p - bb[0], by0 + py_p - bb[1]), km_str, font=font, fill=(250, 204, 21, 255))


def _paint_territory_on_canvas(
    base_rgba, base_rgb, info, place_name, side,
    center_px, center_py, n, width, height,
    label_size=36, draw_label=True, map_style="dark_vector",
):
    if not info:
        return None

    polys = _filter_main_cluster(_extract_polygons(info.get("geojson")))
    is_country, cc = _is_country_info(info)
    accent = (14, 165, 233) if side == "right" else (250, 204, 21)
    is_light = map_style == "clean_editorial"

    if not polys:
        mx, my = _lonlat_to_mercator(float(info["lon"]), float(info["lat"]))
        px = int((mx * n * TILE_SZ - center_px) + width / 2.0)
        py = int((my * n * TILE_SZ - center_py) + height / 2.0)
        pdraw = ImageDraw.Draw(base_rgba)
        ring_col = (15, 23, 42) if is_light else (255, 255, 255)
        pdraw.ellipse([px - 22, py - 22, px + 22, py + 22], fill=(*accent, 255), outline=(*ring_col, 255), width=5)
        if draw_label:
            _draw_map_label_pill(base_rgba, px, py + 52, place_name, accent_rgb=accent, font_size=label_size)
        return (px - 120, py - 120, px + 120, py + 120)

    mask = Image.new("L", (width, height), 0)
    mdraw = ImageDraw.Draw(mask)
    px_polys = []
    for ring in polys:
        pts = []
        for lon, lat in ring:
            mx, my = _lonlat_to_mercator(lon, lat)
            pts.append((
                (mx * n * TILE_SZ - center_px) + width / 2.0,
                (my * n * TILE_SZ - center_py) + height / 2.0,
            ))
        if len(pts) >= 3:
            px_polys.append(pts)
            mdraw.polygon(pts, fill=255)

    bbox = mask.getbbox()
    if not bbox:
        return None

    bw, bh = max(1, bbox[2] - bbox[0]), max(1, bbox[3] - bbox[1])
    lcx = (bbox[0] + bbox[2]) // 2

    shadow_mask = Image.new("L", (width, height), 0)
    shadow_mask.paste(mask, (10, 18))
    shadow_mask = shadow_mask.filter(ImageFilter.GaussianBlur(radius=18))
    shadow_layer = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    sh_mul = 0.42 if is_light else 0.82
    shadow_layer.putalpha(shadow_mask.point(lambda p: int(p * sh_mul)))
    base_rgba.alpha_composite(shadow_layer)

    fill_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    applied_flag = False
    if is_country and cc:
        flag = _fetch_flag(cc)
        if flag:
            f_fit = ImageOps.fit(flag.convert("RGB"), (bw, bh), Image.Resampling.LANCZOS).convert("RGBA")
            fill_layer.paste(f_fit, (bbox[0], bbox[1]))
            fill_layer.putalpha(mask.point(lambda p: int(p * 0.96)))
            applied_flag = True

    if not applied_flag:
        grad = _make_vibrant_gradient(bw, bh, side=side)
        if map_style == "dof_satellite":
            terrain_crop = base_rgb.crop(bbox).convert("RGBA")
            sticker = Image.blend(grad, terrain_crop, 0.14)
        else:
            sticker = grad
        fill_layer.paste(sticker, (bbox[0], bbox[1]))
        fill_layer.putalpha(mask.point(lambda p: int(p * 0.95)))

    base_rgba.alpha_composite(fill_layer)

    aura = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    adraw = ImageDraw.Draw(aura)
    aura_col = (*accent, 165) if not is_light else (15, 23, 42, 95)
    for pts in px_polys:
        adraw.line(pts + [pts[0]], fill=aura_col, width=12)
    aura = aura.filter(ImageFilter.GaussianBlur(radius=7))
    base_rgba.alpha_composite(aura)

    odraw = ImageDraw.Draw(base_rgba)
    border_col = (15, 23, 42, 240) if is_light else (255, 255, 255, 255)
    for pts in px_polys:
        odraw.line(pts + [pts[0]], fill=border_col, width=5)

    if draw_label:
        if bh < 210 or bw < 220:
            lcy = min(height - 120, bbox[3] + 44)
            dyn_font = label_size
        else:
            lcy = int(bbox[1] + bh * 0.54)
            dyn_font = max(28, min(label_size, int(bw * 0.16)))
        _draw_map_label_pill(base_rgba, lcx, lcy, place_name, accent_rgb=accent, font_size=dyn_font)
    return bbox


def build_flag_map_canvas(place_name, width=1240, height=2204, side="left", info=None, map_style="dark_vector"):
    map_style = normalize_map_style(map_style)
    slug = _slug(place_name)
    side_tag = "right" if side == "right" else "left"
    cache_path = os.path.join(MAP_CACHE_DIR, f"{slug}_{side_tag}_{map_style}_{RIG_VERSION}_{width}x{height}.png")
    if os.path.exists(cache_path) and os.path.getsize(cache_path) > 5000:
        try:
            return Image.open(cache_path).convert("RGB")
        except Exception:
            pass

    if info is None:
        try:
            info = _query_nominatim(place_name)
        except Exception:
            info = None

    if not info:
        return _render_fallback_grid(width, height, map_style=map_style)

    is_country, _cc = _is_country_info(info)
    polys = _filter_main_cluster(_extract_polygons(info.get("geojson")))
    if polys:
        merc = [[_lonlat_to_mercator(lon, lat) for lon, lat in r] for r in polys]
        xs = [p[0] for r in merc for p in r]
        ys = [p[1] for r in merc for p in r]
        cx, cy = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
        span_x = max(1e-6, max(xs) - min(xs))
        span_y = max(1e-6, max(ys) - min(ys))
        if is_country:
            zx = math.log2((width * 0.58) / (span_x * TILE_SZ))
            zy = math.log2((height * 0.36) / (span_y * TILE_SZ))
            zoom = max(3, min(7, int(math.floor(min(zx, zy)))))
        else:
            zx = math.log2((width * 0.54) / (span_x * TILE_SZ))
            zy = math.log2((height * 0.33) / (span_y * TILE_SZ))
            zoom = max(4, min(9, int(math.floor(min(zx, zy)))))
        n = 2 ** zoom
        cy = cy - (height * 0.055) / float(n * TILE_SZ)
    else:
        cx, cy = _lonlat_to_mercator(float(info["lon"]), float(info["lat"]))
        zoom = 8

    base, center_px, center_py, n = _fetch_styled_map_canvas(cx, cy, zoom, width, height, map_style=map_style)
    vig_str = 38 if map_style == "clean_editorial" else 65
    vig_col = (148, 163, 184) if map_style == "clean_editorial" else (4, 8, 18)
    base_rgba = _apply_cinematic_vignette(base.convert("RGBA"), strength=vig_str, color_rgb=vig_col)

    bbox = _paint_territory_on_canvas(
        base_rgba, base, info, place_name, side_tag,
        center_px, center_py, n, width, height,
        label_size=38, draw_label=True, map_style=map_style,
    )

    _draw_macro_geo_labels(
        base_rgba, center_px, center_py, n, width, height,
        map_style=map_style,
        exclude_names=[place_name],
        blocked_boxes=[bbox] if bbox else [],
        is_hi_res=True,
    )

    final_rgb = base_rgba.convert("RGB")
    try:
        final_rgb.save(cache_path, "PNG")
    except Exception:
        pass
    return final_rgb


def _make_cam_box(bbox, canvas_w, canvas_h, target_w=1080, target_h=1920, fill_ratio=0.48):
    aspect = target_w / float(target_h)
    bw = max(80, bbox[2] - bbox[0])
    bh = max(80, bbox[3] - bbox[1])
    cx = (bbox[0] + bbox[2]) / 2.0
    cy = (bbox[1] + bbox[3]) / 2.0

    crop_w = max(bw / fill_ratio, (bh / (fill_ratio * 0.78)) * aspect)
    max_w = min(canvas_w * 0.96, canvas_h * 0.96 * aspect)
    min_w = min(640.0, max_w)
    crop_w = max(min_w, min(max_w, crop_w))
    crop_h = crop_w / aspect

    cx = max(crop_w / 2.0, min(canvas_w - crop_w / 2.0, cx))
    cy = max(crop_h / 2.0, min(canvas_h - crop_h / 2.0, cy))
    return {"cx": cx, "cy": cy, "w": crop_w, "h": crop_h}


def build_versus_map_rig(left_name, right_name, target_w=1080, target_h=1920, map_style="dark_vector"):
    map_style = normalize_map_style(map_style)
    slug = f"rig_{_slug(left_name)}_vs_{_slug(right_name)}_{map_style}_{RIG_VERSION}"
    img_cache = os.path.join(MAP_CACHE_DIR, f"{slug}.png")
    meta_cache = os.path.join(MAP_CACHE_DIR, f"{slug}.json")

    if os.path.exists(img_cache) and os.path.exists(meta_cache):
        try:
            master = Image.open(img_cache).convert("RGB")
            with open(meta_cache, "r", encoding="utf-8") as f:
                meta = json.load(f)
            hi_left = build_flag_map_canvas(left_name, 1240, 2204, side="left", map_style=map_style)
            hi_right = build_flag_map_canvas(right_name, 1240, 2204, side="right", map_style=map_style)
            flag_codes = meta.get("flag_codes") or {}
            flags = {
                "left": _fetch_flag(flag_codes.get("left")) if flag_codes.get("left") else None,
                "right": _fetch_flag(flag_codes.get("right")) if flag_codes.get("right") else None,
            }
            return {
                "master": master,
                "cams": meta["cams"],
                "hi_res": {"left": hi_left, "right": hi_right},
                "flags": flags,
                "map_style": map_style,
                "distance_km": meta.get("distance_km"),
                "ok": True,
            }
        except Exception:
            pass

    try:
        left_info = _query_nominatim(left_name)
    except Exception:
        left_info = None
    try:
        right_info = _query_nominatim(right_name)
    except Exception:
        right_info = None

    if not left_info or not right_info:
        return {"master": None, "cams": None, "hi_res": {}, "flags": {}, "map_style": map_style, "ok": False}

    def _merc_bounds(info):
        polys = _filter_main_cluster(_extract_polygons(info.get("geojson")))
        if polys:
            pts = [_lonlat_to_mercator(lon, lat) for r in polys for lon, lat in r]
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            return min(xs), max(xs), min(ys), max(ys)
        mx, my = _lonlat_to_mercator(float(info["lon"]), float(info["lat"]))
        return mx - 0.002, mx + 0.002, my - 0.002, my + 0.002

    lx0, lx1, ly0, ly1 = _merc_bounds(left_info)
    rx0, rx1, ry0, ry1 = _merc_bounds(right_info)

    min_x, max_x = min(lx0, rx0), max(lx1, rx1)
    min_y, max_y = min(ly0, ry0), max(ly1, ry1)
    cx, cy = (min_x + max_x) / 2.0, (min_y + max_y) / 2.0
    span_x = max(1e-5, max_x - min_x)
    span_y = max(1e-5, max_y - min_y)

    mw, mh = 2200, 2400
    zx = math.log2((mw * 0.64) / (span_x * TILE_SZ))
    zy = math.log2((mh * 0.60) / (span_y * TILE_SZ))
    zoom = max(2, min(8, int(math.floor(min(zx, zy)))))

    base, center_px, center_py, n = _fetch_styled_map_canvas(cx, cy, zoom, mw, mh, map_style=map_style)
    base_rgba = base.convert("RGBA")

    l_bbox = _paint_territory_on_canvas(
        base_rgba, base, left_info, left_name, "left",
        center_px, center_py, n, mw, mh, label_size=34, map_style=map_style,
    )
    r_bbox = _paint_territory_on_canvas(
        base_rgba, base, right_info, right_name, "right",
        center_px, center_py, n, mw, mh, label_size=34, map_style=map_style,
    )

    if not l_bbox or not r_bbox:
        return {"master": None, "cams": None, "hi_res": {}, "flags": {}, "map_style": map_style, "ok": False}

    _draw_macro_geo_labels(
        base_rgba, center_px, center_py, n, mw, mh,
        map_style=map_style,
        exclude_names=[left_name, right_name],
        blocked_boxes=[l_bbox, r_bbox],
        is_hi_res=False,
    )

    try:
        dist_km = _haversine_km(
            float(left_info["lat"]), float(left_info["lon"]),
            float(right_info["lat"]), float(right_info["lon"]),
        )
    except Exception:
        dist_km = None

    l_ctr = ((l_bbox[0] + l_bbox[2]) / 2.0, (l_bbox[1] + l_bbox[3]) / 2.0)
    r_ctr = ((r_bbox[0] + r_bbox[2]) / 2.0, (r_bbox[1] + r_bbox[3]) / 2.0)
    _draw_flight_arc(base_rgba, l_ctr, r_ctr, map_style=map_style, distance_km=dist_km)

    vig_str = 30 if map_style == "clean_editorial" else 50
    vig_col = (148, 163, 184) if map_style == "clean_editorial" else (4, 8, 18)
    base_rgba = _apply_cinematic_vignette(base_rgba, strength=vig_str, color_rgb=vig_col)
    master_rgb = base_rgba.convert("RGB")

    both_bbox = (
        min(l_bbox[0], r_bbox[0]),
        min(l_bbox[1], r_bbox[1]),
        max(l_bbox[2], r_bbox[2]),
        max(l_bbox[3], r_bbox[3]),
    )

    cams = {
        "left": _make_cam_box(l_bbox, mw, mh, target_w, target_h, fill_ratio=0.48),
        "right": _make_cam_box(r_bbox, mw, mh, target_w, target_h, fill_ratio=0.48),
        "wide": _make_cam_box(both_bbox, mw, mh, target_w, target_h, fill_ratio=0.76),
    }

    l_is_c, l_cc = _is_country_info(left_info)
    r_is_c, r_cc = _is_country_info(right_info)
    flag_codes = {
        "left": l_cc if l_is_c else "",
        "right": r_cc if r_is_c else "",
    }
    flags = {
        "left": _fetch_flag(flag_codes["left"]) if flag_codes["left"] else None,
        "right": _fetch_flag(flag_codes["right"]) if flag_codes["right"] else None,
    }

    try:
        master_rgb.save(img_cache, "PNG")
        with open(meta_cache, "w", encoding="utf-8") as f:
            json.dump({"cams": cams, "flag_codes": flag_codes, "map_style": map_style, "distance_km": dist_km}, f)
    except Exception:
        pass

    hi_left = build_flag_map_canvas(left_name, 1240, 2204, side="left", info=left_info, map_style=map_style)
    hi_right = build_flag_map_canvas(right_name, 1240, 2204, side="right", info=right_info, map_style=map_style)

    return {
        "master": master_rgb,
        "cams": cams,
        "hi_res": {"left": hi_left, "right": hi_right},
        "flags": flags,
        "map_style": map_style,
        "distance_km": dist_km,
        "ok": True,
    }
