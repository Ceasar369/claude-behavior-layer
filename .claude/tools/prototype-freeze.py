#!/usr/bin/env python3
"""prototype-freeze.py — a real page no prototype can import, frozen whole, for a prototype to show before and after."""

import argparse
import hashlib
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from html import escape

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import ports  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
from prototypes import APP, BASE, SUBJECT  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
USAGE = """\
  prototype-freeze.py page <subject> <address> ...   1100's pages, as /p/clarify/02 or /agenda
  prototype-freeze.py copy <subject>                 the subject's own copy of the docs, to rework; prints its two places
  prototype-freeze.py docs NN <subject> <page> ...   each docs page frozen twice: today's, and the copy's

A docs page is its address under /docs, as lists/rename-a-list, or
api/lists for the API tab. Today's comes from band 00, the reworked one
from the copy, whose pages and API file are free to edit. A mermaid chart,
drawn after 1100's page, is missing.

The files land in code/prototypes/<subject>/frozen/, each path printed, and
code/prototypes/src/shells/frozen-page.tsx draws them. A freeze never
rewrites one an earlier generation draws."""

SITE = os.path.join(registry.ROOT, "code", "docs")
SPEC = os.path.join(registry.ROOT, "code", "api")
TODAY = 2200 + ports.SHIFT
STYLES = "/docs/@id/__x00__virtual:ssr-css.css?direct"
# What a docs server needs no link to: what is copied, what it writes, and its own setting of a port.
OWN = {"pages", "dist", ".env", "tsconfig.json"}
WAIT = 45
# The dev script's own guard: every server stays on 127.0.0.1.
LOCAL = ("data:text/javascript,import{Server}from'node:net';const{listen}=Server.prototype;"
         "Server.prototype.listen=function(...a){return(typeof(a[0])==='number'&&typeof(a[1])!=='string')"
         "?listen.call(this,a[0],'127.0.0.1',...a.slice(1)):listen.apply(this,a)}")


def fail(said: str) -> None:
    sys.exit(f"prototype-freeze.py: {said}")


def folder(subject: str) -> str:
    at = os.path.join(APP, subject)
    if not re.fullmatch(SUBJECT, subject) or not os.path.isdir(at):
        fail(f"no prototype is named {subject}.")
    return at


def copy(subject: str) -> str:
    """The subject's copy of the docs, made once. Its folder."""
    at = folder(subject)
    docs, api = os.path.join(at, "docs"), os.path.join(at, "api")
    if not os.path.isdir(docs):
        made = tempfile.mkdtemp(dir=at, prefix="docs.")
        shutil.copytree(os.path.join(SITE, "pages"), os.path.join(made, "pages"))
        for name in os.listdir(SITE):
            if name not in OWN:
                os.symlink(os.path.join(SITE, name), os.path.join(made, name))
        # Its settings name their parent by a path, which only the real place can follow.
        with open(os.path.join(SITE, "tsconfig.json")) as f:
            text = re.sub(r'"(\.\.?/[^"]*)"', lambda m: f'"{os.path.normpath(os.path.join(SITE, m.group(1)))}"', f.read())
        with open(os.path.join(made, "tsconfig.json"), "w") as f:
            f.write(text)
        os.makedirs(api, exist_ok=True)
        for name in os.listdir(SPEC):
            to = os.path.join(api, name)
            if not os.path.lexists(to):
                (shutil.copy if name == "openapi.json" else os.symlink)(os.path.join(SPEC, name), to)
        os.rename(made, docs)
    return docs


def keep(subject: str, page: str, look: str, html: str) -> None:
    """One frozen page, written, its path printed."""
    to = os.path.join(folder(subject), "frozen")
    os.makedirs(to, exist_ok=True)
    name = re.sub(r"[^a-z0-9]+", "-", page.lower()).strip("-") or "home"
    html = re.sub(r"<script\b[\s\S]*?</script>", "", html)
    # Named by what it holds: a later generation's freeze of the same page never rewrites the file an earlier one draws.
    path = os.path.join(to, f"{name}.{look}.{hashlib.sha256(html.encode()).hexdigest()[:8]}.html")
    with open(path, "w") as f:
        f.write(html)
    print(os.path.relpath(path, registry.ROOT))


def pages(subject: str, addresses: list) -> None:
    """Each of 1100's pages, as Chrome holds it once its scripts ran."""
    folder(subject)
    with tempfile.TemporaryDirectory() as own:
        for address in addresses:
            if not address.startswith("/"):
                fail(f"{address} is no address of 1100's. It opens with a slash, as /p/clarify/02.")
            try:
                got = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run",
                                      f"--user-data-dir={own}", "--window-size=1920,1080", "--timeout=5000",
                                      "--dump-dom", f"http://127.0.0.1:{serve.PORT}{address}"],
                                     capture_output=True, text=True, timeout=30).stdout
            except subprocess.TimeoutExpired:
                got = ""
            if "<style" not in got:
                fail(f"1100 drew nothing at {address}.")
            keep(subject, address.removeprefix("/p/"), "today", placed(got, address))


