#!/usr/bin/env python3
"""guard.py — refuses a shell command that reaches what other sessions hold."""

# Every session shares one Mac, one folder and band 00, so one wrong command reaches all of them.

import functools
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import incident  # noqa: E402
import project  # noqa: E402
import registry  # noqa: E402
from shell import Reader, core  # noqa: E402

NAMED = {"pkill", "killall"}
FILTERS = {"grep", "egrep", "fgrep", "rg", "awk", "sed"}
REWRITES = {"reset", "checkout", "switch", "restore", "stash", "clean", "rebase",
            "merge", "pull"}
TOOL = "python3 .claude/tools/ports.py stop PORT"

# What the memory guard leaves for a session whose program it stopped.
OPEN = os.path.join(hook.ROOT, ".claude", "state", "memory-guard", "open")
REFUSED_FOR = 1800
# A command that only looks at a port, or stops what is on it, starts nothing.
LOOKS = {"curl", "wget", "lsof", "nc", "netstat", "ps", "pgrep", "grep", "egrep", "rg", "cat", "echo", "printf",
         "ls", "head", "tail", "wc", "sleep", "true", "test", "[", "open", "stat", "find", "jq", "kill", "tee"}

BY_NAME = ("Refused: it stops programs by name, and a name reaches every session's. "
           f"Stop a pid you checked, or your own port: {TOOL}.")
NO_PORT = ("Refused: this lsof feeds a kill without naming one port. "
           f"Stop a pid you checked, or your own port: {TOOL}.")
GIT = ("Refused: git {} rewrites the folder every session shares. Edit the files "
       "back by hand, and unstage with git restore --staged. Reading git still "
       "runs, and a copy under /tmp runs freely.")
SAVES = {"commit", "add"}
SAVE = ("Refused: a plain git {} takes other sessions' files along. Your stop saves your files, "
        "and a push saves before it goes: never save mid-work.")


def kill_targets(args: list):
    """What a kill aims at, or None when it stops nothing."""
    # Signal 0 only asks whether a pid lives, and -l only lists the signals.
    sig, targets, ended, i = None, [], False, 0
    while i < len(args):
        a = args[i]
        if not ended and a == "--":
            ended = True
        elif not ended and sig is None and a.startswith("-") and len(a) > 1:
            if a.startswith("-l") or a == "-L":
                return None
            if a in ("-s", "-n"):
                sig = args[i + 1] if i + 1 < len(args) else ""
                i += 1
            else:
                sig = a[1:]
        else:
            targets.append(a)
        i += 1
    if sig is not None and sig.upper().removeprefix("SIG") == "0":
        return None
    return targets


def lsof_ports(args: list) -> tuple:
    """Whether an lsof prints bare pids, and the ports it names; None names no one port."""
    terse, specs, i = False, [], 0
    while i < len(args):
        a = args[i]
        if a.startswith("-") and len(a) > 1 and not a.startswith("--"):
            body = a[1:]
            for j, c in enumerate(body):
                if c == "t":
                    terse = True
                if c == "i":
                    rest = body[j + 1:]
                    if not rest and i + 1 < len(args) and not args[i + 1].startswith("-"):
                        i += 1
                        rest = args[i]
                    specs.append(rest)
                    break
                if c in "scdpuagFk":
                    if not body[j + 1:]:
                        i += 1
                    break
        i += 1
    if not specs:
        return terse, None
    found = []
    for s in specs:
        if re.search(r":[^:]*(\$|\x00)", s):
            continue
        m = re.search(r":(\d+)(?:-(\d+))?$", s)
        if not m or (m.group(2) and m.group(2) != m.group(1)):
            return terse, None
        found.append(int(m.group(1)))
    return terse, found


def git(words: list, assigns: dict, cwd, path) -> str:
    """The refusal for a git command that rewrites this project, or ""."""
    # An unknown folder counts as this project: a copy outside it runs freely.
    named, i = {}, 1
    while i < len(words) and words[i].startswith("-"):
        w = words[i]
        if w in ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path",
                 "--config-env", "--super-prefix") and i + 1 < len(words):
            if w == "-C":
                cwd = path(words[i + 1], cwd)
            elif w in ("--git-dir", "--work-tree"):
                named[w] = words[i + 1]
            i += 2
        else:
            if w.startswith(("--git-dir=", "--work-tree=")):
                flag, _, value = w.partition("=")
                named[flag] = value
            i += 1
    gitdir = named.get("--git-dir") or assigns.get("GIT_DIR")
    worktree = named.get("--work-tree") or assigns.get("GIT_WORK_TREE")
    if i >= len(words):
        return ""
    sub, rest = words[i], words[i + 1:]
    if sub not in REWRITES | SAVES:
        return ""
    where = [path(p, cwd or hook.ROOT) if p else cwd for p in (gitdir, worktree)]
    if all(p is not None and not inside(p) for p in where):
        return ""
    if sub in SAVES:
        return "" if by_name(sub, rest, cwd, path) else SAVE.format(sub)
    if sub == "restore" and any(w in ("--staged", "-S") for w in rest) \
            and not any(w in ("--worktree", "-W") for w in rest):
        return ""
    if sub == "stash" and rest[:1] and rest[0] in ("list", "show"):
        return ""
    if sub == "clean" and any(w in ("-n", "--dry-run") or re.fullmatch(r"-[a-z]*n[a-z]*", w)
                              for w in rest):
        return ""
    return GIT.format(sub)


