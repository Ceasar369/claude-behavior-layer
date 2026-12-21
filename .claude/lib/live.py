#!/usr/bin/env python3
"""live.py — a page's contract, and the picture 1100 keeps of each open page."""

import collections
import hashlib
import html
import os
import re
import stat
import sys
import threading
import time
import traceback

import page
import reader
import serve

# Every script the pages on the contract share or own, one file each:
# lib/page.py's folder. Each style sits beside it, in page.STYLES.
SCRIPTS = page.SCRIPTS
# A picture this many seconds old is drawn afresh and compared, whatever
# was written: the safety net for a file its page forgot to name.
CHECK = 25
# A picture drawn this beat, and this young, is answered as it is, its
# files and looks unread: a page's key and the page itself, asked a moment
# apart, are one draw, however fast its files are written. Every beat
# reads them again, so no write and no look is ever passed over.
YOUNG = 0.2
# A watch takes the pulse's word that no file was written, and reads every
# file itself once its last read is this many seconds old, the pulse's recheck.
REREAD = 3
# A page nobody asked about for this long is forgotten, its picture with it.
FORGOTTEN = 600
# A file a page names is heard for this long after its page was last asked about.
HEARD = 60
# How many presses' answers are kept, for the same press sent again.
PRESSES = 256
# How long the same press, sent again, waits on the first one's answer.
PRESSING = 120
# What a press answers at an address that takes none, when its take
# raised, and when the same press, sent again, outwaited the first.
NO_PRESS = "Nothing at this address takes a press."
FAILED = "This press failed. The log holds the whole error."
STILL = "This press is still running. Nothing more was done."
# What each kind of shared file goes as.
KINDS = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}
ASSET = re.compile(r"/pages/([\w-]+\.(?:js|css))")

# Each shared file as first read, and each failure already in the log.
ASSETS: dict = {}
LOGGED: set = set()


def logged(name: str, what: str) -> None:
    """The error being handled, into the server's log, once per name."""
    if len(LOGGED) > 512:
        LOGGED.clear()
    if name not in LOGGED:
        LOGGED.add(name)
        print(f"{serve.stamp()} live: {what} failed", file=sys.stderr)
        traceback.print_exc()


def asset(name: str) -> tuple:
    """One file of .claude/pages/, as (its bytes, their mark), read once per process."""
    # 1100 serves the scripts it started with, as it runs the Python it started with.
    if name not in ASSETS:
        with open(page.where(name), "rb") as f:
            raw = f.read()
        ASSETS[name] = (raw, hashlib.sha1(raw).hexdigest()[:12])
    return ASSETS[name]


def read_all() -> None:
    """Every shared file, read as 1100 starts."""
    # One first asked for after an edit whose restart failed would go out beside the old Python.
    for folder in (page.SCRIPTS, page.STYLES):
        for name in os.listdir(folder):
            if os.path.splitext(name)[1] in KINDS:
                asset(name)
                page.shared(name)


read_all()


def src(name: str) -> str:
    """Where a page loads one such file from, its mark in the address."""
    # A changed script is a changed address, so an open page learns its own code changed.
    return f"/pages/{name}?v={asset(name)[1]}"


def watch(session: str = "") -> str:
    """What opens a page on the contract, first in its body: its watch, then the shared script."""
    # `session` is an id, never a number: my unsent words belong to the session, and a number is used again.
    # serve.KEY reads a page's first data-key, so no element before this one may carry one.
    return (f'<div id="watch" data-key="whole" data-session="{html.escape(session)}" hidden></div>\n'
            f'<script src="{src("live.js")}"></script>\n')


def part(what: str, fn, *args) -> str:
    """One part of a page: what `fn` draws, or one line saying `what` failed."""
    try:
        return fn(*args)
    except Exception as e:
        line = f"{type(e).__name__}: {e}"
        logged(f"{what}: {line}", f"the draw of {what.lower()}")
        return (f'<p class="note">{html.escape(what)} failed to draw: {html.escape(line)}. '
                'The log holds the whole error.</p>')


def failed(line: str) -> str:
    """The page a draw that raised whole answers with, in the shell."""
    # It still wears its watch, so it draws again once a file it names is written.
    return page.render("00-failed", [("", watch() + '<p class="note">This page failed to draw. The log holds '
                                      f'the whole error.</p><pre class="doc">{html.escape(line)}</pre>')], refresh=0)


def mark(path: str):
    """One file's mark: which file it is, its size, and when it was last written; None while missing."""
    # A folder's mark moves when a name in it is added, removed, renamed or swapped, a status line's aside.
    st = page.registry.stood(path)
    if st is None:
        return None
    if stat.S_ISDIR(st.st_mode):
        return st.st_ino, page.registry.kept(path, inside)
    return st.st_ino, st.st_size, st.st_mtime_ns


