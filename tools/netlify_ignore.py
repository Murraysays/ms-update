#!/usr/bin/env python3
"""Netlify "ignore" check for MS UPDATE: decides whether a push deserves a deploy.

Netlify runs this before building. Exit code 0 = skip this deploy (uses no
credits), 1 = go ahead and build. The GitHub website is not affected.

Deploy only when:
  1. one of the owner's own posts was added, edited or deleted, or
  2. the weekly release time (Monday 08:00 Lagos) has passed since the last
     deploy, so the week's imported posts can go live, or
  3. anything other than posts, share pages and post images changed (site
     design, quizzes, settings files), or
  4. there is no previous deploy to compare with.
Otherwise (an ordinary automatic-import update) the deploy is skipped.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from netlify_build import is_auto, last_release  # noqa: E402

BUILD, SKIP = 1, 0


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def owner_posts(raw):
    data = json.loads(raw)
    posts = data.get("posts", data if isinstance(data, list) else [])
    return {p.get("id"): (p.get("updatedAt"), p.get("title"), p.get("body"), p.get("imageAsset"))
            for p in posts if not is_auto(p)}


def decide():
    old = os.environ.get("CACHED_COMMIT_REF", "")
    new = os.environ.get("COMMIT_REF", "HEAD") or "HEAD"
    if not old or old == new:
        return BUILD, "no previous deploy to compare with"
    try:
        changed = [f for f in git("diff", "--name-only", old, new).splitlines() if f]
        old_time = int(git("show", "-s", "--format=%ct", old).strip())
    except Exception as e:  # history not available: play safe
        return BUILD, f"could not compare with last deploy ({e.__class__.__name__})"

    other = [f for f in changed if f != "posts.json" and not f.startswith(("p/", "images/"))]
    if other:
        return BUILD, "site files changed: " + ", ".join(other[:5])

    if last_release().timestamp() > old_time:
        return BUILD, "weekly release time has passed"

    if "posts.json" in changed:
        try:
            before = owner_posts(git("show", f"{old}:posts.json"))
            after = owner_posts(git("show", f"{new}:posts.json"))
        except Exception:
            return BUILD, "could not read posts.json history"
        if before != after:
            return BUILD, "owner's own posts changed"

    return SKIP, "only imported posts changed; they wait for the weekly release"


if __name__ == "__main__":
    code, why = decide()
    print(("Deploying: " if code == BUILD else "Skipping deploy: ") + why)
    sys.exit(code)
