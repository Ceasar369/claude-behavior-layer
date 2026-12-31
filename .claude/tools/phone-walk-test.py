#!/usr/bin/env python3
"""Reason: the flow it walks, and bugs that really happened. Check lib/phone_walk.py on a stand-in iPhone: no real one boots."""

import http.server
import itertools
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.request
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import phone_walk as pw  # noqa: E402

STEPS = [[1, "open", "/p#pass=secret", ""], [2, "press", "Start", ""], [3, "see", "Enter the code", ""], [4, "type", "Code", "000000"], [5, "press", "Confirm", ""]]


class Site(http.server.BaseHTTPRequestHandler):
    """Our page, as its server sends it: its policy lets an outside window in."""

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-security-policy", "script-src 'self'; frame-src 'self' https://widget.example; base-uri 'none'")
        self.end_headers()
        self.wfile.write(b"<!doctype html><html><head><title>Our page</title></head><body></body></html>")


class Glass:
    """The stand-in iPhone: one page in two screens, its keyboard, and what a touch does to them."""

    def __init__(self, field=168, button=237, roll=0, off=0, picked=None):
        self.field, self.button, self.roll, self.off, self.picked = field, button, roll, off, picked
        self.screen, self.up, self.shut, self.mac, self.held, self.born = "Start", False, False, True, "", ""

    def __call__(self, act, *args):
        box = {"x": 16, "w": 358, "h": 53}
        if act == "text":
            return {"Start": "Start", "Code": "Enter the code we've texted", "Done": "All done"}[self.screen]
        if act == "picked":
            return self.picked if args[0] == "Large" else None
        if act == "date":
            self.born = args[1] if args[0] == "Due date" else self.born
            return self.born if args[0] == "Due date" else None
        if act == "field" and args[0] == "Due date":
            return None
        if act in ("button", "field"):
            return {**box, "y": 560 if self.screen == "Start" else self.button if act == "button" else self.field}
        if act == "fill":
            self.held = args[1]
            return self.held
        return {"seen": 699 if not self.up else 599 if self.mac else 389, "top": self.off if self.shut and not self.up else 0, "past": 0, "name": "Confirm",
                "field": {**box, "y": self.field} if self.up else None, "button": {**box, "y": self.button}}

    def unplugged(self, _udid):
        self.mac = False
        return True

    def axe(self, act, *args):
        # Keys sent from the Mac attach its keyboard again.
        if act == "type":
            self.mac = True
        elif act == "swipe":
            self.button -= self.roll
        elif float(args[3]) > 700:
            self.up, self.shut = False, True
        elif self.picked == "false":
            self.picked = "true"
        elif self.screen == "Start":
            self.screen = "Code"
        elif not self.up:
            self.up = True


class Phone(unittest.TestCase):
    def walk(self, glass, fields=(2,), steps=STEPS):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        with patch.multiple(pw.phone, take=lambda nn: None, opened=lambda nn, url: None, used=lambda nn, act: act(), axe=glass.axe, device=lambda: "U",
                            run=lambda *a: None, unplugged=glass.unplugged, screen=list, found=lambda things, words: ("Done", "", "", True, 329, 791, 40, 38)), \
                patch.object(pw.Between, "ask", lambda page, act, *args: glass(act, *args)), patch.object(pw.time, "sleep", lambda s: None):
            return pw.walked({"at": "http://localhost:1", "steps": steps, "folder": folder.name}, {n: "http://localhost:1/p" for n in fields})

    # The flow I ruled: keyboard up, code typed, keyboard closed, then no further than the last field.
    def test_a_field_is_typed_in_under_its_keyboard_and_pictured_in_order(self):
        glass = Glass()
        got = self.walk(glass)
        self.assertEqual((got["wrong"], got["shots"]), ([], ["02-keyboard-up-phone-en.png", "02-code-typed-phone-en.png", "02-keyboard-closed-phone-en.png"]))
        # Guards: words typed from the Mac, whose keyboard put the phone's own away, and lost some of them.
        self.assertEqual((glass.held, glass.mac, glass.screen), ("000000", False, "Code"))

    def test_each_of_the_three_faults_is_named_and_a_long_form_passes(self):
        self.assertIn('hides the field "Code"', self.walk(Glass(field=380))["wrong"][0])
        self.assertIn('no swiping shows its main button, "Confirm"', self.walk(Glass(button=900))["wrong"][0])
        self.assertIn("stays displaced, 40 points", self.walk(Glass(off=40))["wrong"][0])
        # Guards: a good long form failed, its button four swipes away.
        self.assertEqual(self.walk(Glass(button=900, roll=180))["wrong"], [])

    # Guards: a date, which raises no keyboard, and a curly apostrophe in a step: each stopped a good path.
    def test_a_date_is_filled_with_no_keyboard_and_a_curly_apostrophe_reads_straight(self):
        glass = Glass()
        got = self.walk(glass, steps=[*STEPS[:2], [3, "see", "Enter the code we’ve texted", ""], [4, "type", "Due date", "2026-03-21"], [5, "type", "Code", "000000"], [6, "press", "Confirm", ""]])
        self.assertEqual((got["wrong"], glass.born, glass.held), ([], "2026-03-21", "000000"))
        self.assertIn("02-code-typed-phone-en.png", got["shots"])

    # Guards: a choice picked, which changes no word of its page, read as a dead button.
    def test_a_choice_counts_once_picked_and_never_when_picked_already(self):
        steps = [STEPS[0], [2, "press", "Large", ""], [3, "press", "Start", ""], *[[n + 1, *step] for n, *step in STEPS[3:]]]
        self.assertEqual(self.walk(Glass(picked="false"), (3,), steps)["wrong"], [])
        already = Glass(picked="true")
        already.axe = lambda *a: None
        # Its wait passes at once.
        with patch.object(pw.time, "time", itertools.count().__next__):
            self.assertIn('"Large" changes nothing', self.walk(already, (3,), steps)["wrong"][0])

    # Guards: a widget refusing us for too many tries.
    def test_the_phone_gets_our_page_whole_and_no_vendor_window(self):
        site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=site.serve_forever, daemon=True).start()
        page = pw.Between(f"http://127.0.0.1:{site.server_port}")
        for one in (site, page):
            self.addCleanup(one.server_close)
            self.addCleanup(one.shutdown)
        with urllib.request.urlopen(page.here + "/p") as answer:
            self.assertIn("frame-src 'none'; base-uri 'none'", answer.headers["content-security-policy"])
            self.assertIn(b'<head><script src="/__walk.js"></script><title>Our page', answer.read())
        # What the page is asked reaches it, and what it says comes back.
        said = []
        asking = threading.Thread(target=lambda: said.append(page.ask("holds", "Code")))
        asking.start()
        with urllib.request.urlopen(page.here + "/__walk") as answer:
            asked = json.load(answer)
        self.assertEqual((asked["act"], asked["args"]), ("holds", ["Code"]))
        urllib.request.urlopen(page.here + "/__walk", data=json.dumps({"id": asked["id"], "said": "000000"}).encode()).close()
        asking.join(5)
        self.assertEqual(said, ["000000"])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *sys.argv[1:]])
