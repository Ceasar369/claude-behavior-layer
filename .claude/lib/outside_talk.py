"""outside_talk.py — a Codex, Grok or Gemini session's conversation, kept as a transcript lib/transcripts.py reads."""
# Each AI keeps its own: Codex and Gemini one file of lines a conversation, Grok one small database a session.
# path() turns each new line into the records Claude Code writes, in ais.RUNS/<session id>.jsonl.
# 1100 and every session's reading tool call it at once: a lock lets one process add at a time, and the place
# read to is kept beside the file, so each adds only what none added before.

import base64
import contextlib
import datetime
import fcntl
import glob
import json
import mimetypes
import os
import re
import sqlite3
import threading
import time

import ais
import registry
import transcripts

GROK, GEMINI = os.path.expanduser("~/.grok/agent-host/sessions"), os.path.expanduser("~/.gemini")
# One reader at a time: two would each add the same new lines. The file lock holds other processes; this, threads.
READING = threading.Lock()


# ---- the records Claude Code writes ---------------------------------------------

def said(at: str, text: str, pictures: list = ()) -> dict:
    return {"type": "user", "timestamp": at, "message": {"content": [{"type": "text", "text": text}, *pictures]}}


def answered(at: str, text: str) -> dict:
    return {"type": "assistant", "timestamp": at, "message": {"content": [{"type": "text", "text": text}]}}


def called(at: str, uid: str, name: str, got: dict) -> dict:
    return {"type": "assistant", "timestamp": at, "message": {"content": [
        {"type": "tool_use", "id": uid, "name": name, "input": got}]}}


def returned(at: str, uid: str, text: str, bad: bool = False, **sent) -> dict:
    """What a call brought back. Sent to the background, `sent` names its helper, agentId, or its task, backgroundTaskId."""
    return {"type": "user", "timestamp": at, "message": {"content": [
        {"type": "tool_result", "tool_use_id": uid, "content": text, "is_error": bad}]},
            **({"toolUseResult": {"isAsync": True, **sent}} if sent else {})}


def hooked(at: str, why: str) -> dict:
    """A stop hook held the answer before this: lib/transcripts.py's held()."""
    return {**said(at, f"{transcripts.HELD}\n{why}"), "isMeta": True}


def ended(at: str, task: str, how: str, words: str = "", working: bool = True) -> dict:
    """A helper or a background command ended, `how`. Not working, the session wakes on it."""
    told = (f"<task-notification>\n<task-id>{task}</task-id>\n<status>{how}</status>\n<result>{words}</result>\n"
            "</task-notification>")
    if working:
        return {"type": "attachment", "timestamp": at, "attachment": {"type": "notice", "prompt": told}}
    return {"type": "user", "timestamp": at, "turnOrigin": "task_notification", "origin": {"kind": "task-notification"},
            "message": {"content": told}}


def reported(at: str, helper: str, words: str, working: bool) -> dict:
    """A helper's report, read while the session worked, or waking it."""
    origin = {"kind": "peer", "handback": True, "senderTaskId": helper, "body": words}
    if working:
        return {"type": "attachment", "timestamp": at, "attachment": {"type": "report", "prompt": "", "origin": origin}}
    return {"type": "user", "timestamp": at, "turnOrigin": "peer", "origin": origin, "message": {"content": ""}}


def added(path: str, at: int) -> tuple:
    """Each whole line a file gained past `at`, read, and where its next one starts."""
    out = []
    with open(path, "rb") as f:
        f.seek(at)
        for line in f:
            if not line.endswith(b"\n"):
                break
            at += len(line)
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out, at


def picture(part: dict) -> list:
    """A picture I gave, pasted whole or named by its file. One gone from this Mac is left out."""
    if found := re.match(r"data:([\w/+.-]+);base64,(.*)", str(part.get("image_url") or ""), re.S):
        kind, data = found.groups()
    else:
        try:
            with open(str(part.get("path") or ""), "rb") as f:
                data = base64.b64encode(f.read()).decode()
        except OSError:
            return []
        kind = mimetypes.guess_type(part["path"])[0] or "image/png"
    return [{"type": "image", "source": {"type": "base64", "media_type": kind, "data": data}}]


