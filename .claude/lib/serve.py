#!/usr/bin/env python3
"""serve.py — one page server on one port, told of each move, and how any server starts and stops."""

import collections
import contextlib
import glob
import gzip
import hashlib
import html
import http.client
import http.server
import mimetypes
import os
import re
import resource
import select
import shutil
import signal
import socket
import socketserver
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse

import hear
import panes
import ports
import pressed_by
import reader

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Every server's pid and log, one folder each. A page's folder ends in its
# session's number, so a session's end deletes its own and nothing else.
SERVERS = os.path.join(ROOT, ".claude", "state", "servers")
# The key a page wears, as live.watch() writes it.
KEY = re.compile(r'data-key="([^"]*)"')
# A burst of writes is heard as one: a beat comes at most this often, and
# a write inside the gap waits it out, so none is ever missed.
GAP = 0.3
# Every beat this process's pulse has given. lib/live.py reads it: a
# picture is answered unread only within the beat it was drawn in.
BEATS = [0]
# Each file this process's pulse watches, by its path: the count, COUNT's,
# as its watch was set or its last write heard. A file counted no later than
# a read of it stands as read, so lib/live.py asks the disk for no such file.
HEARING: dict = {}
COUNT = [0]
# Set on a thread while it asks for a watch: a page opened reads its files.
WATCHING = threading.local()


# Each file named and not there: the nearest folder over it that is there
# and watched, and COUNT as both were seen. Making the file, or a folder on
# the way to it, writes that folder.
MISSING: dict = {}


def absent(path: str, count: int) -> bool:
    """Whether a file missing as COUNT stood at `count` still is: the folder vouching for it heard no write since."""
    folder, _ = MISSING.get(path, ("", 0))
    return HEARING.get(folder, count + 1) <= count


# A held /heard answers after this long, moved or not, and is asked again
# at once. A tab closed mid-hold frees its thread by then.
HOLD = 25
# How long a page drawn for its key is kept for the ask that follows.
KEPT = 2
# Who goes first in the line, Turns: a press, then a page I just opened, then
# one I act on, then one I only read, which gives way this many seconds at most.
PRESS, OPEN, ACT, READ = 0, 1, 2, 3
GIVES = 1.0
# A burst of draws is named in the log, once a minute at most: each address
# drawn, the page that asked and its browser, and how many watches are held
# then, so a flood says which page, and for whom.
BURST, BURST_SECONDS = 30, 10
# The most requests one server serves at once, presses apart: a press always
# lands. Past it, a request is told busy at once, and asks again. With no
# ceiling, 1100 can run out of threads.
MOST = 128
# An answer past this many bytes, of a kind made of words, goes gzipped.
SQUEEZE, WORDS = 1024, ("text/", "application/json", "application/javascript", "image/svg+xml")
# Past either, half of each ceiling, the log counts threads and open files,
# once a minute at most.
MANY_THREADS, MANY_FILES = 64, 2048
# What a page asked for past MOST shows, in the shell's own dark and dim.
BUSY = ('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="2">'
        '<body style="margin:0;padding:24px;background:#0f1115;color:#8b91a3;'
        'font:13px/1.45 ui-monospace,SFMono-Regular,Menlo,monospace">'
        '{port} is busy. This page asks again in two seconds.')
# 1100, the one page server, with the shift in force: 21100 while it holds.
# Every file that reaches it reads this.
PORT = 1100 + ports.SHIFT


def hashed(page: str) -> str:
    """The key of a page that wears none: a hash of the whole answer."""
    return hashlib.sha1(page.encode()).hexdigest()[:12]


def worn(page) -> str:
    """The key a page wears, unescaped as its browser's dataset.key reads it, else a hash of it."""
    if isinstance(page, tuple):
        body = page[0] if isinstance(page[0], bytes) else str(page[0]).encode()
        return hashlib.sha1(body).hexdigest()[:12]
    got = KEY.search(page)
    return html.unescape(got.group(1)) if got else hashed(page)


def stamp() -> str:
    """Now, as each of a server's own log lines opens: its date, then its time."""
    return time.strftime("%Y-%m-%d %H:%M:%S")


def address(kind: str, nn: str) -> str:
    """Where 1100 draws session NN's page of KIND, as its router parses it back."""
    return f"/p/{kind}/{nn}"


class Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
    """Requests side by side, so one held by /heard never blocks a click."""
    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request, client_address):
        """A request that failed past its handler, dated in the log."""
        print(f"{stamp()} serve: a request from {client_address[0]} failed", file=sys.stderr)
        traceback.print_exc()


