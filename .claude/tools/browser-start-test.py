#!/usr/bin/env python3
"""Check browser-start.py holds the real server back until a tool is called, then passes every line.

A made-up server, run by node as the real one is, stands for it, with a made-up npx cache.

  python3 .claude/tools/browser-start-test.py [-v]
"""

import json
import os
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "browser-start.py")
PIN = "@playwright/mcp@0.0.82"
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
    say({jsonrpc: '2.0', id: m.id, result: {did: m.params.name}});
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

    def open(self, words=None):
        p = subprocess.Popen(["/usr/bin/python3", "-S", TOOL, PIN, *(words or WORDS)], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, text=True, env={**os.environ, "BROWSER_START_CACHE": self.dir})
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

    def test_it_answers_alone_until_a_call(self):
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

    def test_the_first_call_starts_it_with_the_sessions_own_opening(self):
        p = self.open()
        self.greet(p)
        self.ask(p, id=1, method="tools/call", params={"name": "x"})
        self.assertEqual(self.answer(p, 1)["result"], {"did": "x"})
        heard = self.heard()
        self.assertEqual(heard.count("STARTED"), 1)
        self.assertLess(heard.index("2025-06-18"), heard.index("notifications/initialized"))
        self.assertLess(heard.index("notifications/initialized"), heard.index("tools/call"))

    # Guards: the real server's own ask reaches the session, and its answer comes back.
    def test_its_own_asks_pass_both_ways(self):
        p = self.open()
        self.greet(p)
        self.ask(p, id=1, method="tools/call", params={"name": "roots"})
        asked = json.loads(p.stdout.readline())
        self.assertEqual(asked["method"], "roots/list")
        self.ask(p, id=asked["id"], result={"roots": []})
        self.assertEqual(self.answer(p, 1)["result"], {"did": "roots"})
        time.sleep(0.3)
        self.assertIn('"roots": []', self.heard())

    # Guards: a real server that dies leaves the stand-in, answers what it owed, and starts again.
    def test_a_dead_server_is_named_then_started_again(self):
        p = self.open()
        self.greet(p)
        self.ask(p, id=1, method="tools/call", params={"name": "die"})
        self.assertIn("ended", self.answer(p, 1)["error"]["message"])
        self.ask(p, id=2, method="tools/call", params={"name": "again"})
        self.assertEqual(self.answer(p, 2)["result"], {"did": "again"})
        self.assertEqual(self.heard().count("STARTED"), 2)

    # Guards: words no kept list is for still browse, the real server started at once.
    def test_other_words_start_the_real_server_at_once(self):
        p = self.open([*WORDS, "--vision"])
        self.assertTrue(self.greet(p)["result"]["real"])
        self.ask(p, id=1, method="tools/list")
        self.assertEqual(self.answer(p, 1)["result"], {"tools": ["real"]})

    def test_the_session_ending_ends_the_real_server(self):
        p = self.open()
        self.greet(p)
        self.ask(p, id=1, method="tools/call", params={"name": "x"})
        self.answer(p, 1)
        p.stdin.close()
        p.wait(10)
        left = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True).stdout
        self.assertNotIn(self.pkg, left)

    def test_term_ends_both(self):
        p = self.open()
        self.greet(p)
        self.ask(p, id=1, method="tools/call", params={"name": "x"})
        self.answer(p, 1)
        p.send_signal(signal.SIGTERM)
        p.wait(10)
        left = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True).stdout
        self.assertNotIn(self.pkg, left)

    # Guards: every server .mcp.json runs through the stand-in finds its kept list.
    def test_every_server_finds_its_kept_list(self):
        with open(os.path.join(os.path.dirname(os.path.dirname(HERE)), ".mcp.json")) as f:
            servers = json.load(f)["mcpServers"]
        sys.path.insert(0, HERE)
        start = __import__("browser-start")
        for name, server in servers.items():
            args = shlex.split(server["args"][-1])
            at = next(i for i, w in enumerate(args) if w.startswith("@playwright/mcp@"))
            self.assertTrue(start.saved(args[at], args[at + 1:]), name)

    # Guards: profiles share one kept list, since a profile names no other tools.
    def test_a_profile_names_no_other_tools(self):
        p = self.open(["--extension", "--profile-dir-name", "Any Profile", "--caps", "vision,pdf"])
        self.assertFalse(self.greet(p)["result"].get("real"))

    # Guards: a server driving Chrome gets its profile's key as it starts, and none without one.
    def test_only_a_chrome_server_reads_a_key(self):
        sys.path.insert(0, HERE)
        start = __import__("browser-start")
        os.environ.pop("PLAYWRIGHT_MCP_EXTENSION_TOKEN", None)
        self.assertNotIn("PLAYWRIGHT_MCP_EXTENSION_TOKEN", start.env(WORDS))
        self.assertNotIn("PLAYWRIGHT_MCP_EXTENSION_TOKEN",
                         start.env(["--extension", "--profile-dir-name", "No Such Profile"]))


if __name__ == "__main__":
    unittest.main()
