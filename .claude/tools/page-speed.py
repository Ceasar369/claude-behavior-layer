#!/usr/bin/env python3
"""page-speed.py — asks 1100 for every page under load, and opens those a script change reaches, before a page change goes live."""

import argparse
import contextlib
import html
import http.server
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

# What I look at shows within this many seconds, one opening of RUNS at
# least. An opening is given up past GIVE_UP, in milliseconds.
SLOW, RUNS, GIVE_UP = 1.0, 3, 3000
# How much heavier a page may get unsaid: a share of what it was, and this
# many files, megabytes and elements, so a light page may gain a button.
SLACK = 0.25
LEAST = {"files": 5, "MB of memory": 1, "MB of files": 1, "elements": 300}
# What serves every page: one of them changed opens every page in a browser.
SERVER = [os.path.join(".claude", *rel) for rel in (
    ("lib", "serve.py"), ("lib", "live.py"), ("lib", "reader.py"), ("tools", "sessions-dashboard.py"), ("tools", "page-speed.py"))]
# In a page's answer: a script it runs, never its data; a file it loads; an element; and lib/live.py's word for a draw that failed.
CODE = re.compile(r"<script(?![^>]*application/json)([^>]*)>(.*?)</script>", re.S)
# What 1100's home writes in its script that moves with the sessions, never with the code: its page's key, and an order's moment.
KEY = re.compile(r"""(["'])(?:[0-9a-f]{12}|\d+)\1""")
LOADS = re.compile(r"""<(?:script|img|iframe|source)\b[^>]*?\ssrc=["'](/[^"']+)|<link\b[^>]*?\shref=["'](/[^"']+)""")
ELEMENT = re.compile(r"<[a-zA-Z][\w-]*")
FAILED = re.compile(r'<p class="note">[^<]*failed to draw')
# The made-up load: sessions writing, and quiet ones, whose tabs stand open.
# A quiet page is the worst neighbour: nothing moves, so its watch is held
# to its end, where a busy one's is answered each second.
BUSY = [str(n) for n in range(30, 40)]
TABS = [str(n) for n in range(40, 45)]
# How many lines each busy session has written already, and the files one
# picture of the made-up prototype loads.
WRITTEN, PARTS = 400, 40
PROTOTYPE = "/proto/?subject=trial&session=05"
USAGE = """\
  page-speed.py check NN BEFORE   this layer's pages, against BEFORE's, the
                                  project whose layer is live now

fix.py's check runs it in a session's copy, for a fix changing a page. It
serves the copy's 1100 on 11NN, then the live layer's, each on lib/trial.py's
made-up sessions, never a real one, while ten of them write every second.

Each page is asked of its server alone first, RUNS times, in no browser. One
that fails to draw, or answers slower than SLOW every time, refuses the fix.
Each is weighed: files, their size, elements. One heavier than the live
page's by more than SLACK is mine to rule: fix.py says how.

A hidden browser then opens only the pages whose scripts changed, or every
page once a file of SERVER did. Beside each, 1100's home and five quiet
sessions' tabs stand open. Each opens RUNS times, until its words show, or a
prototype's big picture, and is judged the same, scripts' memory weighed too.
A page a style or Python change alone makes slow to draw is never seen. The
prototype is drawn by a stand-in for 1400, on 14NN: PARTS files, framing two
pages of 1100's own.

Exit: 0 all well, 1 a page failed, slow or untimed, 2 one only heavier."""


# ---- one layer's 1100, on made-up sessions -------------------------------------

def line(sid: str, n: int) -> str:
    """One more line of a busy session's transcript."""
    at = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + ".000Z"
    return json.dumps({"type": "assistant", "sessionId": sid, "timestamp": at, "uuid": f"w{n}", "parentUuid": f"w{n - 1}",
                       "message": {"role": "assistant", "model": "claude-opus-5-5", "content": [
                           {"type": "text", "text": f"Step {n}. " + "It reads one file more, and goes on. " * 8}]}}) + "\n"