class Turns:
    """One draw at a time, by rank, then by arrival: a press waits only on the draw running."""

    def __init__(self):
        self.cond = threading.Condition()
        self.busy = False
        self.waiting: list = []

    def first(self):
        """Who goes next, of those waiting."""
        now = time.monotonic()
        # A page I only read gives way GIVES seconds at most, so none waits forever.
        return min(self.waiting, key=lambda w: (ACT if w[0] == READ and now - w[1] >= GIVES else w[0], w[1]))

    @contextlib.contextmanager
    def take(self, rank: int):
        me = [rank, time.monotonic()]
        with self.cond:
            self.waiting.append(me)
            try:
                self.cond.wait_for(lambda: not self.busy and self.first() is me)
                self.busy = True
            finally:
                self.waiting.remove(me)
        try:
            yield
        finally:
            with self.cond:
                self.busy = False
                self.cond.notify_all()


class Typing:
    """Slow work a take or route hands back: `outside` runs off the draw queue, `inside` back on it."""

    def __init__(self, outside, inside=None):
        self.outside, self.inside = outside, inside

    def run(self) -> str:
        """Both halves, now: for a caller with no queue, a tool run alone."""
        said = self.outside()
        return self.inside(said) if self.inside else said


class Said(str):
    """A take's one line when it did what was asked, sent as a 200; a plain sentence is a refusal."""


class Pulse:
    """Every write a server's pages hear, heard once on one thread; a burst, or a recheck, is one beat."""

    def __init__(self, hears, recheck: float):
        # The recheck is the safety net for what no file carries: a pane closing, a port going down.
        self.beat = 0
        self.cond = threading.Condition()
        # A byte written here ends the wait for a write: renew().
        self.renewed = os.pipe()
        for fd in self.renewed:
            os.set_blocking(fd, False)
        # The watch, and each file it is set on, by its path: kept from one
        # beat to the next, so a beat opens only what it was not set on yet.
        self.kq, self.held = None, {}
        threading.Thread(target=self.listen, args=(hears, recheck), daemon=True).start()

    def renew(self) -> None:
        """End the wait now, so the watch is set again on what `hears` names now, and a beat follows."""
        with contextlib.suppress(OSError):
            os.write(self.renewed[1], b"1")

    def bump(self) -> None:
        with self.cond:
            self.beat += 1
            BEATS[0] += 1
            self.cond.notify_all()

    def wait(self, beat: int, seconds: float) -> None:
        """Until a beat after `beat`, or `seconds` out."""
        with self.cond:
            self.cond.wait_for(lambda: self.beat != beat, max(0.0, seconds))

    def listen(self, hears, recheck: float) -> None:
        while True:
            try:
                self.once(hears, recheck)
            except Exception:
                self.unset()
                time.sleep(recheck)

    def unset(self) -> None:
        """The watch, taken off every file: the next beat sets it whole."""
        for path in list(self.held):
            with contextlib.suppress(OSError):
                self.drop(path)
        self.held = {}
        if self.kq is not None:
            with contextlib.suppress(OSError):
                self.kq.close()
        self.kq = None

    def drop(self, path: str) -> None:
        """The watch, taken off one file."""
        HEARING.pop(path, None)
        os.close(self.held.pop(path))

    def count(self, path: str) -> None:
        """One file's watch set, or its write heard: whatever was read of it before is read again."""
        COUNT[0] += 1
        HEARING[path] = COUNT[0]

    def miss(self, path: str) -> None:
        """One file not there, left to the nearest folder over it that is, when that one is watched already."""
        # No folder is watched for this alone: /tmp, say, is written by everything.
        below, folder = path, os.path.dirname(path)
        while folder not in self.held and folder != os.path.dirname(folder) and not os.path.lexists(folder):
            below, folder = folder, os.path.dirname(folder)
        # Looked at once its folder is watched, so a name added meanwhile is never passed over.
        if folder in self.held and not os.path.lexists(below):
            MISSING[path] = (folder, COUNT[0])

    def heard(self, got: list) -> bool:
        """Whether `got` holds a file's write, a renew apart."""
        # A file swapped whole is a new file under its old name: the next beat sets the watch on it.
        wrote = {e.ident: e.fflags & hear.GONE for e in got if e.filter == select.KQ_FILTER_VNODE}
        for path in [p for p, fd in self.held.items() if fd in wrote] if wrote else ():
            if wrote[self.held[path]]:
                self.drop(path)
            else:
                self.count(path)
        return any(e.ident != self.renewed[0] for e in got)

    def once(self, hears, recheck: float) -> None:
        """Set the watch, beat, then wait for a write or the recheck."""
        # Set before the beat, so a write landing meanwhile is seen by whatever the beat wakes.
        # Kept between beats: reopening every file each beat cost tens of milliseconds.
        if self.kq is None:
            self.kq = select.kqueue()
            self.kq.control([select.kevent(self.renewed[0], select.KQ_FILTER_READ, select.KQ_EV_ADD)], 0)
        # What was written while the burst was waited out is seen by
        # whatever this beat wakes: it is no beat of its own. A renew asked
        # from here on finds `hears` already read, and ends the next wait.
        while got := self.kq.control(None, 64, 0):
            self.heard(got)
            with contextlib.suppress(OSError):
                os.read(self.renewed[0], 4096)
        try:
            # A path named twice is opened once.
            paths = dict.fromkeys(hears()) if hears else {}
        except Exception:
            paths = {}
        for path in [p for p in self.held if p not in paths]:
            self.drop(path)
        for path in [p for p in MISSING if p not in paths]:
            del MISSING[path]
        gone = []
        for path in paths:
            if path in self.held or path in MISSING and absent(path, MISSING[path][1]):
                continue
            MISSING.pop(path, None)
            try:
                fd = os.open(path, hear.EVENTS)
            except OSError:
                gone.append(path)
                continue
            self.held[path] = fd
            self.kq.control([select.kevent(fd, select.KQ_FILTER_VNODE,
                                           select.KQ_EV_ADD | select.KQ_EV_CLEAR, hear.WRITTEN)], 0)
            self.count(path)
        for path in gone:
            self.miss(path)
        self.bump()
        # A renew alone sets the watch again at once. A write waits out
        # its burst first.
        if self.heard(self.kq.control(None, 8, recheck)):
            time.sleep(GAP)