def by_name(sub: str, rest: list, cwd, path) -> bool:
    """Whether a git add or commit takes only the files it names, no folder, glob or flag."""
    # /8-ship is the one save, and leaves out a running session's files.
    if sub == "commit":
        names = rest[rest.index("--") + 1:] if "--" in rest else []
    else:
        names = [w for w in rest if w != "--"]
        if any(w.startswith("-") and w not in ("-n", "--dry-run", "-v", "--verbose") for w in names):
            return False
        names = [w for w in names if not w.startswith("-")]
    for w in names:
        p = path(w, cwd or hook.ROOT)
        if p is None or re.search(r"[*?\[]", w) or os.path.isdir(p):
            return False
    return bool(names)


def inside(path: str) -> bool:
    root = os.path.realpath(hook.ROOT)
    real = os.path.realpath(path)
    return real == root or real.startswith(root + os.sep)


def held(me: int, number) -> dict:
    """Every pid this session may not stop, with whose it is."""
    import ports
    import registry
    table, at = ports.processes(), ports.listeners()
    started = ports.mine(number, table, at)
    parent = {pid: pp for pid, (pp, _, _) in table.items()}
    kids = {}
    for pid, pp in parent.items():
        kids.setdefault(pp, []).append(pid)
    out = {}

    def mark(pid: int, label: str) -> None:
        up = pid
        while up > 1 and up != me and up in parent:
            out.setdefault(up, label)
            up = parent[up]
        todo = list(kids.get(pid, []))
        while todo:
            p = todo.pop()
            out.setdefault(p, label)
            todo += kids.get(p, [])

    entries = registry.entries()
    for sid, d in registry.claude_records().items():
        pid = int(d.get("pid") or 0)
        if pid and pid != me:
            nn = registry.number_of(sid, entries)
            mark(pid, f"session {nn}" if nn else "another session")
    for port, pid in at.items():
        s = str(ports.plain(port))
        if port in started:
            continue
        if s in ("1100", "1400"):
            mark(pid, s)
        elif ports.in_scheme(port) and s[2:] == "00":
            mark(pid, "band 00")
        elif ports.own(port, s[2:]):
            mark(pid, f"session {s[2:]}'s port {port}")
        else:
            mark(pid, f"port {port}, outside your band")
    if band := ports.band():
        mark(band, "band 00")
    mine, todo = {me}, [me]
    while todo:
        p = todo.pop()
        for k in kids.get(p, []):
            mine.add(k)
            todo.append(k)
    return {p: label for p, label in out.items() if p not in mine}


GROUP = "Refused: {} stops a whole group of processes, or every one. Stop one pid you checked."
COMPUTED = ("Refused: its script stops a pid it works out as it runs, so this hook cannot check whose it is. "
            f"Find the pid, then type its kill: one refused comes to me first. Your own port: {TOOL}.")
# What runs a script file: an interpreter, or a shell.
RUNS = re.compile(r"(python[\d.]*|node|deno|bun|ruby|perl|osascript|bash|sh|zsh|dash|ksh|source)$")
SHELL_FILES = {"bash", "sh", "zsh", "dash", "ksh", "source"}
# An interpreter's option that takes the next word, or runs no file.
TAKES = {"-X", "-W", "-r", "--require", "--import", "--loader", "-I", "-M"}
INLINE = {"-c", "-e", "-m", "--eval", "-p", "--print"}
# A call that signals a pid: Python's os.kill and os.killpg, Node's process.kill, Ruby's Process.kill.
CALLS = re.compile(r"\b(os\.killpg|os\.kill|process\.kill|Process\.kill)\s*\(")
# A kill a script hands a shell, in a string or a list: "kill 123", ['kill', pid], `pkill x`.
SHELLED = re.compile(r"""(?:["'`\[]|[;&|(]\s*|^\s*)(pkill|killall|kill)\b(?!\s*[(=.:])""", re.M)
# A pid the script started itself: a handle's, its own, or their group.
OWN = re.compile(r"-?(?:[A-Za-z_][\w.]*\.pid|os\.getpid\(\)|process\.pid|\$\$)"
                 r"|os\.getpgid\(\s*(?:[A-Za-z_][\w.]*\.pid|os\.getpid\(\))\s*\)")


def arguments(text: str, at: int) -> list:
    """A call's arguments, its open bracket at AT, split at its own commas."""
    out, depth, word = [], 0, ""
    for c in text[at + 1:]:
        if c in "([{":
            depth += 1
        elif c in ")]}":
            if depth == 0:
                break
            depth -= 1
        if c == "," and depth == 0:
            out.append(word.strip())
            word = ""
        else:
            word += c
    return out + [word.strip()]


