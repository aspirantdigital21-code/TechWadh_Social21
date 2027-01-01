import os
import json
import urllib.request
import urllib.parse
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "_versus_cache", "maps")
os.makedirs(CACHE_DIR, exist_ok=True)

WORLD_GEOJSON_URL = (
    "https://raw.githubusercontent.com/datasets/geo-countries/master/data/countries.geojson"
)
WORLD_GEOJSON_PATH = os.path.join(CACHE_DIR, "countries.geojson")

COMMON_ISO = {
    "india": "in",
    "pakistan": "pk",
    "usa": "us",
    "united states": "us",
    "china": "cn",
    "japan": "jp",
    "russia": "ru",
    "uk": "gb",
    "united kingdom": "gb",
    "france": "fr",
    "germany": "de",
    "brazil": "br",
    "australia": "au",
    "canada": "ca",
    "nepal": "np",
    "bangladesh": "bd",
    "sri lanka": "lk",
    "uae": "ae",
    "saudi arabia": "sa",
    "indonesia": "id",
    "turkey": "tr",
    "south korea": "kr",
}


def download_file(url, dest, timeout=20):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "TechWadh_Social21/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            with open(dest, "wb") as f:
                f.write(resp.read())
        return os.path.exists(dest) and os.path.getsize(dest) > 100
    except Exception:
        return False


def ensure_geojson():
    if os.path.exists(WORLD_GEOJSON_PATH) and os.path.getsize(WORLD_GEOJSON_PATH) > 50000:
        return WORLD_GEOJSON_PATH
    ok = download_file(WORLD_GEOJSON_URL, WORLD_GEOJSON_PATH, timeout=30)
    return WORLD_GEOJSON_PATH if ok else None


def find_country_feature(country_name):
    path = ensure_geojson()
    if not path:
        return None
    target = country_name.strip().lower()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for feat in data.get("features", []):
            props = feat.get("properties", {})
            admin = str(props.get("ADMIN", props.get("name", ""))).strip().lower()
            iso = str(props.get("ISO_A2", props.get("ISO_A2_EH", ""))).strip().lower()
            if target == admin or target == iso or target in admin:
                return feat
    except Exception:
        pass
    return None


def fetch_flag_image(country_name, iso_hint=None):
    iso = (iso_hint or COMMON_ISO.get(country_name.strip().lower(), "")).lower()
    if not iso:
        return None
    out = os.path.join(CACHE_DIR, f"flag_{iso}.png")
    if not os.path.exists(out):
        url = f"https://flagcdn.com/w1280/{iso}.png"
        if not download_file(url, out, timeout=15):
            return None
    try:
        return Image.open(out).convert("RGBA")
    except Exception:
        return None


def geocode_location(place_name):
    """Fallback geocoding using OpenStreetMap Nominatim for cities/states."""
    safe = urllib.parse.quote(place_name.strip())
    url = f"https://nominatim.openstreetmap.org/search?q={safe}&format=json&limit=1"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "TechWadh_Social21/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            items = json.loads(resp.read().decode("utf-8"))
        if items:
            return float(items[0]["lat"]), float(items[0]["lon"])
    except Exception:
        pass
    return None


def _extract_polygons(geometry):
    gtype = geometry.get("type")
    coords = geometry.get("coordinates", [])
    polys = []
    if gtype == "Polygon":
        polys.append(coords[0])
    elif gtype == "MultiPolygon":
        for poly in coords:
            if poly and poly[0]:
                polys.append(poly[0])
    return polys


def build_flag_map_canvas(location_name, width=1080, height=1920):
    """
    Build a dark satellite-style canvas with the country's GeoJSON outline
    filled with its flag fitted EXACTLY to the country's bounding box
    and a crisp glowing white border.
    """
    cache_file = os.path.join(
        CACHE_DIR, f"canvas_v2_{location_name.strip().lower().replace(' ', '_')}_{width}x{height}.png"
    )
    if os.path.exists(cache_file):
        try:
            return Image.open(cache_file).convert("RGB")
        except Exception:
            pass

    # Base dark atmospheric ocean/map tone (no heavy grid lines)
    base = Image.new("RGBA", (width, height), (7, 13, 24, 255))
    bg_draw = ImageDraw.Draw(base)
    cx, cy = width // 2, height // 2
    for r in range(950, 100, -120):
        alpha = max(6, int(22 * (1 - r / 1000.0)))
        bg_draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(18, 34, 58, alpha))

    feat = find_country_feature(location_name)
    if feat:
        geom = feat.get("geometry", {})
        props = feat.get("properties", {})
        iso = str(props.get("ISO_A2", props.get("ISO_A2_EH", ""))).strip().lower()
        polys = _extract_polygons(geom)

        all_pts = [pt for poly in polys for pt in poly]
        if all_pts:
            lons = [p[0] for p in all_pts]
            lats = [p[1] for p in all_pts]
            min_lon, max_lon = min(lons), max(lons)
            min_lat, max_lat = min(lats), max(lats)
            lon_span = max(0.01, max_lon - min_lon)
            lat_span = max(0.01, max_lat - min_lat)

            pad_x, pad_y = 110, 340
            scale_x = (width - 2 * pad_x) / lon_span
            scale_y = (height - 2 * pad_y) / lat_span
            scale = min(scale_x, scale_y)

            mid_lon = (min_lon + max_lon) / 2.0
            mid_lat = (min_lat + max_lat) / 2.0

            def to_px(lon, lat):
                return (
                    cx + (lon - mid_lon) * scale,
                    cy - (lat - mid_lat) * scale,
                )

            mask = Image.new("L", (width, height), 0)
            mdraw = ImageDraw.Draw(mask)
            border_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            bdraw = ImageDraw.Draw(border_layer)

            for poly in polys:
                pts = [to_px(p[0], p[1]) for p in poly]
                if len(pts) >= 3:
                    mdraw.polygon(pts, fill=255)
                    bdraw.line(pts + [pts[0]], fill=(255, 255, 255, 240), width=6)

            glow = border_layer.filter(ImageFilter.GaussianBlur(radius=12))
            base = Image.alpha_composite(base, glow)

            # FIT FLAG TO COUNTRY BOUNDING BOX (fixes cropped tricolor / crescent!)
            bbox = mask.getbbox()
            flag_img = fetch_flag_image(location_name, iso_hint=iso if len(iso) == 2 else None)
            if flag_img and bbox:
                bx0, by0, bx1, by1 = bbox
                bw = max(1, bx1 - bx0)
                bh = max(1, by1 - by0)
                flag_fitted = flag_img.resize((bw, bh), Image.Resampling.LANCZOS)
                dark_tint = Image.new("RGBA", (bw, bh), (0, 0, 0, 45))
                flag_fitted = Image.alpha_composite(flag_fitted, dark_tint)

                flag_canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
                flag_canvas.paste(flag_fitted, (bx0, by0))
                base.paste(flag_canvas, (0, 0), mask)
            else:
                solid = Image.new("RGBA", (width, height), (34, 85, 130, 235))
                base.paste(solid, (0, 0), mask)

            base = Image.alpha_composite(base, border_layer)
    else:
        for r in (160, 280, 420):
            bg_draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(56, 189, 248, 120), width=4)
        bg_draw.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(250, 204, 21, 255))

    result = base.convert("RGB")
    try:
        result.save(cache_file, "PNG")
    except Exception:
        pass
    return result
