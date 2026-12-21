#!/usr/bin/env python3
"""browser-start.py — stands in for a session's browser server, and starts the real one at its first use."""

import fcntl
import glob
import json
import os
import queue
import re
import shlex
import signal
import subprocess
import sys
import threading
import time

USAGE = """usage: browser-start.py <pin> <the server's own words> | save

.mcp.json runs it in the server's place. Each session kept npm and the
Playwright server open, about 120 MB, whether it browsed or not. This
holds about 7 MB.

  browser-start.py <pin> <the server's own words>   stand in, over stdin and stdout
  browser-start.py save                             write browser-tools.json from the servers .mcp.json names

Until a tool is called it answers the session itself, from
browser-tools.json. The first call starts the real server, and one idle
too long ends: the next call starts it again, with no page open. No entry
for a server's words starts the real one at once. `save` after a new pin
or server.

A server driving my own Chrome, --extension with --profile-dir-name, gets
that profile's Playwright key and the session's name as it starts. Its tabs
sit in the one window their profile keeps for sessions, behind mine.
browser_close there, and the session's end, close the session's tabs, never
one I dragged in.

It runs on macOS's own /usr/bin/python3, 3.9, started with -S: the least
memory of any Python here."""

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SAVED = os.path.join(HERE, "browser-tools.json")
SESSIONS = os.path.join(ROOT, ".claude", "state", "sessions")
WINDOWS = os.path.join(ROOT, ".claude", "state", "playwright-mcp")
CACHE = os.environ.get("BROWSER_START_CACHE") or os.path.expanduser("~/.npm/_npx")
OURS = "browser-start-"                        # opens the ids this gives its own asks
VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")
# How long a hidden browser's server, and one driving my Chrome, stays unused, in seconds.
IDLE = float(os.environ.get("BROWSER_START_IDLE") or 600)
CHROME_IDLE = float(os.environ.get("BROWSER_START_CHROME_IDLE") or 300)
OPENING = {"jsonrpc": "2.0", "method": "initialize", "params": {
    "protocolVersion": VERSIONS[-1], "capabilities": {}, "clientInfo": {"name": "browser-start", "version": "1"}}}
# Only an extension's own page opens a window without taking the front.
MAKE = """async (page) => {
  const home = %s;
  await page.goto(home.split('#')[0]);
  await page.evaluate(home => chrome.windows.create({ url: home, focused: false }), home);
  await page.close();
}"""
# A tab the session opens arrives blank, or from one of its own. One I drag in arrives showing its page.
WATCH = """async (page) => {
  const all = page.context();
  all.dragged = new Set();
  all.on('page', async p => { if (/^http/.test(p.url()) && !await p.opener()) all.dragged.add(p); });
}"""
HOLDS = "async (page) => 'dragged: ' + (page.context().dragged?.size || 0)"
# A popup can sit in the session's group unlisted. The extension's page sees the whole group, so it closes the rest.
TIDY = """async (page) => {
  const all = page.context(), last = await all.newPage();
  for (const p of all.pages()) if (p !== last && !all.dragged?.has(p)) await p.close();
  if (all.dragged?.size) return last.close();
  await last.goto('chrome-extension://%s/manage.html');
  await last.evaluate(async () => {
    const { id, groupId } = await chrome.tabs.getCurrent();
    const group = groupId < 0 ? [] : await chrome.tabs.query({ groupId });
    await chrome.tabs.remove([id, ...group.map(t => t.id).filter(t => t !== id)]);
  }).catch(() => {});
}"""


def idle(words: list) -> float:
    return IDLE if "--headless" in words else CHROME_IDLE


def shape(words: list) -> list:
    """The words that change which tools a server has: all but where it writes, and its Chrome profile."""
    out, skip = [], False
    for w in words:
        if skip:
            skip = False
        elif w in ("--output-dir", "--profile-dir-name"):
            skip = True
        else:
            out.append(w)
    return out


def command(pin: str, words: list) -> list:
    """What runs the real server: node on npx's kept copy of the pin, or npx."""
    name, _, version = pin.rpartition("@")
    for manifest in sorted(glob.glob(os.path.join(CACHE, "*", "node_modules", name, "package.json"))):
        try:
            with open(manifest) as f:
                if json.load(f).get("version") == version:
                    return ["node", os.path.join(os.path.dirname(manifest), "cli.js"), *words]
        except (OSError, ValueError):
            continue
    return ["npx", "-y", pin, *words]