def script_kills(text: str) -> tuple:
    """What a script's text stops: a refusal it alone earns, or "", and the pids it names."""
    pids = []

    def aim(target: str) -> str:
        if re.fullmatch(r"-?\d+", target):
            if int(target) <= 0:
                return GROUP.format(target)
            pids.append(int(target))
            return ""
        return "" if OWN.fullmatch(target) else COMPUTED

    for m in CALLS.finditer(text):
        args = arguments(text, m.end() - 1)
        ruby = m.group(1) == "Process.kill"
        if (args[0] if ruby else args[1] if len(args) > 1 else "") == "0":
            continue
        refused = aim(args[1] if ruby and len(args) > 1 else args[0])
        if refused:
            return refused, pids
    for m in SHELLED.finditer(text):
        if m.group(1) != "kill":
            return BY_NAME, pids
        line = text[m.end():].split("\n", 1)[0]
        aimed = kill_targets(re.findall(r"""[^\s,'"`\[\](){};&|]+""", line))
        if aimed is None:
            continue
        if not aimed:
            return COMPUTED, pids
        # Its pids lead. The first other word ends the shell's string: what follows is the script's own.
        for k, t in enumerate(aimed):
            if k and not re.fullmatch(r"-?\d+", t):
                break
            refused = aim(t)
            if refused:
                return refused, pids
    return "", pids


def yours(path: str) -> bool:
    """Whether a script file is my saved code or layer: inside this project or a fix copy, but its state."""
    real, root = os.path.realpath(path), os.path.realpath(hook.ROOT)
    m = re.match(re.escape(root) + r"(-fix-[^/]+)?/", real)
    return bool(m) and not real.startswith(m.group(0) + ".claude/state/")


def scripts(reader: Reader) -> list:
    """The text of each script the typed command hands an interpreter; a shell's file goes to READER."""
    written, out, k, read = {}, [], 0, 0
    while k < len(reader.found):
        words, _, where, inner = reader.found[k]
        k += 1
        for kind, body, feeds in inner:
            if kind == "heredoc":
                for w in feeds[1:]:
                    written.setdefault(w, body)
                    full = reader.path(w, where, inner)
                    if full:
                        written.setdefault(full, body)
        if not words or not RUNS.match(os.path.basename(words[0])):
            continue
        shell = os.path.basename(words[0]) in SHELL_FILES
        if not shell:
            out += [reader.text(w, inner) for j, w in enumerate(words[2:], 2) if words[j - 1] in ("-c", "-e", "--eval")]
            out += [body for kind, body, feeds in inner if kind == "heredoc" and core(feeds)[0]
                    and RUNS.match(os.path.basename(core(feeds)[0][0]))
                    and os.path.basename(core(feeds)[0][0]) not in SHELL_FILES]
        i = 1
        while i < len(words) and words[i].startswith("-"):
            if words[i] in INLINE or (shell and re.fullmatch(r"-[a-z]*c[a-z]*", words[i])):
                i = len(words)
                break
            i += 2 if words[i] in TAKES else 1
        if i >= len(words) or words[i] == "-":
            continue
        full = reader.path(words[i], where, inner)
        text = written.get(words[i]) or (written.get(full) if full else None)
        if text is None and full and not yours(full) and read < 20:
            try:
                with open(full, errors="ignore") as f:
                    text = f.read(1_000_000)
            except OSError:
                continue
        if text is None:
            continue
        read += 1
        if shell:
            reader.read(text, where)
        else:
            out.append(text)
    return out


def latest(transcript: str, number) -> tuple:
    """My latest message in a transcript, as lib/yes.py reads it, then any later line another typed, and its typist."""
    import transcripts
    import typist
    import yes
    kept, last = typist.into(number) if number else [], ("", "", "")
    try:
        for d, meant in yes.each(transcripts.records(transcript)):
            said = transcripts.mine(d)
            if not transcripts.REPORT.match(said):
                by = typist.typer(kept, said, transcripts.stamp(d))
                last = (last[0], meant, by) if by else (meant, "", "")
    except OSError:
        return "", "", ""
    return last


def past_me(pids: list, me: int, number, said) -> str:
    """The refusal for the first pid another holds, or ""; my latest message naming it lets it through."""
    guarded = held(me, number)
    for pid in pids:
        names = re.compile(rf"(?<!\d){pid}(?!\d)")
        if pid in guarded and not names.search(said()[0]):
            whose, (_, line, by) = guarded[pid], said()
            if by.isdigit() and names.search(line):
                return (f"Refused: pid {pid} belongs to {whose}. Session {by} typed the line naming it, not me: only "
                        f"my own words lift this. I type them here, or to session {by}, which then stops it.")
            # Another session's process has one more way: that session stops it, on my word.
            way = f" {whose.capitalize()} stops it, on my word. Or bring" if re.fullmatch(r"session \d\d", whose) \
                else " Bring"
            return (f"Refused: pid {pid} belongs to {whose}. Stop only your own.{way} it to me: "
                    f"my latest message naming pid {pid}, or my yes to your Ruling naming it, lets it through.")
    return ""