# ---- Codex ------------------------------------------------------------------------

# The tokens Codex leaves out of its context's count, its own opening words.
OPENING = 12_000


def codex_file(sessions: str, since: float, words: str) -> str:
    """The conversation a Codex seat opened at `since` writes, under its account's `sessions`; "" before its first line."""
    # Its first message, `words`, says which file is its. One I typed open has none.
    held = json.dumps(words, ensure_ascii=False)[1:-1].encode()
    days = dict.fromkeys(time.strftime("%Y/%m/%d", time.localtime(t)) for t in (since, time.time()))
    made = [f for day in days for f in glob.glob(os.path.join(sessions, day, "rollout-*.jsonl"))
            if registry.born(f) >= since]
    for path in sorted(made, key=registry.born):
        with open(path, "rb") as f:
            got = f.read()
        if held in got if words else registry.OPENS.encode() not in got:
            return path
    return ""


def sides(diff: str) -> tuple:
    """A change's lines taken out, and its lines put in."""
    lines = [line for line in diff.splitlines() if not line.startswith("@@")]
    return tuple("\n".join(line[1:] for line in lines if line.startswith(mark)) for mark in "-+")


def codex_step(item: dict) -> list:
    """What one Codex step did, as [(its id, tool, what went in, what came back, whether it failed)]."""
    kind, uid = item.get("type"), str(item.get("id", ""))
    if kind == "CommandExecution":
        return [(uid, "Bash", {"command": (item.get("command") or [""])[-1]}, item.get("aggregated_output") or "",
                 item.get("exit_code") not in (0, None))]
    if kind == "FileChange":
        out = []
        for k, (path, change) in enumerate((item.get("changes") or {}).items()):
            if change.get("type") == "add":
                name, got = "Write", {"file_path": path, "content": change.get("content", "")}
            else:
                old, new = sides(change.get("unified_diff") or "") if change.get("type") == "update" else (
                    change.get("content", ""), "")
                name, got = "Edit", {"file_path": path, "old_string": old, "new_string": new}
            out.append((f"{uid}-{k}", name, got, item.get("stderr") or item.get("stdout") or "",
                        item.get("status") != "completed"))
        return out
    if kind == "McpToolCall":
        result = item.get("result") or {}
        back = "\n".join(p.get("text", "") for p in result.get("content") or [] if isinstance(p, dict))
        return [(uid, f"mcp__{item.get('server')}__{item.get('tool')}", item.get("arguments") or {}, back,
                 item.get("status") != "completed")]
    if kind == "Extension" and item.get("kind") == "web.search":
        back = "\n".join(f"{r.get('title', '')} · {r.get('url', '')}" for r in item.get("results") or [])
        return [(uid, "WebSearch", {"query": item.get("query", "")}, back, False)]
    if kind == "ImageView":
        return [(uid, "Read", {"file_path": str(item.get("path", "")).removeprefix("file://")}, "A picture.", False)]
    return []


def codex_records(d: dict) -> list:
    """One line of Codex's file, as the records Claude Code would have written."""
    got, at = d.get("payload") or {}, d.get("timestamp", "")
    # What cut its turn short, as a week used up.
    if got.get("type") == "task_complete" and (error := got.get("error")):
        return [answered(at, str(error.get("message") or "It ended on an error."))]
    if d.get("type") != "event_msg" or got.get("type") != "item_completed":
        return []
    item = got.get("item") or {}
    kind, parts = item.get("type"), item.get("content") or []
    text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)) if isinstance(parts, list) else ""
    if kind == "UserMessage":
        return [said(at, text, [x for p in parts if p.get("type") in ("image", "local_image") for x in picture(p)])]
    if kind == "AgentMessage":
        return [answered(at, text)]
    if kind == "HookPrompt":
        return [hooked(at, "\n".join(p.get("text", "") for p in item.get("fragments") or []))]
    if kind == "SubAgentActivity":
        helper = str(item.get("agent_thread_id", ""))
        if item.get("kind") == "completed":
            return [ended(at, helper, "completed")]
        if item.get("kind") != "started":
            return []
        uid = str(item.get("id", ""))
        return [called(at, uid, "Agent", {"description": str(item.get("agent_path", "")).rsplit("/", 1)[-1],
                                          "model": item.get("model"), "effort": item.get("reasoning_effort")}),
                returned(at, uid, "Started", agentId=helper)]
    began = got.get("started_at_ms")
    start = datetime.datetime.fromtimestamp(began / 1000, datetime.timezone.utc).isoformat() if began else at
    return [r for uid, name, went, back, bad in codex_step(item)
            for r in (called(start, uid, name, went), returned(at, uid, back, bad))]


