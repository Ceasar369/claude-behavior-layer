#!/usr/bin/env python3
"""fix.py — a session's own copy of my layer, where a fix is built and tested, and its landing."""

import argparse
import ast
import contextlib
import datetime
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import fix as layer  # noqa: E402  lib/fix.py: which files are the layer

USAGE = """A fix to my layer never edits a live file: every running session would
meet a half-built hook or tool at its next call. A session builds in a
copy, tests there, and lands the proven fix whole, in one step.

  fix.py copy NN    session NN's copy, made once; prints its folder
  fix.py check NN    what NN's fix would land, and who could trip; changes nothing live
  fix.py land NN     the fix, landed whole, its undo kept
  fix.py undo NN     NN's last landing, taken back
  fix.py end NN      NN's copy, removed once it holds no fix; its undo stays
  fix.py refresh NN [--take REL ...]
                     NN's copy brought up to the live layer, its fix kept: a
                     file both changed is named, and --take REL puts the live
                     one in the copy, to edit again. A copy is never set aside

The copy sits beside this project, as <project>-fix-NN, outside it. Its
tools, hooks and tests run on its own files, and on its own empty
.claude/state/, never on a real session's. It holds the layer, lib/fix.py's
LAYER: .claude/ but its state and its worktrees, CLAUDE.md, and the
playbook. Beside it, it takes what its tests read but no fix holds,
TAKEN: .mcp.json, whose Playwright pin lib/trial.py's browsers() reads.
That is never in BASE, so a check never lists it and a landing never
writes it. Nothing else is copied. hooks/live-layer.py refuses an edit
of the live layer, and names the copy.

BASE, in the copy's root, keeps each copied file's digest as it was made.
What a fix changed is what differs from it: a file changed, added or
removed there.

A copy already there is refused: a second would lose the first's work.
A copy makes no copy of itself.

check first refreshes the copy, unless a live file the fix changes moved
too. It then says the fix, file by file, then nine things, and lands nothing:
  how many lines it adds to my tools, and my words behind them, sized().
      No size refuses it. Each STEP lines past COUNTED, it names my
      behaviour lead to tell;
  each live file changed since the copy was made, which refuses the
      landing: another session's work would be overwritten unseen;
  each file holding a style fault, by Biome, which refuses the landing.
      None is mended by itself: a mend can break the file;
  the copy's own tests of what the fix changed, run in the copy through
      its tool-tests.py: a red refuses the landing. A changed skill or
      playbook protocol runs links-test.py. A test a check saw
      green is not run again while its own file and the changed files it
      covers stay as that run saw them, so a landing right after a check
      runs none twice. GREEN, in the copy's root, keeps what each saw;
  once those are green, and when the fix changes a page of 1100's, PAGES:
      each page under load, by the copy's page-speed.py: asked of its
      server, seconds in all, then opened in a browser only where a script
      changed. A page that fails or is slow refuses the landing. One only
      heavier than the live one refuses it too, until my lift names a
      page's file the fix changes;
  each running session that used a changed file today, by its transcript:
      a skill it called, a tool or hook its commands named;
  each thing the fix removes, a whole file, or a command or an option of
      a tool: refused while a session that used that file still runs.
      The new way lands beside the old, and the old goes later. Either
      goes now only on my lift: one of my last messages to the landing
      session says lift and names the file, lifted();
  each function, class or constant a changed program deletes, while
      another program still uses it, still_used(): refused, naming that
      line. A program is Python, shell or JavaScript, one with no ending
      by its first line, or .mcp.json. In Python, a use reaches the deleted
      thing through its file: imported, loaded, or handed on, uses(). In
      any other, it names the thing and its file, outside a comment.
      Nothing lifts it;
  each line still naming a file the fix removes, in every tracked file,
      the layer's as the copy holds it: refused, but a line in
      .claude/state/ or in a test file, which is printed alone. A skill
      is named by its folder's path, and in the layer by its command and,
      unless a plain word, its name in backticks, while no hook of its
      name stays; any other file by its own name, a document's also
      without .md, and by its folder too when a kept file shares it.
Nothing refuses it → the session shows its lines in its turn, and lands.
One changing what I see, or my standards, waits for my ruling first, as
the behaviour axioms' Order rules. Any other I read after, never before.

land checks again. Then, holding the landing lock, UNDO's folder, it checks
each file for a move once more, keeps each file it is about to replace
or remove, and its record, in UNDO, and only then writes them all: a fix
of new files alone keeps its undo too, and a crash midway leaves no file
landed unrecorded. A folder its removals leave empty goes too, up to
the root. A check's tests take long
enough for another landing to write meanwhile. A refusal
names the session whose kept landing wrote the file, and when.

It restarts nothing: 1100 takes its own new code by itself. Each file
it writes is dated as written now, never as
in the copy: 1100's watch restarts on a file of its own newer than any
it saw, and a fix built before 1100 last started is older. The copy then
holds no fix: its BASE is the landed files. undo puts the kept files
back, dated now too, and removes what the landing added, unless a landed
file changed since, which it names. One landing is kept per session:
the next replaces it. Each whole landing also adds a line, kept for good, to
lib/transcripts.py's LANDED: the doctor and the ship name its session
as the writer of each file it landed."""

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE, files, digest = layer.BASE, layer.files, layer.digest
# What a copy takes beside the layer, for its tests, and never lands: the browser tests' Playwright pin.
TAKEN = (".mcp.json",)
# A session's last landing, under the project's own state: the files as they were.
UNDO = os.path.join(".claude", "state", "fix")
# My tools' lines I count from, and the growth my behaviour lead hears of. Neither refuses anything.
COUNTED, STEP = 81175, 10000
# The most of my messages a landing shows behind its lines.
WORDS = 5
# What reads a file's style, in the project and in a copy.
LINT = os.path.join(".claude", "hooks", "lint-edit.py")
# In the copy's root: each test a check saw green, as covered() saw its files.
GREEN = "fix-green.json"
# The folders whose files carry a test file of their own, tool-tests.py's.
TESTED = tuple(os.path.join(".claude", d) + os.sep for d in ("tools", "hooks", "lib"))
# A tool's commands and options, as argparse names them.
NAMED = re.compile(r"""add_(?:argument|parser)\(\s*["'](-{0,2}[\w-]+)["']""")
CHOICES = re.compile(r"choices=\(([^)]*)\)")
SKILL = re.compile(r"^\.claude/skills/([^/]+)/SKILL\.md$")
# A playbook protocol: its Run by line and the skills naming it, links-test.py's.
PROTOCOL = re.compile(r"^knowledge/0010-playbook/(?:.+/)?protocol-[^/]+\.md$")
LINKS = os.path.join(".claude", "tools", "links-test.py")
# What times 1100's pages, and the files whose change it times: a page's tool, script or style, and what serves them.
SPEED = os.path.join(".claude", "tools", "page-speed.py")
PAGES = re.compile(r"^\.claude/(?:pages/.+|tools/(?:[\w-]+-page|page-speed|workstation|sessions-dashboard)\.py"
                   r"|lib/(?:page|live|serve|reader|chart)\.py)$")