def judge(command: str, cwd: str, session_id: str, me: int, transcript: str = "") -> str:
    """The refusal for one typed command and the scripts it runs, or "" when it runs."""
    reader = Reader()
    reader.read(command, cwd)
    pids = []
    for text in scripts(reader):
        refused, named = script_kills(text)
        if refused:
            return refused
        pids += named
    # A search, or an lsof, reaches only a later kill that takes pids it
    # cannot see: a variable, a substitution, or xargs. Literal pids are
    # checked below, and a search after a kill is a look, nothing more.
    kills, lsofs, looked, named = [], [], [], False
    pgrep = ps = filters = False
    for words, assigns, where, inner in reader.found:
        name = os.path.basename(words[0])
        if name in NAMED:
            return BY_NAME
        if name == "fuser" and any(re.fullmatch(r"-[a-z]*k[a-z]*", w) for w in words[1:]):
            return BY_NAME
        pgrep |= name == "pgrep"
        ps |= name == "ps" and not any(w.startswith(("-p", "-q")) for w in words[1:])
        filters |= name in FILTERS
        if name == "lsof":
            looked.append(words[1:])
        if name == "kill":
            aimed = kill_targets(words[1:])
            if aimed is not None:
                kills.append(aimed)
                if not aimed or any(not re.fullmatch(r"\d+|%\S*|\$!", t) for t in aimed):
                    named |= pgrep or (ps and filters)
                    lsofs, looked = lsofs + looked, []
        if name == "git":
            refused = git(words, assigns, where,
                          lambda w, c, inner=inner: reader.path(w, c, inner))
            if refused:
                return refused
    if named:
        return BY_NAME
    if not kills and not pids:
        return ""
    for aimed in kills:
        for t in aimed:
            if re.fullmatch(r"-?\d+", t):
                if int(t) <= 0:
                    return GROUP.format(t)
                pids.append(int(t))
    import ports
    import registry
    number = registry.number_of(session_id)
    ports_named = []
    for args in lsofs:
        terse, found = lsof_ports(args)
        if not terse:
            continue
        if found is None:
            return NO_PORT
        ports_named += found
    ports_named = [p for p in ports_named if not ports.own(p, number)]
    started = ports.mine(number, ports.processes(), ports.listeners()) if ports_named else ()
    for port in ports_named:
        if port not in started:
            mine = f"your band, {number}" if number else "any band, because this session holds no number"
            return (f"Refused: port {port} is outside {mine}. Stop only your own ports: "
                    f"{TOOL}.")
    if not pids:
        return ""
    return past_me(pids, me, number, functools.cache(lambda: latest(transcript, number)))


def starts(command: str, cwd: str, note: dict) -> bool:
    """Whether a command starts the stopped program again in its folder, or anything on its port."""
    here = " ".join(command.split())
    folder = note.get("cwd") or ""
    what = " ".join((note.get("command") or "").split())
    same = not folder or cwd == folder or folder in command
    if len(what) >= 8 and what in here and same:
        return True
    reader = Reader()
    try:
        reader.read(command, cwd)
    except Exception:
        return False
    for words, assigns, where, inner in reader.found:
        first = os.path.basename(words[0])
        if first in LOOKS or any(w.endswith("memory-guard.py") for w in words[:3]) \
                or (first.startswith("python") and any(w.endswith("ports.py") for w in words[:3]) and "stop" in words[:5]):
            continue
        text = " ".join(words + ["%s=%s" % kv for kv in assigns.items()])
        if any(re.search(r"(?<![\d.])%d(?!\d)" % p, text) for p in note.get("ports") or []):
            return True
        if len(what) >= 8 and what in " ".join(words) and (where is None or os.path.realpath(where) == os.path.realpath(folder or where)):
            return True
    return False


def stopped(session: str, command: str, cwd: str) -> str:
    """The refusal for a session whose program the memory guard stopped, or "" when it has none open."""
    try:
        names = [n for n in os.listdir(OPEN) if n.endswith(".json")]
    except OSError:
        return ""
    for n in sorted(names):
        path = os.path.join(OPEN, n)
        try:
            with incident.lock(os.path.dirname(OPEN)):       # two calls at once tell the session once
                note = incident.read(path)
                if note is None:
                    continue
                mine = next((x for x in note["for"] if x["session"] == session), None)
                if mine is None:
                    continue
                if mine["told"] is None:
                    mine["told"] = round(time.time(), 2)
                    incident.write(path, note)
                    return mine["text"]
        except (OSError, KeyError):
            continue
        if note["restart"] and time.time() - note["at"] < REFUSED_FOR and starts(command, cwd, note):
            return ("Refused: the memory guard stopped this program at %s (incident %s). Do not start it again, and stop any "
                    "loop of yours that restarts it. The refusal lifts when the incident is cleared, or at %s. Tell "
                    "me, then go on with your own work."
                    % (time.strftime("%H:%M", time.localtime(note["at"])), note["incident"],
                       time.strftime("%H:%M", time.localtime(note["at"] + REFUSED_FOR))))
    return ""


CHAT = ("Refused: a headless claude chat holds Claude Code's own tools, and reaches real sessions. A test "
        "never does. A test chat runs on stand-ins: python3 .claude/tools/test-chat.py \"<your words>\".")
SCRIPT = ("Refused: this script starts claude. Each claude it starts is a whole session with tools, and can "
          "start more, until the Mac runs out of memory. Only my own tools start "
          "claude: tools/test-chat.py and lib/finish.py.")

