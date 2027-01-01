import io
import json
import math
import os
import re
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAP_CACHE_DIR = os.path.join(BASE_DIR, "_versus_cache", "maps")
os.makedirs(MAP_CACHE_DIR, exist_ok=True)

HEADERS = {"User-Agent": "TechWadhVersusStudio/2.0 (contact: local-render)"}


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
    # Find largest polygon by vertex count / spread to avoid antimeridian wrap (USA/Russia)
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
        "&format=jsonv2&polygon_geojson=1&polygon_threshold=0.004"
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
    img = Image.new("RGB", (width, height), (10, 15, 28))
    d = ImageDraw.Draw(img)
    for x in range(0, width, 60):
        d.line([(x, 0), (x, height)], fill=(20, 30, 50), width=1)
    for y in range(0, height, 60):
        d.line([(0, y), (width, y)], fill=(20, 30, 50), width=1)
    return img


def _fetch_tile_background(cx, cy, zoom, width, height):
    n = 2 ** zoom
    center_px = cx * n * 256.0
    center_py = cy * n * 256.0

    left_px = center_px - width / 2.0
    top_px = center_py - height / 2.0
    right_px = center_px + width / 2.0
    bottom_px = center_py + height / 2.0

    tx0 = int(math.floor(left_px / 256.0))
    tx1 = int(math.floor(right_px / 256.0))
    ty0 = int(math.floor(top_px / 256.0))
    ty1 = int(math.floor(bottom_px / 256.0))

    canvas = _render_dark_grid(width, height)
    # Limit tile count so it stays fast on mobile
    if (tx1 - tx0 + 1) * (ty1 - ty0 + 1) > 42:
        return canvas, center_px, center_py, n

    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            if ty < 0 or ty >= n:
                continue
            tx_wrap = tx % n
            url = f"https://basemaps.cartocdn.com/dark_all/{zoom}/{tx_wrap}/{ty}.png"
            try:
                tile = Image.open(io.BytesIO(_fetch_bytes(url, timeout=6))).convert("RGB")
                paste_x = int(round(tx * 256 - left_px))
                paste_y = int(round(ty * 256 - top_px))
                canvas.paste(tile, (paste_x, paste_y))
            except Exception:
                pass
    return canvas, center_px, center_py, n


def _fetch_flag(country_code):
    if not country_code:
        return None
    try:
        url = f"https://flagcdn.com/w640/{country_code.lower()}.png"
        return Image.open(io.BytesIO(_fetch_bytes(url, timeout=8))).convert("RGBA")
    except Exception:
        return None


def build_flag_map_canvas(place_name, width=1080, height=1920):
    slug = _slug(place_name)
    cache_path = os.path.join(MAP_CACHE_DIR, f"{slug}_{width}x{height}.png")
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
        fallback = _render_dark_grid(width, height)
        return fallback

    polys = _filter_main_cluster(_extract_polygons(info.get("geojson")))
    addr = info.get("address") or {}
    cc = addr.get("country_code", "")
    is_country = info.get("addresstype") == "country" or (
        info.get("class") == "boundary" and str(info.get("type")) == "administrative" and int(info.get("place_rank") or 99) <= 4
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
        # Fit polygon into ~78% width and ~52% height of the vertical frame
        zx = math.log2((width * 0.78) / (span_x * 256.0))
        zy = math.log2((height * 0.52) / (span_y * 256.0))
        zoom = max(2, min(14, int(math.floor(min(zx, zy)))))
    else:
        cx, cy = _lonlat_to_mercator(float(info["lon"]), float(info["lat"]))
        zoom = 11
        merc_polys = []

    base, center_px, center_py, n = _fetch_tile_background(cx, cy, zoom, width, height)
    base_rgba = base.convert("RGBA")

    # Darken map slightly for contrast with foreground cutouts & captions
    shade = Image.new("RGBA", (width, height), (6, 10, 20, 95))
    base_rgba = Image.alpha_composite(base_rgba, shade)

    if merc_polys:
        mask = Image.new("L", (width, height), 0)
        glow_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        mdraw = ImageDraw.Draw(mask)
        gdraw = ImageDraw.Draw(glow_layer)

        px_polys = []
        for ring in merc_polys:
            pts = [
                (
                    (mx * n * 256.0 - center_px) + width / 2.0,
                    (my * n * 256.0 - center_py) + height / 2.0,
                )
                for mx, my in ring
            ]
            if len(pts) >= 3:
                px_polys.append(pts)
                mdraw.polygon(pts, fill=255)
                gdraw.line(pts + [pts[0]], fill=(56, 189, 248, 240), width=10)

        # Fill polygon with country flag (for countries) or glowing cyan/amber tint (for cities/states)
        fill_layer = Image.new("RGBA", (width, height), (56, 189, 248, 88))
        if is_country and cc:
            flag = _fetch_flag(cc)
            if flag:
                bbox = mask.getbbox()
                if bbox:
                    bw, bh = max(1, bbox[2] - bbox[0]), max(1, bbox[3] - bbox[1])
                    f_resized = flag.resize((bw, bh), Image.Resampling.LANCZOS)
                    f_resized.putalpha(165)
                    fill_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
                    fill_layer.paste(f_resized, (bbox[0], bbox[1]))

        base_rgba.paste(fill_layer, (0, 0), mask)
        blurred_glow = glow_layer.filter(ImageFilter.GaussianBlur(radius=10))
        base_rgba = Image.alpha_composite(base_rgba, blurred_glow)

        odraw = ImageDraw.Draw(base_rgba)
        for pts in px_polys:
            odraw.line(pts + [pts[0]], fill=(250, 204, 21, 255), width=4)
    else:
        # Point-only fallback (radar pulse at center)
        pdraw = ImageDraw.Draw(base_rgba)
        cx_i, cy_i = width // 2, height // 2
        for r, a in [(140, 60), (90, 110), (45, 190)]:
            pdraw.ellipse([cx_i - r, cy_i - r, cx_i + r, cy_i + r], outline=(56, 189, 248, a), width=5)
        pdraw.ellipse([cx_i - 16, cy_i - 16, cx_i + 16, cy_i + 16], fill=(250, 204, 21, 255))

    final_rgb = base_rgba.convert("RGB")
    try:
        final_rgb.save(cache_path, "PNG")
    except Exception:
        pass
    return final_rgb