class Codex:
    # What a reader learned, kept between calls and processes.
    KEEP = ("file", "at", "model", "effort", "used", "five")

    def __init__(self, rec: dict, run: dict):
        self.sessions = os.path.join(ais.folder(rec["ai"]), "sessions")
        self.since = run["startedAt"] / 1000
        try:
            with open(os.path.join(registry.folder(rec["number"]), registry.FIRST), encoding="utf-8") as f:
                self.words = f.read().strip()
        except OSError:
            self.words = ""
        self.file, self.at = "", 0
        self.model, self.effort, self.used, self.five = "", "", None, None

    def note(self, d: dict) -> None:
        """The model and effort it runs on, and how full its context is, in percent, as its own foot counts it."""
        got = d.get("payload") or {}
        if d.get("type") == "turn_context":
            self.model, self.effort = got.get("model") or "", got.get("effort") or ""
        elif got.get("type") == "token_count" and (info := got.get("info")):
            room = (info.get("model_context_window") or 0) - OPENING
            held = (info.get("last_token_usage") or {}).get("total_tokens", 0) - OPENING
            self.used = max(0, 100 * held / room) if room > 0 else None

    def sources(self) -> list:
        day = os.path.join(self.sessions, time.strftime("%Y/%m/%d"))
        return [self.file] if self.file else [self.sessions, os.path.dirname(day), day, *glob.glob(f"{day}/rollout-*.jsonl")]

    def more(self) -> list:
        self.file = self.file or codex_file(self.sessions, self.since, self.words)
        out = []
        if self.file:
            new, self.at = added(self.file, self.at)
            for d in new:
                self.note(d)
                out += codex_records(d)
        return out


# ---- Grok -------------------------------------------------------------------------

ASKED = re.compile(r"<user_query>\s*(.*?)\s*</user_query>", re.S)
# The time Grok writes over my message: Saturday, Dec 12, 2026, 8:55 PM (UTC-5).
WHEN = re.compile(r"<timestamp>\w+, (\w{3})\w* (\d+), (\d+), (\d+):(\d+) ([AP]M) \(UTC([+-]\d+)(?::(\d+))?\)")
MONTHS = "JanFebMarAprMayJunJulAugSepOctNovDec"
# Each of Grok's tools with one of Claude Code's: its name, and its words' own.
TOOLS = {"Shell": ("Bash", {}), "Read": ("Read", {"path": "file_path"}), "Grep": ("Grep", {}),
         "Glob": ("Glob", {"glob_pattern": "pattern", "target_directory": "path"}),
         "StrReplace": ("Edit", {"path": "file_path"}), "Write": ("Write", {"path": "file_path", "contents": "content"}),
         "WebSearch": ("WebSearch", {"search_term": "query"}), "WebFetch": ("WebFetch", {})}


def grok_time(text: str) -> str:
    m = WHEN.search(text)
    if not m:
        return ""
    month, day, year, hour, minute, half, off, more = m.groups()
    ahead = datetime.timedelta(hours=abs(int(off)), minutes=int(more or 0)) * (-1 if off[0] == "-" else 1)
    return datetime.datetime(int(year), MONTHS.index(month) // 3 + 1, int(day), int(hour) % 12 + 12 * (half == "PM"),
                             int(minute), tzinfo=datetime.timezone(ahead)).isoformat()