# The program text an interpreter reads: its heredoc, or its -c or -e.
INTERPRETERS = re.compile(r"(python[\d.]*|node|deno|bun|ruby|perl|osascript)$")
# claude started from program text: a "claude" opening a command list, or
# claude then -p or --print on one line. A path's .claude/ is no program.
STARTS = re.compile(r"""(["'])claude\1\s*[,\]]|(?<![\w./-])claude[ \t]+(?:[^\n]*?[ \t"',])?(?:-p|--print)(?![\w-])""")


def chat(command: str, cwd: str) -> str:
    """The refusal for a headless claude chat, typed or in a script's text, or ""."""
    # Its Claude Code tools message the sessions on this Mac; tools/test-chat.py runs a test's on stand-ins.
    headless = lambda words: os.path.basename(words[0]) == "claude" and any(
        w in ("-p", "--print") or w.startswith("--print=") for w in words[1:])
    reader = Reader()
    try:
        reader.read(command, cwd)
        if any(headless(words) for words, _, _, _ in reader.found if words):
            return CHAT
        for words, _, _, inner in reader.found:
            if not words or not INTERPRETERS.match(os.path.basename(words[0])):
                continue
            texts = [reader.text(w, inner) for k, w in enumerate(words[2:], 2) if words[k - 1] in ("-c", "-e")]
            texts += [body for kind, body, feeds in inner if kind == "heredoc" and core(feeds)[0]
                      and INTERPRETERS.match(os.path.basename(core(feeds)[0][0]))]
            if any(STARTS.search(x) for x in texts):
                return SCRIPT
        return ""
    except Exception:
        if re.search(r"(^|[\s;&|(`/])claude\s+(.*\s)?(-p|--print)\b", command):
            return CHAT
        return SCRIPT if STARTS.search(command) else ""


LAYER = ("Refused: my layer is public, and a plain git push reads nothing first. "
         "Its one push is python3 .claude/tools/export.py push, from the project that builds it.")


def push_of(words: list, where) -> tuple:
    """A git push's folder, "" when unsaid, and the words after push; None for any other command."""
    if os.path.basename(words[0]) != "git":
        return None
    i = 1
    while i < len(words) and words[i].startswith("-"):
        if words[i] == "-C" and i + 1 < len(words):
            where = os.path.join(where or "", words[i + 1])
        i += 2 if words[i] in ("-C", "-c", "--git-dir", "--work-tree") else 1
    if words[i:i + 1] != ["push"]:
        return None
    return os.path.realpath(where) if where else "", words[i + 1:]


def layer_push(command: str, cwd: str) -> str:
    """The refusal for a git push of my layer, typed in the shell, or ""."""
    # The layer is public: tools/export.py push is its one push, after its check.
    folder = os.path.realpath(project.LAYER_FOLDER) if project.LAYER_FOLDER else ""

    def pushes(words: list, where) -> bool:
        found = push_of(words, where)
        if not found:
            return False
        here, rest = found
        if folder and here and (here == folder or here.startswith(folder + os.sep)) or any("layer" in w for w in rest):
            return True
        named = [w for w in rest if not w.startswith("-")]
        return project.to_layer(here or hook.ROOT, named[0] if named else "")

    reader = Reader()
    try:
        reader.read(command, cwd)
        found = any(pushes(words, where or cwd) for words, _, where, _ in reader.found if words)
    except Exception:
        found = bool(re.search(r"\bgit\b[^;&|\n]*\bpush\b", command)) and "layer" in command
    return LAYER if found else ""


PUSH = ("Refused: a plain git push checks nothing first, and every push spends GitHub's minutes. "
        "This branch's one push is /8-ship push.")
RERUN = ("Refused: restarting GitHub's checks spends minutes on a commit already checked. "
         "The next push checks again. Only I restart one, on GitHub's own page.")


def own_push(command: str, cwd: str) -> str:
    """The refusal for a git push of this project's branch, typed in the shell, or ""."""
    # /8-ship push is its one push, and holds one that would waste GitHub's minutes.

    def mine(words: list, where) -> bool:
        found = push_of(words, where)
        if not found or any(w in ("-n", "--dry-run") for w in found[1]) or (found[0] and not inside(found[0])):
            return False
        aimed = [w for w in found[1] if not w.startswith("-")][1:]
        return not aimed or any(w.lstrip("+").split(":")[-1].removeprefix("refs/heads/") in (project.BRANCH, "HEAD")
                                for w in aimed)

    reader = Reader()
    try:
        reader.read(command, cwd)
        found = any(mine(words, where or cwd) for words, _, where, _ in reader.found if words)
    except Exception:
        found = bool(re.search(r"(^|[;&|(]\s*)git\s+push\b", command))
    return PUSH if found else ""


ALMANAC = ("Refused: the almanac branch takes one push, its publish command: "
           "pnpm --filter almanac run publish. It publishes saved work alone, and keeps my co-founder's answers.")