# A line naming a removed file that never refuses: saved state, or a test file's sample.
STATE = os.path.join(".claude", "state") + os.sep
SAMPLE = re.compile(r"(?:-test\.py|\.test\.[jt]sx?)$")
# A program whose deleted names still_used() looks for, and where: Python, shell, JavaScript, .mcp.json.
PROGRAM = re.compile(r"\.(?:py|sh|[cm]?[jt]sx?)$|(?:^|/)\.mcp\.json$")
JS = re.compile(r"\.[cm]?[jt]sx?$")
PYTHON = re.compile(r"#!.*python")
# A name a JavaScript or shell file defines at its top.
DEFINED = re.compile(r"^(?:export\s+)?(?:async\s+)?(?:function\*?\s+(\w+)|(?:const|let|var|class)\s+(\w+))"
                     r"|^(\w+)\s*\(\)\s*\{", re.M)
# My lift of a running session's hold, in one of my last LIFT_ASKED messages to the landing session,
# never negated: "I lift the hold: delete `reset.sql` now".
LIFT = re.compile(r"(?<!n't )(?<!n’t )(?<!not )(?<!never )\blift(?:s|ed)?\b", re.I)
LIFT_ASKED = 3


def home(nn: str) -> str:
    """Where session NN's copy sits: beside the project, outside it."""
    return layer.home(ROOT, nn)


def copy(nn: str) -> str:
    """Session NN's copy, made whole, with its BASE. Returns its folder."""
    if os.path.exists(os.path.join(ROOT, BASE)):
        raise RuntimeError("This folder is a copy itself. A copy makes no copy.")
    dest = home(nn)
    if os.path.exists(dest):
        raise RuntimeError(f"Session {nn}'s copy is already there: {dest}. Nothing was copied.")
    kept = {}
    for rel in files(ROOT):
        to = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(to), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, rel), to, follow_symlinks=False)
        kept[rel] = digest(to)
    for rel in TAKEN:
        if os.path.isfile(os.path.join(ROOT, rel)):
            shutil.copy2(os.path.join(ROOT, rel), os.path.join(dest, rel))
    with open(os.path.join(dest, BASE), "w") as f:
        json.dump({"session": nn, "from": ROOT, "files": kept}, f, indent=1)
    return dest


def base(nn: str) -> dict:
    """Session NN's BASE. Raises RuntimeError when it has no copy."""
    try:
        with open(os.path.join(home(nn), BASE)) as f:
            return json.load(f)
    except (OSError, ValueError):
        raise RuntimeError(f"Session {nn} has no copy. Make it first: fix.py copy {nn}.")


def fix(nn: str) -> tuple:
    """Session NN's fix against its BASE, as sorted (changed, added, removed) layer paths."""
    kept, there = base(nn)["files"], files(home(nn))
    changed = [r for r in there if r in kept and digest(os.path.join(home(nn), r)) != kept[r]]
    return changed, [r for r in there if r not in kept], sorted(set(kept) - set(there))


def drifted(nn: str, changed: list, added: list, removed: list) -> list:
    """Each live file the fix would overwrite unseen: changed, gone or added since the copy."""
    kept = base(nn)["files"]
    out = []
    for r in changed + removed:
        live = os.path.join(ROOT, r)
        if not os.path.lexists(live) or digest(live) != kept[r]:
            out.append(r)
    return sorted(out + [r for r in added if os.path.lexists(os.path.join(ROOT, r))])