class Grok:
    """Grok dates my messages alone: its own words and steps wear the time of the message they answer."""
    KEEP = ("row", "seen", "when")

    def __init__(self, rec: dict, run: dict):
        self.file = os.path.join(GROK, rec["session_id"], "session.sqlite")
        self.row, self.seen, self.when = 0, set(), ""
        # It tells neither its effort nor how full its context is.
        self.model, self.effort, self.used, self.five = ais.ONE["grok"][0], "", None, None

    def sources(self) -> list:
        return [os.path.dirname(self.file), self.file, f"{self.file}-wal"]

    def more(self) -> list:
        if not os.path.exists(self.file):
            return []
        db = sqlite3.connect(f"file:{self.file}?mode=ro", uri=True, timeout=1)
        try:
            rows = db.execute("SELECT rowid, key, value FROM cursorDiskKV WHERE rowid > ? ORDER BY rowid",
                              (self.row,)).fetchall()
        except sqlite3.Error:
            return []  # locked, or not made yet: the next read takes it
        finally:
            db.close()
        out = []
        for self.row, key, value in rows:
            # A piece written again keeps its name, and was read.
            if key in self.seen:
                continue
            self.seen.add(key)
            try:
                d = json.loads(value)
            except (ValueError, TypeError):
                continue
            if isinstance(d, dict):
                out += self.records(d)
        return out

    def records(self, d: dict) -> list:
        role, parts = d.get("role"), d.get("content")
        parts = parts if isinstance(parts, list) else [{"type": "text", "text": str(parts or "")}]
        if role == "user":
            text = "\n".join(p.get("text", "") for p in parts)
            asked = ASKED.findall(text)
            self.when = grok_time(text) or self.when
            # A stop hook's words arrive as if I had typed them.
            if asked and asked[0].startswith(transcripts.HELD):
                return [hooked(self.when, asked[0].removeprefix(transcripts.HELD).strip())]
            return [said(self.when, "\n\n".join(asked))] if asked else []
        out = []
        for p in parts if role in ("assistant", "tool") else []:
            uid = re.sub(r"[^\w-]", "-", str(p.get("toolCallId", "")))
            if p.get("type") == "text" and p.get("text", "").strip():
                out.append(answered(self.when, p["text"]))
            elif p.get("type") == "tool-call":
                name, got = p.get("toolName", ""), p.get("args") if isinstance(p.get("args"), dict) else {}
                if name == "CallDynamicTool":
                    name, got = str(got.get("toolName", "")), got.get("arguments") or {}
                name, words = TOOLS.get(name, (name, {}))
                out.append(called(self.when, uid, name, {words.get(k, k): v for k, v in got.items()}))
            elif p.get("type") == "tool-result":
                back = p.get("result")
                back = back if isinstance(back, str) else json.dumps(back, ensure_ascii=False)
                code = re.match(r"exit: (\d+)\n?", back)
                out.append(returned(self.when, uid, back[code.end():] if code else back, bool(code and code.group(1) != "0")))
        return out


# ---- Gemini -----------------------------------------------------------------------

WANTED = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.S)
# What opens each answer of Gemini's, before its words.
STAMPED = re.compile(r"\A(?:(?:Created|Completed) At: .*\n)+")
# What Gemini is told mid-work: a stop hook's words, a helper's message, a background command's end.
STOPPED = "Stop hook blocked termination:"
MESSAGE = re.compile(r"\[Message\] timestamp=\S+ sender=(\S+) priority=\S+ content=(.*)", re.S)
TASK_ENDED = re.compile(r'Task id "([^"]+)" (finished|was canceled)[^\n]*\n(.*)', re.S)
# A call sent to the background: a helper's own conversation, or a command's task.
HELPER, TASK = re.compile(r'"conversationId":\s*"([^"]+)"'), re.compile(r"background task with task id: (\S+)")
# What stands before a command's own output.
EXITED = re.compile(r"\A(?:The tool's output was truncated.*?\n)?Command exited with code \d+\.\n+"
                    r"(?:No output from the command\.|(?:.*?\n)??Command output:\n)", re.S)
# Each of Gemini's tools with one of Claude Code's: its name, and its words' own.
GEMINI_TOOLS ={"run_command": ("Bash", {"CommandLine": "command", "toolSummary": "description"}),
                "read_file": ("Read", {"Path": "file_path"}), "write_file": ("Write", {"Path": "file_path", "Content": "content"}),
                "edit_file": ("Edit", {"Path": "file_path", "Target": "old_string", "Replacement": "new_string"}),
                "search_web": ("WebSearch", {}),
                "invoke_subagent": ("Agent", {"Role": "description", "Prompt": "prompt", "Model": "model"})}


