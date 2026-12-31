"""transcripts.py — every session's transcript, read as what was said: the one reader every tool uses."""

import base64
import datetime
import fnmatch
import functools
import glob
import io
import json
import keyword
import os
import re
import struct
import subprocess
import textwrap
import threading
import time
import tokenize
import traceback

import fix
import registry
import shell
import warm
from typed import NOTICES

ROOT = registry.ROOT

# Every account directory in registry.LIVE holds one folder per project,
# named after its path with every separator turned into a dash.
SLUG = ROOT.replace("/", "-")

# A bookmark: a record's time on this Mac's clock, to the second.
STAMP = "%Y-%m-%dT%H:%M:%S"

# The tool calls that write a file.
WRITERS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
# Each landing tools/fix.py made, one JSON line each, from the root: its
# session's transcript, its time and the files it wrote. A file built in a
# copy is written by the landing, whatever the build's commands named.
LANDED = os.path.join(".claude", "state", "fix", "landed.jsonl")
# Each file a project's tool wrote whose command never names it, one JSON
# line each, from the root: {"session": its Claude session's id, "at", "file"}.
WROTE = os.path.join(".claude", "state", "writes", "tools.jsonl")

# Wrappers the harness adds around what was actually said.
REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
NOISE = ("<local-command-", "<bash-input>", "<bash-stdout>", "<bash-stderr>",
         "Caveat:", "[Request interrupted", "[Your previous response")
PASTED = re.compile(r"<pasted_content[^>]*>(.*?)</pasted_content[^>]*>", re.S)
TYPED = re.compile(r"<command-name>(/[^<]+)</command-name>"
                   r"(?:\s*<command-args>(.*?)</command-args>)?", re.S)
BODY = re.compile(r"Base directory for this skill: ")
# What one of Claude Code's own commands answered, as /context's grid.
OUT = re.compile(r"<local-command-std(?:out|err)>(.*?)</local-command-std(?:out|err)>", re.S)
# A line I typed after !, run in the pane's shell, and what it printed.
BASH_IN = re.compile(r"<bash-input>(.*?)</bash-input>", re.S)
BASH_OUT = re.compile(r"<bash-std(?:out|err)>(.*?)</bash-std(?:out|err)>", re.S)
# The colours a terminal draws an answer in.
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
REPORT = re.compile(r"Session (\d{2}) reports:")
# What opens every line my push watcher types into a pane: tools/push-watch.py
# types it, and tools/successor.py's close reads it as the watcher's, never mine.
WATCH = "My push watcher reports on "
# A line opening a turn's move, however its label is marked: "**Your move**",
# "**Your move:**", "**Your move.**", "**Your move**:" or "Your move:". The
# move follows on the same line, or below. Every reader of a move finds it
# here: move(), the transcript page, and the hooks reading a turn's move.
MOVE = re.compile(r"^\s*(?:\*\*Your move[.:]?\*\*[.:]?|Your move[.:])[ \t]*(.*)$", re.I)
# What Claude Code hands the session when a stop hook holds its answer.
# The session answers again, and only that answer is kept: held().
HELD = "Stop hook feedback:"
# How Claude Code records a prompt of mine a hook answered: one system line.
HOOK_ANSWERED = "UserPromptSubmit operation blocked by hook:"


def records(path: str):
    with open(path, errors="ignore") as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def title_of(path: str) -> str:
    """The last title a transcript carries. A rename wins over Claude Code's own."""
    custom = ai = ""
    for d in records(path):
        custom = d.get("customTitle") or custom
        ai = d.get("aiTitle") or ai
    return custom or ai


def of(rec: dict) -> str:
    """A seat's transcript: its record's, or another company's AI's conversation, as lib/outside_talk.py keeps it."""
    if (rec or {}).get("ai"):
        import outside_talk  # noqa: PLC0415  it reads this module's marks
        return outside_talk.path(rec)
    return (rec or {}).get("transcript", "")


def by_id(sid: str) -> list:
    """Each transcript of the session holding this id, in any account's folder."""
    return [p for account in registry.LIVE if sid
            for p in glob.glob(os.path.expanduser(f"{account}/projects/{SLUG}/{sid}.jsonl"))]


def find(number: str) -> tuple:
    """Session NN's transcript and title: its record's, else the newest title opening with its number."""
    rec = registry.entries().get(number)
    if rec and os.path.isfile(rec.get("transcript", "")):
        return rec["transcript"], rec.get("title", number)
    if rec and rec.get("ai"):  # an older session's is never its own
        return of(rec), rec.get("title", number)
    found = []
    for account in registry.LIVE:
        found += glob.glob(os.path.expanduser(f"{account}/projects/{SLUG}/*.jsonl"))
    for path in sorted(found, key=os.path.getmtime, reverse=True):
        title = title_of(path)
        if title.startswith(f"{number}-") or title == number:
            return path, title
    return "", ""


def last_kept(number: str) -> list:
    """An outside AI's last words, registry.SAID, as its one turn shaped as turns() shapes each, or none."""
    path = os.path.join(registry.folder(number), registry.SAID)
    try:
        with open(path, encoding="utf-8") as f:
            said, at = f.read().strip(), time.localtime(os.path.getmtime(path))
    except OSError:
        return []
    return [(f"Session {number}", time.strftime("%H:%M", at), [said], time.strftime(STAMP, at))]


def since(t: datetime.datetime, agents: bool = False) -> list:
    """Every transcript written since `t`, account by account, and its subagents' too when asked."""
    found = []
    for account in registry.LIVE:
        base = os.path.expanduser(f"{account}/projects/{SLUG}")
        for path in glob.glob(f"{base}/*.jsonl") + (glob.glob(f"{base}/*/subagents/*.jsonl") if agents else []):
            if os.path.getmtime(path) < t.timestamp():
                continue
            found.append(path)
    return found


def moment(d: dict):
    """A record's time, or None when it carries none."""
    try:
        return datetime.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
    except (KeyError, ValueError):
        return None


def when(d: dict, form: str) -> str:
    at = moment(d)
    return at.astimezone().strftime(form) if at else ""


def clock(d: dict) -> str:
    return when(d, "%H:%M")


def stamp(d: dict) -> str:
    """A record's time on this Mac's clock, to the second. A bookmark is one."""
    return when(d, STAMP)


def texts(message: dict) -> str:
    content = message.get("content")
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or []
                     if isinstance(b, dict) and b.get("type") == "text")


# The one line a wake with nothing for me ends on. Claude Code refuses a turn with no text, so it says what it waits on.
QUIET = "Still waiting on session 11."
# That line whole, whatever it waits on, and the mark transcripts already written hold in its place.
STILL = re.compile(r"Still waiting on [^\n.!?:]+\.|·")


# The head of the table a driving session's turn ends on while something waits on me, one act of mine a row: `team-drive`
# Step 2 says when.
TABLE = "| Open | What you see | What you do |"


def quiet(said: str) -> bool:
    """Whether a turn's words are a silent wake's line alone, or none."""
    return not said.strip() or bool(STILL.fullmatch(said.strip()))


def words(message: dict) -> str:
    """What one record says to me, or "" for nothing, a silent wake's line included."""
    said = texts(message).strip()
    return "" if quiet(said) else said


def opener(d: dict) -> bool:
    """A record that starts a turn: my prompt, a picture alone too, or a task's notice."""
    if d.get("type") != "user" or d.get("isMeta") or d.get("sourceToolUseID"):
        return False
    content = (d.get("message") or {}).get("content")
    return not (isinstance(content, list) and any(
        isinstance(b, dict) and b.get("type") == "tool_result" for b in content))


def began(path: str):
    """When a transcript's last turn began, or None; the whole file is read only past its tail."""
    if not os.path.isfile(path):
        return None
    for got in (registry.tail(path), records(path)):
        found = None
        for d in got:
            if opener(d):
                found = d
        if found:
            return moment(found)
    return None


def first_act(lines: list) -> str:
    """The first act a turn's table of what waits on me asks, as an Action, or ""."""
    # A silent wake holds that table and no move: read as a note, its session would look at work while I am awaited.
    lines = [" ".join(line.split()) for line in lines]
    rows = lines[lines.index(TABLE) + 2:][:1] if TABLE in lines else []
    cells = [c.strip() for c in rows[0].strip("|").split("|")] if rows and rows[0].startswith("|") else []
    return f"Action: {cells[0]}: {cells[2]}".replace("**", "") if len(cells) > 2 else ""


def move(text: str) -> str:
    """A turn's move: the first words under its last Your move label, bold dropped, else its table's first act, or ""."""
    lines = text.split("\n")
    at = next((i for i in range(len(lines) - 1, -1, -1) if MOVE.match(lines[i])), None)
    if at is None:
        return first_act(lines)
    said = MOVE.match(lines[at]).group(1).strip() or next((s.strip() for s in lines[at + 1:] if s.strip()), "")
    return said.replace("**", "").strip()