def almanac_push(command: str, cwd: str) -> str:
    """The refusal for a git push aimed at the almanac branch, from any folder, or ""."""
    # The almanac's publish is its one push: it sends saved work alone, and keeps my co-founder's answers.

    def aimed(words: list, where) -> bool:
        found = push_of(words, where)
        if not found or any(w in ("-n", "--dry-run") for w in found[1]):
            return False
        named = [w for w in found[1] if not w.startswith("-")]
        if len(named) < 2 and found[0] and os.path.isdir(found[0]):
            run = subprocess.run(["git", "-C", found[0], "branch", "--show-current"],
                                 capture_output=True, text=True, timeout=10)
            return run.stdout.strip() == "almanac"
        return any(w.lstrip("+").split(":")[-1].removeprefix("refs/heads/") == "almanac" for w in named[1:])

    reader = Reader()
    try:
        reader.read(command, cwd)
        found = any(aimed(words, where or cwd) for words, _, where, _ in reader.found if words)
    except Exception:
        found = bool(re.search(r"\bgit\b[^;&|\n]*\bpush\b[^;&|\n]*\balmanac\b", command))
    return ALMANAC if found else ""


def rerun(command: str, cwd: str) -> str:
    """The refusal for a restart of GitHub's checks, or ""."""

    def restarts(words: list) -> bool:
        if os.path.basename(words[0]) != "gh" or any(w in ("-h", "--help") for w in words):
            return False
        plain = [w for w in words[1:] if not w.startswith("-")]
        pairs = set(zip(plain, plain[1:]))
        return bool({("run", "rerun"), ("workflow", "run")} & pairs) \
            or "api" in plain and any(re.search(r"/(rerun(-failed-jobs)?|dispatches)/?$", w) for w in plain)

    reader = Reader()
    try:
        reader.read(command, cwd)
        found = any(restarts(words) for words, _, _, _ in reader.found if words)
    except Exception:
        found = bool(re.search(r"\bgh\s+(run\s+rerun|workflow\s+run)\b", command))
    return RERUN if found else ""


TEST = ("Refused: a test file started by itself takes no turn, and two running at once go red together. "
        "Start it through the turn: python3 .claude/tools/tool-tests.py run {}.")
PYTHON = re.compile(r"python[\d.]*$")


def test_alone(command: str, cwd: str) -> str:
    """The refusal for one of this project's test files started by itself, or ""."""
    # Alone it takes no turn, and two at once go red together; tools/tool-tests.py run starts it.

    def script(words: list) -> str:
        """The file a command starts: the program itself, or what Python runs."""
        if os.path.basename(words[0]) == "taskpolicy":
            i = 1
            while i < len(words) and words[i].startswith("-"):
                i += 1 if words[i] in ("-b", "-B") else 2
            words = words[i:]
        if not words or not PYTHON.match(os.path.basename(words[0])):
            return words[0] if words else ""
        i = 1
        while i < len(words) and words[i].startswith("-"):
            if words[i] in ("-c", "-m"):
                return ""
            i += 2 if words[i] in ("-X", "-W") else 1
        return words[i] if i < len(words) else ""

    reader = Reader()
    try:
        reader.read(command, cwd)
    except Exception:
        m = re.search(r"python[\d.]*\s+(?:-\S+\s+)*(\S*-test\.py)", command)
        return TEST.format(m.group(1)) if m else ""
    root = os.path.realpath(hook.ROOT)
    for words, _, where, inner in reader.found:
        named = script(words)
        if not named.endswith("-test.py"):
            continue
        full = reader.path(named, where, inner)
        if full is None:
            return TEST.format(named)
        rel = os.path.relpath(os.path.realpath(full), root)
        if re.fullmatch(r"\.claude/(tools|hooks)/[^/]+-test\.py", rel):
            return TEST.format(rel)
    return ""


CHECK = "Refused: a {} run around the limit's door never shows on 1100's Tests tab. Run {}."
# Each kind of check: its name, and its way through the door.
DOOR = {
    "test": ("test", "its package's pnpm test, or one file through the door, from its package's folder: "
             "node ../../host/test-limit.ts kept node --test --test-force-exit --test-timeout=120000 <file>"),
    "typecheck": ("type check", "its package's pnpm typecheck, which runs it through the door: "
                  "node code/checks/test-limit.ts check typecheck <command>"),
    "lint": ("lint", "its package's pnpm lint, which runs it through the door: "
             "node code/checks/test-limit.ts check lint <command>"),
    "static": ("static check", "pnpm --filter almanac static-check, which runs it through the door: "
               "node code/checks/test-limit.ts check static <command>"),
}
# Words that only launch the program after them: a one-off runner, and a
# package manager's own run of a program.
RUNNERS = {"npx", "pnpx", "bunx"}
MANAGERS = {"pnpm", "npm", "yarn"}
NODE = re.compile(r"node[\d.]*$")