def saved(pin: str, words: list) -> dict:
    """browser-tools.json's entry for this pin and these words. {} when it holds none."""
    try:
        with open(SAVED) as f:
            kept = json.load(f)["kept"]
        return next((e for e in kept if e["pin"] == pin and e["words"] == shape(words)), {})
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def title() -> str:
    """The name of the session this serves, empty when it claimed no number."""
    # Its records are read here: lib/registry.py does not load on Python 3.9.
    for path in glob.glob(os.path.join(SESSIONS, "[0-9][0-9]", "record.json")):
        try:
            with open(path) as f:
                record = json.load(f)
            # A /clear changes the session's id, and a restart its pid: either finds it.
            # An outside AI's seat names its number instead: tools/outside-ai.py's browsers().
            if record.get("session_id") == os.environ.get("CLAUDE_CODE_SESSION_ID", "-") \
                    or record.get("pid") == os.getppid() \
                    or record.get("number") == os.environ.get("LAYER_SESSION", "-"):
                return record.get("title") or ""
        except (OSError, ValueError, AttributeError):
            continue
    return ""


def env(words: list) -> dict:
    """The real server's environment, with a driven Chrome profile's Playwright key and session name."""
    out = dict(os.environ)
    if "--extension" in words and "--profile-dir-name" in words[:-1]:
        sys.path.insert(0, HERE)
        import chrome  # takes seconds to load: only a server that drives my Chrome needs it
        got = chrome.key(words[words.index("--profile-dir-name") + 1])
        if got:
            out["PLAYWRIGHT_MCP_EXTENSION_TOKEN"] = got
        name = title()
        if name:
            out["PLAYWRIGHT_MCP_SESSION_NAME"] = name
    return out


