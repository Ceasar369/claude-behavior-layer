#!/usr/bin/env python3
"""Check browser-start.py holds the real server back until a tool is called, then passes every line."""

import json
import os
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "browser-start.py")
PIN = "@playwright/mcp@0.0.82"
CHROME_PIN = "@playwright/mcp@0.0.87"
WORDS = ["--isolated", "--headless", "--browser", "chromium", "--caps",
         "vision,pdf,devtools,network,storage,testing"]
# The made-up server: it writes what it hears, answers opening and calls,
# asks the session for its roots on the call "roots", and ends on "die".
FAKE = """
const fs = require('fs'), path = require('path');
const log = path.join(__dirname, 'heard');
const say = m => process.stdout.write(JSON.stringify(m) + '\\n');
fs.appendFileSync(log, 'STARTED\\n');
require('readline').createInterface({input: process.stdin}).on('line', l => {
  fs.appendFileSync(log, l + '\\n');
  const m = JSON.parse(l);
  if (m.method === 'initialize') say({jsonrpc: '2.0', id: m.id, result: {real: true, protocolVersion: m.params.protocolVersion}});
  else if (m.method === 'tools/call') {
    if (m.params.name === 'die') process.exit(1);
    if (m.params.name === 'roots') say({jsonrpc: '2.0', id: 1, method: 'roots/list'});
    say({jsonrpc: '2.0', id: m.id, result: {did: m.params.name, ...(m.params.name === 'browser_navigate' && {content: []})}});
  } else if (m.method === 'tools/list') say({jsonrpc: '2.0', id: m.id, result: {tools: ['real']}});
});
"""