def pidfile(skill: str) -> str:
    return os.path.join(SERVERS, skill, "server.pid")


def logfile(skill: str) -> str:
    return os.path.join(SERVERS, skill, "server.log")


def heldfile(skill: str) -> str:
    """The line saying a server kept its old code, and why. Gone once a restart lands."""
    return os.path.join(SERVERS, skill, "held.txt")


def held(skill: str) -> str:
    """What heldfile() says, or ""."""
    try:
        with open(heldfile(skill)) as f:
            return f.read().strip()
    except OSError:
        return ""


# 1100's own files: the code it runs, and what its pages load. A test
# file is none of them.
OWN = [os.path.join(ROOT, ".claude", "tools", "*.py"), os.path.join(ROOT, ".claude", "lib", "*.py"),
       os.path.join(ROOT, ".claude", "pages", "**", "*")]


def newest(patterns: list) -> tuple:
    """The newest file `patterns` match, test files aside, as (time written, path)."""
    best = (0.0, "")
    for pattern in patterns:
        for f in glob.iglob(pattern, recursive=True):
            if f.endswith("-test.py"):
                continue
            with contextlib.suppress(OSError):
                s = os.stat(f)
                if s.st_mtime > best[0] and not os.path.isdir(f):
                    best = (s.st_mtime, f)
    return best


def runsfile(skill: str) -> str:
    """The files a server runs, one a line, as it last wrote them."""
    return os.path.join(SERVERS, skill, "runs.txt")


def runs(skill: str) -> list:
    """The files runsfile() names, or OWN while there is none."""
    try:
        with open(runsfile(skill)) as f:
            return f.read().splitlines() or OWN
    except OSError:
        return OWN


def behind(skill: str, patterns: list | None = None) -> str:
    """The line saying a running server serves code older than a file it runs, or ""."""
    # The pid file is written once the port is bound: a file newer than it was never loaded.
    try:
        born = os.path.getmtime(pidfile(skill))
    except OSError:
        return ""
    at, f = newest(patterns or runs(skill))
    if at <= born:
        return ""
    return (f"It still serves code older than {os.path.relpath(f, ROOT)}, written "
            f"{time.strftime('%H:%M:%S', time.localtime(at))}: it swaps once the new code loads.")


# A log past LONG keeps only its newest KEEP, about a day of band 00's
# lines. A walk reads each email the stubs send from them.
LONG = 200 * 1024 * 1024
KEEP = 100 * 1024 * 1024


def trim(path: str) -> None:
    """Cut one log past LONG down to its newest KEEP, from a line's start; a line written meanwhile can be lost."""
    try:
        if os.path.getsize(path) <= LONG:
            return
        with open(path, "r+b") as f:
            f.seek(-KEEP, os.SEEK_END)
            kept = f.read()
            kept = kept[kept.find(b"\n") + 1:]
            f.seek(0)
            f.write(kept)
            f.truncate()
    except OSError:
        pass


def keep_short(skill: str) -> None:
    """One server's log, kept short on a thread of its own while 1100 runs, woken by its writes."""
    log = logfile(skill)
    while True:
        try:
            trim(log)
            hear.until(lambda: os.path.getsize(log) > LONG if os.path.exists(log) else False,
                       [log, os.path.dirname(log)], seconds=3600)
        except Exception:
            time.sleep(60)