def landed_by(rel: str) -> tuple:
    """(session, time on this Mac's clock) of the kept landing that left the live REL as it is."""
    live = os.path.join(ROOT, rel)
    now = digest(live) if os.path.lexists(live) else None
    try:
        kept = sorted(os.listdir(os.path.join(ROOT, UNDO)))
    except OSError:
        kept = []
    for n in kept:
        path = os.path.join(ROOT, UNDO, n, "landing.json")
        try:
            with open(path) as f:
                was = json.load(f)
        except (OSError, ValueError):
            continue
        if (now and was.get("landed", {}).get(rel) == now) or (not now and rel in was.get("removed", [])):
            return n, datetime.datetime.fromtimestamp(os.stat(path).st_mtime).strftime("%H:%M:%S")
    return None, None


def moved(nn: str, rels: list) -> list:
    """A refusal for each live file of RELS moved since NN's copy: who wrote it, when, and what next."""
    lines = []
    for r in rels:
        who, when = landed_by(r)
        lines += [f"Refused: the live {r} changed since the copy was made.",
                  (f"  Session {who} landed it at {when}." if who else "  No landing kept here wrote it.")
                  + f" Bring your copy up to date in place: fix.py refresh {nn}. Then land."]
    return lines


@contextlib.contextmanager
def held():
    """The landing lock, held until the block ends: one landing or undo writes at a time."""
    path = os.path.join(ROOT, UNDO)
    os.makedirs(path, exist_ok=True)
    fd = os.open(path, os.O_RDONLY)  # the folder itself is locked, so no lock file is left behind
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def tool_tests(nn: str, *argv) -> subprocess.CompletedProcess:
    """The copy's tool-tests.py, run in the copy."""
    return subprocess.run([sys.executable, os.path.join(".claude", "tools", "tool-tests.py"), *argv],
                          capture_output=True, text=True, cwd=home(nn))


def covered(nn: str, paths: list) -> dict:
    """Each test the copy picks for PATHS, with each file it covers and its digest now, None once removed."""
    found = {}
    for p in (p for p in paths if p.startswith(TESTED) and p.endswith(".py")):
        for test in tool_tests(nn, "pick", p).stdout.splitlines():
            if test == "no test:":
                break
            found.setdefault(test, {test}).add(p)
    if os.path.isfile(os.path.join(home(nn), LINKS)):
        for p in (p for p in paths if SKILL.match(p) or PROTOCOL.match(p)):
            found.setdefault(LINKS, {LINKS}).add(p)
    def now(p: str):
        path = os.path.join(home(nn), p)
        return digest(path) if os.path.lexists(path) else None
    return {t: {p: now(p) for p in sorted(ps)} for t, ps in sorted(found.items())}


def tested(nn: str, paths: list) -> tuple:
    """The copy's own tests of PATHS, run in the copy: (green, its lines)."""
    now = covered(nn, paths)
    if not now:
        return True, ["No changed file carries a test of its own."]
    kept = os.path.join(home(nn), GREEN)
    try:
        with open(kept) as f:
            was = json.load(f)
    except (OSError, ValueError):
        was = {}
    due = [t for t in now if was.get(t) != now[t]]
    said = [f"green {t} · not run again: unchanged since its green" for t in now if t not in due]
    if not due:
        return True, said
    r = tool_tests(nn, "run", *due)
    out = (r.stdout + r.stderr).strip().splitlines()
    for words in (line.split() for line in out):
        if words[:1] == ["green"] and words[1] in due:
            was[words[1]] = now[words[1]]
    with open(kept, "w") as f:
        json.dump(was, f, indent=1)
    return r.returncode == 0, said + out


def timed(nn: str, paths: list) -> tuple:
    """How fast 1100's pages open with the fix: (lands, its lines)."""
    # Kept in GREEN as a test is, so a landing right after a check times nothing twice.
    pages = [p for p in paths if PAGES.match(p)]
    if not pages or not os.path.isfile(os.path.join(home(nn), SPEED)):
        return True, []
    now = {p: digest(os.path.join(home(nn), p)) for p in sorted({SPEED, *pages})}
    kept = os.path.join(home(nn), GREEN)
    try:
        with open(kept) as f:
            was = json.load(f)
    except (OSError, ValueError):
        was = {}
    if was.get(SPEED) == now:
        return True, ["Pages not timed again: unchanged since they passed."]
    r = subprocess.run([sys.executable, SPEED, "check", nn, ROOT], capture_output=True, text=True, cwd=home(nn))
    said = (r.stdout + r.stderr).strip().splitlines()
    if r.returncode == 2:
        if not any(lifted(nn, p) for p in pages):
            return False, said + ["Refused: a page grew heavier. Only my words lift it: a message of mine to session "
                                  f"{nn} saying lift, naming {' or '.join(os.path.basename(p) for p in pages)}, "
                                  "or my yes to your Ruling saying it."]
        said.append("Lifted by my words: a page grows heavier.")
    elif r.returncode:
        return False, said + ["Refused: a page fails to draw, is slow under load, or could not be timed."]
    was[SPEED] = now
    with open(kept, "w") as f:
        json.dump(was, f, indent=1)
    return True, said


def running(nn: str) -> dict:
    """Each running session but NN, as its number and its transcript's path."""
    sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
    import page  # the page library loads only when a landing is checked
    import registry
    held = registry.entries()
    return {n: held[n].get("transcript", "") for n, (colour, _, _) in sorted(page.colours().items())
            if n != nn and colour != "grey" and n in held}


