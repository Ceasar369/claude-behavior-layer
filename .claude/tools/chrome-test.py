#!/usr/bin/env python3
"""Check chrome.py reads a profile's key and saved accounts as Chrome stores them, and picks a site's or an inbox's profile."""

import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chrome  # noqa: E402
import chrome_sites  # noqa: E402


class Key(unittest.TestCase):
    def kept(self, write):
        real = chrome.newest
        chrome.newest = lambda store, wanted=None: {chrome.KEY: write} if write else {}
        self.addCleanup(setattr, chrome, "newest", real)

    # Guards: a latin-1 or a UTF-16 value reads whole; a deleted key, or none, reads as no key.
    def test_a_key_reads_whole_or_empty(self):
        self.kept((7, 1, b"\x01abc-123"))
        self.assertEqual(chrome.key("Profile 6"), "abc-123")
        self.kept((7, 1, b"\x00" + "abc".encode("utf-16-le")))
        self.assertEqual(chrome.key("Profile 6"), "abc")
        self.kept(None)
        self.assertEqual(chrome.key("Profile 6"), "")
        self.kept((7, 0, b""))
        self.assertEqual(chrome.key("Profile 6"), "")


class Logins(unittest.TestCase):
    # Guards: a site's accounts are its own and its subdomains', each once, and a site I said never to save is none.
    def test_each_account_of_a_site_once(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.object(chrome, "CHROME", home):
            os.makedirs(os.path.join(home, "Profile 6"))
            for name, rows in (("Login Data", [("https://auth.site.test/in", "a@x.test", 0)]),
                               ("Login Data For Account", [("https://site.test/", "a@x.test", 0),
                                                           ("https://site.test/", "b@x.test", 0),
                                                           ("https://site.test/", "", 1),
                                                           ("https://notsite.test/", "c@x.test", 0)])):
                db = sqlite3.connect(os.path.join(home, "Profile 6", name))
                db.execute("CREATE TABLE logins (origin_url, username_value, blacklisted_by_user)")
                db.executemany("INSERT INTO logins VALUES (?, ?, ?)", rows)
                db.commit()
                db.close()
            self.assertEqual(chrome.logins("Profile 6", "site.test"), ["a@x.test", "b@x.test"])
            self.assertEqual(chrome.logins("Profile 6", "other.test"), [])
            self.assertEqual(chrome.logins("Profile 9", "site.test"), [])


MAP = """
| Inbox | Receives | Address | Directory | Chrome label |
|---|---|---|---|---|
| Gmail | me@mail.test | `mail.test` | `Default` | Mine |
| Outlook | b@firm.test, team@firm.test | `office.test` | `Profile 6` | Firm |
| Outlook | a@firm.test | `office.test` | `Default` | Mine |

| Site | Address | Directory | Chrome label |
|---|---|---|---|
| Shop, as me@mail.test | `shop.test` | `Profile 1` | Other |
| Shop's desk | `desk.shop.test` | `Profile 6` | Firm |
"""


class Sites(unittest.TestCase):
    def setUp(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(MAP)
        self.addCleanup(os.remove, f.name)
        held = mock.patch.object(chrome_sites, "MAP", f.name)
        held.start()
        self.addCleanup(held.stop)

    def picked(self, what):
        return [(r["name"], r["directory"]) for r in chrome_sites.holding(what)]

    # Guards: a session opened Profile 1 for a plus-tagged Gmail address, and took an alias for another person's inbox.
    def test_an_email_address_picks_the_one_inbox_receiving_it(self):
        self.assertEqual(self.picked("me+walk8@mail.test"), [("Gmail", "Default")])
        self.assertEqual(self.picked("Team+walk1@firm.test"), [("Outlook", "Profile 6")])
        self.assertEqual(self.picked("nobody@firm.test"), [])

    def test_a_site_picks_its_longest_address(self):
        self.assertEqual(self.picked("https://desk.shop.test/in"), [("Shop's desk", "Profile 6")])
        self.assertEqual(self.picked("www.shop.test"), [("Shop, as me@mail.test", "Profile 1")])
        self.assertEqual(self.picked("office.test"), [("Outlook", "Profile 6"), ("Outlook", "Default")])
        self.assertEqual(self.picked("notshop.test"), [])

    def test_a_plain_name_picks_its_rows(self):
        self.assertEqual(self.picked("Gmail"), [("Gmail", "Default")])
        self.assertEqual(self.picked("shop desk"), [("Shop's desk", "Profile 6")])
        self.assertEqual(self.picked("mail"), [])
        self.assertEqual(self.picked("https://gmail/"), [])


if __name__ == "__main__":
    unittest.main()