class StandIn:
    def __init__(self, pin: str, words: list, out=None):
        self.command, self.kept, self.words = command(pin, words), saved(pin, words), words
        self.out = out or sys.stdout
        self.writing, self.calling = threading.Lock(), threading.Lock()
        self.real, self.hello, self.ready, self.owed, self.tries = None, None, False, {}, 0
        self.used = 0.0                        # when a line last passed, either way
        self.pin, self.name, self.waiting = pin, "", {}
        # Whether it drives my Chrome, has reached it, watches for a tab I drag in, and left tabs as it rested.
        self.chrome = "--extension" in words and "--profile-dir-name" in words[:-1]
        self.reached = self.watching = self.left = False

    # ----- to the session -----
    def say(self, message: dict) -> None:
        self.line(json.dumps(message))

    def line(self, text: str) -> None:
        with self.writing:
            self.out.write(text.rstrip("\n") + "\n")
            self.out.flush()

    def fail(self, id_, words: str) -> None:
        self.say({"jsonrpc": "2.0", "id": id_, "error": {"code": -32000, "message": words}})

    # ----- the real server -----
    def alive(self) -> bool:
        return self.real is not None and self.real.poll() is None

    def give(self, text: str) -> None:
        self.used = time.monotonic()
        self.real.stdin.write(text.rstrip("\n") + "\n")
        self.real.stdin.flush()

    def start(self, around=None) -> None:
        """The real server started, given the session's own opening when the session was already answered."""
        if around is None:
            around = env(self.words)
            if self.chrome and around.get("PLAYWRIGHT_MCP_EXTENSION_TOKEN"):
                self.window(around)
        self.name, self.reached = around.get("PLAYWRIGHT_MCP_SESSION_NAME", ""), False
        self.watching = self.left = False
        self.real = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                     env=around)
        if self.hello is not None:
            self.tries += 1
            ask = {**self.hello, "id": f"{OURS}{self.tries}"}
            self.give(json.dumps(ask))
            while True:
                text = self.real.stdout.readline()
                if not text:
                    raise OSError("the browser server ended as it opened")
                try:
                    if json.loads(text).get("id") == ask["id"]:
                        break
                except ValueError:
                    continue
                self.line(text)
            if self.ready:
                self.give(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        threading.Thread(target=self.hear, args=(self.real,), daemon=True).start()
        threading.Thread(target=self.rest, args=(self.real,), daemon=True).start()

    # ----- my Chrome -----
    def window(self, around: dict) -> None:
        """The window this profile keeps for sessions, made when it has none."""
        import sessions_window
        profile = self.words[self.words.index("--profile-dir-name") + 1]
        os.makedirs(WINDOWS, exist_ok=True)
        with open(os.path.join(WINDOWS, f"{profile}.lock"), "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)   # two sessions finding none would make two
            if sessions_window.ask(profile, "find") != "no window":
                return
            with open(os.devnull, "w") as nowhere:
                maker = StandIn(self.pin, self.words, nowhere)
                maker.hello, maker.ready = OPENING, True
                # Its own name, and no tab taken back: it must never open its page over a tab of the session's.
                maker.start({**around, "PLAYWRIGHT_MCP_SESSION_NAME": "sessions", "PLAYWRIGHT_MCP_RESUME_SESSION": "false"})
                maker.ask("browser_run_code_unsafe", 40, code=MAKE % json.dumps(sessions_window.home(profile)))
                maker.end()

    def ask(self, tool: str, seconds: float = 10, **arguments) -> str:
        """What the real server answers a call of this file's own; empty when SECONDS pass first."""
        self.tries += 1
        id_ = f"{OURS}{self.tries}"
        came = self.waiting[id_] = queue.Queue()
        self.give(json.dumps({"jsonrpc": "2.0", "id": id_, "method": "tools/call",
                              "params": {"name": tool, "arguments": arguments}}))
        try:
            return came.get(timeout=seconds) if seconds else ""
        except queue.Empty:
            return ""

    def has_tabs(self) -> bool:
        # A code run needs a tab, and opens one when the session has none.
        return "No open tabs" not in self.ask("browser_tabs", action="list")

    def tidy(self) -> None:
        """Each tab of the session's closed, but one I dragged in."""
        if self.chrome and self.alive() and self.reached and self.has_tabs():
            import sessions_window
            self.ask("browser_run_code_unsafe", code=TIDY % sessions_window.EXTENSION)

    def leave(self) -> None:
        """The session is over: its tabs closed, then the real server ended."""
        if self.alive():
            self.tidy()
        elif self.left:
            subprocess.Popen([sys.executable, "-S", os.path.abspath(__file__), "leave", self.name, self.pin, *self.words],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        self.end()

    def rest(self, real) -> None:
        """The real server ended, once unused for idle() seconds, no call owed."""
        wait = idle(self.words)
        while real.poll() is None:
            time.sleep(wait / 10)
            with self.calling:
                if self.real is real and not self.owed and time.monotonic() - self.used >= wait:
                    left = self.chrome and self.reached and self.has_tabs()
                    if left and re.search(r"dragged: [1-9]", self.ask("browser_run_code_unsafe", code=HOLDS)):
                        continue
                    self.end()
                    self.left = left

    def hear(self, real) -> None:
        """Every line the real server says, passed on, until it ends."""
        for text in real.stdout:
            self.used = time.monotonic()
            try:
                said = json.loads(text)
                if str(said.get("id")).startswith(OURS):
                    self.waiting.pop(said["id"]).put(text)
                    continue
                if "method" not in said:       # its own asks carry ids of their own
                    self.owed.pop(repr(said.get("id")), None)
                    self.reached = self.reached or "content" in said.get("result", {}) and not said["result"].get("isError")
            except (ValueError, AttributeError):
                pass
            self.line(text)
        real.wait()
        with self.calling:
            owed, self.owed = (self.owed, {}) if self.real is real else ({}, self.owed)
        for id_ in owed.values():
            self.fail(id_, "The browser server ended. Call again: it starts anew, with no page open.")

    def send(self, text: str, message: dict) -> None:
        """One line of the session's handed to the real server, started if it is not running."""
        with self.calling:
            try:
                if not self.alive():
                    self.start()
                if self.chrome and self.reached:
                    if (message.get("params") or {}).get("name") == "browser_close":
                        self.tidy()
                        self.reached = self.watching = False
                    elif not self.watching:
                        self.watching = True
                        self.ask("browser_run_code_unsafe", 0, code=WATCH)
                if "id" in message and "method" in message:
                    self.owed[repr(message["id"])] = message["id"]
                self.give(text)
            except OSError as e:
                self.owed.pop(repr(message.get("id")), None)
                if "id" in message and "method" in message:
                    self.fail(message["id"], f"The browser server did not start: {e}")

    # ----- from the session -----
    def take(self, text: str) -> None:
        try:
            message = json.loads(text)
        except ValueError:
            return
        if not isinstance(message, dict):
            return
        method, id_ = message.get("method"), message.get("id")
        if method == "initialize":
            self.hello = message
            if not self.kept:
                self.hello = None          # it hears the session's own opening
                self.send(text, message)
                self.hello = message
                return
            asked = (message.get("params") or {}).get("protocolVersion")
            self.say({"jsonrpc": "2.0", "id": id_, "result": {
                **self.kept["hello"], "protocolVersion": asked if asked in self.kept["versions"]
                else self.kept["hello"]["protocolVersion"]}})
            return
        if method == "notifications/initialized":
            self.ready = True
            if self.alive():
                self.send(text, message)
            return
        if self.alive() or method == "tools/call":
            self.send(text, message)
        elif method == "tools/list" and self.kept:
            self.say({"jsonrpc": "2.0", "id": id_, "result": self.kept["tools"]})
        elif method == "ping":
            self.say({"jsonrpc": "2.0", "id": id_, "result": {}})
        elif method and id_ is not None:
            if self.kept:
                self.say({"jsonrpc": "2.0", "id": id_,
                          "error": {"code": -32601, "message": f"Method not found: {method}"}})
            else:
                self.send(text, message)

    def end(self) -> None:
        if self.alive():
            self.real.terminate()
            try:
                self.real.wait(5)
            except subprocess.TimeoutExpired:
                self.real.kill()


def ask(cmd: list, version: str) -> tuple:
    """A server's opening answer and its tools, then the server ended."""
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        for m in ({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": version, "capabilities": {}, "clientInfo": {"name": "save", "version": "1"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}):
            p.stdin.write(json.dumps(m) + "\n")
            p.stdin.flush()
        got = {}
        while 2 not in got:
            text = p.stdout.readline()
            if not text:
                raise OSError("the browser server ended before it answered")
            m = json.loads(text)
            got[m.get("id")] = m
        return got[1]["result"], got[2]["result"]
    finally:
        p.terminate()
        p.wait()


def save() -> str:
    """browser-tools.json written for every server .mcp.json or chrome-servers.json runs through this."""
    sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))  # a server's start reads no library
    import mcp
    servers = mcp.servers(ROOT)
    kept, said = [], []
    for server in servers.values():
        args = shlex.split(server["args"][-1])
        if not any(a.endswith("browser-start.py") for a in args):
            continue
        at = next(i for i, w in enumerate(args) if w.startswith("@playwright/mcp@"))
        pin, words = args[at], shape(args[at + 1:])
        if any(e["pin"] == pin and e["words"] == words for e in kept):
            continue
        versions = [v for v in VERSIONS if ask(command(pin, words), v)[0]["protocolVersion"] == v]
        hello, tools = ask(command(pin, words), VERSIONS[-1])
        kept.append({"pin": pin, "words": words, "versions": versions, "hello": hello, "tools": tools})
        said.append(f"Kept {len(tools['tools'])} tools of {pin} {' '.join(words)}.")
    with open(SAVED, "w") as f:
        json.dump({"kept": kept}, f, indent=1)
        f.write("\n")
    return "\n".join(said)


def main(argv: list) -> int:
    if argv == ["save"]:
        print(save())
        return 0
    if argv in (["-h"], ["--help"]):  # no argparse: it runs on the least memory
        print(USAGE)
        return 0
    if not argv:
        print("browser-start.py takes the pin, then the server's own words.", file=sys.stderr)
        return 2
    if argv[0] == "leave":
        with open(os.devnull, "w") as nowhere:
            here = StandIn(argv[2], argv[3:], nowhere)
            here.hello, here.ready = OPENING, True
            here.start({**env(here.words), "PLAYWRIGHT_MCP_SESSION_NAME": argv[1]})
            here.reached = True
            here.tidy()
            here.end()
        return 0
    here = StandIn(argv[0], argv[1:])

    def over(*_) -> None:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        here.leave()
        os._exit(0)

    signal.signal(signal.SIGTERM, over)
    signal.signal(signal.SIGINT, over)
    for text in sys.stdin:
        here.take(text)
    here.leave()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