def name(rel: str) -> str:
    """How a session's calls name a layer file: a skill by its name, any other by its path."""
    m = SKILL.match(rel)
    return m.group(1) if m else rel.removeprefix(".claude" + os.sep)


def users(paths: list, sessions: dict) -> dict:
    """For each of PATHS, the running sessions whose calls named it today, lowest first."""
    today = datetime.date.today().isoformat()
    found = {p: set() for p in paths}
    for n, transcript in sessions.items():
        try:
            lines = open(transcript, errors="ignore").read().splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            content = (d.get("message") or {}).get("content")
            when = str(d.get("timestamp", ""))
            try:
                when = datetime.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone().date().isoformat()
            except ValueError:
                continue
            if d.get("type") != "assistant" or when != today or not isinstance(content, list):
                continue
            for b in content:
                if not isinstance(b, dict) or b.get("type") != "tool_use":
                    continue
                called = b.get("input") or {}
                said = json.dumps(called)
                for p in paths:
                    if (SKILL.match(p) and b.get("name") == "Skill" and called.get("skill") == name(p)) \
                            or (not SKILL.match(p) and name(p) in said):
                        found[p].add(n)
    return {p: sorted(ns) for p, ns in found.items() if ns}


def lifted(nn: str, rel: str) -> bool:
    """Whether one of my last LIFT_ASKED messages to session NN says lift naming REL, or says yes to a Ruling that does."""
    # Only my words lift it, never a session's flag.
    import registry
    import transcripts
    import yes
    path = registry.entries().get(nn, {}).get("transcript", "")
    if not os.path.isfile(path):
        return False
    said = yes.said(transcripts.back(path, lambda records: len(yes.said(records)) >= LIFT_ASKED))
    m = SKILL.match(rel)
    word = m.group(1) if m else os.path.basename(rel)
    return any(LIFT.search(x) and re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", x) for x in said[-LIFT_ASKED:])


def named(text: str) -> set:
    """Each command and option a tool's code names, through argparse."""
    out = set(NAMED.findall(text))
    for inside in CHOICES.findall(text):
        out |= set(re.findall(r"""["']([\w-]+)["']""", inside))
    return out


def gone(nn: str, changed: list, removed: list) -> dict:
    """What the fix removes, by file: the whole file, or each command and option it drops."""
    out = {r: ["the whole file"] for r in removed}
    for r in changed:
        if not r.endswith(".py"):
            continue
        with open(os.path.join(ROOT, r), errors="ignore") as f:
            before = named(f.read())
        with open(os.path.join(home(nn), r), errors="ignore") as f:
            lost = sorted(before - named(f.read()))
        if lost:
            out[r] = lost
    return out


def defined(text: str, rel: str) -> set:
    """Each function, class and constant a program defines at its top, by its own language."""
    if rel.endswith(".py") or (not os.path.splitext(rel)[1] and PYTHON.match(text)):
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            return set()
        out = set()
        for d in tree.body:
            if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                out.add(d.name)
            for t in d.targets if isinstance(d, ast.Assign) else [d.target] if isinstance(d, ast.AnnAssign) else []:
                if isinstance(t, ast.Name):
                    out.add(t.id)
        return out
    return {next(n for n in m if n) for m in DEFINED.findall(text)}


def program(rel: str, text: str) -> bool:
    """Whether REL is a program: Python, shell or JavaScript by its ending, by its first line with none, or .mcp.json."""
    return bool(PROGRAM.search(rel)) or (not os.path.splitext(rel)[1] and text.startswith("#!"))


def code_of(line: str, rel: str) -> str:
    """LINE without its comment."""
    mark = "//" if JS.search(rel) else "#"
    return line.split(mark, 1)[0] if not rel.endswith(".json") else line


def reached(tree: ast.AST, stem: str) -> set:
    """Each name in a Python program that may hold the file STEM: imported, loaded by path, or handed on from one that does."""
    named, held = re.compile(rf"(?<![\w-]){re.escape(stem)}(?![\w-])"), {stem}
    nodes = list(ast.walk(tree))
    defs = {d.name: d for d in nodes if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef))}

    def names(target: ast.AST) -> set:
        if isinstance(target, ast.Attribute):  # self.b = file: b holds it, never self
            return {target.attr}
        return {target.id} if isinstance(target, ast.Name) else {n for t in ast.iter_child_nodes(target) for n in names(t)}

    def holds(node: ast.AST | None) -> bool:
        return node is not None and reaches(node, held, named)
    for a in (a for n in nodes if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names):
        if a.name.split(".")[-1] == stem:
            held.add(a.asname or a.name)
    while True:
        before = len(held)
        for n in nodes:
            if isinstance(n, ast.Assign) and holds(n.value):
                held.update(*(names(t) for t in n.targets))
            elif isinstance(n, (ast.AnnAssign, ast.NamedExpr)) and holds(n.value):
                held |= names(n.target)
            elif isinstance(n, (ast.For, ast.AsyncFor, ast.comprehension)) and holds(n.iter):
                held |= names(n.target)
            elif isinstance(n, ast.withitem) and n.optional_vars and holds(n.context_expr):
                held |= names(n.optional_vars)
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in defs and any(
                    holds(a) for a in [*n.args, *(k.value for k in n.keywords)]):
                held |= {a.arg for a in ast.walk(defs[n.func.id].args) if isinstance(a, ast.arg)}
        held |= {name for name, d in defs.items() if any(isinstance(r, ast.Return) and holds(r.value) for r in ast.walk(d))}
        if len(held) == before:
            return held