def held(d: dict) -> bool:
    """Whether a record is a stop hook holding the session's answer, which its next answer replaces."""
    return (d.get("type") == "user" and bool(d.get("isMeta"))
            and texts(d.get("message") or {}).startswith(HELD))


def mine(d: dict) -> str:
    """What I said in one record, or "" when it holds nothing of mine."""
    # Notices, agents' reports and compaction summaries arrive as user records too: their marks tell them apart.
    if d.get("type") not in (None, "user", "attachment"):
        return ""  # a session's reply or a harness record is never mine
    if d.get("type") == "attachment":
        queued = d.get("attachment") or {}
        if (not isinstance(queued, dict) or queued.get("type") != "queued_command"
                or (queued.get("origin") or {}).get("kind") != "human"):
            return ""
        d = {"message": {"content": queued.get("prompt")}}
    if d.get("isMeta") or d.get("sourceToolUseID") or d.get("isCompactSummary"):
        return ""
    if (d.get("origin") or {}).get("kind", "human") != "human":
        return ""
    text = texts(d.get("message") or {}).strip()
    typed = TYPED.search(text) if text.startswith("<command-") else None
    if typed:
        return f"{typed.group(1)} {(typed.group(2) or '').strip()}".strip()
    if BODY.match(text):
        return ""
    # A paste is mine, and so are the words I type beside it: each keeps its place, its tags dropped.
    text = "\n\n".join(p.strip() for p in PASTED.split(REMINDER.sub("", text)) if p.strip())
    if not text or any(text.startswith(n) for n in NOISE):
        return ""
    return text


def warms(d: dict) -> bool:
    """Whether a record is lib/warm.py's keep-warm line, typed at the prompt or read mid-turn."""
    return d.get("type") in ("user", "attachment") and mine(d) == warm.LINE


class Warmth:
    """Tells a keep-warm exchange's records from every other, in order: nobody's turn, so every reader skips it."""

    def __init__(self):
        self.on = False

    def drops(self, d: dict) -> bool:
        if warms(d):
            self.on = d.get("type") == "user"
            return True
        if not self.on:
            return False
        if d.get("type") == "system" and d.get("subtype") == "turn_duration":
            self.on = False
            return True
        if opener(d):
            self.on = False
            return False
        return True


def unwarmed(found):
    """Records, in order, without each keep-warm exchange."""
    warmth = Warmth()
    return (d for d in found if not warmth.drops(d))


# Each transcript's tail without its keep-warm exchanges, kept while
# registry.tail() hands back the same list.
UNWARMED: dict = {}


def tail(path: str) -> list:
    """registry.tail() without each keep-warm exchange, shared: read it, never change it."""
    got = registry.tail(path)
    kept = UNWARMED.get(path)
    if kept and kept[0] is got:
        return kept[1]
    out = list(unwarmed(got))
    UNWARMED[path] = (got, out, {})
    return out


def of_tail(path: str, read):
    """What `read` answers of tail(path)'s records, read again only once the tail moved."""
    got, kept = tail(path), UNWARMED.get(path)
    if not kept or kept[1] is not got:
        return read(got)
    if read not in kept[2]:
        kept[2][read] = read(got)
    return kept[2][read]


def back(path: str, enough) -> list:
    """tail()'s records, read back four times further at a time until ENOUGH(records) holds, or the whole file."""
    # One turn's tool results can fill tail()'s fixed window, and hide my words just before it.
    got = tail(path)
    try:
        size = os.path.getsize(path)
    except (OSError, TypeError):
        return got
    window = registry.TAIL
    while not enough(got) and window < size:
        window *= 4
        start = max(0, size - window)
        with open(path, "rb") as f:
            f.seek(start)
            lines = f.read().decode("utf-8", "ignore").splitlines()
        found = []
        for line in lines[1:] if start else lines:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if isinstance(d, dict):
                found.append(d)
        got = list(unwarmed(found))
    return got


def newest_mine(path: str) -> str:
    """My newest message in a transcript, however far back, or ""."""
    got = back(path, lambda records: any(mine(d) for d in records))
    return next((said for d in reversed(got) if (said := mine(d))), "")


def last_said(path: str) -> tuple:
    """A session's last words since my turn, as (words, the record carrying them, move), else ("", {}, "")."""
    said, at, waits = of_tail(path, saying)
    if waits and idle(path):
        said, at = waits[0]
    if not said:
        return "", {}, ""
    return said, at, move(said) or said.splitlines()[-1].replace("**", "").strip()


def saying(records: list) -> tuple:
    """The last words in a transcript's records, their record, and my prompt still unanswered, for last_said()."""
    # A prompt I took back is no turn of mine; one a hook answered is, though no user record holds it.
    said, at, waits = "", {}, None
    for d in records:
        if waits and (got := settles(d, waits[1])):
            said, at = waits[0] if got == "back" else (said, at)
            waits = None
        if d.get("type") == "assistant":
            text = words(d.get("message") or {})
            if text:
                said, at = text, d
        elif d.get("type") == "user" and mine(d):
            waits = ((said, at), d.get("parentUuid")) if d.get("uuid") else None
            said, at = "", {}
        elif d.get("type") == "system" and str(d.get("content") or "").startswith(HOOK_ANSWERED):
            said, at, waits = "", {}, None
    return said, at, waits


def last_turn(path: str) -> str:
    """The words that ended the turn before this one, or "" past the tail's reach."""
    opened = False
    for d in reversed(tail(path)):
        if d.get("isCompactSummary"):
            return ""
        if opener(d):
            opened = True
        elif opened and d.get("type") == "assistant":
            text = words(d.get("message") or {})
            if text:
                return text
    return ""


def written(block: dict) -> str:
    """The file one tool call writes, or "" when it writes none."""
    if block.get("type") != "tool_use" or block.get("name") not in WRITERS:
        return ""
    got = block.get("input") or {}
    return got.get("file_path") or got.get("notebook_path") or ""


def acts(message: dict) -> list:
    """One line per skill run and per file written."""
    out = []
    for b in message.get("content") or []:
        if not isinstance(b, dict) or b.get("type") != "tool_use":
            continue
        got = b.get("input") or {}
        if b.get("name") == "Skill":
            out.append(f"→ ran {got.get('skill', '')} {got.get('args', '')}".rstrip())
        elif written(b):
            out.append(f"→ wrote {os.path.relpath(written(b), ROOT)}")
    return out


def settles(d: dict, parent) -> str:
    """What one record says of my unanswered prompt after `parent`: "back", "kept", or "" for neither."""
    if not d.get("uuid"):
        return ""
    # Escape writes nothing: the next record just follows the prompt's own parent, as if never sent.
    if d.get("parentUuid") == parent:
        return "back"
    return "" if d.get("type") == "attachment" or d.get("isMeta") else "kept"


def idle(path: str) -> bool:
    """Whether the session writing this transcript runs, and waits on me."""
    rec = registry.claude_records().get(os.path.basename(path).removesuffix(".jsonl"))
    return (rec or {}).get("status") == "idle"


def ended(path: str) -> bool:
    """Whether the session writing this transcript ended its last turn."""
    return closed_at(path) is not None


def closed_at(path: str):
    """When the session ended its last turn, at its turn_duration record, as a bookmark; None while one runs."""
    return of_tail(path, closing)


def closing(records: list):
    """closed_at(), read in a transcript's records."""
    for d in reversed(records):
        if d.get("isSidechain") or d.get("queueTranscriptOnly"):  # answered by no turn, so it opens none
            continue
        if d.get("type") == "system" and d.get("subtype") == "turn_duration":
            return stamp(d)
        if d.get("type") in ("user", "assistant"):
            return None
    return None


def closed(path: str, since: str) -> list:
    """Each turn closed after `since`, oldest first, as (when its last words were written, its move)."""
    return [(at, move(said) or said.splitlines()[-1].replace("**", "").strip()) for at, said in closings(path, since)]


def closings(path: str, since: str) -> list:
    """Each turn closed after `since`, oldest first, as (when its last words were written, those words whole)."""
    if not os.path.isfile(path):
        return []
    # With no bookmark, only what the tail still holds is news: a turn long past never wakes a wait.
    first = "" if since else min((stamp(d) for d in tail(path) if moment(d)), default="")
    with READING:
        return [(at, said) for at, said in read_on(path).closed if at > since and at >= first]


