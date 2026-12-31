"""phone_walk.py — walks our page's screens holding a field on the simulated iPhone: its keyboard up, then closed."""
# lib/screen_walk.py says which steps show a field, so no list names them. Safari's page tells nothing from outside, so
# the phone opens it through a go-between on this Mac: our page whole, and one script saying where a button stands.
# Each touch is the phone's own. The page it serves frames no vendor: an outside window is never opened for a keyboard.

import http.client
import http.server
import json
import os
import queue
import re
import sys
import threading
import time
import urllib.parse

import registry
import shot_path
from prototype_walk import FIELDS, WORDS

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import phone  # noqa: E402

# Safari's page starts under the clock, on the glass of phone.KIND.
CLOCK = 47
# That page's width, whose size word each picture's name carries.
WIDE = 390
# Where a fault was met, and a picture taken, as its label says.
WHERE = "on the simulated iPhone"
# Seconds an answer, a screen's words or a keyboard is waited on.
PATIENCE = 30

# What a page answers. A box is in points of the glass, under the clock. A part off the glass is brought to its middle
# first, since nothing there can be touched.
PAGE = "(() => {" + WORDS + r"""
const FIELDS = %FIELDS%, wait = ms => new Promise(r => setTimeout(r, ms)), vv = visualViewport;
const shown = e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
const says = e => [...(e.labels || [])].map(l => l.innerText).concat(e.innerText || '', e.getAttribute('aria-label') || '', e.placeholder || '').map(low).filter(Boolean);
const best = (all, words) => [(s, w) => s === w, (s, w) => s.startsWith(w), (s, w) => s.includes(w)].map(is => all.find(e => says(e).some(s => is(s, low(words))))).find(Boolean);
const button = (words, row) => { const from = row ? [...document.querySelectorAll('tr, li, [role=row], section')].filter(e => low(e.innerText).includes(low(row))).pop() : document;
  return from && best([...from.querySelectorAll(BUTTONS)].filter(shown), words); };
const fields = () => [...document.querySelectorAll(FIELDS)].filter(shown), field = words => words ? best(fields(), words) : fields()[0];
// Our page enlarges itself, and Safari gives a part's place from before that: a part made twice its size says whether.
const before = () => { const e = document.body.appendChild(document.createElement('i')); e.style.cssText = 'position:fixed;width:10px;height:1px;zoom:2'; const w = e.getBoundingClientRect().width; e.remove(); return w < 15; };
const grown = e => { let z = 1; if (before()) for (let p = e; p; p = p.parentElement) z *= parseFloat(getComputedStyle(p).zoom) || 1; return z; };
// What the page slid by is counted after it, under a keyboard too.
const box = e => { const r = e.getBoundingClientRect(), z = grown(e); return {x: Math.round(r.x * z), y: Math.round((r.y + scrollY) * z - scrollY), w: Math.round(r.width * z), h: Math.round(r.height * z)}; };
const reached = async e => { if (!e || e.disabled) return null; const b = box(e); if (b.y < 0 || b.y + b.h > vv.height - 60) { e.scrollIntoView({block: 'center'}); await wait(400); } return box(e); };
// A value set past React's own watch on it, then told, so the page keeps it.
const put = (e, value) => { Object.getOwnPropertyDescriptor(Object.getPrototypeOf(e), 'value').set.call(e, value); for (const heard of ['input', 'change']) e.dispatchEvent(new Event(heard, {bubbles: true})); };
const ACTS = {
  text: () => flat(document.body.innerText),
  button: (words, row) => reached(button(words, row)),
  field: words => reached(field(words)),
  picked: (words, row) => button(words, row)?.getAttribute('aria-checked'),
  // How the page stands, nothing moved: what shows of it, the field in hand, and its main button.
  stands: (words, row) => { const b = words ? button(words, row) : [...document.querySelectorAll('[type=submit], .button-primary')].filter(shown).pop(), f = document.activeElement, d = document.scrollingElement;
    return {seen: Math.round(vv.height), top: Math.round(vv.offsetTop), past: Math.round(scrollY - Math.max(0, d.scrollHeight - innerHeight)), field: f && f.matches(FIELDS) ? box(f) : null, button: b ? box(b) : null, name: b ? flat(b.innerText) : ''}; },
  fill: async (words, said) => { put(field(words), said); await wait(300); return field(words).value; },
  // A date raises a wheel, never a keyboard: it is set alone, and any other field is left to `fill`.
  date: async (words, said) => { const e = best([...document.querySelectorAll(FIELDS + ', [type=date]')].filter(shown), words); if (e?.type !== 'date') return null; put(e, said); await wait(300); return e.value; },
  pick: (words, choice) => { const e = best([...document.querySelectorAll('select')].filter(shown), words), o = e && [...e.options].find(o => low(o.text) === low(choice)); if (o) put(e, o.value); return o ? o.text : null; },
};
(async () => { for (;;) try {
  const asked = await fetch('/__walk', {cache: 'no-store'});
  if (asked.status !== 200) continue;
  const {id, act, args} = await asked.json();
  let said; try { said = {said: await ACTS[act](...args) ?? null}; } catch (e) { said = {wrong: e.message}; }
  await fetch('/__walk', {method: 'POST', body: JSON.stringify({id, ...said})});
} catch (e) { await wait(300); } })();
})();""".replace("%FIELDS%", json.dumps(FIELDS))