def reaches(node: ast.AST, held: set, named: re.Pattern) -> bool:
    """Whether an expression holds one of the names HELD, or a path or a module's name that is the file's."""
    if isinstance(node, ast.Name):
        return node.id in held
    if isinstance(node, ast.Attribute):  # what a file defines, or returns, is not the file
        return node.attr in held
    if isinstance(node, ast.Constant):  # a sentence naming the file loads nothing
        return isinstance(node.value, str) and not re.search(r"\s", node.value) and bool(named.search(node.value))
    return any(reaches(x, held, named) for x in ast.iter_child_nodes(node))


def uses(text: str, rel: str, stem: str, names: set, python: bool = False) -> list:
    """Each line of program REL using one of NAMES, which the file STEM defined, as (line number, name)."""
    lines = text.splitlines()
    # Another file reaches a name only through its file: by import, or by path. JavaScript imports no Python, so there its path alone.
    way = r"\.py(?!\w)" if JS.search(rel) and python else r"(?![\w-])"
    if not any(re.search(rf"(?<![\w-]){re.escape(stem)}{way}", code_of(line, rel)) for line in lines):
        return []
    try:
        tree = ast.parse(text) if rel.endswith(".py") or not os.path.splitext(rel)[1] and PYTHON.match(text) else None
    except (SyntaxError, ValueError):
        tree = None
    if tree is None:  # a shell, JavaScript or unreadable program: any line holding the name's word
        return [(i, n) for i, line in enumerate(lines, 1) for n in sorted(names)
                if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", code_of(line, rel))]
    # In Python, a plain word as a name of its own, in a sentence or on another module is no use of it.
    held, named, out = reached(tree, stem), re.compile(rf"(?<![\w-]){re.escape(stem)}(?![\w-])"), set()
    dotted = re.compile(rf"(?<![\w.]){re.escape(stem)}\.({'|'.join(map(re.escape, sorted(names)))})(?!\w)")
    told = {id(x.value) for x in ast.walk(tree) if isinstance(x, ast.Expr)}  # a docstring runs nothing
    for x in ast.walk(tree):
        # A program written as text, which another Python then runs.
        if isinstance(x, ast.Constant) and isinstance(x.value, str) and id(x) not in told and dotted.search(x.value):
            out |= {(i, n) for i in range(x.lineno, x.end_lineno + 1) for n in dotted.findall(lines[i - 1])}
        if isinstance(x, ast.ImportFrom) and (x.module or "").split(".")[-1] == stem:
            out |= {(a.lineno, a.name) for a in x.names if a.name in names}
            if any(a.name == "*" for a in x.names):
                out |= {(y.lineno, y.id) for y in ast.walk(tree) if isinstance(y, ast.Name) and y.id in names}
        elif isinstance(x, ast.Attribute) and x.attr in names and reaches(x.value, held, named):
            out.add((x.end_lineno, x.attr))
        # Named in text beside its file: patch.object(file, "name"), getattr(file, "name"), or a row of either.
        elif isinstance(x, (ast.Call, ast.Tuple, ast.List)):
            beside = x.args if isinstance(x, ast.Call) else x.elts
            out |= {(a.lineno, a.value) for a in beside if isinstance(a, ast.Constant) and isinstance(a.value, str)
                    and a.value in names and any(b is not a and reaches(b, held, named) for b in beside)}
    return sorted(out)


def still_used(nn: str, changed: list) -> list:
    """Each line of another program still using a name NN's fix deletes from a changed file, as (file, name, user, number, text)."""
    there = files(home(nn))
    lost = {}
    for r in changed:
        with open(os.path.join(ROOT, r), errors="ignore") as f:
            before = f.read()
        with open(os.path.join(home(nn), r), errors="ignore") as f:
            after = f.read()
        if program(r, before):
            names = defined(before, r) - defined(after, r)
            if names:
                lost[r] = names
    if not lost:
        return []
    words = {n for ns in lost.values() for n in ns}
    r = subprocess.run(["git", "grep", "-I", "-l", "-z", "-w", "-F", *(a for w in words for a in ("-e", w))],
                       cwd=ROOT, capture_output=True, text=True)
    found = [(p, os.path.join(ROOT, p)) for p in r.stdout.split("\0") if p and not layer.layer(p)]
    found += [(p, os.path.join(home(nn), p)) for p in there]
    out = []
    for p, path in found:
        if p.startswith(STATE):
            continue
        try:
            with open(path, errors="ignore") as f:
                text = f.read()
        except OSError:
            continue
        if not program(p, text) or not any(w in text for w in words):
            continue
        for rel, names in sorted(lost.items()):
            if p != rel:
                out += [(rel, n, p, i, text.splitlines()[i - 1].strip())
                        for i, n in uses(text, p, os.path.splitext(os.path.basename(rel))[0], names, rel.endswith(".py"))]
    return out


def tracked() -> list:
    """Every file git tracks in the project, as its path from the root; none outside a repository."""
    r = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True)
    return [p for p in r.stdout.split("\0") if p] if r.returncode == 0 else []