class Turns:
    """A transcript's turns so far, each session turn's speaker left "", and each closed one's last words, taken one record at a time."""

    def __init__(self):
        self.out, self.waits, self.warmth = [], None, Warmth()
        self.closed, self.last = [], None

    def take(self, d: dict) -> None:
        if self.warmth.drops(d):
            return
        if not d.get("isSidechain"):
            self.close(d)
        out = self.out
        if self.waits and (got := settles(d, self.waits[1])):
            if got == "back":
                out[:] = [t for t in out if t is not self.waits[0]]
            self.waits = None
        if held(d):
            while out and not out[-1][0] and out[-1][2] and not out[-1][2][-1].startswith("→ "):
                out[-1][2].pop()
            return
        kind = d.get("type")
        if kind in ("user", "attachment"):
            if said := mine(d):
                sender = REPORT.match(said)
                who = f"Session {sender.group(1)} · report" if sender else "User"
                out.append([who, clock(d), [said], stamp(d)])
                self.waits = (out[-1], d.get("parentUuid")) if kind == "user" and d.get("uuid") else self.waits
        elif kind == "assistant":
            message = d.get("message") or {}
            lines = ([t] if (t := words(message)) else []) + acts(message)
            if not lines:
                return
            if not out or out[-1][0]:
                out.append(["", clock(d), [], ""])
            out[-1][2] += lines
            out[-1][3] = stamp(d)

    def close(self, d: dict) -> None:
        """The last words of the turn in hand, kept once its turn_duration record closes it."""
        if d.get("type") == "assistant":
            if text := words(d.get("message") or {}):
                self.last = (stamp(d), text)
        elif d.get("type") == "user" and mine(d):
            self.last = None
        elif d.get("type") == "system" and d.get("subtype") == "turn_duration" and self.last:
            self.closed.append(self.last)
            self.last = None


# Each transcript's turns, by path: its file's inode, how far it was read, the bytes just before that, and its Turns.
# A transcript only grows, so a grown one is read from there on. One swapped or written over is read whole again.
TURNS: dict = {}


def read_on(path: str) -> Turns:
    """A transcript's Turns, read on from where it stopped; its caller holds READING."""
    used(path)
    with open(path, "rb") as f:
        st = os.fstat(f.fileno())
        # Taken out while it is read on: one that raises midway is read whole the next time.
        inode, at, before, got = TURNS.pop(path, None) or (None, 0, b"", None)
        f.seek(max(0, at - len(before)))
        if inode != st.st_ino or at > st.st_size or f.read(len(before)) != before:
            at, before, got = 0, b"", Turns()
        f.seek(at)
        for line in f:
            try:
                d = None if line.startswith(UNREAD) else json.loads(line.decode("utf-8", "ignore"))
            except ValueError:
                if not line.endswith(b"\n"):
                    break  # half written: read again whole
                d = None
            if isinstance(d, dict):
                got.take(d)
            at, before = at + len(line), (before + line)[-registry.BEFORE:]
    TURNS[path] = (st.st_ino, at, before, got)
    return got


def turns(path: str, number: str) -> list:
    """Every turn, in order, as (speaker, time, lines, end), a prompt I took back dropped."""
    # `end` is the last record's stamp, so a turn still being written when bookmarked is read again.
    with READING:
        got = read_on(path)
        out = [[who or f"Session {number}", began_at, list(lines), end] for who, began_at, lines, end in got.out]
        waits = next((i for i, t in enumerate(got.out) if got.waits and t is got.waits[0]), None)
    if waits is not None and idle(path):
        del out[waits]
    return out


def drawn(said: list, first: int = 1) -> list:
    return [f"## {i} · {at} · {who}\n\n" + "\n\n".join(lines)
            for i, (who, at, lines, _) in enumerate(said, first)]


def copy(number: str, out: str) -> list:
    """Session NN's transcript, written whole into `out`, every turn numbered; returns its head, or []."""
    path, title = find(number)
    if not path:
        return []
    said = turns(path, number)
    head = [f"# {title}", "", f"Transcript: {path}",
            f"Turns: {len(said)}, from {said[0][1]} to {said[-1][1]}." if said else "Turns: 0.", ""]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write("\n".join(head) + "\n" + "\n\n".join(drawn(said)) + "\n")
    return head


# ---- the files a transcript wrote, for a checkup and a session's check --------

# A shell command writes a file when it redirects into it, opens it for
# writing, or names it in a command that edits in place, moves, copies or
# deletes. A script writes what its write aims at: what open() takes for
# writing, or what write_text() is called on. A variable there holds what
# last set it: its value, its loop's list, or what each call of its
# function passes it. A name may drop its leading folders, down to its own
# folder and file, since sessions often work from inside one.
SEGMENT = re.compile(r"&&|\|\||;|\||\n|['\"](?=\s*(?:sed -i|tee|mv|cp|rm|git mv|git rm)\s)")
EDITS = re.compile(r"^\s*(?:sed -i|tee|mv|cp|rm|git mv|git rm)\b")
# The edits that delete: one naming a folder deletes every file under it.
DELETES = re.compile(r"^\s*(?:rm|git rm)\s")
# A redirect's file, where no reading splits the text, and a file a script opens by its own path.
REDIRECTED = re.compile(r"(?<![-=])>>?\s*['\"]?([\w./-]+)")
LITERAL = re.compile(r"\bopen\(\s*['\"]([^'\"\n]+)['\"]\s*,\s*['\"][wa]")
# A redirect a script holds as one string: Perl's open(F, ">file").
QUOTED = re.compile(r"['\"]\+?>>?\s*([^\s'\"]+)['\"]")
# The programs running a script in another language, and what a script calls a shell by.
LANGUAGES = re.compile(r"(?:python[\d.]*|node|deno|bun|ruby|perl|osascript)$")
SHELLED = re.compile(r"system|popen|subprocess|exec(?!_module)|spawn|\$`|\.sh\b", re.I)
# The programs whose -c and -e carry words to find or print, never to run.
READS = ("grep", "egrep", "fgrep", "rg", "sed", "jq", "echo", "printf", "git", "gh")
# A write no reading here follows: beside one, a file the command also copies away still counts as written.
OTHER_WRITES = re.compile(r"\b(?:writeFile|appendFile|createWriteStream|write_bytes|shutil\.|os\.(?:rename|replace|remove|unlink))|"
                          r"--write\b|--fix\b|(?:^|[\n;&|]\s*)(?:patch|rsync|install|perl\s+-\w*i|git\s+apply)\b")
# A file nothing runs: a heredoc filling it is text.
DOCUMENTS = re.compile(r"\.(?:mdx?|txt|jsonl?|csv|html|css|ya?ml|log)$")
# A path only the run knows, or free text: a file it names anywhere counts as aimed at.
UNSURE = re.compile(r"[\s$*?{\[%\\`~]")
SCRATCH = ("/tmp/", "/private/tmp/", "/var/folders/", "/private/var/folders/")
PARTS = re.compile(r"\\[nt]|[\s'\"`;|&<>(),=]+")
SCRIPTED = re.compile(r"\bopen\(\s*([A-Za-z_][\w.]*)\s*,\s*['\"][wa]|([\w.]*(?:\([^()]*\))?)\.write_text\(")
# Where a script sets a variable: assigned, looped over, or a parameter of
# a function it defines.
SETS = (r"(?m)(?:^|;)[ \t]*(?:(?P<value>{v}[ \t]*=(?!=))|(?P<loop>for\b[^\n]*?\b{v}\b[^\n]*?\bin\b)"
        r"|def[ \t]+(?P<fn>\w+)\((?P<params>[^)\n]*\b{v}\b[^)\n]*)\))")
# A string's words, whole, or between an f-string's fields.
TEXT = (tokenize.STRING, getattr(tokenize, "FSTRING_MIDDLE", tokenize.STRING))


def statement(text: str) -> list:
    """The tokens of the Python statement `text` opens with, to its `;` or line's end, across open brackets."""
    out = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.NEWLINE or tok.string == ";":
                return out
            out.append(tok)
    except (tokenize.TokenError, SyntaxError):
        pass
    return [t for t in out if t.start[0] == 1]


def reads(toks: list) -> list:
    """The variables a statement reads: each name but a keyword or an attribute."""
    return [t.string for i, t in enumerate(toks) if t.type == tokenize.NAME
            and not keyword.iskeyword(t.string) and not (i and toks[i - 1].string == ".")]


def argument(toks: list, k: int) -> list:
    """The tokens of a call's k-th argument."""
    depth, at, out = 0, 0, []
    for t in toks:
        if t.string in (")", "]", "}"):
            depth -= 1
        if depth == 1 and t.string == ",":
            at += 1
        elif depth and at == k:
            out.append(t)
        if t.string in ("(", "[", "{"):
            depth += 1
    return out


