#!/usr/bin/env python3
"""Netlify "ignore" check for MS UPDATE: decides whether a push deserves a deploy.

Netlify runs this before building. Exit code 0 = skip this deploy (uses no
credits), 1 = go ahead and build. The GitHub website is not affected.

Deploy only when:
  1. a release time has passed since the last deploy (Monday, Wednesday and Friday
     08:00 Lagos for the owner's posts; Monday 08:00 also for imported posts), or
  2. anything other than posts, share pages and post images changed (site
     design, quizzes, settings files), or
  3. there is no previous deploy to compare with.
Every other push is skipped, so the month's free deploys are not used up.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from netlify_build import any_release  # noqa: E402

BUILD, SKIP = 1, 0


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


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

    rel = any_release()
    if rel.timestamp() > old_time:
        return BUILD, f"release time {rel.isoformat()} has passed"

    return SKIP, "posts wait for the next release (Mon/Wed/Fri 08:00 Lagos)"


if __name__ == "__main__":
    code, why = decide()
    print(("Deploying: " if code == BUILD else "Skipping deploy: ") + why)
    sys.exit(code)