class Drawing(http.server.BaseHTTPRequestHandler):
    """The stand-in for 1400: words, PARTS files, and two of 1100's pages framed."""

    def do_GET(self):
        bare = self.path.partition("?")[0]
        if bare.endswith(".js"):
            kind, body = "text/javascript", f"window.part = {json.dumps(bare)};"
        else:
            kind = "text/html; charset=utf-8"
            body = ("<!doctype html><body><p>" + "A made-up drawing of a page. " * 8 + "</p>"
                    + "".join(f'<script src="/proto/part-{n}.js"></script>' for n in range(PARTS))
                    + f'<iframe src="/p/plan/10"></iframe><iframe src="/p/transcript/{TABS[0]}"></iframe>')
        said = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(said)))
        self.end_headers()
        self.wfile.write(said)

    def log_message(self, *args):
        return


def serve(root: str, port: int, app_port: int, project: str) -> None:
    """ROOT's 1100 on PORT, until killed; its first line out is every page to open, as JSON."""
    # The library and my agenda are PROJECT's: a copy holds neither.
    # Told to end, it leaves its blocks, so no made-up folder is left behind.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    sys.path.insert(0, os.path.join(root, ".claude", "lib"))
    import page
    import prototypes
    import reader
    import serve as server
    import trial
    from unittest import mock
    dashboard = page.tool("sessions-dashboard")
    proto = page.tool("prototype-page")
    with trial.world() as w, tempfile.TemporaryDirectory() as kept:
        app = os.path.join(kept, "app")
        routes = os.path.join(app, "src", "routes")
        os.makedirs(os.path.join(app, "trial"))
        os.makedirs(os.path.join(routes, "trial", "g1"))
        looks = [{"n": str(n), "title": f"Look {n}", "group": "A"} for n in (1, 2)]
        with open(os.path.join(app, "trial", "g1.json"), "w") as f:
            json.dump({"generation": 1, "variations": [
                {"id": f"v{n}", "route": f"/trial/g1/v{n}", "direction": "A trial.", "looks": looks} for n in (1, 2, 3)]}, f)
        for n in (1, 2, 3):
            open(os.path.join(routes, "trial", "g1", f"v{n}.tsx"), "w").close()
        for owner in (proto, prototypes):
            for name, value in (("APP", app), ("ROUTES", routes), ("PORT", app_port)):
                mock.patch.object(owner, name, value).start()
        mock.patch.object(dashboard.library, "LIBRARY", os.path.join(project, "library")).start()
        mock.patch.object(dashboard.agenda, "FOLDER", os.path.join(project, ".claude", "state", "agenda")).start()
        mock.patch.object(proto, "SHOTS", os.path.join(kept, "shots")).start()
        mock.patch.object(server, "SERVERS", os.path.join(kept, "servers")).start()
        # A reader starts real programs, which a made-up folder refuses.
        mock.patch.object(reader.Reader, "start", lambda self: None).start()
        said = [w.session(nn, "busy-work", "busy") for nn in BUSY]
        for r in said + [w.session(nn, "quiet-work") for nn in TABS]:
            with open(r["transcript"], "a") as f:
                f.write("".join(line(r["session_id"], n) for n in range(WRITTEN)))

        def write() -> None:
            for n in range(WRITTEN, 10 ** 9):
                for r in said:
                    with open(r["transcript"], "a") as f:
                        f.write(line(r["session_id"], n))
                time.sleep(1)

        first: dict = {}
        for p in dashboard.workstation.model()["pages"].values():
            first.setdefault(p["kind"], p["path"])
        print(json.dumps(list(dict.fromkeys(["/", *first.values(), server.address("launch", "00"), *dashboard.RAIL,
                                             PROTOTYPE]))), flush=True)
        threading.Thread(target=write, daemon=True).start()
        threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", app_port), Drawing).serve_forever,
                         daemon=True).start()
        with mock.patch.object(sys, "argv", ["sessions-dashboard.py", "serve", "--port", str(port)]):
            dashboard.main()


# ---- what a browser sees --------------------------------------------------------

