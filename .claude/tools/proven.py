#!/usr/bin/env python3
"""proven.py — whether a session's own green run still proves a test file, and the guard files each package has.

A team lead checking a mission runs again only what no run proves.

  proven.py files NN <test file> …   each file, named from the project's root: proven, or why it runs again
  proven.py guards [<changed path> …] the guard files' commands, for the packages of those paths; every package with none

A file is proven once its newest run by session NN, since NN claimed its
seat, ended green, held every test of the file, and nothing the file reads
changed after that run began. By anyone: a neighbour's later edit makes it
stale. A run is read from the limit's log, as tests-page.py reads it.

What a file reads is what it imports, own() below: each file its imports
reach, one after another, each file and folder one of them names by its
own address, its package's package.json, .env.example and runner, and
each file its lane names alone. A lane is project.py's LANES, which
code/checks/lanes.ts holds. One reached file that reads a path it never
names, starts a program, or imports a file that is not there, and the
whole lane counts instead, as it did for every file before. On 2 December
a lead judged 85 files stale by their lane: a backend test
imports 252 files, near its whole backend, and its runner starts a
program, so a backend's tests keep their lane, and a frontend's, the
docs' and the checks' are judged by what they import.

Change is each file's own time on disk, so a formatter's, a generator's
and a command's edit count as a hand's does; a file added to or deleted
from a folder that counts shows in that folder's time.

A guard file is one project.py's GUARDS names, and no other: a list, once,
each with the command that starts it in its package. A lead runs each
package's guards of what a mission changed. A guard's red in a file another
session wrote holds no mission: the report names it.
"""

import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import page  # noqa: E402
import project  # noqa: E402