def inside(folder: str):
    """Each name in a folder and which file it is, a session's status line and a file half swapped in aside."""
    # Each running session swaps its status line in every few seconds, and the page showing one names that file.
    try:
        with os.scandir(folder) as found:
            return frozenset((e.name, e.inode()) for e in found if e.name != page.registry.STATUSLINE
                             and not (e.name.startswith(".") and e.name.endswith(".tmp")))
    except OSError:
        return None


class Page:
    """One page's contract: its address, draw, files, looks, take, acts and rest."""
    # `draw` reads files and answers already in hand; it starts no program and draws nothing that ticks.
    # `files` names every file and folder whose write can move the picture; a later file is named by its folder.
    # `looks` answer what no file carries, from an answer already in hand, on every beat.
    # `take` answers "" once done, a sentence when refused, a serve.Said, or a serve.Typing.
    # `acts` puts the page ahead of what I only read; `rest` is the least seconds a picture stands.
    # A change landing during the rest is drawn as the rest ends.

    def __init__(self, at: str, draw, files=None, looks=(), take=None, query: bool = False,
                 acts: bool | None = None, rest: float = 0):
        self.at, self.draw, self.files, self.take, self.query = re.compile(at), draw, files, take, query
        self.looks = tuple(looks)
        self.acts, self.rest = take is not None if acts is None else acts, rest

    def marks(self, path: str, args: tuple) -> tuple:
        """What this page's files and looks read as now; one that raises reads as its error."""
        try:
            files = tuple((f, mark(f)) for f in (self.files(*args) if self.files else ()))
        except Exception as e:
            logged(f"files {path} {type(e).__name__}", f"the files of {path}")
            files = ((f"{type(e).__name__}: {e}", None),)
        return files, self.looked(path)

    def looked(self, path: str) -> list:
        """What this page's looks read as now."""
        seen = []
        for look in self.looks:
            try:
                seen.append(look())
            except Exception as e:
                logged(f"look {path} {type(e).__name__}", f"a look of {path}")
                seen.append(f"{type(e).__name__}: {e}")
        return seen

    def drawn(self, path: str, args: tuple):
        """This page's picture, drawn now. A draw that raises answers failed()."""
        try:
            return self.draw(*args)
        except Exception as e:
            line = f"{type(e).__name__}: {e}"
            logged(f"draw {path} {line}", f"the draw of {path}")
            return failed(line)


class Picture:
    """One open page's last picture, and serve.COUNT as its files' marks were read, and when."""
    __slots__ = ("key", "body", "marks", "drawn", "beat", "asked", "count", "read")

    def __init__(self, key: str, body, marks: tuple, now: float, beat: int = 0, count: int = -1,
                 read: float = 0):
        self.key, self.body, self.marks, self.drawn, self.beat, self.asked = key, body, marks, now, beat, now
        self.count, self.read = count, read

    def moved(self) -> list:
        """Each file whose mark moved, of those the pulse heard written since, or does not watch."""
        heard, count = serve.HEARING.get, self.count
        return [f for f, was in self.marks[0] if heard(f, count + 1) > count
                and not (was is None and serve.absent(f, count)) and mark(f) != was]