BROWSER = r"""
const base = process.env.SPEED_BASE, runs = Number(process.env.SPEED_RUNS), limit = Number(process.env.SPEED_LIMIT);
const seen = () => {
  const big = document.getElementById('stage');
  // A page that failed to draw never shows: live.py's failed() says so in its place.
  const words = d => !!d && !!d.body && d.readyState !== 'loading' && d.body.innerText.trim().length > 30
    && !d.body.innerText.includes('This page failed to draw.');
  if (!big) return words(document);
  const frames = [...big.querySelectorAll('iframe')];
  return frames.length > 0 && frames.every(f => words(f.contentDocument));
};
(async () => {
  const b = await chromium.launch(), ctx = await b.newContext({viewport: {width: 1512, height: 860}});
  for (const tab of JSON.parse(process.env.SPEED_TABS))
    await (await ctx.newPage()).goto(base + tab, {waitUntil: 'commit'}).catch(() => {});
  await wait(2000);
  for (const at of JSON.parse(process.env.SPEED_PAGES)) {
    const took = [];
    let weight = {};
    for (let run = 0; run < runs; run++) {
      const p = await ctx.newPage(), start = Date.now();
      let files = 0, last = start;
      // A page's own address asked for again is a change 1100 told it of, never a file.
      p.on('request', r => { const u = r.url().slice(base.length);
        if (!u.startsWith('/heard') && !u.startsWith('/health') && u !== at) { files++; last = Date.now(); } });
      let shown = null;
      const opened = p.goto(base + at, {waitUntil: 'commit', timeout: limit}).catch(() => {});
      while (shown === null && Date.now() - start < limit) {
        const ok = await Promise.race([p.evaluate(seen).catch(() => false), wait(500).then(() => false)]);
        if (ok) shown = Date.now() - start; else await wait(20);
      }
      await opened;
      took.push(shown === null ? limit : shown);
      if (run === runs - 1) {
        // Weighed once it has asked for nothing a whole second: a chart loads late.
        for (const end = Date.now() + 8000; Date.now() < end && Date.now() - Math.max(last, start + took[run]) < 1000;) await wait(50);
        const c = await ctx.newCDPSession(p);
        await c.send('HeapProfiler.collectGarbage').catch(() => {});
        const of = Object.fromEntries((await c.send('Performance.enable').then(() => c.send('Performance.getMetrics'))).metrics
          .map(m => [m.name, m.value]));
        const count = fs => fs.reduce((t, n) => t + n, 0);
        const elements = count(await Promise.all(p.frames().map(f => f.evaluate(() => document.querySelectorAll('*').length).catch(() => 0))));
        weight = {files, 'MB of memory': Math.round(of.JSHeapUsedSize / 1e5) / 10, elements};
      }
      await p.close();
    }
    console.log(JSON.stringify({at, took, weight}));
  }
  await b.close();
})();
"""


@contextlib.contextmanager
def served(root: str, port: int, project: str):
    """ROOT's 1100 on PORT while the block runs: the address of each page to open."""
    sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
    import ports
    app_port = port + 300
    for p in (port, app_port):
        if ports.answering(p):
            raise RuntimeError(f"{p} already answers. Stop it first: ports.py stop {p}.")
    with tempfile.TemporaryFile("w+") as log:
        server = subprocess.Popen([sys.executable, os.path.abspath(__file__), "serve", root, str(port), str(app_port),
                                   project], stdout=subprocess.PIPE, stderr=log, text=True)
        try:
            pages = server.stdout.readline()
            end = time.time() + 20
            while pages and not ports.answering(port) and time.time() < end and server.poll() is None:
                time.sleep(0.1)
            if not pages or not ports.answering(port):
                log.seek(0)
                raise RuntimeError("The made-up 1100 never answered:\n" + log.read()[-1500:])
            yield json.loads(pages)
        finally:
            server.terminate()
            try:
                server.wait(10)
            except subprocess.TimeoutExpired:
                server.kill()


def got(url: str) -> bytes:
    """What an address answers, read whole."""
    with urllib.request.urlopen(url, timeout=GIVE_UP / 1000) as r:
        return r.read()


def scripts(text: str) -> list:
    """Each script a page runs, as (its tag's words, its code)."""
    return [(tag, KEY.sub("", code)) for tag, code in CODE.findall(text)]


def asked(root: str, port: int, project: str) -> dict:
    """Each page of ROOT's 1100, by address, as its server alone answers it: its times, its weight, its scripts, whether it failed."""
    out, sizes = {}, {}
    with served(root, port, project) as pages:
        base = f"http://localhost:{port}"
        for at in pages:
            took, body, failed = [], b"", False
            for _ in range(RUNS):
                start = time.time()
                try:
                    body = got(base + at)
                except OSError:
                    failed = True
                took.append(round((time.time() - start) * 1000))
            text = body.decode("utf-8", "replace")
            files = {html.unescape(a or b) for a, b in LOADS.findall(text)}
            for f in files - set(sizes):
                try:
                    sizes[f] = len(got(base + f))
                except OSError:
                    sizes[f] = 0
            out[at] = {"took": took, "failed": failed or bool(FAILED.search(text)), "scripts": scripts(text), "weight": {
                "files": len(files), "MB of files": round((len(body) + sum(sizes[f] for f in files)) / 1e6, 1),
                "elements": len(ELEMENT.findall(text))}}
    return out


