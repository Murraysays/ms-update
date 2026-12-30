#!/usr/bin/env python3
"""MS UPDATE site builder.

  python3 tools/build.py missing   -> print image asset ids that still need to be saved into images/
  python3 tools/build.py           -> link saved images into posts.json and write a share page
                                      (p/<post-id>/index.html) for every post

Run from the repository root.
"""
import html
import json
import os
import re
import shutil
import sys

BASE = "https://luminous-chebakia-425716.netlify.app/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, "posts.json")
IMAGES = os.path.join(ROOT, "images")
PAGES = os.path.join(ROOT, "p")
ID_RE = re.compile(r"^[a-z0-9-]{1,80}$", re.I)
ASSET_RE = re.compile(r"^[a-f0-9]{16,64}$")


def load():
    with open(POSTS, encoding="utf-8") as f:
        return json.load(f)


def saved_image(asset_id):
    for ext in ("jpg", "jpeg", "png", "webp"):
        if os.path.exists(os.path.join(IMAGES, f"{asset_id}.{ext}")):
            return f"images/{asset_id}.{ext}"
    return None


def missing():
    data = load()
    for p in data.get("posts", []):
        a = p.get("imageAsset", "")
        if ASSET_RE.match(a or "") and not saved_image(a):
            print(a)


def snippet(text, n=200):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text or "")
    text = re.sub(r"[#*|>`_-]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:n] + ("…" if len(text) > n else "")


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — MS UPDATE</title>
<link rel="icon" href="../../favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="../../apple-touch-icon.png">
<meta name="description" content="{desc}">
<meta property="og:site_name" content="MS UPDATE">
<meta property="og:type" content="article">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{image}">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{image}">
<meta http-equiv="refresh" content="0; url=../../#p-{pid}">
<script>location.replace('../../#p-{pid}')</script>
<style>body{{font:17px/1.5 system-ui,sans-serif;background:#0e2a45;color:#fff;display:grid;place-items:center;min-height:100vh;margin:0;text-align:center;padding:20px}}a{{color:#fdd80a}}</style>
</head>
<body><p>Opening <a href="../../#p-{pid}">{title}</a> on MS UPDATE…</p></body>
</html>
"""


def build():
    data = load()
    posts = data.get("posts", [])
    keep = set()
    os.makedirs(PAGES, exist_ok=True)
    for p in posts:
        pid = str(p.get("id", ""))
        if not ID_RE.match(pid):
            continue
        a = p.get("imageAsset", "")
        img = saved_image(a) if ASSET_RE.match(a or "") else None
        if img:
            p["image"] = img
        else:
            p.pop("image", None)
        if img:
            og = BASE + img
        elif p.get("cat") == "unilag":
            og = BASE + "unilag.jpg"
        else:
            og = BASE + "thumb.png"
        title = html.escape(str(p.get("title", "MS UPDATE")), quote=True)
        desc = html.escape(snippet(p.get("excerpt") or p.get("body", "")), quote=True)
        d = os.path.join(PAGES, pid)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(PAGE.format(title=title, desc=desc, image=html.escape(og, quote=True),
                                url=html.escape(f"{BASE}p/{pid}/", quote=True), pid=pid))
        keep.add(pid)
    for name in os.listdir(PAGES):
        if name not in keep and os.path.isdir(os.path.join(PAGES, name)):
            shutil.rmtree(os.path.join(PAGES, name))
    with open(POSTS, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"built {len(keep)} share pages")


if __name__ == "__main__":
    missing() if sys.argv[1:] == ["missing"] else build()
