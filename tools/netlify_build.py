#!/usr/bin/env python3
"""Netlify-only build step for MS UPDATE.

GitHub Pages serves the repo as it is (every post live at once).
On Netlify this script runs before publishing and holds back posts made by the
automatic import until the weekly release:

- Posts written by the owner on the Write page go live immediately.
- Imported posts ("auto") go live at the weekly release time: every Monday at
  08:00 Lagos time. A post imported on Tuesday appears the following Monday.

An imported post is one marked "auto": true in posts.json. As a fallback, ids
containing a hyphen are treated as imported (the import task uses slug ids;
the Write page uses short random ids without hyphens).
"""
import datetime as dt
import json
import os
import shutil

RELEASE_WEEKDAY = 0      # Monday (Monday = 0 ... Sunday = 6)
RELEASE_HOUR = 8         # 08:00
LAGOS = dt.timezone(dt.timedelta(hours=1))  # Africa/Lagos, no daylight saving

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def last_release(now=None):
    now = now or dt.datetime.now(LAGOS)
    days_back = (now.weekday() - RELEASE_WEEKDAY) % 7
    rel = (now - dt.timedelta(days=days_back)).replace(
        hour=RELEASE_HOUR, minute=0, second=0, microsecond=0)
    if rel > now:
        rel -= dt.timedelta(days=7)
    return rel


def is_auto(p):
    return bool(p.get("auto")) or "-" in str(p.get("id", ""))


def main():
    path = os.path.join(ROOT, "posts.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    posts = data.get("posts", data if isinstance(data, list) else [])
    cutoff = last_release()
    cutoff_ms = int(cutoff.timestamp() * 1000)

    keep, held = [], []
    for p in posts:
        if is_auto(p) and int(p.get("createdAt") or 0) > cutoff_ms:
            held.append(p)
        else:
            keep.append(p)

    if isinstance(data, dict):
        data["posts"] = keep
        data["release"] = cutoff.isoformat()
    else:
        data = keep
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

    # Remove share pages of held-back posts so they cannot be opened early.
    for p in held:
        d = os.path.join(ROOT, "p", str(p.get("id")))
        if os.path.isdir(d):
            shutil.rmtree(d)

    # Netlify copy only: point share links and previews at the Netlify address.
    gh, nl = "https://murraysays.github.io/ms-update/", "https://ms-update.netlify.app/"
    files = [os.path.join(ROOT, "index.html")]
    pdir = os.path.join(ROOT, "p")
    if os.path.isdir(pdir):
        files += [os.path.join(pdir, d, "index.html") for d in os.listdir(pdir)]
    for fp in files:
        if os.path.isfile(fp):
            t = open(fp, encoding="utf-8").read()
            if gh in t:
                open(fp, "w", encoding="utf-8").write(t.replace(gh, nl))

    print(f"Weekly release cutoff: {cutoff.isoformat()}")
    print(f"Published {len(keep)} posts, held back {len(held)} imported posts until next release")


if __name__ == "__main__":
    main()