def measured(root: str, port: int, runs: int, project: str, due: list) -> dict:
    """Each page of DUE ROOT's 1100 draws, by address, in a browser: its openings in milliseconds, and its weight."""
    with served(root, port, project) as pages:
        pages = [at for at in pages if at in due]
        if not pages:
            return {}
        import trial
        r = trial.browsers(BROWSER, {
            "SPEED_BASE": f"http://localhost:{port}", "SPEED_RUNS": str(runs), "SPEED_LIMIT": str(GIVE_UP),
            "SPEED_PAGES": json.dumps(pages), "SPEED_TABS": json.dumps(["/"] + [f"/#{nn}/transcript:{nn}" for nn in TABS])})
    found = [json.loads(said) for said in r.stdout.splitlines() if said.startswith("{")]
    if len(found) != len(pages):
        raise RuntimeError(f"The browser opened {len(found)} of {len(pages)} pages:\n" + r.stderr[-1500:])
    return {f["at"]: f for f in found}


def heavier(was: dict, now: dict) -> list:
    """What grew past SLACK between two weights, each said whole."""
    return [f"{now[k]} {k}, from {was[k]}" for k in now
            if now[k] > was.get(k, 0) + max(LEAST[k], was.get(k, 0) * SLACK)]


def read(path: str) -> bytes:
    """A file's bytes, none once it is gone."""
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return b""


def due(now: dict, was: dict, before: str) -> list:
    """Each page a browser must open: its scripts changed, or what serves every page did."""
    if any(read(os.path.join(ROOT, rel)) != read(os.path.join(before, rel)) for rel in SERVER):
        return list(now)
    return [at for at, f in now.items() if at not in was or f["scripts"] != was[at]["scripts"]]


def checked(port: int, before: str) -> tuple:
    """This layer's pages against BEFORE's, as (exit code, lines): asked of the server first, then opened only where due."""
    now, was = asked(ROOT, port, before), asked(before, port, before)
    code, lines = judged(now, was, "asked of the server", "answers")
    if failed := [f"Failed: {at} does not draw." for at, f in now.items() if f["failed"]]:
        return 1, lines + failed
    pages = due(now, was, before)
    if code or not pages:
        return code, lines + ([] if code else ["No page's script changed: no browser opened."])
    code, said = judged(measured(ROOT, port, RUNS, before, pages), measured(before, port, 1, before, pages))
    return code, lines + said


def judged(now: dict, was: dict, how: str = "opened in a browser", does: str = "shows") -> tuple:
    """Each page's verdict, as (exit code, lines): the slowest, each slow, each heavier."""
    best = {at: min(f["took"]) / 1000 for at, f in now.items()}
    last = max(best, key=best.get)
    lines = [f"{len(now)} page{'' if len(now) == 1 else 's'} {how}, under load. "
             f"The slowest, {last}, {does} in {best[last]:.2f} seconds."]
    slow = [at for at in now if best[at] > SLOW]
    lines += [f"Slow: {at} took {', '.join(f'{ms / 1000:.1f}' for ms in now[at]['took'])} seconds." for at in slow]
    grown = {at: more for at, f in now.items() if at in was and (more := heavier(was[at]["weight"], f["weight"]))}
    lines += [f"Heavier: {at} takes {'; '.join(more)}." for at, more in grown.items()]
    return 1 if slow else 2 if grown else 0, lines


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog=USAGE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verb", choices=("check", "serve"))
    ap.add_argument("of")
    ap.add_argument("rest", nargs="+")
    a = ap.parse_args()
    if a.verb == "serve":
        serve(a.of, int(a.rest[0]), int(a.rest[1]), a.rest[2])
        return 0
    try:
        code, lines = checked(1100 + int(a.of), a.rest[0])
    except RuntimeError as e:
        code, lines = 1, [str(e)]
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