class BrowserStart(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", self.dir], check=False))
        self.pkg = os.path.join(self.dir, "abc", "node_modules", "@playwright", "mcp")
        os.makedirs(self.pkg)
        with open(os.path.join(self.pkg, "package.json"), "w") as f:
            json.dump({"version": "0.0.82"}, f)
        with open(os.path.join(self.pkg, "cli.js"), "w") as f:
            f.write(FAKE)

    def open(self, words=None, pin=PIN, **env):
        p = subprocess.Popen(["/usr/bin/python3", "-S", TOOL, pin, *(words or WORDS)], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, text=True,
                             env={**os.environ, "BROWSER_START_CACHE": self.dir, **env})
        self.addCleanup(lambda: (p.poll() is None and p.terminate(), p.wait(10), p.stdin.close(), p.stdout.close()))
        return p

    def ask(self, p, **m):
        p.stdin.write(json.dumps({"jsonrpc": "2.0", **m}) + "\n")
        p.stdin.flush()

    def answer(self, p, id_):
        while True:
            m = json.loads(p.stdout.readline())
            if m.get("id") == id_ and "method" not in m:
                return m

    def greet(self, p):
        self.ask(p, id=0, method="initialize", params={"protocolVersion": "2025-06-18", "capabilities": {},
                                                       "clientInfo": {"name": "t", "version": "1"}})
        got = self.answer(p, 0)
        self.ask(p, method="notifications/initialized")
        return got

    def heard(self):
        try:
            return open(os.path.join(self.pkg, "heard")).read()
        except FileNotFoundError:
            return ""

    # Guards: the stand-in answers alone until a call; the first call starts the real server
    # with the session's own opening; the real server's own ask reaches the session, and its
    # answer comes back; a real server that dies leaves the stand-in, answers what it owed,
    # and starts again.
    def test_it_holds_the_server_back_until_a_call_then_passes_every_line(self):
        p = self.open()
        self.assertEqual(self.greet(p)["result"]["protocolVersion"], "2025-06-18")
        self.ask(p, id=1, method="tools/list")
        names = [t["name"] for t in self.answer(p, 1)["result"]["tools"]]
        self.assertIn("browser_navigate", names)
        self.ask(p, id=2, method="ping")
        self.assertEqual(self.answer(p, 2)["result"], {})
        self.ask(p, id=3, method="resources/list")
        self.assertEqual(self.answer(p, 3)["error"]["code"], -32601)
        self.assertEqual(self.heard(), "")

        self.ask(p, id=4, method="tools/call", params={"name": "x"})
        self.assertEqual(self.answer(p, 4)["result"], {"did": "x"})
        heard = self.heard()
        self.assertEqual(heard.count("STARTED"), 1)
        self.assertLess(heard.index("2025-06-18"), heard.index("notifications/initialized"))
        self.assertLess(heard.index("notifications/initialized"), heard.index("tools/call"))

        self.ask(p, id=5, method="tools/call", params={"name": "roots"})
        asked = json.loads(p.stdout.readline())
        self.assertEqual(asked["method"], "roots/list")
        self.ask(p, id=asked["id"], result={"roots": []})
        self.assertEqual(self.answer(p, 5)["result"], {"did": "roots"})
        time.sleep(0.3)
        self.assertIn('"roots": []', self.heard())

        self.ask(p, id=6, method="tools/call", params={"name": "die"})
        self.assertIn("ended", self.answer(p, 6)["error"]["message"])
        self.ask(p, id=7, method="tools/call", params={"name": "again"})
        self.assertEqual(self.answer(p, 7)["result"], {"did": "again"})
        self.assertEqual(self.heard().count("STARTED"), 2)

    # Guards: words no kept list is for still browse, the real server started at once; every
    # server .mcp.json or chrome-servers.json runs through the stand-in finds its kept list; profiles share one kept
    # list, since a profile names no other tools.
    def test_only_words_with_a_kept_list_are_held_back(self):
        p = self.open([*WORDS, "--vision"])
        self.assertTrue(self.greet(p)["result"]["real"])
        self.ask(p, id=1, method="tools/list")
        self.assertEqual(self.answer(p, 1)["result"], {"tools": ["real"]})

        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
        import mcp
        servers = mcp.servers(os.path.dirname(os.path.dirname(HERE)))
        self.assertIn("chrome-profile-6", servers)
        sys.path.insert(0, HERE)
        start = __import__("browser-start")
        for name, server in servers.items():
            args = shlex.split(server["args"][-1])
            at = next(i for i, w in enumerate(args) if w.startswith("@playwright/mcp@"))
            self.assertTrue(start.saved(args[at], args[at + 1:]), name)

        p = self.open(["--extension", "--profile-dir-name", "Any Profile", "--caps", "vision,pdf"], CHROME_PIN)
        self.assertFalse(self.greet(p)["result"].get("real"))

    # Guards: the session ending, or TERM, leaving the real server running.
    def test_the_session_ending_or_term_ends_the_real_server(self):
        p = self.open()
        self.greet(p)
        self.ask(p, id=1, method="tools/call", params={"name": "x"})
        self.answer(p, 1)
        p.stdin.close()
        p.wait(10)
        left = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True).stdout
        self.assertNotIn(self.pkg, left)

        p = self.open()
        self.greet(p)
        self.ask(p, id=1, method="tools/call", params={"name": "x"})
        self.answer(p, 1)
        p.send_signal(signal.SIGTERM)
        p.wait(10)
        left = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True).stdout
        self.assertNotIn(self.pkg, left)

    # Guards: a hidden browser kept open long after its last call.
    def test_a_hidden_browser_unused_ends_and_the_next_call_starts_it_again(self):
        p = self.open(BROWSER_START_IDLE="1")
        self.greet(p)
        self.ask(p, id=1, method="tools/call", params={"name": "x"})
        self.answer(p, 1)
        time.sleep(2.5)
        left = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True).stdout
        self.assertNotIn(self.pkg, left)
        self.assertIsNone(p.poll())
        self.ask(p, id=2, method="tools/call", params={"name": "again"})
        self.assertEqual(self.answer(p, 2)["result"], {"did": "again"})
        self.assertEqual(self.heard().count("STARTED"), 2)

    # Guards: seven Chrome servers holding 718 MB long after their last click, only the hidden one ever resting.
    def test_a_chrome_server_rests_after_five_minutes_and_a_hidden_one_after_ten(self):
        sys.path.insert(0, HERE)
        start = __import__("browser-start")
        self.assertEqual(start.idle(["--extension", "--profile-dir-name", "Default"]), 300)
        self.assertEqual(start.idle(WORDS), 600)

    # Guards: a server driving Chrome gets its profile's key as it starts, and none without one;
    # a session's tab group in my Chrome wears that session's name, found by its id or its pid.
    def test_only_a_chrome_server_reads_a_key_and_carries_its_sessions_name(self):
        sys.path.insert(0, HERE)
        start = __import__("browser-start")
        os.environ.pop("PLAYWRIGHT_MCP_EXTENSION_TOKEN", None)
        self.assertNotIn("PLAYWRIGHT_MCP_EXTENSION_TOKEN", start.env(WORDS))
        self.assertNotIn("PLAYWRIGHT_MCP_EXTENSION_TOKEN",
                         start.env(["--extension", "--profile-dir-name", "No Such Profile"]))
        chrome = ["--extension", "--profile-dir-name", "No Such Profile"]
        os.makedirs(os.path.join(self.dir, "04"))
        with mock.patch.object(start, "SESSIONS", self.dir), \
                mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "mine"}):
            for record in ({"session_id": "mine", "pid": 1}, {"session_id": "old", "pid": os.getppid()}):
                with open(os.path.join(self.dir, "04", "record.json"), "w") as f:
                    json.dump({"title": "04-chrome-tabs", **record}, f)
                self.assertEqual(start.env(chrome)["PLAYWRIGHT_MCP_SESSION_NAME"], "04-chrome-tabs")
                self.assertNotIn("PLAYWRIGHT_MCP_SESSION_NAME", start.env(WORDS))
            with open(os.path.join(self.dir, "04", "record.json"), "w") as f:
                json.dump({"title": "04-chrome-tabs", "session_id": "other", "pid": 1}, f)
            self.assertNotIn("PLAYWRIGHT_MCP_SESSION_NAME", start.env(chrome))


    # Guards: sessions' tabs left behind in my Chrome, once their work or the session ended.
    def test_a_chrome_servers_close_and_its_sessions_end_close_its_tabs(self):
        with open(os.path.join(self.pkg, "package.json"), "w") as f:
            json.dump({"version": "0.0.87"}, f)
        p = self.open(["--extension", "--profile-dir-name", "No Such Profile", "--caps", "vision,pdf"], CHROME_PIN,
                      PLAYWRIGHT_MCP_EXTENSION_TOKEN="")
        self.greet(p)
        for n, name in enumerate(("browser_navigate", "browser_close", "browser_navigate"), 1):
            self.ask(p, id=n, method="tools/call", params={"name": name})
            self.assertEqual(self.answer(p, n)["result"]["did"], name)
        p.send_signal(signal.SIGTERM)
        p.wait(10)
        calls = [json.loads(line)["params"] for line in self.heard().splitlines() if '"tools/call"' in line]
        tidied = [i for i, c in enumerate(calls) if "chrome.tabs.remove" in c.get("arguments", {}).get("code", "")]
        closed = next(i for i, c in enumerate(calls) if c["name"] == "browser_close")
        self.assertEqual([i < closed for i in tidied], [True, False])


if __name__ == "__main__":
    unittest.main()