def forget(number: str) -> None:
    """Delete every server folder one session left, its ports already stopped."""
    if number == "00":  # band 00's folders end in 00 too
        return
    for d in glob.glob(os.path.join(SERVERS, f"*-{number}")):
        shutil.rmtree(d, ignore_errors=True)


def tunnel(h, port: int) -> None:
    """One request, passed whole to `port` on this Mac, and its answer back as it comes, websockets too."""
    try:
        far = socket.create_connection(("localhost", port), timeout=5)  # a Vite server binds [::1] alone
    except OSError:
        h.send(f"{port} is not answering.".encode(), "text/plain; charset=utf-8", status=502)
        return
    far.settimeout(None)
    h.close_connection = True
    upgrade = h.headers.get("Upgrade")
    lines = [f"{h.command} {h.path} HTTP/1.1"]
    lines += [f"{k}: {v}" for k, v in h.headers.items()
              if k.lower() not in ("host", "origin", "connection", "keep-alive")]
    # The far server is asked by its own name: this server already welcomed the caller.
    lines.append(f"Host: localhost:{port}")
    if h.headers.get("Origin"):
        lines.append(f"Origin: http://localhost:{port}")
    lines.append("Connection: " + ("Upgrade" if upgrade else "close"))

    def copy(src, dst) -> None:
        try:
            while piece := src.recv(1 << 16):
                dst.sendall(piece)
        except OSError:
            pass
        with contextlib.suppress(OSError):
            dst.shutdown(socket.SHUT_WR)

    try:
        far.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("latin-1"))
        if size := int(h.headers.get("Content-Length") or 0):
            far.sendall(h.rfile.read(size))
        if upgrade:
            threading.Thread(target=copy, args=(h.connection, far), daemon=True).start()
        copy(far, h.connection)
    except OSError:
        pass
    finally:
        far.close()


def passing(through, path: str, upgrade: bool) -> int | None:
    """The port a request at `path` goes whole to, by `through`'s (prefix, port, own…) passes, or None."""
    for prefix, port, *own in through or ():
        # An upgrade always goes: Vite's socket connects at the bare prefix, where the prototype page lives.
        if path.startswith(prefix) and (upgrade or not any(o(path) for o in own)):
            return port
    return None