def holds(cmd: str, var: str, at: int, steps: int = 3) -> list:
    """The strings a script's variable holds where read, `at` characters in, followed `steps` deep."""
    sets = list(re.finditer(SETS.format(v=re.escape(var)), cmd[:at])) if steps else []
    if not sets:
        return []
    got = sets[-1]
    if got.group("fn"):
        params = [p.split("=")[0].split(":")[0].strip(" *") for p in got.group("params").split(",")]
        if var not in params:
            return []
        calls = re.finditer(rf"(?<!def )(?<![\w.])({re.escape(got.group('fn'))}\()", cmd)
        found = [(c.start(1), argument(statement(cmd[c.start(1):]), params.index(var))) for c in calls]
    else:
        toks = statement(cmd[got.start("value") if got.group("value") else got.start("loop"):])
        cut = next((i for i, t in enumerate(toks) if t.string == ("=" if got.group("value") else "in")), len(toks))
        depth, end = 0, len(toks)
        for i, t in enumerate(toks if got.group("loop") else []):
            depth += (t.string in ("(", "[", "{")) - (t.string in (")", "]", "}"))
            if t.string == ":" and not depth:
                end = i  # a loop's own body is no part of what it runs over
                break
        found = [(got.start(), toks[cut + 1:end])]
    out = []
    for where, toks in found:
        out += [t.string for t in toks if t.type in TEXT]
        for name in reads(toks):
            out += holds(cmd, name, where, steps - 1)
    return out


def aimed(text: str) -> list:
    """What each write of a script aims at: each string naming it."""
    out = [m.group(1) for m in LITERAL.finditer(text)]
    for m in SCRIPTED.finditer(text):
        toks = statement(m.group(1) or m.group(2))
        out += [t.string for t in toks if t.type in TEXT]
        out += [s for name in reads(toks) for s in holds(text, name, m.start())]
    return [re.sub(r"""(?s)^\w*("{3}|'{3}|["'])(.*)\1$""", r"\2", s) for s in out]


def rough(text: str) -> tuple:
    """What a text no reading splits aims at, and deletes: each redirect's file, each part opening on an edit, whole."""
    # Where the string holding it ends, the edit ends.
    edits = [re.split(r"['\"]\s*[,)]", s)[0] for s in SEGMENT.split(text) if EDITS.match(s)]
    return ([*REDIRECTED.findall(text), *edits, *aimed(text)],
            [w.strip("'\"()") for s in edits if DELETES.match(s) for w in s.split()])


def scripted(text: str, handed: list) -> tuple:
    """What a script aims at, and deletes: a shell's edits where it calls one, and the words it is handed where it writes."""
    aims, gone = rough(text) if SHELLED.search(text) else ([*aimed(text), *QUOTED.findall(text)], [])
    return aims + (handed if "argv" in text and re.search(r"write|, *['\"][wa]", text) else []), gone


def edited(words: list) -> tuple:
    """The words naming what one simple command edits, and those it deletes."""
    name, args = os.path.basename(words[0]), words[1:]
    if name == "git" and args[:1] in (["mv"], ["rm"]):
        name, args = args[0], args[1:]
    plain = [w for w in args if not w.startswith("-")]
    if name == "rm":
        return plain, plain
    if name == "sed" and any(re.match(r"-[nErsu]*i", w) for w in args):
        # Its expression is text: the word after each -e, else the first word that is no flag.
        after = {i + 1 for i, w in enumerate(args) if re.match(r"-\w*[ef]$|--(?:expression|file)$", w)}
        given = after or any(re.match(r"-[ef]|--(?:expression|file)=", w) for w in args)
        files = [w for i, w in enumerate(args) if w and not w.startswith("-") and i not in after]
        return files if given else files[1:], []
    if name in ("cp", "mv") and plain:
        at = next((i for i, w in enumerate(args[:-1]) if w in ("-t", "--target-directory")), None)
        into = plain[-1] if at is None else args[at + 1]
        # A copy only reads what it takes. Into a folder known only as it runs, each may land on the file it names.
        lands = ["*/" + "/".join(w.split("/")[-2:]) if w.startswith(SCRATCH) else w for w in plain] \
            if UNSURE.search(into) or os.path.normpath(into).endswith(".") else []
        # A folder copied whole fills files it never names: each under its target counts, once the command names it.
        whole = [f"{into}/**"] if name == "cp" and any(re.match(r"-\w*[rRa]", w) for w in args) else []
        took = plain if name == "mv" else []
        return [into, *whole, *lands, *took, *(os.path.join(into, os.path.basename(w)) for w in plain)], []
    return plain if name == "tee" else [], []


def simple(text: str) -> tuple:
    """The simple commands a shell text runs, in order, each with the operator after it, and the texts inside them."""
    tokens, inner = shell.scan(text)
    whole = shell.Reader().text
    out, to, now = [], "", {}
    for kind, value in [*tokens, ("op", "")]:
        if kind == "redir":
            to = value
        elif kind == "in":
            now.setdefault("in", []).append(value)
        elif kind == "w":
            now.setdefault("all", []).append(value)
            now.setdefault("typed" if to == "<<<" else "into" if ">" in to else "from" if to else "words", []).append(
                whole(value, inner))
            to = ""
        else:
            words, sets = shell.core(now.get("words", []))
            out.append({"all": [], "into": [], "typed": [], "in": [], **now, "words": words, "sets": sets, "then": value,
                        "moves": now.get("words", [])[:1] == ["cd"],
                        "name": os.path.basename(words[0]) if words else ""})
            to, now = "", {}
    return out, inner


def runner(one: dict) -> tuple:
    """The shell or language a command runs, or "", and whether it runs the text it is fed: no program's file named."""
    # Past what only launches it: uv run python, gtimeout 60 bash.
    names = [os.path.basename(w) for w in one["words"]]
    at = next((i for i, n in enumerate(names) if n in (*shell.SHELLS, "source", ".") or LANGUAGES.match(n)), None)
    if at is None:
        return "", False
    first = next((w for w in one["words"][at + 1:] if w in ("-", "/dev/stdin")
                  or (not w.startswith("-") and re.search(r"/|\.\w+$", w))), "-")
    return names[at], first in ("-", "/dev/stdin")


def fed(told: list, k: int) -> tuple:
    """Who may run the text command K is fed, down its pipe: (a shell, a script's language)."""
    for one in told[k:]:
        name, reads_it = runner(one)
        kept = [w for w in [*one["into"], *(one["words"][1:] if one["name"] == "tee" else [])]
                if not re.match(r"-|\d$|/dev/", w)]
        if reads_it:
            return not LANGUAGES.match(name), bool(LANGUAGES.match(name))
        # Kept in a file that is no document, it may run later.
        if any(not DOCUMENTS.search(w) for w in kept):
            return not all(re.search(r"\.(?:py|[cm]?[jt]sx?)$", w) for w in kept), True
        # A program this reader never met may run what it is fed. One named by its file reads data.
        if not name and one["name"] not in (*READS, "cat", "tee") and not re.search(r"\.\w+$", one["name"]) and one is told[k]:
            return True, True
        if one["then"] not in ("|", "|&"):
            break
    return False, False


def astray(text: str, kind: str, body: str, feeds: list | None) -> bool:
    """Whether a text inside `text` never closed, or closed past its end: it took later commands along."""
    if kind == "sub":
        fills = re.search(r"<<-?\s*['\"]?(\w+)", body)
        return bool(body and text.endswith(body)) or bool(fills and not body.rstrip().endswith(fills[1]))
    return not kind or bool(body.strip() and text.rstrip().endswith(body.rstrip()))