def check_kind(words: list) -> str:
    """Which check one command starts around the limit's door, or ""."""
    if any(w.endswith(("test-limit.ts", "src/run/test.ts")) for w in words):
        return ""
    i = 0
    while i < len(words):
        name = os.path.basename(words[i])
        if name == "taskpolicy":
            i += 1
            while i < len(words) and words[i].startswith("-"):
                i += 1 if words[i] in ("-b", "-B") else 2
        elif name in RUNNERS:
            i += 1
            while i < len(words) and words[i].startswith("-"):
                i += 1
        elif name in MANAGERS:
            i += 1
            while i < len(words) and words[i].startswith("-"):
                i += 2 if words[i] in ("--filter", "-F", "-C", "--dir", "--workspace") else 1
            if i < len(words) and words[i] in ("exec", "dlx", "x"):
                i += 1
                while i < len(words) and words[i].startswith("-"):
                    i += 1
            break
        else:
            break
    if i >= len(words):
        return ""
    name, args = os.path.basename(words[i]), words[i + 1:]
    if name == "tsc" and any(w.lower() == "--noemit" for w in args):
        return "typecheck"
    if name == "biome" and next((w for w in args if not w.startswith("-")), "") in ("check", "lint", "ci") \
            and not any(w.startswith(("--write", "--fix", "--apply")) for w in args):
        return "lint"
    if NODE.match(name):
        if any(w.endswith("static-check.ts") for w in args):
            return "static"
        if "--test" in args:
            return "test"
    return ""


def check_around(command: str, cwd: str) -> str:
    """The refusal for a check started around the limit's door in this project, or ""."""
    # 1100's Tests tab shows only what the door keeps.
    reader = Reader()
    try:
        reader.read(command, cwd)
    except Exception:
        return ""
    for words, _, where, _ in reader.found:
        kind = check_kind(words)
        if kind and (where is None or inside(where)):
            return CHECK.format(*DOOR[kind])
    return ""


WHOLE = ("Refused: a whole test run fills every session's Mac, and only a wide check's session runs one. "
         "Run the test files you changed, and those reading your change, by name: pnpm test <file>. "
         "A whole run due → report a wide check due to your driver: team-drive's finishes.md. Your team's push runs the rest.")
# Words that only start the command after them.
PREFIXES = {"taskpolicy", "nice", "time", "caffeinate", "env"}
GLOB = re.compile(r"[*?]|[!@+]\(")


def test_files(args: list, where) -> list:
    """The test files a node test run names, each glob or folder as "*"."""
    files = []
    for w in args:
        if w.startswith("-") or NODE.match(os.path.basename(w)) or w in ("kept", "whole", "browser") \
                or w.endswith(("test-limit.ts", "run/test.ts")):
            continue
        folder = os.path.isdir(os.path.join(where or hook.ROOT, w))
        files.append("*" if GLOB.search(w) or folder else w)
    return files


def whole_kind(words: list, where) -> bool:
    """Whether one command starts a whole test run: a package's test script naming no file, a glob, a folder or a proof."""
    if not words or os.path.basename(words[0]) not in PREFIXES | MANAGERS and not NODE.match(os.path.basename(words[0])):
        return False
    i = next((k for k, w in enumerate(words)
              if os.path.basename(w) in MANAGERS or NODE.match(os.path.basename(w))), None)
    if i is None:
        return False
    name, args = os.path.basename(words[i]), words[i + 1:]
    if name in MANAGERS:
        j = 0
        while j < len(args) and args[j].startswith("-"):
            j += 2 if args[j] in ("--filter", "-F", "-C", "--dir", "--workspace") else 1
        if j < len(args) and args[j] in ("run", "run-script"):
            j += 1
        if j >= len(args):
            return False
        script, rest = args[j], [w for w in args[j + 1:] if w != "--"]
        if script == "test" or script.startswith("test:"):
            files = [w for w in rest if not w.startswith("-")]
            return not files or any(GLOB.search(w) for w in files)
        if script == "proof":
            return "--measure" in rest
        return script == "whole-test-run" and not {"--wait", "--list"} & set(rest)
    if NODE.match(name):
        if any(w.endswith("host/proof.ts") for w in args):
            return "--measure" in args
        if any(w.endswith("whole-test-run.ts") for w in args):
            return not {"--wait", "--list"} & set(args)
        if "--test" in args or any(w.endswith("run/test.ts") for w in args):
            files = test_files(args, where)
            return not files or "*" in files
    return False


def wide_check(session_id: str) -> bool:
    """Whether this session is a wide check's, its title naming it."""
    held = registry.entries()
    number = registry.number_of(session_id, held)
    return bool(number) and "wide-check" in (held[number].get("title") or "")


SLOWED = ("Refused: a test run slowed on purpose crawls on a busy Mac, and its files pass the two-minute cut. "
          "Run it at normal priority: the test door already waits until the Mac allows it.")
SLOW_CLASSES = {"utility", "background", "maintenance"}


def slowed(words: list) -> bool:
    """Whether one command starts a test run under taskpolicy's background, utility or maintenance class."""
    if not words or os.path.basename(words[0]) != "taskpolicy":
        return False
    slow, i = False, 1
    while i < len(words) and words[i].startswith("-"):
        if words[i] == "-b":
            slow = True
        elif words[i] in ("-c", "-d", "-g", "-t", "-l", "-p"):
            slow = slow or (words[i] == "-c" and i + 1 < len(words) and words[i + 1] in SLOW_CLASSES)
            i += 1
        i += 1
    if not slow:
        return False
    rest = words[1:]
    if any(w == "--test" or w.endswith(("test-limit.ts", "run/test.ts", "whole-test-run.ts", "host/proof.ts"))
           for w in rest):
        return True
    at = next((k for k, w in enumerate(rest) if os.path.basename(w) in MANAGERS), None)
    script = next((w for w in rest[at + 1:] if not w.startswith("-") and w not in ("run", "run-script")), "") \
        if at is not None else ""
    return script == "test" or script.startswith("test:") or script in ("proof", "whole-test-run")