def plain(value):
    """One word Gemini hands a tool: it writes each as JSON, in quotes of its own."""
    try:
        return json.loads(value) if isinstance(value, str) else value
    except ValueError:
        return value


def gemini_call(tool: str, args: dict) -> tuple:
    """One call of Gemini's, as Claude Code's own: its tool, and what went in."""
    name, own = GEMINI_TOOLS.get(tool, (tool, {}))
    got = {own.get(k, k): plain(v) for k, v in args.items()}
    if isinstance(edits := got.pop("Edits", None), list):
        return "MultiEdit", {**got, "edits": [{"old_string": e.get("Target", ""), "new_string": e.get("Replacement", "")}
                                              for e in edits if isinstance(e, dict)]}
    if name == "Read" and "StartLine" in got:
        start, last = got.pop("StartLine"), got.pop("EndLine", None)
        got.update({"offset": start, **({"limit": last - start + 1} if last else {})})
    if name == "Agent":
        got["model"] = str(got.get("model", "")).replace("_", " ").title()
    return name, got


class Gemini:
    """Gemini's state, handed to its status line; its conversation file holds a line a step."""
    KEEP = ("file", "at", "owed", "helpers", "working", "model", "effort", "used", "five")

    def __init__(self, rec: dict, run: dict):
        self.state = os.path.join(registry.folder(rec["number"]), registry.STATE)
        self.brain = os.path.join(GEMINI, ais.folder(rec["ai"]), "brain")
        # The calls not answered yet, each with its tool; the helpers at work; and whether its turn still runs.
        self.file, self.at, self.owed, self.helpers, self.working = "", 0, [], [], False
        self.model, self.effort, self.used, self.five = ais.ONE["gemini"][0], "", None, None

    def sources(self) -> list:
        return [self.state, self.file or self.brain]

    def more(self) -> list:
        # Half written, it is read whole the next time.
        if now := registry.loaded(self.state):
            self.effort = (now.get("model") or {}).get("effort") or ""
            self.used = (now.get("context_window") or {}).get("used_percentage")
            five = (now.get("quota") or {}).get("gemini-5h") or {}
            if "remaining_fraction" in five:
                ends = datetime.datetime.fromisoformat(five["reset_time"].replace("Z", "+00:00")).timestamp() \
                    if five.get("reset_time") else None
                self.five = 100 * (1 - five["remaining_fraction"]), ends
            file = os.path.join(self.brain, now.get("conversation_id") or "-", ".system_generated", "logs", "transcript_full.jsonl")
            if file != self.file and os.path.exists(file):
                self.file, self.at, self.owed = file, 0, []
        if not self.file:
            return []
        new, self.at = added(self.file, self.at)
        return [r for d in new for r in self.records(d)]

    def records(self, d: dict) -> list:
        at, kind, words = d.get("created_at", ""), d.get("type"), d.get("content") or ""
        working, self.working = self.working, kind != "PLANNER_RESPONSE" or bool(d.get("tool_calls"))
        if kind == "ERROR_MESSAGE":
            return [answered(at, str(d.get("error") or "It met an error."))]
        if kind == "SYSTEM_MESSAGE":
            return self.told(at, words.split("<SYSTEM_MESSAGE>\n", 1)[-1].rsplit("</SYSTEM_MESSAGE>", 1)[0].strip(), working)
        if kind == "USER_INPUT":
            pictures = [x for m in d.get("media") or [] for x in picture({"path": str(m.get("uri", "")).removeprefix("file://")})]
            return [said(at, "\n\n".join(WANTED.findall(words)) or words, pictures)]
        if kind == "PLANNER_RESPONSE":
            out = [answered(at, words)] if words.strip() else []
            self.owed = []
            for k, call in enumerate(d.get("tool_calls") or []):
                uid =f"{os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(self.file))))}-{d.get('step_index')}-{k}"
                out.append(called(at, uid, *gemini_call(call.get("name", ""), call.get("args") or {})))
                self.owed.append((uid, call.get("name")))
            return out
        if kind == "GENERIC" and self.owed:
            (uid, tool), back = self.owed.pop(0), STAMPED.sub("", words)
            bad = d.get("status") == "ERROR" or d.get("exit_code") not in (0, None)
            if tool == "invoke_subagent" and (m := HELPER.search(back)):
                self.helpers.append(m.group(1))
                return [returned(at, uid, "Started", agentId=m.group(1))]
            if tool == "run_command" and (m := TASK.search(back[:400])):
                return [returned(at, uid, back, backgroundTaskId=m.group(1))]
            if tool == "run_command":
                back = EXITED.sub("", back).replace("\r\n", "\n")
            # Every helper ended at once says so here alone.
            gone, self.helpers = (self.helpers, []) if tool == "manage_subagents" and back.startswith(
                "Successfully killed") else ([], self.helpers)
            return [returned(at, uid, back, bad), *(ended(at, helper, "killed") for helper in gone)]
        return []

    def told(self, at: str, words: str, working: bool) -> list:
        if words.startswith(STOPPED):
            return [hooked(at, words.removeprefix(STOPPED).strip())]
        m = MESSAGE.match(words)
        if not m:
            return []
        sender, content = m.groups()
        if task := TASK_ENDED.match(content):
            return [ended(at, task.group(1), "completed" if task.group(2) == "finished" else "killed", task.group(3), working)]
        if sender in self.helpers:
            self.helpers.remove(sender)
            return [reported(at, sender, content, working)]
        return []


