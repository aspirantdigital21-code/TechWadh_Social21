"""Web link -> plain article text + optional video candidates.
Usage:
  fetch.py <url> <out_txt> <status_file>
  fetch.py --videos <url> <out_json> <status_file>
"""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
import json
import re
import sys
import urllib.request


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.keep, self.skip = [], 0, 0
        self.buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "nav", "footer", "aside"):
            self.skip += 1
        elif tag in ("p", "h1", "h2", "li", "title"):
            self.keep += 1
        elif tag == "meta" and a.get("property") == "og:description":
            self.parts.append(a.get("content") or "")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav", "footer", "aside"):
            self.skip = max(0, self.skip - 1)
        elif tag in ("p", "h1", "h2", "li", "title"):
            self.keep = max(0, self.keep - 1)
            line = " ".join("".join(self.buf).split())
            self.buf = []
            if len(line) > 2:
                self.parts.append(line)

    def handle_data(self, data):
        if self.keep and not self.skip:
            self.buf.append(data)


class VideoHunter(HTMLParser):
    """Collect video candidates: video/source, og:video, twitter:player, iframes, JSON-LD VideoObject."""

    def __init__(self, base_url):
        super().__init__()
        self.base = base_url
        self.candidates = []
        self._in_ld = False
        self._ld_buf = []
        self.page_meta = {}

    def _add(self, url, kind, **meta):
        if not url:
            return
        url = url.strip().strip('"').strip("'")
        if url.startswith("//"):
            url = "https:" + url
        else:
            url = urljoin(self.base, url)
        if not url.lower().startswith(("http://", "https://")):
            return
        # Skip tracking pixels / images
        if re.search(r"\.(png|jpe?g|gif|svg|webp)(\?|$)", url, re.I):
            return
        self.candidates.append(dict({"url": url, "kind": kind, "source": urlparse(self.base).netloc}, **{k:v for k,v in meta.items() if v}))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "video":
            self._add(a.get("src"), "video_src", title=a.get("title"), thumbnail=urljoin(self.base,a["poster"]) if a.get("poster") else None)
            self._add(a.get("data-src"), "video_data_src")
            
        elif tag == "source":
            t = (a.get("type") or "").lower()
            if "video" in t or a.get("src"):
                self._add(a.get("src"), "source_tag")
        elif tag == "meta":
            prop = (a.get("property") or a.get("name") or "").lower()
            if prop in ("og:title","twitter:title"): self.page_meta["title"]=a.get("content")
            if prop in ("og:image","twitter:image") and a.get("content"): self.page_meta["thumbnail"]=urljoin(self.base,a["content"])
            if prop in ("video:duration","og:video:duration"): self.page_meta["duration"]=a.get("content")
            if prop in ("og:video", "og:video:url", "og:video:secure_url", "twitter:player:stream"):
                self._add(a.get("content"), "og_video")
            if prop in ("twitter:player", "og:video:iframe"):
                self._add(a.get("content"), "player")
        elif tag == "iframe":
            src = a.get("src") or a.get("data-src") or ""
            if re.search(r"youtube|youtu\.be|vimeo|dailymotion|player|video", src, re.I):
                self._add(src, "iframe")
        elif tag == "script" and "ld+json" in (a.get("type") or ""):
            self._in_ld = True
            self._ld_buf = []
        # Inshorts / amp publisher link patterns often in <a>
        elif tag == "a":
            href = a.get("href") or ""
            text = (a.get("aria-label") or a.get("title") or "").lower()
            if "read more" in text or "original" in text or "publisher" in text:
                self._add(href, "publisher_link")

    def handle_endtag(self, tag):
        if tag == "script" and self._in_ld:
            self._in_ld = False
            raw = "".join(self._ld_buf)
            self._parse_ld(raw)

    def handle_data(self, data):
        if self._in_ld:
            self._ld_buf.append(data)

    def _parse_ld(self, raw):
        try:
            data = json.loads(raw)
        except Exception:
            return
        items = data if isinstance(data, list) else [data]
        for obj in items:
            if isinstance(obj, dict) and isinstance(obj.get("@graph"), list):
                self._parse_ld(json.dumps(obj["@graph"]))
            if not isinstance(obj, dict):
                continue
            types = obj.get("@type") or ""
            if isinstance(types, list):
                types = " ".join(types)
            if "VideoObject" in str(types) or obj.get("contentUrl") or obj.get("embedUrl"):
                thumb = obj.get("thumbnailUrl")
                if isinstance(thumb,list): thumb = next(iter(thumb),None)
                meta = dict(title=obj.get("name"), duration=obj.get("duration"), thumbnail=urljoin(self.base,thumb) if isinstance(thumb,str) else None)
                self._add(obj.get("contentUrl"), "jsonld_content", **meta)
                self._add(obj.get("embedUrl"), "jsonld_embed", **meta)
                self._add(obj.get("url"), "jsonld_url", **meta)