def pointers(rel: str, kept: list) -> tuple:
    """How a line names removed REL, given KEPT: (plain word, regex for any file, regex for a layer file)."""
    m = SKILL.match(rel)
    if m:
        n = re.escape(m.group(1))
        path = rf"(?<![\w-])skills/{n}(?![\w-])"
        # A hook of its name still answers its command.
        if os.path.join(".claude", "hooks", m.group(1) + ".py") in kept:
            return m.group(1), re.compile(path), re.compile(path)
        # A plain word in backticks, as `message`, is as often a field's name.
        quoted = "" if m.group(1).isalpha() else rf"|`{n}`"
        return m.group(1), re.compile(path), re.compile(rf"{path}|(?<![\w/.-])/{n}(?![\w/-]){quoted}")
    own = os.path.basename(rel)
    if any(os.path.basename(k) == own for k in kept):
        own = os.path.join(os.path.basename(os.path.dirname(rel)), own)
    word = own.removesuffix(".md")
    named = re.compile(rf"(?<![\w-]){re.escape(word)}" + (r"(?:\.md)?(?![\w-])" if word != own else r"(?![\w-])"))
    return word, named, named


def still_named(nn: str, removed: list) -> list:
    """Each line still naming a file NN's fix removes, as (path, number, text, removed file, why it never refuses)."""
    if not removed:
        return []
    there = files(home(nn))
    others = [p for p in tracked() if not layer.layer(p)]
    ways = {r: pointers(r, there + others) for r in removed}
    r = subprocess.run(["git", "grep", "-I", "-l", "-z", "-F", *(a for w, _, _ in ways.values() for a in ("-e", w))],
                       cwd=ROOT, capture_output=True, text=True)
    found = [(p, os.path.join(ROOT, p), False) for p in r.stdout.split("\0") if p and not layer.layer(p)]
    found += [(p, os.path.join(home(nn), p), True) for p in there]
    out = []
    for p, path, inside in found:
        try:
            with open(path, errors="ignore") as f:
                text = f.read()
        except OSError:
            continue
        hit = [rel for rel, (word, _, _) in ways.items() if word in text]
        for i, line in enumerate(text.splitlines() if hit else [], 1):
            for rel in hit:
                if ways[rel][2 if inside else 1].search(line):
                    why = "in saved state" if p.startswith(STATE) else "a test's sample" if SAMPLE.search(p) else ""
                    out.append((p, i, line.strip(), rel, why))
    return out


def emptied(folder: str) -> None:
    """FOLDER, and each above it short of the root, removed while it holds only Python's and the Finder's files."""
    while os.path.normpath(folder) != os.path.normpath(ROOT):
        try:
            left = os.listdir(folder)
        except OSError:
            return
        if any(n not in layer.NOISE for n in left):
            return
        for n in left:
            noise = os.path.join(folder, n)
            shutil.rmtree(noise) if os.path.isdir(noise) else os.remove(noise)
        os.rmdir(folder)
        folder = os.path.dirname(folder)


def check(nn: str) -> tuple:
    """What session NN's fix would land, as (lines I read, whether nothing refuses it)."""
    changed, added, removed = fix(nn)
    if not (changed or added or removed):
        return [f"Session {nn}'s copy holds no fix: nothing differs from what it copied."], False
    lines = [f"Session {nn}'s fix: {len(changed)} changed, {len(added)} added, {len(removed)} removed."]
    lines += [f"  {word:8}{r}" for word, rs in (("changed", changed), ("added", added), ("removed", removed)) for r in rs]
    away = drifted(nn, changed, added, removed)
    if not away:
        refresh(nn, [])  # or another session's landing would be weighed as this fix's own
    refused = moved(nn, away)
    refused += [f"Refused: {r} holds a style fault. `node_modules/.bin/biome check --config-path=. "
                f"{os.path.join(home(nn), r)}` shows it. Mend it in your copy by hand." for r in unstyled(nn, changed + added)]
    lines += sized(nn, changed, added, removed) + refused
    lands = not refused
    green, said = tested(nn, changed + added)
    lines += [f"  {s}" for s in said]
    if not green:
        lines.append("Refused: the copy's tests are not green.")
        lands = False
    else:
        fast, said = timed(nn, changed + added)
        lines += [s if s.startswith("Refused") else f"  {s}" for s in said]
        lands = lands and fast
    used = users(changed + removed, running(nn))
    for r, ns in sorted(used.items()):
        lines.append(f"  Used today by running session{'' if len(ns) == 1 else 's'} {', '.join(ns)}: {r}")
    for r, lost in sorted(gone(nn, changed, removed).items()):
        for what in lost:
            lines.append(f"  Removes {what}: {r}")
        if r in used and lifted(nn, r):
            what = "goes" if lost == ["the whole file"] else f"loses {', '.join(lost)}"
            lines.append(f"  Lifted by my words: {r} {what} while session {', '.join(used[r])} still runs.")
        elif r in used:
            lines.append(f"Refused: {r} loses {', '.join(lost)} while session "
                         f"{', '.join(used[r])} still runs, and used it today. "
                         f"Only my words lift it: a message of mine to session {nn} saying lift, naming the file, "
                         "or my yes to your Ruling saying it.")
            lands = False
    for r, what, p, n, text in still_used(nn, changed):
        lines.append(f"Refused: {r} loses {what}, which {p}:{n} still uses: {text[:120]}")
        lands = False
    for p, n, text, r, why in still_named(nn, removed):
        if why:
            lines.append(f"  {p}:{n} still names {r}, {why}, never refused.")
        else:
            lines.append(f"Refused: {p}:{n} still names {r}, which the fix removes: {text[:120]}")
            lands = False
    lines.append("Nothing refuses it. It lands: fix.py land " + nn + ". One changing what I see, "
                 "or my standards, waits for my ruling first." if lands else "Nothing landed.")
    return lines, lands