ROOT = project.ROOT
# A relative import, as a file's text names it: from "./x.ts", import("./x.ts"), import "./x.ts".
IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)["'](\.{1,2}/[^"'\n]+)["']""")
# A file or folder named by the file's own address: new URL("./pages/", import.meta.url).
ADDRESS = re.compile(r"""new URL\(\s*["'](\.{1,2}/[^"'\n]*)["']\s*,\s*import\.meta\.url""")
# A call that reads a file or a folder, and one that starts a program. A method of the same name, as a pattern's exec, is neither.
READS = re.compile(r"(?<![.\w])(?:readFile|readFileSync|createReadStream|readdir|readdirSync|opendir|opendirSync|glob|globSync)\(")
STARTS = re.compile(r"(?<![.\w])(?:spawn|spawnSync|fork|exec|execSync|execFile|execFileSync)\(")
# Files whose own imports are followed, and what an import may leave off its name.
CODE = (".ts", ".tsx", ".js", ".mjs")
ENDS = ("", ".ts", ".tsx", ".js", ".mjs", ".json")
# What every test of a package reads beside its imports: its settings, and its runner where it has one.
BESIDE = ("package.json", ".env.example", os.path.join("src", "run", "test.ts"))


def lanes() -> list:
    """Each lane's folders and what a change to runs it, as code/checks/lanes.ts says, [] when it cannot be asked."""
    if not project.LANES:
        return []
    try:
        r = subprocess.run(project.LANES, capture_output=True, text=True, timeout=30, cwd=ROOT)
        return json.loads(r.stdout) if r.returncode == 0 else []
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


def reads(path: str, held: list) -> list:
    """Every path whose change the test file reads: its lane's, or []."""
    out = []
    for lane in held:
        own = [f"code/{folder}/" for folder in lane.get("folders", [])] or [f"code/{lane.get('name')}/"]
        if any(path.startswith(folder) for folder in own):
            out += [run for run in lane.get("runs", []) if run not in out]
    return out


def package(path: str) -> str:
    """The folder of the package holding the file, from the root: its nearest package.json's. "" when none."""
    folder = os.path.dirname(path)
    while folder and not os.path.isfile(os.path.join(ROOT, folder, "package.json")):
        folder = os.path.dirname(folder)
    return folder


def named(by: str, spec: str) -> str:
    """What a file names by a relative address: a file, a folder ending in /, or "" when nothing is there."""
    path = os.path.normpath(os.path.join(os.path.dirname(by), spec))
    for end in ENDS:
        if os.path.isfile(os.path.join(ROOT, path + end)):
            return path + end
    return path + "/" if os.path.isdir(os.path.join(ROOT, path)) else ""


def own(path: str) -> tuple:
    """What the test file reads by itself, as (its files, its folders, why not): each sorted, from the root.
    Why not is "" unless one reached file makes its whole lane count; it then says which, and how."""
    home = package(path)
    files = {path} | {os.path.join(home, name) for name in BESIDE if home and os.path.isfile(os.path.join(ROOT, home, name))}
    todo = [p for p in files if p.endswith(CODE)]
    folders = set()
    while todo:
        by = todo.pop()
        try:
            with open(os.path.join(ROOT, by), errors="ignore") as f:
                text = f.read()
        except OSError:
            return sorted(files), sorted(folders), f"{by} is not there"
        names = False
        for spec, addressed in [(s, False) for s in IMPORT.findall(text)] + [(s, True) for s in ADDRESS.findall(text)]:
            got = named(by, spec)
            if not got and not addressed:
                return sorted(files), sorted(folders), f"{by} imports {spec}, which is not there"
            if got.endswith("/"):
                # A folder the file sits in is where it is, never what it reads.
                if not (by + "/").startswith(os.path.normpath(got) + "/") and got != "./":
                    folders.add(got)
                    names = True
            elif got:
                names = names or addressed
                if got not in files:
                    files.add(got)
                    if got.endswith(CODE):
                        todo.append(got)
        if STARTS.search(text):
            return sorted(files), sorted(folders), f"{by} starts a program"
        if READS.search(text) and not names:
            return sorted(files), sorted(folders), f"{by} reads a path it never names"
    return sorted(files), sorted(folders), ""


def newest(paths: list) -> tuple:
    """The newest change under those paths, as (its epoch, the path), git's ignored files left out.
    A folder, named with its closing /, counts its folders' own times too; a file named alone, only its own."""
    best = (0.0, "")
    for at in range(0, len(paths), 200):
        r = subprocess.run(["git", "-C", ROOT, "ls-files", "-co", "--exclude-standard", "-z", "--", *paths[at:at + 200]],
                           capture_output=True, text=True, timeout=30)
        names = {name for name in r.stdout.split("\0") if name}
        inside = {os.path.dirname(name) for name in names}
        for name in names | {d for d in inside if any((d + "/").startswith(p) for p in paths if p.endswith("/"))}:
            try:
                best = max(best, (os.lstat(os.path.join(ROOT, name)).st_mtime, name))
            except OSError:
                continue
    return best


def verdict(path: str, nn: str, runs: list, held: list, changed=newest) -> tuple:
    """Whether the test file is proven, and why, from session NN's own runs."""
    tab = page.tool("tests-page")
    mine = [t for t in runs if any(f == path or (tab.WILD.search(f) and tab.wildcard(f).match(path))
                                   for f in t.get("ran", []))]
    if not mine:
        return False, f"session {nn} has no run of it"
    last = max(mine, key=lambda t: t["at"])
    if last["kind"] != "passed":
        return False, f"its newest run, at {tab.clock(last['at'])}, was red"
    if last.get("narrowed"):
        return False, f"its newest run, at {tab.clock(last['at'])}, ran some of its tests alone"
    paths = reads(path, held)
    if not paths:
        return False, "no lane names it"
    files, folders, wide = own(path)
    at, name = changed(paths if wide else files + folders + [p for p in paths if not p.endswith("/")])
    if at > last["at"]:
        return False, (f"{name} changed at {tab.clock(int(at))}, after its green run began at {tab.clock(last['at'])}"
                       + (f"; its whole lane counts: {wide}" if wide else ""))
    return True, f"green at {tab.clock(last['at'])}, and nothing it reads changed since"


def runs_of(nn: str) -> list:
    """Session NN's runs that kept a result, since it claimed its seat."""
    tab = page.tool("tests-page")
    claimed = page.registry.entries().get(nn, {}).get("claimed", "")
    since = int(time.mktime(time.strptime(claimed, "%Y-%m-%dT%H:%M:%S"))) if claimed else 0
    ended = tab.ended_limit(tab.limit_lines(), tab.seats(), set())
    return [t for t in ended if t["seat"] == nn and t["at"] >= since and not t.get("elsewhere")]


def guards(paths: list) -> list:
    """The guard files' commands, for each package of those paths' layers, every package with none."""
    layers = {tuple(p.split("/")[:2]) for p in paths}
    return [f"cd {folder} && {held['run']} {' '.join(held['files'])}" for folder, held in project.GUARDS.items()
            if not paths or tuple(folder.split("/")[:2]) in layers]


def main(argv: list) -> int:
    if argv[:1] == ["guards"]:
        print("\n".join(guards(argv[1:])) or "No guard file is named in project.json for those paths.")
        return 0
    if len(argv) < 3 or argv[0] != "files" or not (argv[1].isdigit() and len(argv[1]) == 2):
        print("proven.py files NN <test file> …, or proven.py guards [<changed path> …]", file=sys.stderr)
        return 2
    nn, files = argv[1], [os.path.normpath(f) for f in argv[2:]]
    runs, held = runs_of(nn), lanes()
    said = [(path, *verdict(path, nn, runs, held)) for path in files]
    for path, ok, why in said:
        print(f"{'proven' if ok else 'run it'} · {path} · {why}")
    print(f"{sum(ok for _, ok, _ in said)} of {len(said)} proven.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
