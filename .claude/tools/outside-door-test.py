#!/usr/bin/env python3
"""Checks outside-door.py over real HTTP: only a login opens it, it only reads, no secret leaves."""

import base64
import hashlib
import http.client
import http.server
import importlib.util
import json
import os
import tempfile
import threading
import unittest
import urllib.parse
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("outside_door", os.path.join(HERE, "outside-door.py"))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)
BACK = "https://chatgpt.com/connector/oauth/abc"
VERIFIER = "v" * 50
CHALLENGE = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).decode().rstrip("=")


class Outside(unittest.TestCase):

    def setUp(self):
        state = tempfile.mkdtemp()
        for owner, name, value in ((d.door, "STATE", state), (d.door, "LOG", os.path.join(state, "log.jsonl")),
                                   (d.outside, "KEPT", os.path.join(state, "outside.json")),
                                   (d.outside, "SHUT", os.path.join(state, "outside-shut")),
                                   (d, "ENV_FILES", [os.path.join(state, "*.env")]),
                                   (d.Door, "base", "https://mac.ts.net:8443")):
            p = mock.patch.object(owner, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.state = state
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), d.Door)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, method, path, body="", **headers):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        conn.request(method, path, body, headers)
        r = conn.getresponse()
        text = r.read().decode()
        conn.close()
        return r.status, text, r.headers

    def form(self, path, **fields):
        return self.ask("POST", path, urllib.parse.urlencode(fields))

    def registered(self):
        status, text, _ = self.ask("POST", "/register", json.dumps({"redirect_uris": [BACK]}))
        self.assertEqual(status, 201)
        return json.loads(text)["client_id"]

    def asked(self, cid, **more):
        return {"client_id": cid, "redirect_uri": BACK, "state": "s&1", "response_type": "code",
                "code_challenge": CHALLENGE, "code_challenge_method": "S256", **more}

    def granted(self, cid):
        status, _, headers = self.form("/authorize", **self.asked(cid, code=d.outside.make_code("chatgpt")))
        self.assertEqual(status, 303)
        back = urllib.parse.urlsplit(headers["Location"])
        self.assertEqual(f"{back.scheme}://{back.netloc}{back.path}", BACK)
        q = urllib.parse.parse_qs(back.query)
        self.assertEqual(q["state"], ["s&1"])
        return q["code"][0]

    def traded(self, cid, got, **more):
        return self.form("/token", **{"grant_type": "authorization_code", "code": got, "client_id": cid,
                                      "redirect_uri": BACK, "code_verifier": VERIFIER, **more})

    def logged_in(self):
        cid = self.registered()
        status, text, _ = self.traded(cid, self.granted(cid))
        self.assertEqual(status, 200)
        return cid, json.loads(text)

    def mcp(self, bearer, method, **params):
        return self.ask("POST", "/mcp", json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}),
                        Authorization=f"Bearer {bearer}")

    # Guards: an agent that cannot find the login, or a login that does not end in a read;
    # an outside agent typing, answering, launching, ending or reading files.
    def test_an_agent_finds_the_login_logs_in_only_reads_and_renews(self):
        status, _, headers = self.ask("POST", "/mcp", "{}")
        self.assertEqual(status, 401)
        self.assertIn('resource_metadata="https://mac.ts.net:8443/.well-known/oauth-protected-resource/mcp"',
                      headers["WWW-Authenticate"])
        found = json.loads(self.ask("GET", "/.well-known/oauth-protected-resource/mcp")[1])
        self.assertEqual(found["resource"], "https://mac.ts.net:8443/mcp")
        login = json.loads(self.ask("GET", "/.well-known/oauth-authorization-server")[1])
        self.assertEqual(login["issuer"], found["authorization_servers"][0])
        cid, got = self.logged_in()
        with mock.patch.object(d.page, "colours", lambda: {"02": ("red", "", "helper")}):
            status, text, _ = self.mcp(got["access_token"], "tools/call", name="list_sessions")
        self.assertEqual((status, json.loads(text)["result"]["content"][0]["text"]),
                         (200, "Session 02, helper: waits on you."))
        status, text, _ = self.form("/token", grant_type="refresh_token", refresh_token=got["refresh_token"], client_id=cid)
        self.assertEqual(self.mcp(json.loads(text)["access_token"], "ping")[0], 200)

        tools = json.loads(self.mcp(got["access_token"], "tools/list")[1])["result"]["tools"]
        self.assertEqual([t["name"] for t in tools],
                         ["list_sessions", "read_session", "read_wave", "read_explanation", "read_agenda"])
        with mock.patch.object(d.app, "pressed", side_effect=AssertionError("pressed")):
            for t in d.app.DEFINED:
                if t["name"] not in d.READERS:
                    said = json.loads(self.mcp(got["access_token"], "tools/call", name=t["name"],
                                               arguments={"session": "02", "text": "x"})[1])
                    self.assertTrue(said["result"]["isError"], t["name"])
                    self.assertIn("This door only reads.", said["result"]["content"][0]["text"])

    # Guards: the internet reading my sessions with no pass, or a made-up one; the switch, or
    # forget, leaving an agent inside; a grant sent to a stranger's site; a stolen grant traded
    # without its proof, or traded again; a code guessed, or used twice.
    def test_no_pass_stranger_or_spent_code_gets_in(self):
        self.assertEqual(self.mcp("made-up", "tools/list")[0], 401)
        self.assertEqual(self.mcp("", "tools/list")[0], 401)
        self.assertEqual(self.ask("GET", "/mcp")[0], 401)
        self.assertEqual(self.ask("GET", "/")[0], 404)

        _, got = self.logged_in()
        d.outside.switch(False)
        self.assertEqual(self.mcp(got["access_token"], "tools/list")[0], 404)
        d.outside.switch(True)
        self.assertEqual(self.mcp(got["access_token"], "tools/list")[0], 200)
        d.outside.forget("muse")
        self.assertEqual(self.mcp(got["access_token"], "tools/list")[0], 200)
        d.outside.forget()
        self.assertEqual(self.mcp(got["access_token"], "tools/list")[0], 401)

        for bad in ("https://evil.com/x", "https://chatgpt.com.evil.com/x", "http://chatgpt.com/x",
                    "https://evilchatgpt.com/x", "https://chatgpt.com@evil.invalid/x", "https://chatgpt.com:99/x",
                    "https://evilgrok.com/x"):
            self.assertEqual(self.ask("POST", "/register", json.dumps({"redirect_uris": [bad]}))[0], 400, bad)
        own = json.dumps({"redirect_uris": ["https://grok.com/connectors-oauth-exchange-code/"]})
        self.assertEqual(self.ask("POST", "/register", own)[0], 201)
        cid = self.registered()
        self.assertEqual(self.form("/authorize", **self.asked(cid, redirect_uri="https://muse.ai/other"))[0], 400)
        self.assertEqual(self.form("/authorize", **self.asked(cid[:-1] + ("0" if cid[-1] != "0" else "1")))[0], 400)

        cid = self.registered()
        self.assertEqual(self.traded(cid, self.granted(cid), code_verifier="w" * 50)[0], 400)
        got = self.granted(cid)
        self.assertEqual(self.traded(cid, got)[0], 200)
        self.assertEqual(self.traded(cid, got)[0], 400)

        cid, code = self.registered(), d.outside.make_code("muse")
        for _ in range(5):
            self.assertEqual(self.form("/authorize", **self.asked(cid, code="WRONG"))[0], 403)
        self.assertEqual(self.form("/authorize", **self.asked(cid, code=code))[0], 403)
        code = d.outside.make_code("muse")
        self.assertEqual(self.form("/authorize", **self.asked(cid, code=code.lower()))[0], 303)
        self.assertEqual(self.form("/authorize", **self.asked(cid, code=code))[0], 403)

    # Guards: a command's output, where a secret often prints, leaving with a turn; a secret
    # a session said aloud leaving this Mac; a login's file opening the door for whoever reads it.
    def test_no_secret_leaves(self):
        turn = {"who": "session", "at": "14:00", "steps": [
            {"k": "text", "t": "Tests pass."}, {"k": "call", "tool": "bash", "say": "Print", "peek": (["hunter2"], 0)}]}
        self.assertEqual(d.said(turn, 3), "Turn 3, the session, 14:00:\nTests pass.")
        mine = {"who": "you", "at": "14:01", "text": "/my-logins", "out": "password hunter2"}
        self.assertNotIn("hunter2", d.said(mine, 4))

        with open(os.path.join(self.state, "x.env"), "w") as f:
            f.write("LOGIN_PASSWORD='correct horse'\nPORT=1100\nAPP_URL=http://localhost:1100\n")
        key = "sk_" + "live_" + "a" * 24
        with mock.patch.object(d.app, "home", lambda: f"correct horse, {key}, postgres://u:pw@h/db, localhost:1100"):
            words, _ = d.call("muse", "list_sessions", {})
        self.assertEqual(words, "[hidden], [hidden], postgres://[hidden]@h/db, localhost:1100")

        _, got = self.logged_in()
        with open(d.outside.KEPT) as f:
            text = f.read()
        self.assertNotIn(got["access_token"], text)
        self.assertNotIn(got["refresh_token"], text)
        self.assertEqual(os.stat(d.outside.KEPT).st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
