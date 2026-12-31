"""InfoReel licensed photo fetcher.
Named subject: Wikimedia Commons only. Generic scene: Pexels, Pixabay, Commons.
Allows CC0, public domain, CC BY, Pexels and Pixabay licenses. Skips photos with corner text/logo.
"""
import hashlib
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

HEADERS = {"User-Agent": "InfoReel/4.4 (personal video tool)"}
CFG = Path("/sdcard/Movies/NewsReel/assets/image_mode.json")
CACHE = Path.home() / ".newsreel" / "cache"
LICENSE_OK = re.compile(r"^(cc0( 1\.0)?|public domain|cc by \d\.\d( [a-z]{2,3})?)$", re.I)
SEARCH_SECONDS = 40   # no new candidate after this
PUBLISH_SECONDS = 55  # never write the photo after this (app waits 75s)


def write_status(status_file, msg):
    tmp = status_file.with_suffix(".tmp")
    tmp.write_text(msg, encoding="utf-8")
    os.replace(tmp, status_file)


def get_json(url, headers=None):
    # 24h cache: Pixabay's API terms ask for it
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / (hashlib.sha256(url.encode()).hexdigest() + ".json")
    if f.exists() and time.time() - f.stat().st_mtime < 86400:
        return json.loads(f.read_text(encoding="utf-8"))
    req = urllib.request.Request(url, headers={**HEADERS, **(headers or {})})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    f.write_text(json.dumps(data), encoding="utf-8")
    return data


def plain(value):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", str(value or ""))).split())


def commons(query, must=""):
    params = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": query + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 50,
        "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 1920})
    data = get_json("https://commons.wikimedia.org/w/api.php?" + params)
    pages = (data.get("query") or {}).get("pages") or {}
    words = re.findall(r"\w+", must.lower())
    for page in sorted(pages.values(), key=lambda p: p.get("index", 99)):
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        val = lambda k: plain((meta.get(k) or {}).get("value"))
        lic = val("LicenseShortName")
        if not LICENSE_OK.match(lic):
            continue
        found = set(re.findall(r"\w+", (page.get("title", "") + " " + val("ImageDescription")).lower()))
        if not all(w in found for w in words):
            continue
        url, link = info.get("thumburl") or info.get("url"), info.get("descriptionurl")
        if url and link:
            who = val("Artist") or "Wikimedia Commons contributor"
            deed = val("LicenseUrl")
            yield url, link, f"{who[:80]}, {lic} {deed}, {link} (cropped/effects added)"


def has_words(text, must):
    found = set(re.findall(r"\w+", text.lower()))
    return all(w in found for w in re.findall(r"\w+", must.lower()))


def pexels(query, key, must="", orient="portrait"):
    o = {"portrait": "portrait", "landscape": "landscape", "square": "square"}.get(orient, "portrait")
    data = get_json("https://api.pexels.com/v1/search?" + urllib.parse.urlencode(
        {"query": query, "orientation": o, "per_page": 40}), {"Authorization": key})
    for p in data.get("photos") or []:
        if has_words(p.get("alt") or "", must):
            yield p["src"]["large2x"], p["url"], f"{p.get('photographer', '')} / Pexels, {p['url']}"


def pixabay(query, key, must="", orient="portrait"):
    o = {"portrait": "vertical", "landscape": "horizontal", "square": "all"}.get(orient, "vertical")
    data = get_json("https://pixabay.com/api/?" + urllib.parse.urlencode(
        {"key": key, "q": query[:100], "image_type": "photo", "orientation": o,
         "safesearch": "true", "per_page": 40}))
    for p in data.get("hits") or []:
        if has_words(p.get("tags") or "", must):
            yield p["largeImageURL"], p["pageURL"], f"{p.get('user', '')} / Pixabay, {p['pageURL']}"


def app_screens(app):
    data = get_json("https://itunes.apple.com/search?" + urllib.parse.urlencode(
        {"term": app, "entity": "software", "country": "in", "limit": 10}))
    want = set(re.findall(r"\w+", app.lower()))
    for a in data.get("results") or []:
        name, seller = a.get("trackName") or "", a.get("sellerName") or ""
        main_name = set(re.findall(r"\w+", re.split(r"[:\-\u2013|]", name)[0].lower()))
        if not (main_name and main_name <= want and has_words(name + " " + seller, app)):
            continue
        link = a.get("trackViewUrl") or ""
        for shot in a.get("screenshotUrls") or []:
            yield shot, shot, f"App screenshot: {name} by {seller}, App Store, {link}"
        return


def candidates(query, subject, kind, cfg, prefer="portrait"):
    place = bool(subject) and kind == "place"
    sources = [lambda: commons(subject, subject)] if subject else []
    # a person (or unknown kind) is never replaced by a stock photo
    if not subject or place:
        must = subject if place else ""
        for name, fn in (("pexels_key", pexels), ("pixabay_key", pixabay)):
            key = str(cfg.get(name) or "").strip()
            if key:
                sources.append(lambda fn=fn, key=key: fn(subject if place else query, key, must, prefer))
        if not subject:
            sources.append(lambda: commons(query))
    for source in sources:
        try:
            yield from source()
        except Exception as err:  # one source failing must not stop the others
            print("source failed:", type(err).__name__, file=sys.stderr)


def probe_image(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "json", str(path)],
        check=True, capture_output=True, text=True, timeout=15
    ).stdout
    streams = json.loads(out).get("streams") or []
    if not streams:
        return 0, 0
    return int(streams[0].get("width", 0)), int(streams[0].get("height", 0))


