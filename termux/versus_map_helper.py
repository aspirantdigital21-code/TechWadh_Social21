from concurrent.futures import ThreadPoolExecutor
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

HEADERS = {"User-Agent": "TechWadhVersusStudio/2.1 (contact: local-render)"}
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
    img = Image.new("RGB", (width, height), (10, 15, 28))
    d = ImageDraw.Draw(img)
    for x in range(0, width, 60):
        d.line([(x, 0), (x, height)], fill=(20, 30, 50), width=1)
    for y in range(0, height, 60):
        d.line([(0, y), (width, y)], fill=(20, 30, 50), width=1)
    return img


def _fetch_tile_background(cx, cy, zoom, width, height):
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
        base_url = f"https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{zoom}/{ty}/{tx_wrap}"
        lbl_url = f"https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{zoom}/{ty}/{tx_wrap}"
        try:
            tile = Image.open(io.BytesIO(_fetch_bytes(base_url, timeout=8))).convert("RGBA")
            try:
                lbl = Image.open(io.BytesIO(_fetch_bytes(lbl_url, timeout=6))).convert("RGBA")
                tile = Image.alpha_composite(tile, lbl)
            except Exception:
                pass
            tile = tile.convert("RGB")
            if tile.size != (TILE_SZ, TILE_SZ):
                tile = tile.resize((TILE_SZ, TILE_SZ), Image.Resampling.BILINEAR)
            return tx, ty, tile
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(_load_tile, coords):
            if res:
                tx, ty, tile = res
                canvas.paste(tile, (int(round(tx * TILE_SZ - left_px)), int(round(ty * TILE_SZ - top_px))))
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
        zx = math.log2((width * 0.78) / (span_x * TILE_SZ))
        zy = math.log2((height * 0.52) / (span_y * TILE_SZ))
        zoom = max(2, min(14, int(math.floor(min(zx, zy)))))
    else:
        cx, cy = _lonlat_to_mercator(float(info["lon"]), float(info["lat"]))
        zoom = 11
        merc_polys = []

    base, center_px, center_py, n = _fetch_tile_background(cx, cy, zoom, width, height)
    base_rgba = base.convert("RGBA")

    shade = Image.new("RGBA", (width, height), (6, 10, 20, 45))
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
                    (mx * n * TILE_SZ - center_px) + width / 2.0,
                    (my * n * TILE_SZ - center_py) + height / 2.0,
                )
                for mx, my in ring
            ]
            if len(pts) >= 3:
                px_polys.append(pts)
                mdraw.polygon(pts, fill=255)
                gdraw.line(pts + [pts[0]], fill=(56, 189, 248, 220), width=10)

        applied_flag = False
        if is_country and cc:
            flag = _fetch_flag(cc)
            if flag:
                bbox = mask.getbbox()
                if bbox:
                    bw, bh = max(1, bbox[2] - bbox[0]), max(1, bbox[3] - bbox[1])
                    f_resized = flag.resize((bw, bh), Image.Resampling.LANCZOS)
                    fill_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
                    fill_layer.paste(f_resized, (bbox[0], bbox[1]))
                    fill_layer.putalpha(mask.point(lambda p: int(p * 0.45)))
                    applied_flag = True

        if not applied_flag:
            fill_layer = Image.new("RGBA", (width, height), (56, 189, 248, 255))
            fill_layer.putalpha(mask.point(lambda p: int(p * 0.22)))

        base_rgba = Image.alpha_composite(base_rgba, fill_layer)
        blurred_glow = glow_layer.filter(ImageFilter.GaussianBlur(radius=10))
        base_rgba = Image.alpha_composite(base_rgba, blurred_glow)

        odraw = ImageDraw.Draw(base_rgba)
        for pts in px_polys:
            odraw.line(pts + [pts[0]], fill=(250, 204, 21, 255), width=4)
    else:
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