def run(skill: str, port: int, render, take=None, route=None,
        hears=None, recheck: float = 3, keyof=None, raw=None, through=None, rank=None, still=None) -> None:
    """Serve one page, or a route's many, until killed, each told of its moves through /heard."""
    turns = Turns()
    pulse = Pulse(hears, recheck)
    # A pane or a process read in the background writes no file: the
    # moment its answer moves, a beat follows, and each look is read again.
    reader.MOVED.append(pulse.renew)
    # Each page's key, and the beat it was drawn at.
    keys = {}
    # Each page drawn for its key alone: the beat, when, and the page.
    kept = {}
    # The last BURST_SECONDS of draws, when the last burst was named, and
    # how many /heard are held now.
    draws, told, held, tally = collections.deque(), [0.0], [0], threading.Lock()
    # A place for each request served now, presses apart: MOST.
    serving = threading.BoundedSemaphore(MOST)
    # When threads and open files are next counted.
    weighed = [0.0]
    # Each address drawing off the queue now: whether it is done, and its page.
    flights = {}
    # When a watch last asked about each address.
    watched = {}

    def weigh() -> None:
        """Count threads and open files every ten seconds at most, logging a flood once a minute."""
        try:
            now = time.time()
            if now < weighed[0]:
                return
            threads, files = threading.active_count(), len(os.listdir("/dev/fd"))
            high = threads > MANY_THREADS or files > MANY_FILES
            weighed[0] = now + (60 if high else 10)
            if not high:
                return
        except Exception:
            return
        print(f"{stamp()} serve: {threads} threads and {files} open files, {held[0]} watches held",
              file=sys.stderr, flush=True)

    def counted(h) -> None:
        """Count one draw, and name the burst once draws flood. Never raises."""
        try:
            now = time.time()
            agent = " ".join(re.findall(r"[A-Za-z]+/[\d.]+", h.headers.get("User-Agent", ""))[-2:])
            page = urllib.parse.urlsplit(h.headers.get("Referer", "")).path
            with tally:
                draws.append((now, f"{h.path} for {page or 'no page'} by {agent or 'no browser'}"))
                while now - draws[0][0] > BURST_SECONDS:
                    draws.popleft()
                if len(draws) < BURST or now - told[0] < 60:
                    return
                told[0], count, watches = now, len(draws), held[0]
                top = collections.Counter(w for _, w in draws).most_common(5)
        except Exception:
            return
        print(f"{stamp()} serve: {count} draws in {BURST_SECONDS} seconds, "
              f"{watches} watches held, from " + ", ".join(f"{w} ({n})" for w, n in top),
              file=sys.stderr, flush=True)

    def draw(path: str) -> str:
        other = route(path) if route else None
        return other if other is not None else render()

    def cheap(path: str):
        """The page's key as its watch asks it, or None when only a draw tells."""
        WATCHING.on = True
        try:
            return keyof(path) if keyof else None
        finally:
            WATCHING.on = False

    def drawn(path: str, left=None, opened: bool = False):
        """A page drawn now, or the draw its key was read from this beat; None once its asker hung up."""
        # Its key is this beat's, so a watch asking the moment it loads is never told of an older one.
        beat = pulse.beat
        with turns.take(OPEN if opened else rank(path) if rank else ACT):
            if left and left():
                return None
            got = kept.pop(path, None)
            if got and got[0] == beat and time.time() - got[1] < KEPT:
                return got[2]
            # The key first, then the draw, and the page wears that key: a
            # write landing during the draw moves the key, and the page's
            # watch is told of it.
            now = keyof(path) if keyof else None
            page = draw(path)
            # A draw finished off the queue wears this key too, and it
            # becomes this beat's. Otherwise a pane opening, which writes no
            # file, leaves the beat's older key, and every fresh draw is told
            # it moved until the recheck, reloading the page in a loop.
            if isinstance(page, Typing) and now is not None:
                keys[path] = (beat, now)
                finish = page.outside

                def outside():
                    got = finish()
                    return KEY.sub(lambda m: f'data-key="{html.escape(now)}"', got, 1) if isinstance(got, str) else got
                page.outside = outside
            if isinstance(page, str):
                if now is not None:
                    page = KEY.sub(lambda m: f'data-key="{html.escape(now)}"', page, 1)
                keys[path] = (beat, worn(page) if now is None else now)
                # A key from an older beat is never read again: once many
                # pile up, as a transcript's asks each wear their own
                # address, they go.
                if len(keys) > 512:
                    for old in [p for p, (b, _) in keys.items() if b != beat]:
                        del keys[old]
            return page

    def known(path: str) -> str:
        """The page's key at `path`, drawn once per beat, whoever asks."""
        beat = pulse.beat
        with turns.take(rank(path) if rank else READ):
            got = keys.get(path)
            if got and got[0] == beat:
                return got[1]
            now = cheap(path)
            if now is None:
                page = draw(path)
                now = worn(page)
                if isinstance(page, str):
                    kept[path] = (beat, time.time(), page)
            keys[path] = (beat, now)
            return now

    # What a draw that raised answers, in place of its page.
    failed = (f"{port} failed on this draw. Its log holds the whole error.\n".encode(),
              "text/plain; charset=utf-8", 500)

    def finished(path: str, page: Typing, left):
        """A draw finished off the queue, one per address at a time, shared with asks landing meanwhile."""
        # An ask whose asker hung up leaves at once: loads given up waiting on iTerm exhaust open files.
        with tally:
            flight = flights.get(path)
            first = flight is None
            if first:
                flight = flights[path] = [threading.Event(), None]
        if not first:
            while not flight[0].wait(0.1):
                if left():
                    return None
            return flight[1]
        try:
            flight[1] = page.outside()
        except Exception:
            print(f"{stamp()} serve: {port} failed on {path}", file=sys.stderr)
            traceback.print_exc()
            flight[1] = failed
        finally:
            with tally:
                flights.pop(path, None)
            flight[0].set()
        return flight[1]

    def hung_up(sock) -> bool:
        """Whether the asker closed its end: its socket reads end of file."""
        # By poll, never select, which refuses a socket numbered 1024 or more.
        try:
            ready = select.poll()
            ready.register(sock, select.POLLIN)
            return bool(ready.poll(0)) and not sock.recv(1, socket.MSG_PEEK)
        except OSError:
            return True

    def heard(asked: list, left) -> list | None:
        """Each page's key once one moved or the hold is up; None once the asker hung up."""
        end = time.time() + HOLD
        # A page no watch asked about in the last beats was just opened, or
        # shown again. `hears` names its files only once its key is read,
        # below, so the pulse sets its watch again after that. The beat
        # that follows wakes this ask, which reads the keys once more: a
        # write landing meanwhile is not missed.
        opened = any(end - HOLD - watched.get(path, 0) > recheck + 2 for path, _ in asked)
        while True:
            beat = pulse.beat
            now = [known(path) for path, _ in asked]
            at = time.time()
            watched.update((path, at) for path, _ in asked)
            if len(watched) > 512:
                for old in [p for p, was in list(watched.items()) if at - was > 60]:
                    watched.pop(old, None)
            if any(n != k for n, (_, k) in zip(now, asked)) or at >= end:
                return now
            if opened:
                pulse.renew()
                opened = False
            pulse.wait(beat, end - time.time())
            if left():
                return None

    # The server types into panes, so only two callers ever reach it: this
    # Mac, by its own name, and my phone, through `tailscale serve`, which
    # names who sent it and strips that header from anyone else. A post
    # from another site, on either, is refused: a page I happen to visit
    # never drives a pane.
    local = {f"127.0.0.1:{port}", f"localhost:{port}"}

    def passed(h) -> int | None:
        """The port request `h` goes whole to, or None: `passing`."""
        return passing(through, h.path, bool(h.headers.get("Upgrade")))

    def welcome(h) -> bool:
        host = h.headers.get("Host", "")
        name = host.rsplit(":", 1)[0]
        mine = host in local or (name.endswith(".ts.net") and h.headers.get("Tailscale-User-Login"))
        origin = h.headers.get("Origin")
        return bool(mine) and (not origin or urllib.parse.urlsplit(origin).netloc == host or watches(h))

    def watches(h) -> bool:
        """Whether a page of this server's own asks for its watch at this Mac's other name, shell.js's watchAt."""
        # The other name, since a browser holds six requests per host and each held watch is one.
        return (h.command == "GET" and h.path.startswith("/heard?") and h.headers.get("Host") in local
                and h.headers.get("Origin") in {f"http://{name}" for name in local})

    class Handler(http.server.BaseHTTPRequestHandler):
        def send(self, page: bytes, kind: str = "text/html; charset=utf-8",
                 told: bool = False, status: int = 200, save: str = "", lasts: bool = False) -> None:
            self.answered = True
            self.send_response(status)
            self.send_header("Content-Type", kind)
            # Its address names its mark, so a changed file is asked for anew:
            # a browser keeps this one, and asks no more.
            if lasts:
                self.send_header("Cache-Control", "max-age=31536000, immutable")
            # A file to save goes as one, named `save`. A link's download
            # name alone saves it in Chrome only: Safari on my phone, and
            # the browser iTerm shows, open it in the page instead.
            if save:
                self.send_header("Content-Disposition", f'attachment; filename="{save}"')
            # Words go gzipped to a browser that takes it, a picture as it
            # is: through Tailscale, a large tab otherwise takes seconds a move.
            if (len(page) > SQUEEZE and kind.startswith(WORDS)
                    and "gzip" in self.headers.get("Accept-Encoding", "")):
                page = gzip.compress(page, 5)
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(page)))
            # A watch that finds this header was told. One that does not is
            # on a server that cannot hold, and asks on a clock instead.
            if told:
                self.send_header("X-Heard", "1")
            if watches(self):
                self.send_header("Access-Control-Allow-Origin", self.headers["Origin"])
                self.send_header("Access-Control-Expose-Headers", "X-Heard")
            # A page that let go of its watch, as home does to ask anew,
            # is gone before its answer. Nothing is owed to it.
            try:
                self.end_headers()
                self.wfile.write(page)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def stream(self, file: str, lasts: bool = False) -> None:
            """One file, whole or the Range a player asks for, in pieces; `lasts` when its address names its mark."""
            self.answered = True
            try:
                size = os.path.getsize(file)
            except OSError:
                self.send_error(404)
                return
            start, end = 0, size - 1
            asked = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "").strip())
            if asked and size:
                a, b = asked.groups()
                start, end = (int(a), min(int(b), end) if b else end) if a else (max(0, size - int(b or 0)), end)
                if start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
            self.send_response(206 if asked and size else 200)
            self.send_header("Content-Type", mimetypes.guess_type(file)[0] or "application/octet-stream")
            self.send_header("Accept-Ranges", "bytes")
            if lasts:
                self.send_header("Cache-Control", "max-age=31536000, immutable")
            self.send_header("Content-Length", str(end - start + 1))
            if asked and size:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            try:
                with open(file, "rb") as f:
                    f.seek(start)
                    left = end - start + 1
                    while left > 0 and (piece := f.read(min(1 << 20, left))):
                        self.wfile.write(piece)
                        left -= len(piece)
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass

        def do_GET(self):
            if not welcome(self):
                self.send_error(403)
                return
            if far := passed(self):
                return tunnel(self, far)
            # Answered apart from the ceiling and the queue, so a keeper
            # learns at once whether this server still answers: keep().
            if self.path == "/health":
                return self.send(b"ok\n", "text/plain; charset=utf-8")
            weigh()
            # Past the ceiling, a page is told busy, and loads itself again.
            # A watch that finds no X-Heard asks again on its own.
            if not serving.acquire(blocking=False):
                self.send(BUSY.format(port=port).encode(), status=503)
                return
            # A request that raises answers in one sentence, as a failed
            # press does, never with a dropped connection.
            try:
                self.get()
            except Exception:
                print(f"{stamp()} serve: {port} failed on {self.path}", file=sys.stderr)
                traceback.print_exc()
                if not getattr(self, "answered", False):
                    self.send(*failed[:2], status=failed[2])
            finally:
                serving.release()

        def get(self):
            bare, _, query = self.path.partition("?")
            if raw and (file := raw(bare)):
                return self.stream(file, query.startswith("v="))
            # A page's own scripts are in hand. Behind the draws in line, they left a page blank for seconds.
            if still and (got := still(self.path)):
                return self.send(*got[:2], lasts=got[2])
            if bare == "/heard":
                # Blanks are kept, so a page asking with no key yet keeps
                # its place in the pairs.
                q = urllib.parse.parse_qs(query, keep_blank_values=True)
                paths, was = q.get("path", []), q.get("key", [])
                asked = [((paths[i] if i < len(paths) else "") or "/",
                          was[i] if i < len(was) else "")
                         for i in range(max(len(paths), len(was), 1))]
                with tally:
                    held[0] += 1
                try:
                    got = heard(asked, lambda: hung_up(self.connection))
                finally:
                    with tally:
                        held[0] -= 1
                if got is not None:
                    self.send("\n".join(got).encode(), "text/plain; charset=utf-8", told=True)
                return
            counted(self)
            left = lambda: hung_up(self.connection)
            # A browser says so when it opens a page, its own frame or tab.
            got = drawn(self.path, left, self.headers.get("Sec-Fetch-Mode") == "navigate")
            # A draw waiting on iTerm finishes off the queue: Typing.
            if isinstance(got, Typing):
                got = finished(self.path, got, left)
            # Its asker hung up: nothing is drawn for it, and nothing owed.
            if got is None:
                return
            # A file that is no page goes as it is: its bytes, their type,
            # a status when it is not 200, as not found, and the name it is
            # saved under when it is a download.
            if isinstance(got, tuple):
                self.send(got[0], got[1], status=got[2] if len(got) > 2 else 200,
                          save=got[3] if len(got) > 3 else "")
            else:
                self.send(got.encode())

        def do_POST(self):
            if not welcome(self):
                self.send_error(403)
                return
            if far := passed(self):
                return tunnel(self, far)
            if take is None:
                self.send_error(405)
                return
            size = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(size).decode("utf-8", "replace")
            bare = self.path.partition("?")[0]
            form = urllib.parse.parse_qs(body, keep_blank_values=True)
            # A take that raises answers in one sentence, as a refusal does,
            # never with a dropped connection, and its error goes to the log.
            # A line a press types is mine: lib/panes.py's pressed().
            # One from inside an outside AI's lock is refused, but its own signed opinion: lib/pressed_by.py.
            try:
                with panes.pressed():
                    why = pressed_by.refusal(self.client_address[1], self.headers.get("X-Forwarded-For", ""), form, bare)
                    if not why:
                        with turns.take(PRESS):
                            why = take(form, bare) if route else take(form)
                    if isinstance(why, Typing):
                        said = why.outside()
                        if why.inside:
                            with turns.take(PRESS):
                                said = why.inside(said)
                        why = said
            except Exception:
                print(f"{stamp()} serve: {port} failed on a press at {bare}", file=sys.stderr)
                traceback.print_exc()
                why = f"{port} failed on this press. Its log holds the whole error."
            pulse.bump()  # a take is a beat, so no key drawn before it is answered after it
            # A page gone before its answer is owed nothing, as send() says.
            try:
                if isinstance(why, Said):
                    said = str(why).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(said)))
                    self.end_headers()
                    self.wfile.write(said)
                    return
                if why:
                    said = str(why).encode()
                    self.send_response(409)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(said)))
                    self.end_headers()
                    self.wfile.write(said)
                    return
                self.send_response(303)  # a redirect, so a refresh never posts twice
                self.send_header("Location", bare if route else "/")
                self.send_header("Content-Length", "0")
                self.end_headers()
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *args):
            return

    # Each held request holds a socket, and the pulse a file for each one
    # its pages hear. The soft limit on open files is raised to 4096, or the
    # hard limit when lower, so a few open tabs never run out.
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (max(soft, min(hard, 4096)), hard))
    with Server(("127.0.0.1", port), Handler) as httpd:
        os.makedirs(os.path.dirname(pidfile(skill)), exist_ok=True)
        # Swapped in whole: start() hears it land, and reads it once.
        with open(pidfile(skill) + ".new", "w") as f:
            f.write(str(os.getpid()))
        os.replace(pidfile(skill) + ".new", pidfile(skill))
        httpd.serve_forever()