class Fault(Exception):
    """Why a walk on the phone stops."""


class Between(http.server.ThreadingHTTPServer):
    """Our page at AT, served to the phone with PAGE inside, and what the walk asks of it."""
    daemon_threads = True

    def __init__(self, at: str):
        super().__init__(("127.0.0.1", 0), Passing)
        self.at, self.asks, self.answers, self.n = urllib.parse.urlsplit(at), queue.Queue(), queue.Queue(), 0
        self.here = f"http://localhost:{self.server_port}"
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def ask(self, act: str, *args):
        """What the page answers ACT; asked again when the page it reached was leaving."""
        for _ in range(3):
            self.n += 1
            self.asks.put({"id": self.n, "act": act, "args": args})
            ends = time.time() + PATIENCE / 3
            while (left := ends - time.time()) > 0:
                try:
                    got = self.answers.get(timeout=left)
                except queue.Empty:
                    break
                if got["id"] == self.n:
                    if "wrong" in got:
                        raise Fault(f"the page failed on {act}: {got['wrong']}")
                    return got["said"]
        raise Fault("the page stopped answering")


class Passing(http.server.BaseHTTPRequestHandler):
    """One request of the phone's, passed on to our page."""
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def answer(self, status: int, body: bytes = b"", kind: str = "application/json", headers=()) -> None:
        self.send_response(status)
        for name, value in [("content-type", kind), ("content-length", str(len(body))), *headers]:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def passed(self) -> None:
        between, body = self.server, self.rfile.read(int(self.headers.get("content-length") or 0))
        if self.path == "/__walk.js":
            return self.answer(200, PAGE.encode(), "text/javascript; charset=utf-8")
        if self.path == "/__walk" and self.command == "POST":
            between.answers.put(json.loads(body))
            return self.answer(204)
        if self.path == "/__walk":
            try:
                return self.answer(200, json.dumps(between.asks.get(timeout=2)).encode())
            except queue.Empty:
                return self.answer(204)
        to = http.client.HTTPConnection(between.at.hostname, between.at.port, timeout=60)
        kept = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "connection", "accept-encoding", "upgrade", "origin", "referer")}
        to.request(self.command, self.path, body or None, {**kept, "host": between.at.netloc})
        got = to.getresponse()
        raw, kind = got.read(), got.headers.get("content-type", "")
        to.close()
        keep = [(k, v) for k, v in got.headers.items() if k.lower() in ("cache-control", "set-cookie", "etag", "location", "content-security-policy")]
        if kind.startswith("text/html"):
            raw = re.sub(rb"<head[^>]*>", lambda m: m[0] + b'<script src="/__walk.js"></script>', raw, count=1)
            keep = [(k, re.sub(r"frame-src [^;]*", "frame-src 'none'", v) if k.lower() == "content-security-policy" else v) for k, v in keep]
        self.answer(got.status, raw, kind or "application/octet-stream", keep)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = passed


def flat(words: str) -> str:
    """A step's words as the page gives its own: WORDS' flat, in Python."""
    return " ".join(re.sub("[‘’]", "'", words).split())


