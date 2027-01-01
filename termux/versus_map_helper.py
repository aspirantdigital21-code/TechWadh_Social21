import io
import json
import math
import os
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAP_CACHE_DIR = os.path.join(BASE_DIR, "_versus_cache", "maps")
os.makedirs(MAP_CACHE_DIR, exist_ok=True)

HEADERS = {"User-Agent": "TechWadhVersusStudio/3.0 (contact: local-render)"}
TILE_SZ = 512


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_") or "unknown"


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


def _render_dark_grid(width, height):
    img = Image.new("RGB", (width, height), (11, 18, 32))
    d = ImageDraw.Draw(img)
    for x in range(0, width, 60):
        d.line([(x, 0), (x, height)], fill=(20, 32, 52), width=1)
    for y in range(0, height, 60):
        d.line([(0, y), (width, y)], fill=(20, 32, 52), width=1)
    return img


def _apply_cinematic_vignette(img_rgba):
    """Add smooth dark radial vignette around edges so the central territory pops."""
    w, h = img_rgba.size
    sw, sh = 180, 320
    vig = Image.new("L", (sw, sh), 0)
    px = vig.load()
    cx, cy = sw / 2.0, sh / 2.0
    for y in range(sh):
        ny = (y - cy) / (sh * 0.52)
        for x in range(sw):
            nx = (x - cx) / (sw * 0.58)
            dist = math.hypot(nx, ny)
            val = max(0.0, min(1.0, (dist - 0.52) / 0.78))
            px[x, y] = int((val * val) * 185)
    vig = vig.resize((w, h), Image.Resampling.BILINEAR)
    dark = Image.new("RGBA", (w, h), (3, 7, 16, 255))
    dark.putalpha(vig)
    return Image.alpha_composite(img_rgba, dark)


def _fetch_satellite_background(cx, cy, zoom, width, height):
    """Fetch clean Esri World Imagery satellite terrain (no cluttered city labels)."""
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

    canvas = _render_dark_grid(width, height)
    if (tx1 - tx0 + 1) * (ty1 - ty0 + 1) > 40:
        return canvas, center_px, center_py, n

    coords = [(tx, ty) for tx in range(tx0, tx1 + 1) for ty in range(ty0, ty1 + 1) if 0 <= ty < n]

    def _load_tile(pair):
        tx, ty = pair
        tx_wrap = tx % n
        urls = [
            f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{zoom}/{ty}/{tx_wrap}",
            f"https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{zoom}/{ty}/{tx_wrap}",
        ]
        for url in urls:
            try:
                tile = Image.open(io.BytesIO(_fetch_bytes(url, timeout=8))).convert("RGB")
                if tile.size != (TILE_SZ, TILE_SZ):
                    tile = tile.resize((TILE_SZ, TILE_SZ), Image.Resampling.BILINEAR)
                return tx, ty, tile
            except Exception:
                continue
        return None

    with ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(_load_tile, coords):
            if res:
                tx, ty, tile = res
                canvas.paste(tile, (int(round(tx * TILE_SZ - left_px)), int(round(ty * TILE_SZ - top_px))))

    # Subtle cinematic grade on satellite terrain so highlighted territory stands out
    canvas = ImageEnhance.Brightness(canvas).enhance(0.74)
    canvas = ImageEnhance.Contrast(canvas).enhance(1.14)
    canvas = ImageEnhance.Color(canvas).enhance(0.88)
    return canvas, center_px, center_py, n


def _fetch_flag(country_code):
    if not country_code:
        return None
    try:
        url = f"https://flagcdn.com/w640/{country_code.lower()}.png"
        return Image.open(io.BytesIO(_fetch_bytes(url, timeout=8))).convert("RGBA")
    except Exception:
        return None


def _make_vibrant_gradient(width, height, side="left"):
    """Rich opaque gradient for states/cities so they pop as 3D map stickers."""
    sw, sh = 128, 128
    grad = Image.new("RGB", (sw, sh))
    px = grad.load()
    if side == "right":
        c1, c2 = (14, 165, 233), (37, 99, 235)   # Electric sky -> cobalt blue
    else:
        c1, c2 = (249, 115, 22), (250, 204, 21)  # Vibrant saffron -> warm gold
    for y in range(sh):
        for x in range(sw):
            t = (x / (sw - 1) * 0.45) + (y / (sh - 1) * 0.55)
            r = int(c1[0] + (c2[0] - c1[0]) * t)
            g = int(c1[1] + (c2[1] - c1[1]) * t)
            b = int(c1[2] + (c2[2] - c1[2]) * t)
            px[x, y] = (r, g, b)
    return grad.resize((width, height), Image.Resampling.BILINEAR).convert("RGBA")