def get(url: str) -> str:
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode()


def placed(html: str, address: str) -> str:
    """HTML naming its own address, by which frozen-page.tsx finds the page a link of another leads to."""
    return html.replace("<html", f'<html data-address="{escape(address)}"', 1)


def files(port: int, subject: str, css: str) -> str:
    """CSS, each file it names on its docs server kept beside the subject's frozen pages, and named where the app serves it."""
    # Only the docs server answers /docs/…: from the prototypes app, Inter's file was a 404 on every check.
    to = os.path.join(folder(subject), "frozen", "files")
    os.makedirs(to, exist_ok=True)

    def kept(m: re.Match) -> str:
        name = os.path.basename(m.group(1))
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{m.group(1)}", timeout=30) as r, \
                open(os.path.join(to, name), "wb") as f:
            f.write(r.read())
        return f"url({BASE}{subject}/frozen/files/{name})"
    return re.sub(r"""url\(["']?(/docs/[^)"']+)["']?\)""", kept, css)


def frozen(port: int, page: str, subject: str) -> str:
    """One docs page as its server draws it, its styles inside."""
    html = get(f"http://127.0.0.1:{port}/docs/{page}")
    if "<h1" not in html:
        said = re.search(r'\\"message\\":\\"(.*?)\\"', html)
        raise ValueError(said.group(1)[:300] if said else "the page came back empty")
    css = files(port, subject, get(f"http://127.0.0.1:{port}{STYLES}"))
    return placed(re.sub(r"<link[^>]*stylesheet[^>]*>", lambda _: f"<style>{css}</style>", html, count=1), f"/docs/{page}")


def waited(port: int, page: str, subject: str, alive=lambda: True) -> str:
    """A page, asked again while its server warms up. What it last said, once it never came."""
    end, said = time.time() + WAIT, ""
    while time.time() < end and alive():
        try:
            return frozen(port, page, subject)
        except (OSError, ValueError, urllib.error.URLError) as e:
            said = str(e)
            time.sleep(0.5)
    fail(f"{page} never came from {port}: {said or 'its server ended'}.")


def settings() -> dict:
    """Band 00's own docs settings, so the copy shows the pages band 00 shows."""
    out = {}
    try:
        with open(os.path.join(SITE, ".env")) as f:
            for line in f:
                key, eq, value = line.strip().partition("=")
                if eq and not key.startswith("#"):
                    out[key] = value.strip("\"'")
    except OSError:
        pass
    return out


def take(nn: str, subject: str, wanted: list) -> None:
    """Each docs page, twice: band 00's, and the copy's, off a server of its own."""
    docs = os.path.join(folder(subject), "docs")
    if not os.path.isdir(docs):
        fail(f"{subject} has no copy of the docs yet: prototype-freeze.py copy {subject}.")
    port = 2200 + int(nn) + ports.SHIFT
    if ports.answering(port):
        fail(f"{port} is taken by your own docs server. Stop it, then take the pages again.")
    env = {**os.environ, **settings(), "PORT": str(port), "DOCS_STORE": f"dev-{port}",
           "NODE_OPTIONS": f"--import={LOCAL} --import=./own-store.ts"}
    cli = os.path.join(os.path.realpath(os.path.join(SITE, "node_modules", "zudoku")), "cli.js")
    server = subprocess.Popen(["node", cli, "dev", "--port", str(port)], cwd=docs, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        for page in (p.strip("/") for p in wanted):
            keep(subject, page, "today", waited(TODAY, page, subject))
            keep(subject, page, "reworked", waited(port, page, subject, lambda: server.poll() is None))
    finally:
        try:
            os.killpg(server.pid, signal.SIGTERM)
        except OSError:
            pass


def main() -> None:
    args = sys.argv[1:]
    if args[:1] in (["-h"], ["--help"]):
        argparse.ArgumentParser(description=__doc__, epilog=USAGE,
                                formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    if len(args) == 2 and args[0] == "copy":
        docs = copy(args[1])
        print(f"Rework the docs pages in {os.path.relpath(os.path.join(docs, 'pages'), registry.ROOT)}/.\n"
              f"Rework the API tab's words in {os.path.relpath(os.path.join(os.path.dirname(docs), 'api', 'openapi.json'), registry.ROOT)}.")
    elif len(args) >= 4 and args[0] == "docs" and re.fullmatch(r"\d{2}", args[1]):
        take(args[1], args[2], args[3:])
    elif len(args) >= 3 and args[0] == "page":
        pages(args[1], args[2:])
    else:
        fail("say page <subject> <address> ..., copy <subject>, or docs NN <subject> <page> ...")


if __name__ == "__main__":
    main()