def shell_aims(text: str, depth: int = 0, known: dict | None = None) -> tuple:
    """What a shell text's writes aim at, and what it deletes, past each `cd` out of the project."""
    told, inner = simple(text) if depth < 7 and "\x00" not in text else ([], [("", "", None)])
    if any(astray(text, *one) for one in inner):
        return rough(text)
    aims, gone, at, was, folds, known = [], [], ROOT, ROOT, [], dict(known or {})

    def full(word: str) -> str:
        # Only what opens a path is a folder set above: a route's own file may be named $id.
        return re.sub(r"^\$\{?(\w+)\}?(?=/|$)", lambda m: known.get(m[1]) or m[0], word)

    for k, one in enumerate(told):
        name, found = one["name"], []
        words = [at if w in (".", "./") and at != ROOT else full(w) for w in one["words"]]
        if at == ROOT or at.startswith(ROOT + os.sep):
            for kind, body, feeds in (inner[n] for n in one["in"]):
                if kind == "sub":
                    found.append(shell_aims(body, depth + 1, known))
                    continue
                by = next((j for j in range(k, -1, -1) if told[j]["all"][:len(feeds)] == feeds), k)
                a_shell, a_script = fed(told, by)
                found += [shell_aims(body, depth + 1, known)] * a_shell
                found += [scripted(body, [full(w) for w in told[by]["words"][1:]])] * a_script
            typed = [*one["typed"], *(words[1:] if name in ("echo", "printf") else [])]
            a_shell, a_script = fed(told, k) if typed else (False, False)
            # The text an option hands over to run: bash -c, python3 -c, node -e.
            given = [(w, words[i + 2:]) for i, (flag, w) in enumerate(zip(words, words[1:]))
                     if re.match(r"-\w*[ce]$|--eval$", flag)]
            if name in ("eval", "trap"):
                given = [(" ".join(words[1:]), [])]
            for body in typed:
                found += [shell_aims(body, depth + 1, known)] * a_shell + [scripted(body, [])] * a_script
            if name.endswith("awk"):
                found.append(rough(" ".join(words[1:])))
            elif name not in READS:
                by = runner(one)[0]
                found += [scripted(w, handed) for w, handed in given if not by or LANGUAGES.match(by)]
                found += [shell_aims(w.replace("\\n", "\n"), depth + 1, known) for w, _ in given if not LANGUAGES.match(by)]
            aim, dropped = edited(words) if words else ([], [])
            aim += [full(w) for w in one["into"]]
            # From a folder it moved to, a bare name is told whole.
            found.append((aim + [os.path.join(at, w) for w in aim if at != ROOT and "/" not in os.path.normpath(w)], dropped))
        for some, dropped in found:
            aims += some
            gone += dropped
        # A folder mktemp makes sits outside the project, as shell.py reads it.
        for var, value in one["sets"].items():
            made = re.match(r"\$\(\s*mktemp\b", value)
            known[var] = "/tmp/mktemp" if made else "" if "$(" in value or "`" in value else full(value)
        if one["moves"]:
            # A folder a variable names is read as the project's: no write is missed.
            to = next((w for w in words[1:] if w != "--"), "~")
            at, was = os.path.normpath(os.path.join(
                at, ROOT if "$" in to else was if to == "-" else os.path.expanduser(to))), at
        if one["then"] == "(":
            folds.append(at)
        elif one["then"] == ")" and folds:
            at = folds.pop()
    return aims, gone


def path_of(word: str) -> str:
    """A word's path from the project's root, or its end where only the folder it runs in completes it."""
    path = os.path.expanduser(word)
    return project_path(path) if path.startswith((ROOT, fix.home(ROOT, ""))) else os.path.normpath(path)


def may_be(word: str, file: str, names: list) -> bool:
    """Whether a word a write aims at may be `file`, which the command names by `names`."""
    # Free text is read path by path.
    if len(some := [w for w in PARTS.split(word) if w]) > 1:
        return any(may_be(w.rstrip(".:"), file, names) for w in some)
    if word.startswith(SCRATCH):
        return False
    if word.endswith("/**"):
        return f"{file}/".startswith(f"{path_of(word[:-3])}/")
    end = re.sub(r"^(?:\.\./)+|^/+", "", path_of(word))
    if UNSURE.search(os.path.expanduser(word)):
        # A part only the run knows may be anything; the parts around it still tell.
        shape = re.sub(r"\$\{?\w+\}?|\{[^{}]*\}|%s", "*", end)
        told = UNSURE.search(re.sub(r"[*?]", "", shape)) or fnmatch.fnmatch(f"//{file}", f"*/{shape}")
        return bool(told) and any(name in word for name in names)
    # One bare name says no folder, so it is the root's own file alone.
    return end == file or ("/" in end and file.endswith("/" + end)) or (word.startswith("..") and end.endswith("/" + file))


def shell_writes(cmd: str, files: set) -> set:
    """The files among `files` one shell command writes, moves or deletes, never one it only names or reads."""
    named = {}
    for f in files:
        parts = f.split("/")
        if names := [n for n in (f, *("/".join(parts[i:]) for i in range(1, len(parts) - 1))) if n in cmd]:
            named[f] = names
    if not named and not re.search(r"\brm\b", cmd):
        return set()
    aims, gone = shell_aims(cmd)
    if OTHER_WRITES.search(cmd):
        aims += [w for one in simple(cmd)[0] if one["name"] == "cp" for w in one["words"][1:]]
    folders = tuple(f"{path_of(w)}/" for w in gone if w)
    return {f for f in files if f.startswith(folders) or (f in named and any(may_be(w, f, named[f]) for w in aims))}


def project_path(target: str) -> str:
    """A written file's path from the project's root, a fix copy's taken as the file it lands on."""
    copy = re.match(rf"{re.escape(fix.home(ROOT, ''))}\d{{2}}{re.escape(os.sep)}(.+)", os.path.normpath(target))
    return copy.group(1) if copy else os.path.relpath(target, ROOT)


def noted(record: str) -> list:
    """Each line of RECORD, LANDED or WROTE, or [] when it cannot be read."""
    try:
        with open(os.path.join(ROOT, record)) as f:
            return [json.loads(line) for line in f if line.strip()]
    except (OSError, ValueError):
        return []


EVER = datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)


def unnamed(path: str, since: datetime.datetime, files: set) -> dict:
    """Each of `files` one transcript's landings and tools wrote after `since`, no command naming it, by its latest time."""
    session, hit = os.path.basename(path).removesuffix(".jsonl"), {}
    for one in [*(x for x in noted(LANDED) if x.get("transcript") == path),
                *({**x, "files": [x.get("file")]} for x in noted(WROTE) if x.get("session") == session)]:
        at = moment({"timestamp": one.get("at", "")})
        if at and at >= since:
            for file in files & set(one.get("files") or []):
                hit[file] = max(at, hit.get(file, at))
    return hit


def latest(path: str, since: datetime.datetime, files: set) -> dict:
    """Each of `files` one transcript wrote after `since`, by tool, shell or fix.py landing, by its latest time."""
    hit = unnamed(path, since, files)
    for d in records(path):
        at = moment(d)
        if not at or at < since:
            continue
        for b in (d.get("message") or {}).get("content") or []:
            if not isinstance(b, dict) or b.get("type") != "tool_use":
                continue
            target, some = written(b), set()
            if target and project_path(target) in files:
                some = {project_path(target)}
            elif b.get("name") == "Bash":
                some = shell_writes((b.get("input") or {}).get("command", ""), files)
            for file in some:
                hit[file] = max(at, hit.get(file, at))
    return hit


def touched(path: str, since: datetime.datetime, files: set) -> set:
    """The files among `files` one transcript wrote after `since`, by tool, shell or fix.py landing."""
    return set(latest(path, since, files))


def threads(nn: str, path: str) -> list:
    """Seat NN's transcripts: `path`, those handed to it, and each one's subagents."""
    return [one for said in [path, *handed(nn)]
            for one in [said, *glob.glob(f"{said[:-len('.jsonl')]}/subagents/*.jsonl")]]


@functools.lru_cache(maxsize=1)
def committed(root: str, head: str) -> dict:
    """Each file's last commit date up to `head`, asked of git once a run: a call for each file took seconds."""
    said = subprocess.run(["git", "log", "-c", "-z", "--no-renames", "--name-only", "--format=%x01%cI", head or "HEAD"],
                          cwd=root, capture_output=True, text=True, errors="surrogateescape").stdout
    dates, at = {}, ""
    for part in said.split("\0"):
        part = part.lstrip("\n")
        if part.startswith("\x01"):
            at, _, part = part[1:].partition("\n")
        if part:
            dates.setdefault(part, at)
    return dates


def unsaved(files: set, nn: str, rec: dict) -> set:
    """Those of `files` session NN wrote since each one's last commit: a file's older lines wait on nobody."""
    path, last, kept = rec.get("transcript") or "", {}, set()
    # Each transcript is read once: it can hold hours of work.
    for one in threads(nn, path) if os.path.isfile(path) else []:
        for file, at in latest(one, EVER, files).items():
            last[file] = max(at, last.get(file, at))
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    saved = committed(ROOT, head) if last else {}
    for file, at in last.items():
        if file not in saved or at >= datetime.datetime.fromisoformat(saved[file]):
            kept.add(file)
    return kept


def writers(files: set, first: str, held: dict | None = None, start: datetime.datetime | None = None) -> dict:
    """The session on record that wrote each of `files` after `start`, subagents included, `first`'s claim winning."""
    held = registry.entries() if held is None else held
    start = start or EVER
    whose = {}
    for nn in [first, *sorted(n for n in held if n != first)]:
        path = (held.get(nn) or {}).get("transcript") or ""
        if not os.path.isfile(path):
            continue
        # A seat handed over keeps what its earlier sessions wrote.
        for one in threads(nn, path):
            for file in touched(one, start, files):
                whose.setdefault(file, nn)
    return whose


def owned(reds: list, first: str, held: dict | None = None) -> tuple:
    """Each red, a line and its files, sorted by writer: (others' by writer, `first`'s, nobody's)."""
    named = {file for _, files in reds for file in files}
    whose = writers(named, first) if held is None else writers(named, first, held)
    theirs, mine, nobody = {}, [], []
    for line, files in reds:
        owners = {whose[file] for file in files if file in whose}
        for owner in sorted(owners - {first}):
            theirs.setdefault(owner, []).append((line, sorted(f for f in files if whose.get(f) == owner)))
        if first in owners:
            mine.append(line)
        elif not owners:
            nobody.append(line)
    return theirs, mine, nobody