def unstyled(nn: str, rels: list) -> list:
    """Each of RELS Biome reads red in session NN's copy, by the live lint-edit.py. None is ever mended."""
    if not os.path.isfile(os.path.join(ROOT, LINT)):
        return []
    r = subprocess.run([sys.executable, os.path.join(ROOT, LINT), "red", "--top", home(nn), *rels],
                       capture_output=True, text=True, cwd=ROOT)
    return r.stdout.splitlines()


def asked(nn: str) -> list:
    """My words to session NN since its last landing, commands apart: the first, then the newest, WORDS in all."""
    import registry
    import transcripts
    import yes
    path = registry.entries().get(nn, {}).get("transcript", "")
    if not os.path.isfile(path):
        return []
    last = max((x.get("at", "") for x in transcripts.noted(os.path.join(ROOT, transcripts.LANDED))
                if x.get("transcript") == path), default="")
    since = transcripts.moment({"timestamp": last})
    said = [" ".join(words.split())[:160] for d, words in yes.each(transcripts.records(path))
            if not words.startswith("/") and not (since and (at := transcripts.moment(d)) and at <= since)]
    return said if len(said) <= WORDS else [said[0], *said[1 - WORDS:]]


def sized(nn: str, changed: list, added: list, removed: list) -> list:
    """What session NN's fix does to my tools' size, every Python file under .claude/: its lines, and my words behind them."""
    def lines(top: str, rels: list) -> int:
        total = 0
        for r in rels:
            if r.startswith(".claude/") and r.endswith(".py") and os.path.isfile(os.path.join(top, r)):
                with open(os.path.join(top, r), "rb") as f:
                    total += sum(1 for _ in f)
        return total
    grown = lines(home(nn), changed + added) - lines(ROOT, changed + removed)
    if grown <= 0:
        return [f"  My tools: {-grown:,} lines fewer."] if grown else []
    now = lines(ROOT, list(files(ROOT)))
    out = [f"  My tools: {grown:,} lines more, {now + grown:,} in all. My words behind them:",
           *(f"    {words}" for words in asked(nn) or ["None found since its last landing."])]
    steps = (now + grown - COUNTED) // STEP
    if steps > max((now - COUNTED) // STEP, 0):
        out.append(f"  My tools passed {COUNTED + steps * STEP:,} lines: tell my behaviour lead what grew, and why.")
    return out


def land(nn: str) -> list:
    """Session NN's fix, landed whole, its undo kept. Returns its lines."""
    lines, lands = check(nn)
    if not lands:
        raise RuntimeError("\n".join(lines))
    with held():
        return write(nn, lines)


def recorded(nn: str, rels: list, landed: dict) -> None:
    """Session NN's landing of RELS, kept for good in lib/transcripts.py's LANDED, as its session's writes."""
    # Each file's digest is kept for hooks/layer-writes.py: the next landing replaces this one's landing.json.
    import registry
    import transcripts
    path = os.path.join(ROOT, transcripts.LANDED)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps({"session": nn, "transcript": (registry.entries().get(nn) or {}).get("transcript", ""),
                            "at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "files": rels,
                            "digests": landed}) + "\n")


def write(nn: str, lines: list) -> list:
    """Session NN's checked fix, written under the landing lock, once no live file moved since its check."""
    changed, added, removed = fix(nn)
    refused = moved(nn, drifted(nn, changed, added, removed))
    if refused:
        raise RuntimeError("\n".join(lines[:-1] + refused + ["Nothing landed."]))
    kept = base(nn)
    undo = os.path.join(ROOT, UNDO, nn)
    shutil.rmtree(undo, ignore_errors=True)
    os.makedirs(undo)
    for r in changed + removed:
        to = os.path.join(undo, "files", r)
        os.makedirs(os.path.dirname(to), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, r), to, follow_symlinks=False)
    # The record is kept before any live write: a crash midway never leaves a file landed with none.
    landed = {r: digest(os.path.join(home(nn), r)) for r in changed + added}
    with open(os.path.join(undo, "landing.json"), "w") as f:
        json.dump({"changed": changed, "added": added, "removed": removed, "landed": landed}, f, indent=1)
    for r in changed + added:
        live, new = os.path.join(ROOT, r), os.path.join(ROOT, r) + ".landing"
        os.makedirs(os.path.dirname(live), exist_ok=True)
        shutil.copy(os.path.join(home(nn), r), new, follow_symlinks=False)
        os.replace(new, live)
        kept["files"][r] = landed[r]
    for r in removed:
        os.remove(os.path.join(ROOT, r))
        del kept["files"][r]
        emptied(os.path.dirname(os.path.join(ROOT, r)))
    with open(os.path.join(home(nn), BASE), "w") as f:
        json.dump(kept, f, indent=1)
    recorded(nn, changed + added + removed, landed)
    return lines[:-1] + [f"Session {nn}'s fix successfully landed: {len(changed) + len(added) + len(removed)} "
                         f"file{'' if len(changed) + len(added) + len(removed) == 1 else 's'}. "
                         f"To take it back: fix.py undo {nn}."]