def build_flag_map_canvas(place_name, width=1080, height=1920, side="left"):
    slug = _slug(place_name)
    side_tag = "right" if side == "right" else "left"
    cache_path = os.path.join(MAP_CACHE_DIR, f"{slug}_{side_tag}_sat3d_{width}x{height}.png")
    if os.path.exists(cache_path) and os.path.getsize(cache_path) > 5000:
        try:
            return Image.open(cache_path).convert("RGB")
        except Exception:
            pass

    try:
        info = _query_nominatim(place_name)
    except Exception:
        info = None

    if not info:
        return _render_dark_grid(width, height)

    polys = _filter_main_cluster(_extract_polygons(info.get("geojson")))
    addr = info.get("address") or {}
    cc = addr.get("country_code", "")
    is_country = info.get("addresstype") == "country" or (
        info.get("class") == "boundary"
        and str(info.get("type")) == "administrative"
        and int(info.get("place_rank") or 99) <= 4
    )

    if polys:
        merc_polys = [[_lonlat_to_mercator(lon, lat) for lon, lat in ring] for ring in polys]
        all_x = [pt[0] for ring in merc_polys for pt in ring]
        all_y = [pt[1] for ring in merc_polys for pt in ring]
        min_x, max_x = min(all_x), max(all_x)
        min_y, max_y = min(all_y), max(all_y)
        cx, cy = (min_x + max_x) / 2.0, (min_y + max_y) / 2.0
        span_x = max(1e-6, max_x - min_x)
        span_y = max(1e-6, max_y - min_y)
        # Fit polygon into ~70% width & ~46% height so rich satellite terrain frames it during zoom/pan
        zx = math.log2((width * 0.70) / (span_x * TILE_SZ))
        zy = math.log2((height * 0.46) / (span_y * TILE_SZ))
        zoom = max(2, min(14, int(math.floor(min(zx, zy)))))
    else:
        cx, cy = _lonlat_to_mercator(float(info["lon"]), float(info["lat"]))
        zoom = 11
        merc_polys = []

    base, center_px, center_py, n = _fetch_satellite_background(cx, cy, zoom, width, height)
    base_rgba = _apply_cinematic_vignette(base.convert("RGBA"))

    if merc_polys:
        mask = Image.new("L", (width, height), 0)
        mdraw = ImageDraw.Draw(mask)
        px_polys = []
        for ring in merc_polys:
            pts = [
                (
                    (mx * n * TILE_SZ - center_px) + width / 2.0,
                    (my * n * TILE_SZ - center_py) + height / 2.0,
                )
                for mx, my in ring
            ]
            if len(pts) >= 3:
                px_polys.append(pts)
                mdraw.polygon(pts, fill=255)

        # 1. Deep 3D Drop Shadow beneath the territory sticker
        shadow_mask = Image.new("L", (width, height), 0)
        shadow_mask.paste(mask, (12, 22))
        shadow_mask = shadow_mask.filter(ImageFilter.GaussianBlur(radius=22))
        shadow_layer = Image.new("RGBA", (width, height), (0, 0, 0, 255))
        shadow_layer.putalpha(shadow_mask.point(lambda p: int(p * 0.85)))
        base_rgba = Image.alpha_composite(base_rgba, shadow_layer)

        # 2. Solid Vibrant Sticker Fill (100% crisp Flag for countries, Rich Gradient for states/cities)
        fill_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        bbox = mask.getbbox()
        applied_flag = False
        if is_country and cc and bbox:
            flag = _fetch_flag(cc)
            if flag:
                bw, bh = max(1, bbox[2] - bbox[0]), max(1, bbox[3] - bbox[1])
                f_fit = ImageOps.fit(flag.convert("RGB"), (bw, bh), Image.Resampling.LANCZOS).convert("RGBA")
                fill_layer.paste(f_fit, (bbox[0], bbox[1]))
                fill_layer.putalpha(mask.point(lambda p: int(p * 0.96)))
                applied_flag = True

        if not applied_flag and bbox:
            bw, bh = max(1, bbox[2] - bbox[0]), max(1, bbox[3] - bbox[1])
            grad = _make_vibrant_gradient(bw, bh, side=side_tag)
            # Blend subtle 12% terrain texture into the solid sticker so it feels grounded yet vibrant
            terrain_crop = base.crop(bbox).convert("RGBA")
            sticker = Image.blend(grad, terrain_crop, 0.14)
            fill_layer.paste(sticker, (bbox[0], bbox[1]))
            fill_layer.putalpha(mask.point(lambda p: int(p * 0.95)))

        base_rgba = Image.alpha_composite(base_rgba, fill_layer)

        # 3. Soft Outer White Aura + Crisp White 3D Sticker Border
        aura = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        adraw = ImageDraw.Draw(aura)
        for pts in px_polys:
            adraw.line(pts + [pts[0]], fill=(255, 255, 255, 160), width=12)
        aura = aura.filter(ImageFilter.GaussianBlur(radius=7))
        base_rgba = Image.alpha_composite(base_rgba, aura)

        odraw = ImageDraw.Draw(base_rgba)
        for pts in px_polys:
            odraw.line(pts + [pts[0]], fill=(255, 255, 255, 255), width=6)
    else:
        pdraw = ImageDraw.Draw(base_rgba)
        cx_i, cy_i = width // 2, height // 2
        for r, a in [(140, 70), (90, 130), (48, 220)]:
            pdraw.ellipse([cx_i - r, cy_i - r, cx_i + r, cy_i + r], outline=(255, 255, 255, a), width=6)
        pdraw.ellipse([cx_i - 18, cy_i - 18, cx_i + 18, cy_i + 18], fill=(250, 204, 21, 255))

    final_rgb = base_rgba.convert("RGB")
    try:
        final_rgb.save(cache_path, "PNG")
    except Exception:
        pass
    return final_rgb