def copied_from(nn: str) -> list:
    """The transcripts seat NN's handover copies were made from, oldest first, as each copy's head names."""
    import handover  # handover imports successor, which imports this
    folder, found = os.path.join(registry.folder(nn), handover.HANDOVERS), []
    for name in handover.copies(nn):
        try:
            with open(os.path.join(folder, name)) as f:
                head = f.read(2048)
        except OSError:
            continue
        if got := re.search(r"^Transcript: (.+\.jsonl)$", head, re.M):
            found.append(got.group(1))
    return found


def handed(nn: str) -> list:
    """The transcripts seat NN's handover copies were made from, still on disk, oldest first."""
    return [p for p in copied_from(nn) if os.path.isfile(p)]


# ---- the whole thread, as the transcript page draws it ------------------------

BROWSER = "mcp__playwright__browser_"
# A browser step, in words. Any other says its own name.
STEPS = {"navigate": "Opened {url}", "navigate_back": "Went back",
         "resize": "Resized the browser to {width} × {height}", "take_screenshot": "Took a screenshot",
         "console_messages": "Read the browser's console", "run_code_unsafe": "Ran a script in the browser",
         "evaluate": "Ran a script in the browser", "click": "Clicked {element}",
         "snapshot": "Read the page's structure", "close": "Closed the browser"}
# A command and an agent each take a line of their own on the page, with
# the first lines of what came back.
LOUD = ("command", "agent")
PEEK = 4
# A browser call still running after two minutes, which Claude Code moves
# to the background, as its answer says.
MOVED = re.compile(r"moved to the background as task (\w+)")
# The tools that stop a background task by hand.
STOPS = ("TaskStop", "KillShell", "KillBash")
# A server, as the command starting it reads. It runs all session long, so
# it never counts as work still running.
SERVER = re.compile(r"\bPORT=\d+|\b(?:pnpm|npm run) dev\b")
# A command waiting on other sessions. One with --all waits on its own session's helpers.
WAITS_ON = re.compile(r"\b(?:transcript|outside-ai)\.py wait\b(?![^|;&\n]* --all\b)([^|;&\n]*)")


def waits_on(command: str) -> list | None:
    """The sessions a command waits on, by number; [] when it names none, None when it is no such wait."""
    got = WAITS_ON.search(command)
    return re.findall(r"(?<!\S)\d{2}(?!\S)", got.group(1)) if got else None


# A task's notice names the call it answers, how it ended, and what it took.
TOLD = re.compile(r"<tool-use-id>([^<\s]+)</tool-use-id>")
# An agent's last notice can name only its task.
TASK = re.compile(r"<task-id>([^<\s]+)</task-id>")
ENDED = re.compile(r"<status>([^<\s]+)</status>")
USED = re.compile(r"<tool_uses>(\d+)</tool_uses>")
TOOK = re.compile(r"<duration_ms>(\d+)</duration_ms>")
RESULT = re.compile(r"<result>([\s\S]*?)</result>")
# Claude Code marks the record that starts each turn with what started it.
# These two are not me: an agent's report, and a task's notice.
WAKES = ("peer", "task_notification")
# An agent's report sits under the harness's frame, each line indented.
FOLLOWS = "The report follows:\n"
# A notice whose result only points at the report, already delivered.
POINTED = "delivered to you as a message"
# A notice from an agent waiting on background work of its own. It is not
# done: its report comes later.
INTERIM = "has not reported yet"
# The agent files a session sends by name, one per agent.
AGENTS = os.path.join(ROOT, ".claude", "agents")


def shown(path: str) -> str:
    """A path as I read it: from the project's root, when it sits inside."""
    path = str(path)
    return os.path.relpath(path, ROOT) if os.path.isabs(path) else path


def bare(url: str) -> str:
    return re.sub(r"^[a-z]+://", "", str(url))


def peek(content) -> tuple:
    """What came back, as its first lines cut short, and how many lines more."""
    text = content if isinstance(content, str) else "\n".join(
        x.get("text", "") for x in content or [] if isinstance(x, dict) and x.get("type") == "text")
    lines = text.rstrip().split("\n") if text.strip() else []
    return [line[:160] for line in lines[:PEEK]], max(0, len(lines) - PEEK)


def summary(name: str, got: dict) -> tuple:
    """One tool call as one line: its kind, and what it did."""
    if name == "Bash":
        return "command", str(got.get("description") or (str(got.get("command", "")).splitlines() or [""])[0])
    if name == "Read":
        start, many = got.get("offset"), got.get("limit")
        first = int(start or 1) if str(start or 1).isdigit() else 1
        span = (f" · lines {first}–{first + int(many) - 1}" if str(many or "").isdigit()
                else f" · from line {first}" if start else "")
        return "read", f"Read {shown(got.get('file_path', ''))}{span}"
    if name in ("Grep", "Glob"):
        where = f" in {shown(got['path'])}" if got.get("path") else ""
        return "search", f"Searched “{got.get('pattern', '')}”{where}"
    if name == "WebSearch":
        return "search", f"Searched “{got.get('query', '')}”"
    if name == "WebFetch":
        return "fetch", f"Fetched {bare(got.get('url', ''))}"
    if name == "ToolSearch":
        asked = str(got.get("query", ""))
        return "load", (f"Loaded {', '.join(asked[7:].split(','))}" if asked.startswith("select:")
                        else f"Looked for tools: {asked}")
    if name in ("Agent", "Task"):
        return "agent", str(got.get("description") or "An agent")
    if name.startswith(BROWSER):
        step = name[len(BROWSER):]
        try:
            return "browser", STEPS[step].format(**{**got, "url": bare(got.get("url", ""))})
        except (KeyError, IndexError, ValueError):
            return "browser", f"Browser: {step.replace('_', ' ')}"
    return "other", str(got.get("description") or name)


def changed(name: str, got: dict) -> tuple:
    """The file one call writes, as (verb, path, lines added, lines removed)."""
    def lines(s) -> int:
        return str(s).count("\n") + 1 if s else 0
    path = got.get("file_path") or got.get("notebook_path") or ""
    if name == "Write":
        return "wrote", path, lines(got.get("content")), 0
    if name == "MultiEdit":
        edits = [e for e in got.get("edits") or [] if isinstance(e, dict)]
        return ("edited", path, sum(lines(e.get("new_string")) for e in edits),
                sum(lines(e.get("old_string")) for e in edits))
    if name == "NotebookEdit":
        return "edited", path, lines(got.get("new_source")), 0
    return "edited", path, lines(got.get("new_string")), lines(got.get("old_string"))


def went_in(name: str, got: dict) -> str:
    """What one call was handed, as I would read it."""
    if name == "Bash":
        return str(got.get("command", ""))
    if name == "Read":
        return str(got.get("file_path", ""))
    if name in ("WebSearch", "ToolSearch"):
        return str(got.get("query", ""))
    if name == "WebFetch":
        return f"{got.get('url', '')}\n\n{got.get('prompt', '')}".strip()
    if name in ("Agent", "Task"):
        return str(got.get("prompt", ""))
    for k in ("code", "function", "url"):
        if name.startswith(BROWSER) and isinstance(got.get(k), str):
            return got[k]
    return json.dumps(got, ensure_ascii=False)


def images(d: dict) -> list:
    """Every picture one record carries, in order: mine, or one a call brought back."""
    content = (d.get("message") or {}).get("content")
    out = []
    for b in content if isinstance(content, list) else []:
        if not isinstance(b, dict):
            continue
        inner = b.get("content") if b.get("type") == "tool_result" else [b]
        out += [x["source"] for x in inner if isinstance(inner, list) and isinstance(x, dict)
                and x.get("type") == "image" and isinstance(x.get("source"), dict)]
    return out


def dimensions(source: dict) -> tuple:
    """A picture's width and height, read from its first bytes, or (0, 0)."""
    try:
        head = base64.b64decode(str(source.get("data", ""))[:87384])
    except ValueError:
        return 0, 0
    if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) >= 24:
        return struct.unpack(">II", head[16:24])
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", head[6:10])
    i = 2 if head[:2] == b"\xff\xd8" else len(head)
    while i + 9 < len(head):
        if head[i] != 0xFF:
            i += 1
            continue
        mark = head[i + 1]
        if mark in (0xD8, 0x01, 0xFF) or 0xD0 <= mark <= 0xD7:
            i += 1 if mark == 0xFF else 2
            continue
        if 0xC0 <= mark <= 0xCF and mark not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", head[i + 5:i + 9])
            return w, h
        i += 2 + struct.unpack(">H", head[i + 2:i + 4])[0]
    return 0, 0