def detect_corner_logos(img_path, w, h):
    """Use Tesseract TSV to find small text/logo boxes in top/bottom 20% corners."""
    tess_dir = str(Path.home() / ".newsreel" / "tessdata")
    cmd = ["tesseract", str(img_path), "stdout", "-l", "eng", "--psm", "11", "tsv"]
    if Path(tess_dir).is_dir():
        cmd.extend(["--tessdata-dir", tess_dir])
    try:
        res = subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=15)
    except Exception:
        return []

    boxes = []
    for line in res.stdout.splitlines()[1:]:
        parts = line.split("	")
        if len(parts) < 12:
            continue
        txt = parts[11].strip()
        try:
            conf = float(parts[10])
            x, y, bw, bh = int(parts[6]), int(parts[7]), int(parts[8]), int(parts[9])
        except ValueError:
            continue
        if not txt or conf < 35 or bw < 10 or bh < 8:
            continue
        in_top = (y + bh) < int(h * 0.20)
        in_bot = y > int(h * 0.80)
        in_side = x < int(w * 0.35) or (x + bw) > int(w * 0.65)
        if (in_top or in_bot) and in_side and bw < int(w * 0.42) and bh < int(h * 0.14):
            pad = 8
            rx = max(1, x - pad)
            ry = max(1, y - pad)
            rw = min(w - rx - 1, bw + pad * 2)
            rh = min(h - ry - 1, bh + pad * 2)
            if rw >= 8 and rh >= 8:
                boxes.append((rx, ry, rw, rh))

    merged = []
    for bx, by, bw, bh in boxes:
        placed = False
        for i, (mx, my, mw, mh) in enumerate(merged):
            if abs(by - my) < 35 and not (bx > mx + mw + 30 or mx > bx + bw + 30):
                nx = min(bx, mx)
                ny = min(by, my)
                nx2 = max(bx + bw, mx + mw)
                ny2 = max(by + bh, my + mh)
                merged[i] = (nx, ny, min(w - nx - 1, nx2 - nx), min(h - ny - 1, ny2 - ny))
                placed = True
                break
        if not placed:
            merged.append((bx, by, bw, bh))
    return merged[:4]


def clean_and_save(raw_path, out_jpg, started, check_logo=True):
    w, h = probe_image(raw_path)
    if check_logo and detect_corner_logos(raw_path, w, h):
        raise RuntimeError("Logo/text found, skipping photo")
    tmp = out_jpg.with_name(out_jpg.stem + ".part.jpg")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw_path),
                    "-frames:v", "1", "-q:v", "2", str(tmp)],
                   check=True, capture_output=True, text=True, timeout=10)
    if time.time() - started > PUBLISH_SECONDS:
        tmp.unlink()
        raise RuntimeError("Too slow, leaving scene to AI")
    os.replace(tmp, out_jpg)


def download_best(query, subject, kind, out_jpg, used_file, app="", prefer="portrait"):
    started = time.time()
    cfg, used = {}, set()
    try:
        cfg_path = out_jpg.parent / "image.snapshot.json"
        cfg = json.loads((cfg_path if cfg_path.exists() else CFG).read_text(encoding="utf-8"))
    except Exception:
        pass
    try:
        used = set(json.loads(used_file.read_text(encoding="utf-8")))
    except Exception:
        pass
    # Soft aspect preference for panel layout (avoid heavy crop of wrong orientation)
    if prefer == "landscape":
        aspect_ok = lambda w, h: w / h >= 1.05
    elif prefer == "square":
        aspect_ok = lambda w, h: 0.75 <= w / h <= 1.35
    else:
        aspect_ok = lambda w, h: w / h <= 1.15

    with tempfile.TemporaryDirectory() as tmpdir:
        for url, page, credit in (app_screens(app) if app else candidates(query, subject, kind, cfg, prefer)):
            if time.time() - started > SEARCH_SECONDS:
                break
            if page in used:
                continue
            raw = Path(tmpdir) / "candidate.img"
            try:
                req = urllib.request.Request(url, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = resp.read(8 * 1024 * 1024)
                if len(data) < (5000 if app else 18000):
                    continue
                raw.write_bytes(data)
                w, h = probe_image(raw)
                if w < (300 if app else 480) or h < 360 or not 0.4 <= w / h <= 2.4:
                    continue
                if not aspect_ok(w, h):
                    continue
                clean_and_save(raw, out_jpg, started, not app)
            except Exception:
                continue
            out_jpg.with_suffix(".credit.txt").write_text(credit, encoding="utf-8")
            used.add(page)
            used_file.write_text(json.dumps(list(used)), encoding="utf-8")
            return page
    raise RuntimeError("No licensed photo passed the filters")


def main():
    if len(sys.argv) < 5:
        print("Usage: imgsearch.py <query_file> <out_jpg> <used_json> <status_file>", file=sys.stderr)
        sys.exit(2)

    query_file = Path(sys.argv[1])
    out_jpg = Path(sys.argv[2])
    used_file = Path(sys.argv[3])
    status_file = Path(sys.argv[4])

    lines = query_file.read_text(encoding="utf-8").split("\n") + ["", "", "", "", ""]
    query, subject, kind, app, orient = (lines[i].strip() for i in range(5))
    if not query:
        write_status(status_file, "ERROR Empty search query")
        sys.exit(1)
    prefer = (orient or "portrait").lower()
    if prefer not in ("portrait", "landscape", "square"):
        prefer = "portrait"

    try:
        url = download_best(query, subject, kind.lower(), out_jpg, used_file, app, prefer=prefer)
        write_status(status_file, "OK:web:" + hashlib.md5(url.encode()).hexdigest()[:8])
    except Exception as err:
        write_status(status_file, "ERROR " + str(err)[:300])
        sys.exit(1)


if __name__ == "__main__":
    main()