# How long a server may take to draw its pages, then take the port of the one it replaces.
TAKES = 90


def start(skill: str, port: int, tool: str, over: int = 0) -> str:
    """Bring a page up and wait for its port, leaving one already answering alone, unless it replaces that one, pid `over`."""
    if not over and ports.answering(port):
        return ""  # restarting a live page would drop the one I am looking at
    cmd = [sys.executable, tool, "serve", "--port", str(port)]
    if not over:
        _, up = spawn(skill, port, cmd)
        return "" if up else f"could not bind {port}. See {logfile(skill)}"
    pid, _ = spawn(skill, port, [*cmd, "--over", str(over)])
    # The port answers throughout: the pid file alone says who holds it.
    hear.until(lambda: kept(skill) == pid or not ports.alive(pid), files=[os.path.dirname(pidfile(skill))],
               pids=[pid], seconds=TAKES)
    if kept(skill) == pid:
        return ""
    with contextlib.suppress(OSError):
        os.kill(pid, signal.SIGTERM)
    return f"the new server never took {port}. See {logfile(skill)}"


def spawn(skill: str, port: int, cmd: list, cwd: str | None = None,
          env: dict | None = None, seconds: float = 4) -> tuple:
    """Start one server detached, logged, and hear up to `seconds` for its port; returns (pid, answered)."""
    folder = os.path.dirname(logfile(skill))
    os.makedirs(folder, exist_ok=True)
    with open(logfile(skill), "ab") as f:
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=f, stderr=f,
                                start_new_session=True)
    hear.until(lambda: ports.answering(port) or proc.poll() is not None,
               files=[folder, pidfile(skill), logfile(skill)], pids=[proc.pid], seconds=seconds)
    return proc.pid, ports.answering(port)


