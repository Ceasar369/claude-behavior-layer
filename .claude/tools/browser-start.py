#!/usr/bin/env python3
"""browser-start.py — stands in for a session's browser server, and starts the real one at its first use.

.mcp.json runs it in the server's place. Each session kept npm and the
Playwright server open, about 120 MB, whether it browsed or not: on 3
December, 12 sessions held 1.5 GB. This holds about 7 MB.

  browser-start.py <pin> <the server's own words>   stand in, over stdin and stdout
  browser-start.py save                             write browser-tools.json from the servers .mcp.json names

Until a tool is called it answers the session itself, from
browser-tools.json: the server's name, its protocol versions and its tools.
The first call starts the real server, hands it the session's own opening,
then passes every line both ways, unread. One already started answers as it
always did.

browser-tools.json keeps one entry per pin and set of words, for every
server .mcp.json runs through this. Words naming no other tools, like a
Chrome profile, share an entry. Any other, or no file, starts the real
server at once: every session can browse still, and only the saving is
lost. `save` after a new pin or server.

A server driving my own Chrome, --extension with --profile-dir-name, needs
that profile's Playwright key. The real server gets it as it starts, from
tools/chrome.py: reading it takes seconds, so no session pays it at boot.

The real server is the one npx keeps for the pin, run by node itself. npx
runs it when it keeps none, and fetches it.

A real server that ends leaves this running. Each call it owed is answered
with an error, and the next call starts it again. This ending takes the real
server with it.

It runs on macOS's own /usr/bin/python3, 3.9, started with -S: the least
memory of any Python here.
"""

import glob
import json
import os
import shlex
import signal
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SAVED = os.path.join(HERE, "browser-tools.json")
CACHE = os.environ.get("BROWSER_START_CACHE") or os.path.expanduser("~/.npm/_npx")
OURS = "browser-start-"                        # opens the ids this gives its own asks
VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")


def shape(words: list) -> list:
    """The words that change which tools a server has: all but where it
    writes, and which Chrome profile it drives."""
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


def env(words: list) -> dict:
    """The real server's environment: this one's, and the Playwright key of
    the Chrome profile it drives, when it drives one."""
    out = dict(os.environ)
    if "--extension" in words and "--profile-dir-name" in words[:-1]:
        sys.path.insert(0, HERE)
        import chrome  # takes seconds to load: only a server that drives my Chrome needs it
        got = chrome.key(words[words.index("--profile-dir-name") + 1])
        if got:
            out["PLAYWRIGHT_MCP_EXTENSION_TOKEN"] = got
    return out


class StandIn:
    def __init__(self, pin: str, words: list, out=None):
        self.command, self.kept, self.words = command(pin, words), saved(pin, words), words
        self.out = out or sys.stdout
        self.writing, self.calling = threading.Lock(), threading.Lock()
        self.real, self.hello, self.ready, self.owed, self.tries = None, None, False, {}, 0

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
        self.real.stdin.write(text.rstrip("\n") + "\n")
        self.real.stdin.flush()

    def start(self) -> None:
        """The real server started, and opened with the session's own opening
        when the session was already answered. Raises OSError when it cannot."""
        self.real = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                     env=env(self.words))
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

    def hear(self, real) -> None:
        """Every line the real server says, passed on, until it ends."""
        for text in real.stdout:
            try:
                said = json.loads(text)
                if "method" not in said:       # its own asks carry ids of their own
                    self.owed.pop(repr(said.get("id")), None)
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
    """browser-tools.json written for every server .mcp.json runs through this."""
    with open(os.path.join(ROOT, ".mcp.json")) as f:
        servers = json.load(f)["mcpServers"]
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
    if not argv:
        print("browser-start.py takes the pin, then the server's own words.", file=sys.stderr)
        return 2
    here = StandIn(argv[0], argv[1:])

    def over(*_) -> None:
        here.end()
        os._exit(0)

    signal.signal(signal.SIGTERM, over)
    signal.signal(signal.SIGINT, over)
    for text in sys.stdin:
        here.take(text)
    here.end()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