def queued(queue: list, op, content) -> None:
    """One queue-operation record's move of what waits typed, made on `queue`."""
    if op == "enqueue":
        queue.append(content if isinstance(content, str) else "")
    elif op == "dequeue":
        queue[:1] = []
    elif op == "remove":
        i = queue.index(content) if content in queue else 0
        queue[i:i + 1] = []
    elif op == "popAll":
        queue.clear()


class Thread:
    """One transcript, read as the transcript page draws it, numbered as turns() numbers it."""

    def __init__(self):
        self.turns, self.calls, self.queue, self.tasks, self.agents = [], {}, [], {}, []
        # My newest prompt nothing has answered yet, and its record's parent.
        self.waits = None
        # Which records belong to a keep-warm exchange, never shown.
        self.warmth = Warmth()

    def hidden(self, turn: dict, idle: bool) -> bool:
        """A prompt of mine the pane no longer shows; its place stays, so later turns keep their index."""
        return bool(turn.get("back")) or (idle and self.waits is not None and turn is self.waits[0])

    def numbered(self, idle: bool) -> list:
        """Each turn shown, as (index, turn, its number), 0 for one the copy never counts."""
        out, n, last = [], 0, 0
        for i, t in enumerate(self.turns):
            if self.hidden(t, idle):
                continue
            if t.get("cont") and last:
                shown = last
            else:
                n += 1 if t["counted"] else 0
                shown = n if t["counted"] else 0
            if t["who"] == "session":
                last = shown
            out.append((i, t, shown))
        return out

    def carried(self) -> bool:
        """Whether the session's next turn carries on its last, every turn of mine since uncounted."""
        for t in reversed(self.turns):
            if t["who"] == "session":
                return True
            if t["counted"] and not t.get("back"):
                return False
        return False

    def take(self, d: dict, at: int) -> None:
        if self.warmth.drops(d):
            return
        if self.waits and (got := settles(d, self.waits[1])):
            self.waits[0]["back"] = got == "back"
            self.waits = None
        kind = d.get("type")
        if kind == "queue-operation":
            self.queued(d.get("operation"), d.get("content"))
            self.notice(d.get("content"))
            return
        if kind == "attachment":
            got = d.get("attachment") or {}
            self.notice(got.get("prompt"))
            # An agent's report, read while the session worked.
            if (got.get("origin") or {}).get("kind") == "peer":
                self.woke(d, at, got.get("prompt"), got["origin"], "arrived")
        if kind == "system" and d.get("subtype") == "local_command":
            self.ran(d)
            return
        if kind == "user" and self.shell(d):
            return
        if held(d):
            turn = self.turns[-1] if self.turns and self.turns[-1]["who"] == "session" else {"steps": []}
            steps = turn["steps"]
            while steps and steps[-1]["k"] == "text":
                steps.pop()
            return
        said = mine(d) if kind in ("user", "attachment") else ""
        if said:
            sender = REPORT.match(said)
            pics = [(at, k, *dimensions(s)) for k, s in enumerate(images(d))]
            self.turns.append({"who": "you", "at": clock(d), "text": said, "pics": pics,
                               "from": sender.group(1) if sender else "", "counted": True,
                               "mid": kind == "attachment"})
            if kind == "user" and d.get("uuid"):
                self.waits = (self.turns[-1], d.get("parentUuid"))
            return
        if kind == "user":
            content = (d.get("message") or {}).get("content")
            self.notice(content)
            if d.get("turnOrigin") in WAKES:
                self.woke(d, at, content, d.get("origin") or {})
            for b in content if isinstance(content, list) else []:
                step = self.calls.get(b.get("tool_use_id")) if isinstance(b, dict) else None
                if step is not None:
                    step.update(out=at, err=bool(b.get("is_error")), pics=len(images(
                        {"message": {"content": [b]}})))
                    if step.get("tool") in LOUD:
                        sent = d.get("toolUseResult") if isinstance(d.get("toolUseResult"), dict) else {}
                        step.update(peek=peek(b.get("content")),
                                    bg=bool(sent.get("isAsync") or sent.get("backgroundTaskId")))
                        task = sent.get("agentId") or sent.get("backgroundTaskId")
                        if task:
                            self.tasks[str(task)] = step
                    elif step.get("tool") == "browser" and (moved := MOVED.search(str(b.get("content")))):
                        step.update(bg=True)
                        self.tasks[moved.group(1)] = step
                    if step.get("bg"):
                        step.update(began=moment(d))
                    self.last(d)
            return
        if kind != "assistant":
            return
        for b in (d.get("message") or {}).get("content") or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text" and b.get("text", "").strip():
                self.add(d, {"k": "text", "t": b["text"].strip()}, True)
            elif b.get("type") == "tool_use":
                name, got, uid = b.get("name", ""), b.get("input") or {}, b.get("id", "")
                # A task stopped by hand sends no notice. Its stop ends it.
                stopped = self.tasks.get(str(got.get("task_id") or got.get("shell_id") or ""))
                if name in STOPS and stopped is not None and not stopped["done"]:
                    stopped["done"] = "killed"
                if name == "Skill":
                    step = {"k": "skill", "name": str(got.get("skill", "")), "args": str(got.get("args", ""))}
                elif name in WRITERS:
                    verb, path, add, cut = changed(name, got)
                    step = {"k": "file", "verb": verb, "path": shown(path), "add": add, "del": cut}
                else:
                    tool, say = summary(name, got)
                    step = {"k": "call", "tool": tool, "say": say,
                            "server": name == "Bash" and bool(SERVER.search(str(got.get("command", "")))),
                            "waits": waits_on(str(got.get("command", ""))) if name == "Bash" else None}
                if name in ("Agent", "Task"):
                    # What its call names, and what its session itself runs on.
                    step.update(asked={k: str(got.get(k) or "") for k in ("model", "effort", "subagent_type")},
                                own=(str((d.get("message") or {}).get("model") or ""), str(d.get("effort") or "")))
                    self.agents.append(step)
                step.update(id=uid, use=at, out=-1, err=False, pics=0, peek=None, bg=False, done="")
                self.calls[uid] = step
                self.add(d, step, step["k"] != "call")

    def ran(self, d: dict) -> None:
        """One of Claude Code's own commands: an uncounted turn of mine, its answer beneath, colours stripped."""
        text = str(d.get("content") or "")
        typed = TYPED.search(text)
        if typed:
            args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
            self.turns.append({"who": "you", "at": clock(d), "pics": [], "from": "", "counted": False, "out": "",
                               "text": f"{typed.group(1)} {(args.group(1) if args else '').strip()}".strip()})
        elif (out := OUT.search(text)) and self.turns and self.turns[-1]["who"] == "you":
            said = ANSI.sub("", out.group(1)).strip()
            self.turns[-1]["out"] = f"{self.turns[-1].get('out', '')}\n{said}".strip()

    def shell(self, d: dict) -> bool:
        """A line I typed after !: an uncounted turn of mine, what the shell printed beneath."""
        text = texts(d.get("message") or {}).strip()
        if typed := BASH_IN.fullmatch(text):
            self.turns.append({"who": "you", "at": clock(d), "pics": [], "from": "", "counted": False, "out": "",
                               "text": f"! {typed.group(1).strip()}", "shell": True})
            return True
        if not text.startswith("<bash-std"):
            return False
        said = "\n".join(s for s in (ANSI.sub("", m).strip() for m in BASH_OUT.findall(text)) if s)
        if said and self.turns and self.turns[-1]["who"] == "you":
            self.turns[-1]["out"] = f"{self.turns[-1].get('out', '')}\n{said}".strip()
        return True

    def add(self, d: dict, step: dict, counted: bool) -> None:
        if not self.turns or self.turns[-1]["who"] != "session":
            self.turns.append({"who": "session", "at": clock(d), "start": moment(d), "end": moment(d),
                               "steps": [], "counted": False, "cont": self.carried()})
        turn = self.turns[-1]
        turn["steps"].append(step)
        turn["counted"] = turn["counted"] or counted
        self.last(d)

    def last(self, d: dict) -> None:
        """The session's turn ran at least until this record."""
        if self.turns and self.turns[-1]["who"] == "session" and moment(d):
            self.turns[-1]["end"] = moment(d)

    def queued(self, op, content) -> None:
        queued(self.queue, op, content)

    def notice(self, text) -> None:
        """A task's notice: the background call it names ended, how, and for an agent its steps and time."""
        if not isinstance(text, str) or not text.lstrip().startswith(NOTICES[0]):
            return
        found, task = TOLD.search(text), TASK.search(text)
        step = self.calls.get(found.group(1)) if found else self.tasks.get(task.group(1)) if task else None
        if step is None or INTERIM in text:
            return
        how, used, took = ENDED.search(text), USED.search(text), TOOK.search(text)
        step.update(done=how.group(1) if how else "completed", used=int(used.group(1)) if used else 0,
                    took=int(took.group(1)) / 1000 if took else 0)

    def woke(self, d: dict, at: int, content, origin: dict, k: str = "wake") -> None:
        """A wake: an agent's report or a task's notice started the next turn, or, `k` "arrived", none."""
        text = content if isinstance(content, str) else ""
        if origin.get("kind") == "peer":
            call = self.tasks.get(str(origin.get("senderTaskId") or origin.get("from") or ""))
            how, has = ("report" if origin.get("handback") else "message"), bool(origin.get("body"))
            if call is not None and how == "report" and not call["done"]:
                call["done"] = "completed"
        else:
            told, task, result = TOLD.search(text), TASK.search(text), RESULT.search(text)
            call = self.calls.get(told.group(1)) if told else self.tasks.get(task.group(1)) if task else None
            words = result.group(1) if result else ""
            has = bool(words.strip()) and POINTED not in words and INTERIM not in words
            how = "waiting" if INTERIM in words else "report" if has else "ended"
        step = {"k": k, "id": f"w{at}", "how": how, "call": call, "has": has,
                "name": str(origin.get("name") or ""), "use": at, "at": clock(d)}
        self.calls[step["id"]] = step
        self.add(d, step, False)

    def running(self, since) -> list:
        """Every call sent to the background since `since`, its process's start, not ended, servers aside."""
        return [s for s in self.calls.values()
                if s["k"] == "call" and s["bg"] and not s["done"] and not s.get("server")
                and s.get("began") and s["began"] >= since]

    def waiting(self) -> list:
        """My lines typed while it worked, that it has not read yet."""
        said = [mine({"type": "user", "message": {"content": q}}) for q in self.queue if q]
        return [s for s in said if s and not s.startswith(NOTICES)]