def holder(port: int) -> int:
    """The pid listening on one port, or 0: the record that cannot go stale, unlike a pid file."""
    r = subprocess.run(
        ["/usr/sbin/lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"],
        capture_output=True, text=True)
    first = r.stdout.split()
    return int(first[0]) if first else 0


def stop(skill: str, port: int) -> bool:
    """Stop this skill's page; True when something was running."""
    # A pid file can go stale, its pid handed on: it is asked only with no port, as for band 00's starter.
    saved, p = kept(skill), pidfile(skill)
    if os.path.isfile(p):
        os.remove(p)
    pid = holder(port) if port else (saved if ports.alive(saved) else 0)
    if pid <= 0:
        return False
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        return False
    return True


# A stop on purpose takes the pid file with it. A keeper leaves that server
# down this many seconds before it starts it again.
LEFT_DOWN = 60


def healthy(port: int, seconds: float = 1.5) -> bool:
    """Whether the server on `port` answers /health within `seconds`, with anything at all."""
    asked = http.client.HTTPConnection("127.0.0.1", port, timeout=seconds)
    try:
        asked.request("GET", "/health")
        asked.getresponse()
        return True
    except (OSError, http.client.HTTPException):
        return False
    finally:
        asked.close()


def keep(skill: str, port: int, tool: str, every: float = 1.5) -> None:
    """One server kept up while the caller runs: back within ten seconds of dying or freezing."""
    # A timer, since neither dying nor freezing writes a file.
    missed, down, failed = 0, 0.0, 0
    while True:
        try:
            if healthy(port):
                missed, down, failed = 0, 0.0, 0
            # A frozen port can refuse connections once asks pile up, so lsof says who listens.
            elif pid := holder(port):
                down, missed = 0.0, missed + 1
                if missed >= 3 and pid == kept(skill):  # another program on its port is left alone
                    missed = 0
                    os.kill(pid, signal.SIGKILL)
                    ports.gone([pid], 3)
                    print(f"{stamp()} serve: {port} answered nothing three asks running. It was killed, "
                          "and starts again.", file=sys.stderr, flush=True)
                    failed = failed + 1 if start(skill, port, tool) else 0
            else:
                missed, down = 0, down or time.time()
                # No pid file: stopped on purpose, or restarting, so it is left LEFT_DOWN seconds.
                if os.path.isfile(pidfile(skill)) or time.time() - down >= LEFT_DOWN:
                    failed = failed + 1 if start(skill, port, tool) else 0
        except Exception:
            traceback.print_exc()
        time.sleep(min(60, every * 2 ** failed))


def kept(skill: str) -> int:
    """The pid a server's pid file names, or 0 with none to read."""
    try:
        with open(pidfile(skill)) as f:
            return int(f.read().strip() or 0)
    except (OSError, ValueError):
        return 0
