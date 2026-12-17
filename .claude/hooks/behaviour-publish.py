#!/usr/bin/env python3
"""behaviour-publish.py — publishes .claude/ and knowledge/ to the behaviour branch once a ship saved."""

# The branch holds no GitHub checks file, so a push there runs no check and costs no minute.
# It builds from the project's newest commit, never the event's: two saves racing never publish the older last.

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import roads  # noqa: E402
from commands import last_line  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# The behaviour's branch, and the folders it holds.
BRANCH = "behaviour"
FOLDERS = (".claude", "knowledge")
REMOTE = f"refs/remotes/origin/{BRANCH}"
# The names check, run on the behaviour alone. A project without it publishes unchecked.
NAMES = os.path.join("code", "host", "names-check.ts")
# How many of the names check's hits a refusal names.
SHOWN = 5


def run(*args: str, given: str = None) -> subprocess.CompletedProcess:
    """One command from the project's root, `given` on its stdin."""
    return subprocess.run(args, cwd=ROOT, input=given, capture_output=True, text=True)


def due(event: dict) -> bool:
    """Whether this commit publishes: it holds behaviour, or the last publish was refused."""
    if event.get("hook_event_name") != "AfterShip":
        return False
    holds = any(p.split("/")[0] in FOLDERS for p in event.get("paths", []))
    return holds or bool(roads.last(BRANCH).get("red"))


def tree(head: str, run=run) -> str:
    """One root tree holding the two folders as `head` holds them."""
    listed = run("git", "ls-tree", head, "--", *FOLDERS)
    if listed.returncode != 0 or not listed.stdout.strip():
        raise Refused(f"{head[:8]} holds neither {' nor '.join(FOLDERS)}.")
    made = run("git", "mktree", given=listed.stdout)
    if made.returncode != 0:
        raise Refused(f"git mktree refused: {last_line(made)}")
    return made.stdout.strip()


class Refused(Exception):
    """Why the publish stopped, in one sentence."""


def newest(run=run) -> str:
    """The branch's newest commit on GitHub, fetched, or "" before its first publish."""
    got = run("git", "fetch", "-q", "origin", f"+refs/heads/{BRANCH}:{REMOTE}")
    if got.returncode != 0:
        if "couldn't find remote ref" in (got.stderr or ""):
            return ""
        raise Refused(f"git fetch refused: {last_line(got)}")
    return run("git", "rev-parse", REMOTE).stdout.strip()


def names(base: str, run=run) -> str:
    """The names check's refusal over the behaviour changed since `base`, or all of it, or ""."""
    if not os.path.isfile(os.path.join(ROOT, NAMES)):
        return ""
    r = run("node", NAMES, "--behaviour", base or "--all")
    if r.returncode == 0:
        return ""
    hits = [x for x in r.stdout.splitlines() if x.strip()]
    if not hits:
        return f"the names check failed: {last_line(r)}"
    more = f", and {len(hits) - SHOWN} more" if len(hits) > SHOWN else ""
    return f"the names check flagged {', '.join(hits[:SHOWN])}{more}. Name each by role or type."


def publish(run=run) -> str:
    """The commit published, or "" when the branch holds this tree already; raises Refused."""
    head = run("git", "rev-parse", "HEAD").stdout.strip()
    root = tree(head, run)
    for attempt in (1, 2):
        parent = newest(run)
        if parent and run("git", "rev-parse", f"{parent}^{{tree}}").stdout.strip() == root:
            return ""
        if held := names(parent, run):
            raise Refused(held)
        made = run("git", "commit-tree", root, *(("-p", parent) if parent else ()),
                    "-m", f"Behaviour of {BRANCH} from work at {head[:8]}")
        if made.returncode != 0:
            raise Refused(f"git commit-tree refused: {last_line(made)}")
        sha = made.stdout.strip()
        pushed = run("git", "push", "-q", "origin", f"{sha}:refs/heads/{BRANCH}")
        if pushed.returncode == 0:
            run("git", "update-ref", REMOTE, sha)
            return f"Published {sha[:8]} onto {BRANCH}, from work at {head[:8]}."
        if attempt == 2 or "rejected" not in (pushed.stderr or ""):
            raise Refused(f"git push refused: {last_line(pushed)}")
    return ""


def said(event: dict, run=run) -> str:
    """The line a commit's publish ends on, kept for the rail, or "" when it publishes nothing."""
    if not due(event):
        return ""
    head = run("git", "rev-parse", "HEAD").stdout.strip()
    try:
        published = publish(run)
    except Refused as e:
        line = f"The behaviour was not published: {e}"
        roads.kept(BRANCH, head, True, line)
        return line
    line = f"The behaviour is published: {published}" if published else \
        f"The behaviour is published: {BRANCH} already holds work at {head[:8]}."
    roads.kept(BRANCH, head, False, line)
    return line


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return
    line = said(event)
    if line:
        print(line)


if __name__ == "__main__":
    main()
