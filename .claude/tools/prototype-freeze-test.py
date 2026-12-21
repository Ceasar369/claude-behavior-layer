#!/usr/bin/env python3
"""Reason: a bug that really happened. A frozen docs page loads every file it names, and a second freeze never rewrites the first."""

import contextlib
import http.server
import importlib.util
import io
import os
import re
import shutil
import tempfile
import threading
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("freeze", os.path.join(HERE, "prototype-freeze.py"))
freeze = importlib.util.module_from_spec(spec)
spec.loader.exec_module(freeze)

FONT = b"wOF2 Inter's own bytes"
# A docs server's page as The docs tool draws it: its styles name Inter's file and the site's mark by the server's own addresses.
SITE = {
    "/docs/team/settings": b'<html><head><link rel="stylesheet" href="/s.css"></head><body><h1>Settings</h1></body></html>',
    freeze.STYLES: b"@font-face{src:url(/docs/@fs/Users/me/node_modules/inter/files/inter-latin-wght-normal.woff2)}"
                   b'.logo{background:url("/docs/mark.svg")}.x{background:url(data:image/png;base64,AA)}',
    "/docs/@fs/Users/me/node_modules/inter/files/inter-latin-wght-normal.woff2": FONT,
    "/docs/mark.svg": b"<svg/>",
}


@contextlib.contextmanager
def docs_server():
    """A made-up docs server serving SITE, and a made-up prototypes app holding subject trial; the server's port."""
    class Docs(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = SITE.get(self.path)
            self.send_response(200 if body is not None else 404)
            self.end_headers()
            self.wfile.write(body or b"")

        def log_message(self, *a):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Docs)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root = os.path.realpath(tempfile.mkdtemp(prefix="freeze-"))
    app = os.path.join(root, "code", "prototypes")
    os.makedirs(os.path.join(app, "trial"))
    try:
        with patch.object(freeze, "APP", app), patch.object(freeze.registry, "ROOT", root):
            yield server.server_port
    finally:
        server.shutdown()
        server.server_close()
        shutil.rmtree(root, ignore_errors=True)


def kept(html: str) -> str:
    """The path keep() printed for HTML, frozen as trial's team/settings, today's."""
    with contextlib.redirect_stdout(io.StringIO()) as said:
        freeze.keep("trial", "team/settings", "today", html)
    return os.path.join(freeze.registry.ROOT, said.getvalue().strip())


class FrozenDocsPage(unittest.TestCase):
    # Guards: a frozen docs page asking 1400 for Inter at /docs/@fs/…, a 404 no check ever read clean.
    def test_every_file_its_styles_name_is_kept_beside_it_and_named_where_the_app_serves_it(self):
        with docs_server() as port:
            html = freeze.frozen(port, "team/settings", "trial")
            self.assertNotIn("url(/docs/", html.replace('"', ""))
            for name, body in (("inter-latin-wght-normal.woff2", FONT), ("mark.svg", b"<svg/>")):
                address = f"/proto/trial/frozen/files/{name}"
                self.assertIn(address, html)
                with open(os.path.join(freeze.APP, address.removeprefix("/proto/")), "rb") as f:
                    self.assertEqual(f.read(), body)
            self.assertIn("url(data:image/png;base64,AA)", html)

    # Guards: generation 2's freeze of the Settings page rewrote the file generation 1 drew, so it showed g2's words.
    def test_a_second_freeze_of_a_page_leaves_the_first_as_it_was(self):
        with docs_server():
            first = kept("<h1>Generation 1</h1>")
            second = kept("<h1>Generation 2</h1>")
            with open(first) as f:
                self.assertEqual(f.read(), "<h1>Generation 1</h1>")
            self.assertNotEqual(first, second)
            self.assertEqual(kept("<h1>Generation 1</h1>"), first)
            self.assertTrue(re.fullmatch(r"team-settings\.today\.\w{8}\.html", os.path.basename(first)), first)


if __name__ == "__main__":
    unittest.main()
