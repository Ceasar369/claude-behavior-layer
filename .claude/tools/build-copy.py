#!/usr/bin/env python3
"""build-copy.py — the copy of my code Codex builds in, and its reviewed build brought into my code."""

import argparse
import datetime
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import ais  # noqa: E402
import transcripts  # noqa: E402

# What the copy takes beside code/: what code/'s tests, types and lint read at the root.
TAKES = ("node_modules", "biome.json", "knip.jsonc", "package.json", "pnpm-lock.yaml", "pnpm-workspace.yaml",
         "tsconfig.base.json", ".gitignore", "*.grit")
# What never reaches a copy: each .env file but its example, as outside-ai.py's lock refuses it.
SECRET = re.compile(r"\.env(?!\.example$)(\..*)?$")
# The packages our code installs: thousands of files, which copied or deleted overload my Mac.
PACKAGES = "node_modules"
# What tools write among them as they run: a copy starts its own, never writing in my project's.
WRITTEN = re.compile(r"\.(vite|cache)")
# pnpm installs before each script once a package file looks newer: in a copy, that reaches my project's own.
WORKSPACE, NO_INSTALL = "pnpm-workspace.yaml", "\nverifyDepsBeforeRun: false\n"

USAGE = """outside-ai.py's lock opens a Codex seat's own copy. protocol-an-outside-ai.md, "When it builds", says the rest.

  build-copy.py make NN            session NN's copy, beside this project as <project>-build-NN
  build-copy.py changes NN [--diff] each file the build changed, every line too with --diff
  build-copy.py bring NN           each changed file of code/, written into my code
  build-copy.py end NN             the copy, removed

The copy holds code/ and TAKES, cloned by cp -c, no secret among them. Each package is a
link to my project's own, never copied: end removes the links alone. A package of our own
code, as code/tokens, is the copy's. No pnpm script installs anything there. Its own git
tags its start `base`: a change is what differs from it. bring is refused whole while
a file it would write changed in my code since: that work would be lost. Each file
brought is noted as the bringing session's, so its stop commits it."""


def git(dst: str, *args: str, raw: bool = False):
    r = subprocess.run(["git", "-c", "user.name=build-copy", "-c", "user.email=build-copy@localhost", *args],
                       cwd=dst, capture_output=True, text=not raw)
    if r.returncode:
        sys.exit(f"git {args[0]} failed in {dst}: {r.stderr!s:.400}")
    return r.stdout


def mixed(src: str) -> bool:
    """Whether a folder holds packages or a secret, however deep."""
    for _, folders, files in os.walk(src):
        if PACKAGES in folders or any(SECRET.match(f) for f in files):
            return True
    return False


def linked(src: str, dst: str) -> None:
    """Each package of the folder SRC, linked in DST: ours to the copy's own code, any other to my project's."""
    os.makedirs(dst)
    for e in os.listdir(src):
        at = os.path.join(src, e)
        if not WRITTEN.match(e):
            ours = os.path.islink(at) and PACKAGES not in os.path.realpath(at).split(os.sep)
            os.symlink(os.readlink(at) if ours else os.path.realpath(at), os.path.join(dst, e))


def clone(src: str, dst: str) -> None:
    """SRC cloned to DST: its packages linked, never copied, and each secret left out."""
    if SECRET.match(os.path.basename(src)):
        return
    if os.path.basename(src) == PACKAGES:
        linked(src, dst)
    elif os.path.isdir(src) and not os.path.islink(src) and mixed(src):
        os.makedirs(dst)
        for e in os.listdir(src):
            clone(os.path.join(src, e), os.path.join(dst, e))
    else:
        subprocess.run(["cp", "-Rc", src, dst], check=True)


def make(root: str, dst: str) -> None:
    if os.path.exists(dst):
        sys.exit(f"Refused: {dst} is there already. Build in it, or end it first.")
    os.makedirs(dst)
    for name in ["code", *(n for n in sorted(os.listdir(root)) if any(fnmatch.fnmatch(n, t) for t in TAKES))]:
        clone(os.path.join(root, name), os.path.join(dst, name))
    if os.path.exists(os.path.join(dst, WORKSPACE)):
        with open(os.path.join(dst, WORKSPACE), "a") as f:
            f.write(NO_INSTALL)
    git(dst, "init", "-q")
    # A build never brings a package back.
    with open(os.path.join(dst, ".git", "info", "exclude"), "a") as f:
        f.write(f"{PACKAGES}\n")
    for args in (("add", "-A"), ("commit", "-qm", "base", "--no-verify"), ("tag", "base")):
        git(dst, *args)


def changed(dst: str) -> list:
    """Each file differing from the copy's start, committed or not: (its letter, its path from the root)."""
    git(dst, "add", "-A")
    return [tuple(line.split("\t", 1)) for line in git(dst, "diff", "--cached", "--name-status", "--no-renames", "base").splitlines()]


def held(path: str) -> bytes | None:
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        return f.read()


def bring(root: str, dst: str, session: str) -> None:
    files = changed(dst)
    mine = [(letter, path) for letter, path in files if path.startswith("code/")]
    moved = [p for letter, p in mine if held(os.path.join(root, p)) != (None if letter == "A" else git(dst, "show", f"base:{p}", raw=True))]
    if moved:
        sys.exit("Refused: changed in my code since the copy was made, so bringing them would lose that work. "
                 "Bring each by hand, with Edit:\n" + "\n".join(moved))
    at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    for letter, path in mine:
        live = os.path.join(root, path)
        if letter == "D":
            os.remove(live)
        else:
            os.makedirs(os.path.dirname(live), exist_ok=True)
            shutil.copy2(os.path.join(dst, path), live)
        print(f"{letter} {path}")
    if session and mine:
        os.makedirs(os.path.dirname(os.path.join(root, transcripts.WROTE)), exist_ok=True)
        with open(os.path.join(root, transcripts.WROTE), "a", encoding="utf-8") as f:
            f.writelines(json.dumps({"session": session, "at": at, "file": p}) + "\n" for _, p in mine)
    print("".join(f"Left, outside code/: {p}\n" for _, p in files if not p.startswith("code/"))
          + f"{len(mine)} file(s) brought into my code.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(" — ")[1], epilog=USAGE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verb", choices=("make", "changes", "bring", "end"))
    ap.add_argument("nn", type=lambda n: f"{int(n):02d}")
    ap.add_argument("--diff", action="store_true")
    args = ap.parse_args()
    dst = ais.build_copy(args.nn)
    if args.verb == "make":
        make(ais.ROOT, dst)
        return print(f"Session {args.nn}'s copy is made: {dst}. Build and test there.")
    if not os.path.isdir(dst):
        sys.exit(f"No copy for session {args.nn}: {dst} is not there.")
    if args.verb == "changes":
        files = changed(dst)
        print("".join(f"{letter} {p}{'' if p.startswith('code/') else '  · outside code/: bring leaves it'}\n"
                      for letter, p in files) or "Nothing changed in the copy.")
        return print(git(dst, "diff", "--cached", "base")) if args.diff and files else None
    if args.verb == "bring":
        return bring(ais.ROOT, dst, os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    shutil.rmtree(dst)
    print(f"Session {args.nn}'s copy is gone.")


if __name__ == "__main__":
    main()
