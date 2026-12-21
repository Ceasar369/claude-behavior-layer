#!/usr/bin/env python3
"""Reason: a bug that really happened. Check a picture a library page names shows on it, and nothing outside is sent."""

import html
import os
import re
import sys
import tempfile
import unittest
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import page  # noqa: E402

lib = page.tool("library-page")

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 32
PAGE = """# Compare MCP servers

Up: [[library-MOC|Library]]

## Each peer's way

### Peer A

Its server lists tools.

![[pictures/compare-mcp-servers/peer-a-1.png]]

### Peer B

![[vendors/peer-b/peer-b-1.png]]

![[pictures/compare-mcp-servers/gone.png]]

Source: https://example.com/mcp
"""


class Pictures(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = os.path.realpath(folder.name)
        self.library, self.captures = os.path.join(root, "library"), os.path.join(root, "captures")
        self.ours = self.write(self.library, "pictures/compare-mcp-servers/peer-a-1.png", PNG)
        self.theirs = self.write(self.captures, "vendors/peer-b/peer-b-1.png", PNG + b"peer-b")
        self.write(root, "secret.png", PNG)
        self.write(self.library, "notes.md", b"# secret")
        for name, value in (("LIBRARY", self.library), ("CAPTURES", self.captures)):
            self.addCleanup(setattr, lib, name, getattr(lib, name, None))
            setattr(lib, name, value)

    def write(self, root, rel, data):
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def sent(self, src):
        """What 1100 streams for an address the page draws, or None."""
        return lib.raw(urllib.parse.urlsplit(html.unescape(src)).path)

    def test_each_named_picture_shows_where_it_is_named(self):
        drawn = lib.reading("compare-mcp-servers", "Compare MCP servers", [], PAGE)
        srcs = re.findall(r'<img[^>]* src="([^"]+)"', drawn)
        self.assertEqual([self.sent(s) for s in srcs], [self.ours, self.theirs])
        # Each sits under its peer, in the page's order.
        self.assertLess(drawn.index("<h3>Peer A</h3>"), drawn.index(srcs[0]))
        self.assertLess(drawn.index(srcs[0]), drawn.index("<h3>Peer B</h3>"))
        self.assertLess(drawn.index("<h3>Peer B</h3>"), drawn.index(srcs[1]))
        self.assertIn("No picture at pictures/compare-mcp-servers/gone.png", drawn)

    def test_nothing_outside_the_two_folders_or_not_a_picture_is_sent(self):
        for rel in ("../secret.png", "%2e%2e/secret.png", "notes.md", "/etc/hosts", ""):
            self.assertIsNone(lib.raw(f"/library/pic/{rel}"), rel)
        self.assertIsNone(lib.raw("/files/pic/vendors/peer-b/peer-b-1.png"))


if __name__ == "__main__":
    unittest.main()
