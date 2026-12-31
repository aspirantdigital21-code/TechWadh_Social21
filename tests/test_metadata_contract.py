#!/usr/bin/env python3
"""Exercise actual fetch.py entry point using mocked HTTP, not fabricated output."""
import json,sys,tempfile,runpy
from pathlib import Path
from unittest.mock import patch
from email.message import Message
ROOT=Path(__file__).resolve().parents[1]
HTML=b'''<html><title>Publisher article</title><p>Article body with confirmed source context.</p>
<meta property="og:video" content="https://example.test/a.mp4">
<script type="application/ld+json">{"@type":"VideoObject","name":"Test clip","duration":"PT5S","thumbnailUrl":"/cover.jpg","contentUrl":"https://example.test/a.mp4"}</script></html>'''
class Response:
    headers=Message()
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def read(self,n):return HTML
    def geturl(self):return "https://example.test/news"
def check(cond,name):
    assert cond,name
    print("PASS",name)
with tempfile.TemporaryDirectory() as td:
    d=Path(td);out=d/"article.txt";status=d/"article.status"
    with patch("urllib.request.urlopen",return_value=Response()),patch.object(sys,"argv",["fetch.py","https://example.test/start",str(out),str(status)]):
        runpy.run_path(str(ROOT/"termux/fetch.py"),run_name="__main__")
    meta=d/"article.meta.json";m=json.loads(meta.read_text())
    check(status.read_text()=="OK","actual fetch status")
    check(meta.is_file() and not (d/"article.txt.meta.json").exists(),"canonical path")
    check(m["original_url"].endswith("/start") and m["page_url"].endswith("/news"),"original and redirect URLs")
    check(m["videos"][0]["url"].endswith(".mp4"),"actual discovered video")
    check(m["videos"][0]["title"]=="Test clip" and m["videos"][0]["thumbnail"].endswith("cover.jpg") and m["videos"][0]["duration"]=="PT5S","merged metadata")
    check("Article body" in out.read_text() and "https://example.test/a.mp4" in out.read_text(),"body and video URL retained")