def undo(nn: str) -> str:
    """Session NN's last landing, taken back: each file as it was, the fix kept in its copy."""
    kept_at = os.path.join(ROOT, UNDO, nn)
    try:
        with open(os.path.join(kept_at, "landing.json")) as f:
            was = json.load(f)
    except (OSError, ValueError):
        raise RuntimeError(f"Session {nn} keeps no landing to take back.")
    with held():
        return put_back(nn, was)


def put_back(nn: str, was: dict) -> str:
    """Session NN's landing WAS, taken back under the landing lock, once no landed file changed since."""
    kept_at = os.path.join(ROOT, UNDO, nn)
    since = []
    for r, d in sorted(was["landed"].items()):
        live, old = os.path.join(ROOT, r), os.path.join(kept_at, "files", r)
        now = digest(live) if os.path.lexists(live) else None
        before = digest(old) if os.path.lexists(old) else None
        if now not in (d, before):  # a file a crashed landing never wrote is still as before
            since.append(r)
    if since:
        raise RuntimeError(f"Refused: {', '.join(since)} changed since it landed. Nothing was taken back.")
    kept = base(nn)
    for r in was["changed"] + was["removed"]:
        live = os.path.join(ROOT, r)
        os.makedirs(os.path.dirname(live), exist_ok=True)
        shutil.copy(os.path.join(kept_at, "files", r), live + ".landing", follow_symlinks=False)
        os.replace(live + ".landing", live)
        kept["files"][r] = digest(live)
    for r in was["added"]:
        with contextlib.suppress(FileNotFoundError):
            os.remove(os.path.join(ROOT, r))
        kept["files"].pop(r, None)
    for r in was["landed"]:  # a crashed landing's half-written file
        with contextlib.suppress(FileNotFoundError):
            os.remove(os.path.join(ROOT, r) + ".landing")
    with open(os.path.join(home(nn), BASE), "w") as f:
        json.dump(kept, f, indent=1)
    shutil.rmtree(kept_at)
    n = len(was["changed"]) + len(was["added"]) + len(was["removed"])
    return f"Session {nn}'s landing is taken back: {n} file{'' if n == 1 else 's'} as before. Its fix stays in its copy."


def end(nn: str) -> str:
    """Session NN's copy, removed whole, once it holds no fix. Its kept undo stays."""
    base(nn)
    changed, added, removed = fix(nn)
    if n := len(changed) + len(added) + len(removed):  # removing it would lose that work
        raise RuntimeError(f"Refused: session {nn}'s copy holds a fix not landed, {n} file{'' if n == 1 else 's'}. "
                           f"Land it first: fix.py land {nn}. Nothing was removed.")
    shutil.rmtree(home(nn))
    return f"Session {nn}'s copy is ended: {home(nn)} is gone. Its last landing's undo stays."


def refresh(nn: str, take: list) -> str:
    """Session NN's copy, brought up to the live layer in place, its fix kept."""
    # In place, never set aside: copies set aside filled my Projects folder.
    record = base(nn)
    kept = record["files"]
    changed, added, removed = fix(nn)
    both = set(drifted(nn, changed, added, removed))
    if left := sorted(both - set(take)):
        raise RuntimeError("Refused: these files changed live and in your fix: "
                           + ", ".join(left) + f". Take each live one, then edit it again: "
                           f"fix.py refresh {nn} --take " + " --take ".join(left) + ". Nothing was refreshed.")
    mine = (set(changed) | set(added) | set(removed)) - set(take)
    live = set(files(ROOT))
    for rel in sorted((live | set(kept)) - mine):
        src, dest = os.path.join(ROOT, rel), os.path.join(home(nn), rel)
        if rel in live:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy2(src, dest, follow_symlinks=False)
            kept[rel] = digest(dest)
        else:
            if os.path.lexists(dest):
                os.remove(dest)
            kept.pop(rel, None)
    with open(os.path.join(home(nn), BASE), "w") as f:
        json.dump({**record, "files": kept}, f, indent=1)
    return (f"Session {nn}'s copy is refreshed in place: its fix kept, every other file live."
            + (f" Taken live, to edit again: {', '.join(sorted(take))}." if take else ""))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog=USAGE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verb", choices=("copy", "check", "land", "undo", "end", "refresh"))
    ap.add_argument("session")
    ap.add_argument("--take", action="append", default=[])
    a = ap.parse_args()
    if not re.fullmatch(r"\d{2}", a.session):
        ap.error("a session is its two digits, as 02")
    try:
        if a.verb == "copy":
            print(f"Session {a.session}'s copy is made: {copy(a.session)}. Build and test there. "
                  "Nothing live changed.")
        elif a.verb == "check":
            lines, _ = check(a.session)
            print("\n".join(lines))
        elif a.verb == "land":
            print("\n".join(land(a.session)))
        elif a.verb == "undo":
            print(undo(a.session))
        elif a.verb == "refresh":
            print(refresh(a.session, a.take))
        else:
            print(end(a.session))
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