def extract(page):
    parser = Text()
    parser.feed(page)
    return "\n".join(dict.fromkeys(parser.parts))[:16000]


def extract_videos(page, base_url):
    hunter = VideoHunter(base_url)
    try:
        hunter.feed(page)
    except Exception:
        pass
    # Also regex for common direct mp4/m3u8 in page source
    for m in re.finditer(r"""https?://[^\s"'<>]+\.(?:mp4|webm|m3u8)(?:\?[^\s"'<>]*)?""", page, re.I):
        hunter._add(m.group(0), "regex_direct")
    # Deduplicate preserving order
    seen, out = {}, []
    for c in hunter.candidates:
        u = c["url"]
        if u in seen:
            for k in ("title","thumbnail","duration","source"):
                if c.get(k) and not seen[u].get(k): seen[u][k]=c[k]
            continue
        seen[u]=c
        out.append(c)
    for c in out:
        if c.get("kind") in ("og_video","player","video_src","source_tag"):
            for k,v in hunter.page_meta.items():
                if v and not c.get(k):c[k]=v
    return out


def fetch_page(url):
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError("Link http se shuru hona chahiye")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Android) InfoReel/4.4"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read(3 * 1024 * 1024)
        charset = "utf-8"
        try:
            charset = resp.headers.get_content_charset() or "utf-8"
        except Exception:
            pass
        page = raw.decode(charset, "replace")
        final_url = resp.geturl() or url
    return page, final_url


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--videos":
        url, out, status = sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
        try:
            page, final = fetch_page(url)
            vids = extract_videos(page, final)
            Path(out).write_text(json.dumps({"status": "OK", "page_url": final, "videos": vids}, ensure_ascii=False), encoding="utf-8")
            status.write_text("OK", encoding="utf-8")
        except Exception as err:
            Path(out).write_text(json.dumps({"status": "ERROR", "error": str(err)[:300]}), encoding="utf-8")
            status.write_text("ERROR " + str(err)[:200], encoding="utf-8")
    else:
        url, out, status = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
        try:
            page, final = fetch_page(url)
            text = extract(page)
            vids = extract_videos(page, final)
            # Canonical metadata contract: <stem>.meta.json next to article text
            # e.g. article.txt -> article.meta.json (NOT article.txt.meta.json)
            meta_path = Path(out).with_suffix(".meta.json")
            meta_obj = {
                "original_url": url,
                "page_url": final,
                "resolved_url": final,
                "videos": vids,
                "article_chars": len(text),
            }
            meta_path.write_text(json.dumps(meta_obj, ensure_ascii=False), encoding="utf-8")
            if len(text) < 300 and not vids:
                raise ValueError("Is link se article nahi mila (login/paywall ho sakta hai)")
            # Append discovered video URLs into text so JS detectReferenceCandidates can see them
            if vids:
                text = text + "\n\n" + "\n".join(v["url"] for v in vids[:12])
            out.write_text(text, encoding="utf-8")
            status.write_text("OK", encoding="utf-8")
        except Exception as err:
            status.write_text("ERROR " + str(err)[:200], encoding="utf-8")
