#!/usr/bin/env python3
"""Netlify-only build step for MS UPDATE.

GitHub Pages serves the repo as it is (every post live at once).
On Netlify this script runs before publishing and holds back posts made by the
automatic import until the weekly release:

- Posts written by the owner on the Write page go live three times a week, at the
  owner release times: Monday, Wednesday and Friday at 08:00 Lagos time.
- Imported posts ("auto") go live once a week: Monday at 08:00 Lagos time.
(The Netlify free plan allows about 20 deploys a month, so posts are batched.)

An imported post is one marked "auto": true in posts.json. As a fallback, ids
containing a hyphen are treated as imported (the import task uses slug ids;
the Write page uses short random ids without hyphens).
"""
import datetime as dt
import json
import os
import shutil

# (weekday, hour) with Monday = 0 ... Sunday = 6, in Lagos time
OWNER_RELEASES = [(0, 8), (2, 8), (4, 8)]   # Monday, Wednesday and Friday 08:00
AUTO_RELEASES = [(0, 8)]            # Monday 08:00
LAGOS = dt.timezone(dt.timedelta(hours=1))  # Africa/Lagos, no daylight saving

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def last_release(times=AUTO_RELEASES, now=None):
    """Most recent release moment (weekday, hour) at or before now."""
    now = now or dt.datetime.now(LAGOS)
    best = None
    for wd, hr in times:
        days_back = (now.weekday() - wd) % 7
        rel = (now - dt.timedelta(days=days_back)).replace(
            hour=hr, minute=0, second=0, microsecond=0)
        if rel > now:
            rel -= dt.timedelta(days=7)
        if best is None or rel > best:
            best = rel
    return best


def any_release(now=None):
    return last_release(OWNER_RELEASES + AUTO_RELEASES, now)


def is_auto(p):
    return bool(p.get("auto")) or "-" in str(p.get("id", ""))


def main():
    path = os.path.join(ROOT, "posts.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    posts = data.get("posts", data if isinstance(data, list) else [])
    cutoff = last_release(AUTO_RELEASES)
    cutoff_ms = int(cutoff.timestamp() * 1000)
    owner_cut = last_release(OWNER_RELEASES)
    owner_ms = int(owner_cut.timestamp() * 1000)

    keep, held = [], []
    for p in posts:
        limit = cutoff_ms if is_auto(p) else owner_ms
        if int(p.get("createdAt") or 0) > limit:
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

    print(f"Owner posts up to {owner_cut.isoformat()}, imported posts up to {cutoff.isoformat()}")
    print(f"Published {len(keep)} posts, held back {len(held)} until their release time")


if __name__ == "__main__":
    main()