# ---- the kept file ------------------------------------------------------------------

KINDS = {"codex": Codex, "grok": Grok, "gemini": Gemini}


def kept(sid: str) -> str:
    return os.path.join(ais.RUNS, f"{sid}.jsonl")


def place(sid: str) -> str:
    """Where a session's reader stopped, and how long its kept file was then."""
    return os.path.join(ais.RUNS, f"{sid}.place.json")


def learned(mine) -> dict:
    return {k: sorted(v) if isinstance(v := getattr(mine, k), set) else v for k in mine.KEEP}


@contextlib.contextmanager
def reader(rec: dict):
    """A running session's one reader, at the place any process left it, held by this one alone; None for Claude's."""
    sid = (rec or {}).get("session_id", "")
    kind = KINDS.get(ais.company(rec))
    run = registry.claude_records().get(sid) if kind and sid else None
    if not run:
        yield None
        return
    os.makedirs(ais.RUNS, exist_ok=True)
    with READING, open(os.path.join(ais.RUNS, f"{sid}.lock"), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        mine, out = kind(rec, run), kept(sid)
        was = registry.loaded(place(sid)) or {}
        # Another run's file, or one a crash left between its two writes, is read again from the start.
        if was.get("since") == run["startedAt"] and os.path.exists(out) and was.get("size") == os.path.getsize(out):
            for k, v in (was.get("learned") or {}).items():
                setattr(mine, k, set(v) if isinstance(getattr(mine, k), set) else v)
        else:
            registry.write_whole(out, "")
            was = {}
        yield mine
        now = {"since": run["startedAt"], "size": os.path.getsize(out), "learned": learned(mine)}
        if now != was:
            registry.write_whole(place(sid), json.dumps(now, ensure_ascii=False))


def path(rec: dict) -> str:
    """A session's conversation as a transcript, brought up to date, or "" while nothing is said."""
    with reader(rec) as mine:
        if not mine:
            return ""
        out = kept(rec["session_id"])
        if new := mine.more():
            with open(out, "a", encoding="utf-8") as f:
                f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in new))
        return out if os.path.getsize(out) else ""


def running(rec: dict) -> tuple:
    """What a session runs on, as path() last read it; None untold, () for a session this reads none of."""
    with reader(rec) as mine:
        if not mine:
            return ()
        names = {word: name for word, name, _ in ais.offers(ais.company(rec))["models"]}
        return names.get(mine.model, mine.model), mine.effort, mine.used, mine.five


def sources(rec: dict) -> list:
    """The AI's own files whose write adds to a session's conversation."""
    with reader(rec) as mine:
        return mine.sources() if mine else []