# Each transcript read so far, by path: how far into it, and what it held;
# and when each was last used, by thread() or read_on(). A big transcript's thread takes a few
# megabytes, so one not used in ten minutes is forgotten, its tail with
# it: a stopped session's, or a page long closed.
THREADS: dict = {}
LAST_USED: dict = {}
FORGOTTEN = 10 * 60
# One reader at a time. Two reading one transcript at once, a draw and the
# buzz, would each take the same new lines, and its thread would hold every
# turn twice from then on.
READING = threading.Lock()
# Claude Code's api-request records, and their -blob and -shape kin: most of
# a transcript's bytes, and nothing here reads one, so none is decoded.
UNREAD = b'{"type":"api-request'


def used(path: str) -> None:
    """A transcript is read now, and each one not read in ten minutes is forgotten."""
    now = time.time()
    for old in [p for p, at in LAST_USED.items() if now - at > FORGOTTEN and p != path]:
        for kept in (LAST_USED, THREADS, TURNS, registry.TAILS, UNWARMED):
            kept.pop(old, None)
    LAST_USED[path] = now


def thread(path: str) -> Thread:
    """A transcript's whole thread, read again only from where it stopped, forgotten after ten idle minutes."""
    with READING:
        used(path)
        try:
            size = os.path.getsize(path)
        except OSError:
            return Thread()
        at, got = THREADS.get(path, (0, None))
        if got is None or size < at:
            at, got = 0, Thread()
        # Line by line, so a big transcript never sits in memory whole. A
        # line half written waits for the next read. One that raises is
        # logged and passed, never taken again.
        with open(path, "rb") as f:
            f.seek(at)
            for line in f:
                if not line.endswith(b"\n"):
                    break
                if not line.startswith(UNREAD):
                    try:
                        d = json.loads(line)
                    except ValueError:
                        d = None
                    if isinstance(d, dict):
                        try:
                            got.take(d, at)
                        except Exception:
                            traceback.print_exc()
                at += len(line)
        THREADS[path] = (at, got)
        for step in got.agents:
            ran_on(path, step)
        return got


# ---- the model and effort each agent ran on -------------------------------------

# An agent file's head, between two --- lines, and the two lines read there.
FRONT = re.compile(r"\A---\n(.*?)\n---", re.S)
FIELD = re.compile(r"""^(model|effort):[ \t]*["']?([^\s"']+)["']?[ \t]*$""", re.M)
# Each agent file read, by path: when it was written, and what it fixes.
FRONTS: dict = {}
# Each session's agents' own transcripts, by the call that sent each, and
# when their folder last changed.
SENT: dict = {}


def fixed(kind: str) -> dict:
    """The model and effort agent file `kind` fixes in its head, each only when named; "inherit" names none."""
    path = os.path.join(AGENTS, f"{kind}.md")
    try:
        at = os.path.getmtime(path) if re.fullmatch(r"[\w-]+", kind) else None
    except OSError:
        at = None
    if at is None:
        return {}
    if FRONTS.get(path, (None,))[0] != at:
        try:
            with open(path, errors="ignore") as f:
                head = FRONT.match(f.read())
        except OSError:
            return {}
        got = {k: v for k, v in FIELD.findall(head.group(1) if head else "") if v != "inherit"}
        FRONTS[path] = (at, got)
    return FRONTS[path][1]


def sent_from(path: str) -> dict:
    """Each agent's own transcript, by the call that sent it, as its meta file names it."""
    folder = os.path.join(path.removesuffix(".jsonl"), "subagents")
    try:
        at = os.path.getmtime(folder)
    except OSError:
        return {}
    if SENT.get(folder, (None,))[0] != at:
        found = {}
        for meta in glob.glob(os.path.join(folder, "agent-*.meta.json")):
            try:
                with open(meta) as f:
                    uid = json.load(f).get("toolUseId")
            except (OSError, ValueError, AttributeError):
                continue
            if uid:
                found[uid] = meta.removesuffix(".meta.json") + ".jsonl"
        SENT[folder] = (at, found)
    return SENT[folder][1]


def first_answer(path: str) -> tuple:
    """The model and effort an agent's transcript records on its first answer, or ("", "")."""
    try:
        with open(path, "rb") as f:
            for line in f:
                if not line.endswith(b"\n") or line.startswith(UNREAD) or b'"assistant"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                model = str((d.get("message") or {}).get("model") or "") if isinstance(d, dict) else ""
                if d.get("type") == "assistant" and model and not model.startswith("<"):
                    return model, str(d.get("effort") or "")
    except OSError:
        pass
    return "", ""


def ran_on(path: str, step: dict) -> None:
    """An agent's model and effort, as `ran`: its transcript's once it answers, else its call's, file's or session's."""
    # A model named with no effort leaves the effort unknown: Claude Code picks that model's own.
    if step.get("known"):
        return
    own = sent_from(path).get(step["id"])
    model, effort = first_answer(own) if own else ("", "")
    if model:
        step.update(ran=(model, effort), known=True)
        return
    asked = step["asked"]
    file = fixed(asked["subagent_type"])
    model = asked["model"] or file.get("model", "")
    effort = asked["effort"] or file.get("effort", "") or ("" if model else step["own"][1])
    step["ran"] = (model or step["own"][0], effort)


def awaited(path: str, th: Thread) -> list:
    """The files whose write tells what an unknown agent ran on: its transcript, else its meta file's folder."""
    # Heard there, since an idle session writes nothing while its agent works.
    sent, folder = sent_from(path), os.path.join(path.removesuffix(".jsonl"), "subagents")
    return list(dict.fromkeys(sent.get(s["id"]) or folder for s in th.agents if not s.get("known")))


def record(path: str, at: int) -> dict:
    """The record starting `at` bytes into a transcript."""
    try:
        with open(path, "rb") as f:
            f.seek(at)
            d = json.loads(f.readline())
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def call_of(path: str, step: dict) -> tuple:
    """A call's whole: (its tool's name, what it was handed, what came back, None while it runs)."""
    use = next((b for b in (record(path, step["use"]).get("message") or {}).get("content") or []
                if isinstance(b, dict) and b.get("id") == step["id"]), {})
    back = None
    if step["out"] >= 0:
        for b in (record(path, step["out"]).get("message") or {}).get("content") or []:
            if isinstance(b, dict) and b.get("tool_use_id") == step["id"]:
                content = b.get("content")
                back = content if isinstance(content, str) else "\n".join(
                    x.get("text", "") for x in content or [] if isinstance(x, dict) and x.get("type") == "text")
    return use.get("name", ""), use.get("input") or {}, back


def brought(path: str, step: dict) -> str:
    """The words a wake brought, an agent's report unframed or a notice's result, or ""."""
    d = record(path, step["use"])
    body = str((d.get("origin") or (d.get("attachment") or {}).get("origin") or {}).get("body") or "")
    if body:
        _, frame, report = body.partition(FOLLOWS)
        return textwrap.dedent(report).strip() if frame else body.strip()
    found = RESULT.search(texts(d.get("message") or {}))
    return found.group(1).strip() if found else ""