class Table:
    """Every page on the contract, and each open one's picture."""

    def __init__(self, pages):
        self.pages = list(pages)
        self.lock = threading.Lock()
        # Each open page's picture, by its whole address.
        self.kept: dict = {}
        # Each press by its id: whether it is answered, and its answer.
        self.pressed: collections.OrderedDict = collections.OrderedDict()
        # One lock per pane typed into, by its session's number.
        self.typing: dict = {}
        # When each page that moved with no file written was last named.
        self.named: dict = {}
        # Each resting page whose change waits for its rest to end.
        self.owed: set = set()

    def find(self, path: str):
        """The page at `path` and what its address hands it, or None."""
        bare, _, query = path.partition("?")
        for page in self.pages:
            if m := page.at.fullmatch(bare):
                return page, (*m.groups(), query) if page.query else m.groups()
        return None

    def picture(self, path: str):
        """The picture of the page at `path`, or None when the table holds no such page."""
        # The marks are read before the draw, so a write landing during it is seen by the next ask.
        found = self.find(path)
        if found is None:
            return None
        page, args = found
        now, beat, held = time.time(), serve.BEATS[0], self.kept.get(path)
        if held and held.beat == beat and 0 <= now - held.drawn < YOUNG:
            held.asked = now
            return held
        count = serve.COUNT[0]
        heard = held and getattr(serve.WATCHING, "on", False) and 0 <= now - held.read < REREAD
        read = now
        if heard and not held.moved():
            marks, read = (held.marks[0], page.looked(path)), held.read
        elif heard and 0 <= now - held.drawn < page.rest:
            self.owe(path, page.rest - (now - held.drawn))
            held.asked = now
            return held
        else:
            marks = page.marks(path, args)
        if held and held.marks == marks and 0 <= now - held.drawn < CHECK:
            held.asked, held.count, held.read = now, count, read
            return held
        if held and 0 <= now - held.drawn < page.rest:
            self.owe(path, page.rest - (now - held.drawn))
            held.asked = now
            return held
        body = page.drawn(path, args)
        got = Picture(serve.worn(body), body, marks, now, beat, count, read)
        if held and held.marks == marks and held.key != got.key and now - self.named.get(path, 0) >= 60:
            self.named[path] = now
            print(f"{serve.stamp()} live: {path} moved with no file it names written", file=sys.stderr, flush=True)
        with self.lock:
            self.kept[path] = got
            for old in [p for p, k in self.kept.items() if not 0 <= now - k.asked < FORGOTTEN]:
                del self.kept[old]
        return got

    def owe(self, path: str, left: float) -> None:
        """One beat as the rest of the page at `path` ends, so a change it rested through is drawn."""
        with self.lock:
            if path in self.owed:
                return
            self.owed.add(path)

        def due():
            with self.lock:
                self.owed.discard(path)
            reader.moved()
        waits = threading.Timer(left + 0.01, due)
        waits.daemon = True
        waits.start()

    def rank(self, path: str) -> int:
        """The page's place in the server's line: READ for one I only read, else ACT."""
        found = self.find(path)
        return serve.READ if found and not found[0].acts else serve.ACT

    def route(self, path: str):
        """What `path` answers: a shared file, a page's picture, or None."""
        if got := self.still(path):
            return got[:2]
        got = self.picture(path)
        return None if got is None else got.body

    def still(self, path: str):
        """The shared file at `path`, as (its bytes, its type, whether the address names its very mark), or None."""
        bare, _, query = path.partition("?")
        m = ASSET.fullmatch(bare)
        try:
            return m and (asset(m.group(1))[0], KINDS[os.path.splitext(m.group(1))[1]], query == f"v={asset(m.group(1))[1]}")
        except OSError:
            return None

    def keyof(self, path: str):
        """The key of the page at `path`, or None when the table holds none."""
        got = self.picture(path)
        return None if got is None else got.key

    def hears(self) -> list:
        """Every file named by a page asked about in the last HEARD seconds."""
        now = time.time()
        with self.lock:
            open_now = [k for k in self.kept.values() if 0 <= now - k.asked < HEARD]
        return [f for k in open_now for f, _ in k.marks[0]]

    def take(self, form: dict, path: str):
        """A press at `path`, answered by its page's take, or None when the table holds no page there."""
        # A press naming its id acts once: sent again, it waits off the queue for the first answer.
        # A take that types is held to one press at a time per pane.
        found = self.find(path)
        if found is None:
            return None
        page, args = found
        if page.take is None:
            return NO_PRESS
        sent = (form.get("press") or [""])[0]
        flight = None
        if sent:
            with self.lock:
                flight = self.pressed.get(sent)
                first = flight is None
                if first:
                    flight = self.pressed[sent] = [threading.Event(), STILL]
                    while len(self.pressed) > PRESSES:
                        self.pressed.popitem(last=False)
            if not first:
                if flight[0].is_set():
                    return flight[1]
                return serve.Typing(lambda: flight[1] if flight[0].wait(PRESSING) else STILL)

        def done(answer):
            if flight:
                flight[1] = answer
                flight[0].set()
            return answer

        try:
            # A press is posted to the bare address: its take gets no query.
            answer = page.take(*(args[:-1] if page.query else args), form)
        except Exception:
            done(FAILED)
            raise
        if not isinstance(answer, serve.Typing):
            return done(answer)
        with self.lock:
            pane = self.typing.setdefault(args[0] if args else path, threading.Lock())
        outside, inside = answer.outside, answer.inside

        def typed():
            with pane:
                try:
                    return outside()
                except Exception:
                    print(f"{serve.stamp()} live: a press at {path} failed", file=sys.stderr)
                    traceback.print_exc()
                    return FAILED

        def after(said):
            try:
                return done(inside(said) if inside else said)
            except Exception:
                done(FAILED)
                raise

        return serve.Typing(typed, after)

    def riding(self, route=None, keyof=None, take=None, hears=None) -> dict:
        """What serve.run takes as route, keyof, take, hears, rank and still: this table first, then the older four."""
        def routed(path: str):
            got = self.route(path)
            return got if got is not None else route(path) if route else None

        def keyed(path: str):
            got = self.keyof(path)
            return got if got is not None else keyof(path) if keyof else None

        def took(form: dict, path: str = "/"):
            got = self.take(form, path)
            return got if got is not None else take(form, path) if take else NO_PRESS

        def heard() -> list:
            return self.hears() + (hears() if hears else [])

        return {"route": routed, "keyof": keyed, "take": took, "hears": heard, "rank": self.rank,
                "still": self.still}