def whole_run(command: str, cwd: str, session_id: str) -> str:
    """The refusal for a test run slowed on purpose, or a whole one outside a wide check's session, in this project, or ""."""
    reader = Reader()
    try:
        reader.read(command, cwd)
    except Exception:
        return ""
    for words, _, where, _ in reader.found:
        if where is not None and not inside(where):
            continue
        if slowed(words):
            return SLOWED
        if whole_kind(words, where):
            return "" if wide_check(session_id) else WHOLE
    return ""


WALK = ("Refused: a walk in a hidden browser runs only cut at five minutes, and no session waits on one past it. "
        "Run it as python3 .claude/tools/capped.py <its command>, and walk fewer paths at once.")
BROWSER = re.compile(r"playwright|chromium\.launch|puppeteer", re.I)


def uncapped_walk(command: str, cwd: str) -> str:
    """The refusal for a script driving a hidden browser, started outside capped.py, or ""."""
    reader = Reader()
    try:
        reader.read(command, cwd)
    except Exception:
        return ""
    if any(any(w.endswith("capped.py") for w in words[:3]) for words, _, _, _ in reader.found):
        return ""
    for k, (words, assigns, where, inner) in enumerate(reader.found):
        i = 0
        if words and os.path.basename(words[0]) == "taskpolicy":
            i = 1
            while i < len(words) and words[i].startswith("-"):
                i += 2 if words[i] in ("-c", "-d", "-g", "-t", "-l", "-p") else 1
        reader.found[k] = (words[i:], assigns, where, inner)
    return WALK if any(BROWSER.search(text) for text in scripts(reader)) else ""


BROKEN = "Refused: this hook could not read the command, and a kill it cannot read is never let through. Say it plainly, or use " + TOOL + "."


def fallback(command: str) -> str:
    """The same refusals by plain search, for a text the reader cannot take."""
    text = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n.*?\n\s*\1\s*(\n|$)", "\n", command, flags=re.S)
    if re.search(r"(^|[\s;&|(`/])(pkill|killall)\b", text):
        return BY_NAME
    if re.search(r"\bkill\b", text) and re.search(r"\bpgrep\b", text):
        return BY_NAME
    m = re.search(r"\bgit\s+(?:-\S+\s+)*(reset|checkout|switch|rebase|merge|pull|clean|stash(?!\s+(?:list|show))|restore(?!.*--staged))\b", text)
    if m and not re.search(r"(cd|-C)\s+['\"]?/(private/)?tmp/", text):
        return GIT.format(m.group(1))
    m = re.search(r"\bgit\s+(?:-\S+\s+)*commit\b(?![^;&|\n]*\s--\s)", text)
    if m and not re.search(r"(cd|-C)\s+['\"]?/(private/)?tmp/", text):
        return SAVE.format("commit")
    return ""


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    given = event.get("tool_input") if isinstance(event, dict) else None
    command = given.get("command") if isinstance(given, dict) else ""
    if not isinstance(command, str):
        command = ""
    event = event if isinstance(event, dict) else {}
    hook.answering = "PreToolUse"
    cwd = event.get("cwd") or os.getcwd()
    try:
        note = stopped(event.get("session_id") or "", command, cwd)
    except Exception:
        note = ""
    if note:
        hook.done(note)
    if re.search(r"claude", command) and (why := chat(command, cwd)):
        hook.done(why)
    if re.search(r"push", command) and (why := layer_push(command, cwd) or own_push(command, cwd)
                                        or almanac_push(command, cwd)):
        hook.done(why)
    if re.search(r"\bgh\b", command) and (why := rerun(command, cwd)):
        hook.done(why)
    if "-test.py" in command and (why := test_alone(command, cwd)):
        hook.done(why)
    if re.search(r"tsc|biome|static-check|--test", command) and (why := check_around(command, cwd)):
        hook.done(why)
    if re.search(r"test|proof", command) and (why := whole_run(command, cwd, event.get("session_id") or "")):
        hook.done(why)
    if re.search(r"python|node|bun|deno", command) and (why := uncapped_walk(command, cwd)):
        hook.done(why)
    if not re.search(r"kill|git|fuser|\b(python[\d.]*|node|deno|bun|ruby|perl|osascript|bash|sh|zsh|dash|ksh|source)\b",
                     command):
        sys.exit(0)
    me = int(os.environ.get("CLAUDE_PID") or 0)
    transcript = event.get("transcript_path")
    try:
        refused = judge(command, cwd, event.get("session_id") or "", me,
                        transcript if isinstance(transcript, str) else "")
    except Exception:
        # The reader broke. A kill it cannot read is refused, never let through.
        refused = fallback(command) or (BROKEN if re.search(r"\b(kill|fuser)\b", command) else "")
    if refused:
        hook.done(refused)
    sys.exit(0)


if __name__ == "__main__":
    main()