def slug(words: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")[:40].strip("-") or "field"


class Hand:
    """One walk's touches on session NN's phone, and what each screen did under its keyboard."""

    def __init__(self, nn: str, page: Between, folder: str):
        self.nn, self.page, self.folder = nn, page, folder
        self.wrong, self.shots, self.n, self.name, self.rest, self.typed = [], [], 0, "", None, []

    def until(self, ok, why, most: float = PATIENCE):
        """What OK answers once it answers something, or WHY, said."""
        ends = time.time() + most
        while not (got := ok()):
            if time.time() > ends:
                raise Fault(why() if callable(why) else why)
            time.sleep(0.2)
        return got

    def still(self, act: str, *words) -> dict:
        """Where a button or a field stands, once two reads agree: a screen sliding in is touched beside."""
        was = []

        def twice():
            was.append(self.page.ask(act, *words))
            return was[-1] if was[-1] and was[-2:-1] == [was[-1]] else None
        return self.until(twice, lambda: f"no {act} \"{words[0]}\" to touch. It shows: {self.page.ask('text')[:200]}")

    def touch(self, box: dict) -> None:
        phone.used(self.nn, lambda: phone.axe("tap", "-x", str(box["x"] + box["w"] / 2), "-y", str(CLOCK + box["y"] + box["h"] / 2)))

    def typed_in(self, words: str, said: str) -> None:
        """SAID put in a field under its keyboard, as typing it would leave it."""
        # Keys sent from this Mac attach its keyboard, which puts the phone's own away, and some are lost as the two swap.
        self.holds(words, self.page.ask("fill", words, said), said)
        self.typed.append(words)

    def dated(self, words: str, said: str) -> bool:
        """SAID, as 2026-03-21, put in a date field; False when WORDS name another field."""
        held = self.page.ask("date", words, said)
        if held is not None:
            self.holds(words, held, said)
        return held is not None

    def holds(self, words: str, held: str, said: str) -> None:
        if held != said:
            raise Fault(f"\"{words}\" holds \"{held}\", where \"{said}\" was typed")

    def up(self) -> bool:
        # A Mac keyboard attached leaves a bar 100 tall; the phone's own takes three times that.
        return self.page.ask("stands")["seen"] < self.rest["seen"] - 200

    def shot(self, what: str) -> None:
        try:
            file = shot_path.name(self.n, what, shot_path.size_of(WIDE), "en")
        except ValueError as wrong:
            raise Fault(str(wrong))
        phone.used(self.nn, lambda: phone.run("simctl", "io", phone.device(), "screenshot", os.path.join(self.folder, file)))
        self.shots.append(file)

    def found(self, fault: str) -> None:
        self.wrong.append(f"{self.n} · {self.name} · {WHERE}: {fault}")

    def raised(self, words: str) -> None:
        """A field touched: its keyboard rises, and the field stays in sight."""
        first = not self.rest
        self.rest = self.rest or self.page.ask("stands")
        at = self.still("field", words)
        if first and not phone.unplugged(phone.device()):
            raise Fault("the phone kept a Mac keyboard attached, so its own never shows")
        self.touch(at)
        self.until(self.up, f"the keyboard never rose on \"{words or 'its first field'}\"")
        time.sleep(0.5)
        now = self.page.ask("stands")
        if not now["field"] or now["field"]["y"] < 0 or now["field"]["y"] + now["field"]["h"] > now["seen"]:
            self.found(f"the keyboard hides the field \"{words or 'first'}\"")
        if first:
            self.shot("keyboard-up")

    def lowered(self, words: str, row: str) -> None:
        """The main button, WORDS, swiped to under the keyboard; then the keyboard closed, and the page whole again."""
        if self.typed:
            self.shot(f"{slug(self.typed[0]) if len(self.typed) == 1 else 'fields'}-typed")
        hidden = lambda now: now["button"]["y"] + now["button"]["h"] > now["seen"]
        was, now = None, self.page.ask("stands", words, row)
        while now["button"] and now["button"] != was and hidden(now):
            was = now["button"]
            phone.used(self.nn, lambda: phone.axe("swipe", "--start-x", "195", "--start-y", "360", "--end-x", "195", "--end-y", "160", "--duration", "0.4"))
            time.sleep(0.8)
            now = self.page.ask("stands", words, row)
        if not now["button"] or hidden(now):
            self.found(f"no swiping shows its main button, \"{now['name'] or words}\", under the keyboard")
        done = self.until(lambda: phone.found(phone.screen(), "Done"), "its keyboard shows no Done")
        self.touch({"x": done[4], "y": done[5] - CLOCK, "w": done[6], "h": done[7]})
        ends = time.time() + 5
        while self.up() and time.time() < ends:
            time.sleep(0.2)
        time.sleep(0.8)
        now = self.page.ask("stands")
        off = max(now["top"], now["past"], self.rest["seen"] - now["seen"])
        if off > 1:
            self.found(f"the keyboard closed, and the page stays displaced, {off} points")
        self.shot("keyboard-closed")


def woken(nn: str, page: Between) -> None:
    """Safari awake, on an empty page: a phone just booted lets its first link time out, and ours opens only once."""
    for left in (2, 1, 0):
        try:
            return phone.opened(nn, page.here + "/__walk.js")
        except RuntimeError:
            if not left:
                raise


def origin(address: str) -> str:
    return urllib.parse.urlunsplit((*urllib.parse.urlsplit(address)[:2], "", "", ""))


def walked(walk: dict, fields: dict) -> dict:
    """WALK's steps on our page, on the phone, up to the last screen FIELDS holds by step: {wrong, shots, seconds}."""
    ours = origin(next(iter(fields.values())))
    began, page, steps, here = time.time(), Between(ours), walk["steps"], False
    hand = Hand(registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", "")) or "00", page, walk["folder"])

    def leave(words: str = "", row: str = "") -> None:
        if hand.n in fields:
            if not hand.rest:
                hand.raised("")
            hand.lowered(words, row)
        hand.rest, hand.typed = None, []
    step = steps[0]
    try:
        phone.take(hand.nn)
        woken(hand.nn, page)
        for step in steps:
            k, verb, a, b = step
            if verb in ("open", "press") and hand.n:
                leave(*((a, b) if verb == "press" else ()))
                if hand.n == max(fields):
                    break
            if verb == "open":
                here, hand.n = origin(a if a[0] != "/" else walk["at"]) == ours, 0
            if not here:
                continue
            if verb == "open":
                at = urllib.parse.urlsplit(a)
                phone.opened(hand.nn, page.here + urllib.parse.urlunsplit(("", "", at.path, at.query, at.fragment)))
                hand.until(lambda: page.ask("text"), "the page stayed empty")
                hand.n, hand.name = k, slug(at.path)
            elif verb == "press":
                was = page.ask("text")
                box = hand.still("button", a, b)
                # A choice picked changes no word of its page.
                off = page.ask("picked", a, b) == "false"
                hand.touch(box)
                hand.until(lambda: page.ask("text") != was or (off and page.ask("picked", a, b) == "true"), f"\"{a}\" changes nothing")
                hand.n, hand.name = k, slug(a)
            elif verb == "type":
                if not hand.dated(a, b):
                    hand.raised(a)
                    hand.typed_in(a, b)
            elif verb == "pick" and not page.ask("pick", a, b):
                raise Fault(f"no choice \"{b}\" in \"{a}\"")
            elif verb == "see":
                hand.until(lambda: flat(a) in page.ask("text"), lambda: f"never shows \"{a}\". It shows: {page.ask('text')[:300]}")
            elif verb == "miss" and flat(a) in page.ask("text"):
                raise Fault(f"shows \"{a}\"")
        else:
            leave()
    except (Fault, RuntimeError, OSError) as why:
        # A link holds its person's pass after its #, which no line repeats.
        said = re.sub(r"#\S+", "", " ".join(x for x in step[1:] if x))
        hand.wrong.append(f"{step[0]} · {said} · {WHERE}: {str(why).splitlines()[0]}")
        hand.n = step[0]
        try:
            hand.shot("failed")
        except (RuntimeError, OSError):
            pass
    finally:
        page.shutdown()
        page.server_close()
    return {"wrong": hand.wrong, "shots": hand.shots, "seconds": round(time.time() - began)}
