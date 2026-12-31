#!/usr/bin/env python3
"""sessions-dashboard.py — 1100, the one page server."""

import argparse
import ast
import contextlib
import fcntl
import glob
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.parse

# When this server began loading its code: a file of its own written since
# is code it does not run. Set before any of that code is imported.
BORN = time.time()

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import accounts  # noqa: E402
import chart  # noqa: E402
import context  # noqa: E402
import finish  # noqa: E402
import healthchecks  # noqa: E402
import live  # noqa: E402
import models  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import ports  # noqa: E402
import project  # noqa: E402
import registry  # noqa: E402
import roads  # noqa: E402
import serve  # noqa: E402
import show  # noqa: E402
import stall_alarm  # noqa: E402
import appwake  # noqa: E402
import trial  # noqa: E402
import wake  # noqa: E402
import warm  # noqa: E402

SKILL = "sessions-dashboard"
PORT = serve.PORT
HERE =os.path.dirname(os.path.abspath(__file__))

# Home, and every view, through it.
workstation = page.tool("workstation")
views = workstation.views
skills = page.tool("skills-page")
library = page.tool("library-page")
agenda = page.tool("agenda-page")
groups = page.tool("groups-page")
transcript = page.tool("transcript-page")

# The one command that starts every band-00 server, the project's own.
# It goes through a login shell, so it finds what my shell finds, which a
# hook's own PATH does not carry. A project naming none runs 1100 alone.
DEV = ["/bin/zsh", "-lc", project.COMMAND] if project.COMMAND else None

# ---- System and Files -------------------------------------------------------------

# Each is a page tool of its own: system-page.py and files-page.py. Every
# name another file calls here still answers, from there: tools/app-door.py
# reads System and Files through this file.
system = page.tool("system-page")
files = page.tool("files-page")
BAND, PORTS, DATABASE, LEVELS, PLANS = system.BAND, system.PORTS, system.DATABASE, system.LEVELS, system.PLANS
band_state, seen, other, clock, usage = system.band_state, system.seen, system.other, system.clock, system.usage
findings = system.findings
size, count, listed, inside, tree, text, raw = (files.size, files.count, files.listed, files.inside, files.tree,
                                                files.text, files.raw)


def gathered(name: str) -> list:
    """What each page tool states under `name`, LIVE or READERS, one or several."""
    # A page joining the contract states both in its own file, and changes no other.
    out = []
    for tool in dict.fromkeys([*views.tools.values(), views.plan_page, views.advisor, skills, library, agenda,
                               groups, transcript, workstation, system, files]):
        found = getattr(tool, name, None)
        out += found if isinstance(found, (list, tuple)) else [found] if found else []
    return out


# Every page that states a contract, lib/live.py's: every page 1100 draws.
# 1100 asks this table before route(), and every address that is no page
# rides on.
TABLE = live.Table(gathered("LIVE"))


def passes() -> list:
    """What 1100 passes whole to another port, serve.run's `through`: /proto/ to 1400 but its own page, the almanac to 1500."""
    return [(views.prototypes.BASE, views.prototypes.PORT, lambda path: TABLE.find(path) is not None),
            (workstation.ALMANAC, ALMANAC_PORT)]


def served() -> live.Table:
    """A fresh table of every page TABLE holds, no picture kept, so the gate draws each now."""
    return live.Table(TABLE.pages)


# Every address the rail opens, for the gate to walk. The almanac's is
# 1500's, passed through, so no page here answers it: passes().
RAIL = ["/system", "/files", "/skills", "/library", "/agenda", "/groups", views.prototypes.BASE]
# The almanac, band 00's, with the shift in force: 21500 while it holds.
ALMANAC_PORT = 1500 + project.SHIFT
# Each part a session's transcript asks for as I read it: transcript-page.py's answer().
TRANSCRIPT = re.compile(serve.address("transcript", r"(\d{2})") + r"(/pane|/step/[\w-]+|/pic/\d+/\d+)")
# Each of a walk's screenshots: walk-shots-page.py's answer().
SHOTS = re.compile(serve.address("shots", r"(\d{2})") + r"(/pic/\d+)")
# A session's explanation documents, each one as HTML, and all of them
# saved: explanation-page.py's answer().
EXPLANATION = re.compile(serve.address("explanation", r"(\d{2})") + r"/([a-z0-9-]+\.html|documents\.zip)")
# A session's wave, saved as an explanation document: clarify-page.py's answer().
WAVE = re.compile(serve.address("clarify", r"(\d{2})") + r"(/wave-\d+\.html)")
# What an address nothing lives at answers, and a press there.
NOT_FOUND = (b"Nothing lives at this address.\n", "text/plain; charset=utf-8", 404)
# The type data goes as: show's order, the app home's wake line.
JSON = "application/json"
NO_PRESS = "Nothing at this address takes a press."


def view_of(query: str) -> str:
    """The view /show's address names, as ?view=2. None named is view 1."""
    return (urllib.parse.parse_qs(query).get("view") or ["1"])[0]


def keyof(path: str):
    """The key of /show's order and of /app's wake line, or None for every other address no page holds."""
    try:
        if path.partition("?")[0] == "/show":
            # An app home names itself, so 1100 knows which panels are open now.
            show.asked(view_of(path.partition("?")[2]),
                       (urllib.parse.parse_qs(path.partition("?")[2]).get("home") or [""])[0])
            return show.key(view_of(path.partition("?")[2]))
        if path.partition("?")[0] == "/app":
            return hashlib.sha1(appwake.panel()["line"].encode()).hexdigest()[:12]
        return None
    except Exception:
        live.logged(f"key {path}", f"the key of {path}")
        return None


def either(words) -> str:
    """Words as a choice reads: low, medium or high."""
    words = [str(w) for w in words]
    return ", ".join(words[:-1]) + " or " + words[-1] if len(words) > 1 else "".join(words)


def refused(form: dict) -> str:
    """The one sentence a system setting's bad value is refused with, or "" when every value would save."""
    # Each check is its save's own rule, so a valid value saves exactly as before.
    get = lambda k: form.get(k, [""])[0]
    if "order" in form and accounts.parse(get("order")) is None:
        return f"Order '{get('order')}' is refused. Use only accounts {either(accounts.KNOWN)}."
    if "effort" in form and get("effort") not in panes.EFFORTS:
        return f"Effort '{get('effort')}' is refused. Choose {either(panes.EFFORTS)}."
    if "model" in form and not re.fullmatch(r"[A-Za-z0-9.-]+", get("model")):
        return f"Model '{get('model')}' is refused. A model's name holds only letters, digits, dots and dashes."
    if "own" in form:
        a, family, effort = get("own"), get("own_model"), get("own_effort")
        if a not in accounts.KNOWN:
            return f"Account '{a}' is refused. Choose {either(accounts.KNOWN)}."
        if accounts.settings(a) is None:
            return f"claude-{a}'s settings.json is not a JSON object, so nothing was saved."
        families = [f for f, _ in models.families()]
        if family and family not in families:
            return f"Model '{family}' is refused for claude-{a}. Choose {either(families)}."
        if effort and effort not in accounts.SAVED:
            return f"Effort '{effort}' is refused for claude-{a}. Choose {either(accounts.SAVED)}."
        if effort and not accounts.own(a)["model"]:
            return f"claude-{a} has no model saved. Pick its model first, then its effort."
    if "rule" in form:
        family, effort, a = get("rule"), get("rule_effort"), get("rule_account")
        families = [f for f, _ in models.families()]
        if family not in families:
            return f"Model '{family}' is refused for the account rule. Choose {either(families)}."
        if effort not in panes.EFFORTS:
            return f"Effort '{effort}' is refused for the account rule. Choose {either(panes.EFFORTS)}."
        if a and a not in accounts.KNOWN:
            return f"Account '{a}' is refused for the account rule. Choose {either(accounts.KNOWN)}."
    if "ban" in form:
        family, a = get("ban"), get("ban_account")
        if family not in chart.FAMILIES:
            return f"Model '{family}' is refused for a ban. Choose {either(chart.FAMILIES)}."
        if a not in accounts.KNOWN:
            return f"Account '{a}' is refused for a ban. Choose {either(accounts.KNOWN)}."
    s = get("threshold").strip()
    if "threshold" in form and not (s.isdigit() and 1 <= int(s) <= 99):
        return f"Threshold '{get('threshold')}' is refused. Choose a whole percent from 1 to 99."
    return ""


def app_home(form: dict) -> str:
    """The app home's own posts, that lib/appwake.py waits on: my cursor held, or my Copy of the wake line."""
    if "held" in form:
        appwake.held(form["held"][0] == "1")
    if "taken" in form:
        appwake.waiting("")
    return ""


def take(form: dict, path: str = "/") -> str:
    """A post to an address no page holds: saved documents, the app home's, or a system setting; else nothing."""
    # Download all, pressed on this Mac: the zip's address, posted to.
    if (e := EXPLANATION.fullmatch(path)) and e.group(2) == "documents.zip":
        return views.explanation.unpacked(e.group(1))
    if path == "/app":
        return app_home(form)
    if path != "/":
        return NO_PRESS
    if why := refused(form):
        return why
    # A chart row's save checks its own values: a backup never above its row.
    if "chart" in form:
        get = lambda k: form.get(k, [""])[0]
        return chart.save(get("chart"), get("chart_part"), get("chart_model"), get("chart_effort"))
    if "order" in form:
        accounts.save(accounts.parse(form["order"][0]))
    if "effort" in form:
        accounts.save_effort(form["effort"][0])
    if "model" in form:
        accounts.save_model(form["model"][0])
    if "own" in form:
        accounts.save_own(form["own"][0], form.get("own_model", [""])[0], form.get("own_effort", [""])[0])
    if "rule" in form:
        accounts.save_rule(form["rule"][0], form["rule_effort"][0], form.get("rule_account", [""])[0])
    if "ban" in form:
        accounts.save_ban(form["ban"][0], form["ban_account"][0], form.get("ban_on", [""])[0] == "1")
    if "threshold" in form:
        context.save(form["threshold"][0])
    return ""


# ---- my iPhone's icon -----------------------------------------------------------------------

# 1100 on my iPhone's home screen: the project's color filling the square, and
# its glyph, white, centred. A project naming neither gets orange and the
# rocket Launch wears. With no icon tag, iOS asks the site's root for it.
# librsvg draws it.
TOUCH = ('<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180" viewBox="0 0 180 180">'
         '<rect width="180" height="180" fill="{}"/><g transform="translate(36 36) scale(4.5)" fill="none" '
         'stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">{}</g></svg>')


def touch_icon() -> bytes:
    """The icon, 180 by 180, as a PNG."""
    svg = TOUCH.format(project.COLOR, project.GLYPH or page.PATHS["launch"])
    return subprocess.run(["/opt/homebrew/bin/rsvg-convert"], input=svg.encode(),
                          capture_output=True, check=True).stdout


# 1100 as an app of its own on my phone: its name, its icon, and no Safari
# around it.
MANIFEST = json.dumps({"name": project.NAME, "short_name": project.NAME, "id": "/", "start_url": "/",
                       "scope": "/", "display": "standalone", "background_color": "#0f1115",
                       "theme_color": "#0f1115",
                       "icons": [{"src": "/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"}]})


# ---- the server -------------------------------------------------------------------------

def one_list(fn):
    """`fn`, asking the Mac for its process table once per draw, however many sessions it shows."""
    def run(*args):
        with wake.once():
            return fn(*args)
    return run


def contained(fn):
    """`fn`, its error kept to the page that raised it, so every other page goes on being told."""
    def run(*args):
        try:
            return fn(*args)
        except Exception as e:
            line = f"{type(e).__name__}: {e}"
            live.logged(hashlib.sha1(f"{args}{line}".encode()).hexdigest()[:12],
                        f"the draw of {args[0] if args else '/'}")
            return live.failed(line)
    return run


def front() -> str:
    """Home, around the model its table holds, so home and /model agree."""
    got = TABLE.route("/model")
    return workstation.home(got[0].decode()) if isinstance(got, tuple) else got


def route(path: str):
    """Home is /, every page the table's, every other address named here; else not found."""
    bare, _, query = path.partition("?")
    bare = bare.split("#")[0]
    if bare == "/":
        return None
    # The last order show.py wrote for one view: what its home switches to.
    if bare == "/show":
        return json.dumps(show.read(view_of(query))).encode(), JSON
    # How many app homes hold each view right now, as the app door asks.
    if bare == "/views":
        return json.dumps(show.homes()).encode(), JSON
    # The wake line waiting on the app home's panel, or "".
    if bare == "/app":
        return json.dumps({"line": appwake.panel()["line"]}).encode(), JSON
    if m := TRANSCRIPT.fullmatch(bare):
        got = transcript.answer(m.group(1), m.group(2), query)
        return NOT_FOUND if got is None else got
    if m := SHOTS.fullmatch(bare):
        got = views.shots.answer(m.group(1), m.group(2))
        return NOT_FOUND if got is None else got
    if m := EXPLANATION.fullmatch(bare):
        got = views.explanation.answer(m.group(1), "/" + m.group(2), query)
        return NOT_FOUND if got is None else got
    if m := WAVE.fullmatch(bare):
        got = views.clarify.answer(m.group(1), m.group(2), query)
        return NOT_FOUND if got is None else got
    if m := re.fullmatch(r"/tree/(\d{2})/?(.*)", bare):
        return tree(m.group(1), urllib.parse.unquote(m.group(2)))
    if m := re.fullmatch(r"/text/(\d{2})/(.+)", bare):
        return text(m.group(1), urllib.parse.unquote(m.group(2)))
    if bare == "/apple-touch-icon.png":
        return touch_icon(), "image/png"
    if bare == "/manifest.webmanifest":
        return MANIFEST.encode(), "application/manifest+json"
    if bare == project.ASKED:
        return project.identity().encode(), "application/json"
    return NOT_FOUND


def start_band() -> str:
    """Bring up every band-00 server that is not already answering, waiting for none."""
    # Nothing waits: a dev server binds far slower than a prompt should block, and the system page
    # turns each port green. A live launcher blocks a second: a port that never binds would
    # otherwise relaunch the whole band on every call.
    if not DEV or not PORTS:
        return "This project names no band 00, so 1100 runs alone."
    pidfile = serve.pidfile("band-00")
    if ports.alive(serve.kept("band-00")):
        return "Band 00 is already running."
    down = sorted(p for p, up in band_state().items() if not up)
    if not down:
        return "Band 00 was already up."
    log = serve.logfile("band-00")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with open(log, "ab") as f:
        started = subprocess.Popen(DEV, cwd=serve.ROOT, stdout=f, stderr=f,
                                   start_new_session=True)
    with open(pidfile, "w") as f:
        f.write(str(started.pid))
    return f"Band 00 starting, {len(down)} to come up."


def stop_band() -> list:
    """Take down band 00, and wait until it is gone. Returns the ports stopped."""
    running = ports.held("00")
    running.pop(PORT, 0)
    killed = ports.stop(running)
    # The command that started the band outlives the servers under it. Left
    # alive, it would tell the next start that band 00 is still running.
    band = serve.kept("band-00")
    serve.stop("band-00", 0)
    ports.gone([p for p in (*running.values(), band) if p], 10)
    return killed


def restart_band(asked: float) -> str:
    """Band 00 alone, started again on the code on disk, once for every ask made before it started."""
    pidfile = serve.pidfile("band-00")
    if not ports.alive(serve.kept("band-00")):
        return "Band 00 is not running, so nothing restarted."
    fd = os.open(os.path.dirname(pidfile), os.O_RDONLY)
    try:
        # Two stops at once would each take down what the other just started.
        fcntl.flock(fd, fcntl.LOCK_EX)
        if os.path.isfile(pidfile) and os.path.getmtime(pidfile) > asked:
            return "Band 00 already restarted since."
        stop_band()
        return start_band()
    finally:
        os.close(fd)


def stop_everything() -> str:
    """Take down band 00 and this page, and wait until they are gone; each session stops its own."""
    # This page goes last, so it is watching until the end.
    killed = stop_band()
    page = serve.holder(PORT)
    if serve.stop(SKILL, PORT):
        killed.append(str(PORT))
    ports.gone([page] if page else [], 10)
    if not killed:
        return "Nothing was running."
    return f"{len(killed)} successfully stopped: {', '.join(sorted(killed))}."


# A page's own scripts: each script tag but a JSON one.
SCRIPTS = re.compile(r"<script(?![^>]*application/json)[^>]*>(.*?)</script>", re.S)
# Node compiles each script file it is handed, as node --check would, and
# prints each one failing: its file, its line, and why.
PARSE = r"""
const fs = require('fs'), vm = require('vm');
for (const f of process.argv.slice(1)) {
  try { new vm.Script('(function(){' + fs.readFileSync(f, 'utf8') + '\n})', {filename: f}); }
  catch (e) { console.log(f + '\t' + ((String(e.stack).split('\n')[0].match(/:(\d+)$/) || [])[1] || '?') + '\t' + e.message); }
}
"""


def node() -> str:
    """Node, as this Mac holds it: on the PATH, else nvm's newest. "" with none."""
    found = sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/node")))
    return shutil.which("node") or (found[-1] if found else "")


def parsed(drawn: dict) -> None:
    """Every script the drawn pages carry or share, compiled by Node; one failing raises, naming where."""
    # Compiled, so a slip inside a Python string never blanks a page.
    runner = node()
    if not runner:
        return
    with tempfile.TemporaryDirectory() as tmp:
        files = {f: os.path.relpath(f, serve.ROOT) for f in sorted(glob.glob(os.path.join(live.SCRIPTS, "*.js")))}
        for path, html in drawn.items():
            for i, src in enumerate(SCRIPTS.findall(html)):
                f = os.path.join(tmp, f"{len(files)}.js")
                with open(f, "w") as out:
                    out.write(src)
                files[f] = f"{path} script {i + 1}"
        r = subprocess.run([runner, "-e", PARSE, *files], capture_output=True, text=True, timeout=60)
    bad = [line.split("\t") for line in r.stdout.splitlines() if line.count("\t") == 2]
    if bad:
        f, line, why = bad[0]
        raise SyntaxError(f"{files.get(f, f)}, line {line}: {why}"
                          + (f" (and {len(bad) - 1} more)" if len(bad) > 1 else ""))


def bound(node) -> list:
    """The names one top-level statement binds, an import's aside."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.Assign):
        return [n.id for t in node.targets for n in ast.walk(t)
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)]
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]
    return []


def twice() -> None:
    """Every file under lib, tools and hooks, read for a name bound twice at its top level; one raises."""
    # The second binding takes the first's place for every reader: a table once shadowed a pattern,
    # and every transcript holding a task notice failed to draw.
    root = os.path.dirname(HERE)
    for f in sorted(glob.glob(os.path.join(root, "lib", "*.py")) + glob.glob(os.path.join(root, "tools", "*.py"))
                    + glob.glob(os.path.join(root, "hooks", "*.py"))):
        with open(f, encoding="utf-8") as src:
            tree = ast.parse(src.read(), f)
        seen = {}
        for node in tree.body:
            for name in bound(node):
                if name in seen:
                    raise SyntaxError(f"{os.path.relpath(f, serve.ROOT)} binds {name} twice, "
                                      f"at lines {seen[name]} and {node.lineno}")
                seen[name] = node.lineno


# A press every page must refuse in a sentence: one naming no act it knows.
# A page with one act is also handed that act with a value it never
# offered, by the start of its address.
REFUSED = {"act": ["no such act"]}
OFFERED = {serve.address("launch", ""): {"act": ["save"], "rows": ["{"]},
           serve.address("handover", ""): {"act": ["handover"], "model": ["no such model"]}}


def stood(path: str):
    """One address, drawn now as 1100 draws it; an address no page holds is refused."""
    if path == "/":
        return workstation.home()
    found = TABLE.find(path)
    if found is None:
        raise LookupError(f"home opens {path}, which no page on the contract answers")
    held, args = found
    return held.draw(*args)


@contextlib.contextmanager
def still_agenda():
    """My agenda, copied as it stands, drawn by /agenda while the block runs."""
    # No made-up folder holds an agenda, so the gate draws mine; a session writing it between two
    # draws is no clock moving, and once refused 1100's restart.
    root = tempfile.mkdtemp(prefix="agenda-")
    still = os.path.join(root, "agenda")
    try:
        with contextlib.suppress(shutil.Error, FileNotFoundError):
            shutil.copytree(agenda.FOLDER, still, ignore=shutil.ignore_patterns(".lock"))
        os.makedirs(still, exist_ok=True)
        was, agenda.FOLDER = agenda.FOLDER, still
        try:
            yield
        finally:
            agenda.FOLDER = was
    finally:
        shutil.rmtree(root, ignore_errors=True)


def made_up() -> dict:
    """Home and every page of lib/trial.py's made-up folder, drawn twice, the clock set on between; a fault raises."""
    # The clock moves between draws: a page drawing the current second reloaded 28 times in ten.
    drawn, logged = {}, io.StringIO()
    with trial.world() as w, still_agenda(), contextlib.redirect_stderr(logged):
        workstation.FAILED.clear()
        live.LOGGED.clear()
        pages = workstation.model()["pages"]
        if workstation.FAILED:
            raise RuntimeError("home could not read the made-up " + ", ".join(sorted(f[0] for f in workstation.FAILED)))
        def steady(draw, path: str):
            first = draw(path)
            with trial.clock():
                trial.forget()
                again = draw(path)
            if first != again:
                raise RuntimeError(f"the made-up {path} draws differently once the clock moves: "
                                   "what ticks is drawn in the browser, never by 1100")
            return first

        drawn["made-up /"] = steady(stood, "/")
        # Each page as the table draws it and takes its press: a page opens
        # with its watch, and loads the shared script. Home's model is data.
        table = served()
        for path in sorted({p["path"] for p in pages.values()}) + RAIL + ["/model"]:
            if not table.find(path):
                raise RuntimeError(f"home opens {path}, which no page on the contract answers")
            first = steady(table.route, path)
            if isinstance(first, str):
                if 'id="watch"' not in first or live.src("live.js") not in first:
                    raise RuntimeError(f"the made-up {path} draws without live.watch()")
                drawn[f"made-up {path}"] = first
            for form in [REFUSED, *(f for at, f in OFFERED.items() if path.startswith(at))]:
                said = table.take(form, path)
                if type(said) is not str or not said.strip():
                    raise RuntimeError(f"the page at {path} took a press it must refuse: {said!r}")
        if w.started:
            raise RuntimeError(f"a draw of the made-up folder started a program: {w.started[0][:120]}")
    # The made-up folder holds nothing a page cannot read, so an error
    # logged while drawing it is the code's.
    if "Traceback" in logged.getvalue():
        raise RuntimeError("a draw of the made-up folder logged an error: "
                           + [line for line in logged.getvalue().splitlines() if line.strip()][-1])
    return drawn


def check() -> None:
    """Raises unless the code on disk draws: no name bound twice, made-up and real pages drawn, scripts parsed."""
    twice()
    drawn = made_up()
    first = {}
    for p in workstation.model()["pages"].values():
        first.setdefault(p["kind"], p["path"])
    drawn["/"] = workstation.home()
    for path in [*first.values(), serve.address("launch", "00"), "/system", "/files", "/skills", "/library", "/agenda"]:
        got = stood(path)
        if isinstance(got, str):
            drawn[path] = got
    parsed(drawn)


def skill_of(port: int) -> str:
    """The server folder of the page on `port`: 1100's, or a session's copy's."""
    return SKILL if port == PORT else f"{SKILL}-{port % 100:02d}"


def restart(port: int = 0, tool: str = "") -> str:
    """1100 alone, replaced by one on the code on disk; band 00 and every session's servers stay up."""
    # The new code draws in a child first: a broken edit never leaves me with no page.
    port, tool = port or PORT, tool or os.path.abspath(__file__)
    skill = skill_of(port)

    def kept(why: str) -> str:
        said = f"1100 kept its old code. {why}"
        os.makedirs(os.path.dirname(serve.heldfile(skill)), exist_ok=True)
        with open(serve.heldfile(skill), "w") as f:
            f.write(f"{serve.stamp()} {said}\n")
        return said

    r = subprocess.run([sys.executable, tool, "check"], capture_output=True, text=True)
    if r.returncode:
        return kept("The new code fails to draw: " + (r.stderr.strip().splitlines() or ["it printed nothing"])[-1])
    with contextlib.suppress(OSError):
        os.remove(serve.heldfile(skill))
    old = serve.holder(port)
    if not (problem := serve.start(skill, port, tool, old)):
        return "1100 successfully restarted on the new code."
    return kept(problem[:1].upper() + problem[1:]) if old else problem


# How long a server taking over draws, in seconds, before it ends the old one.
DRAWS = 45


def take_over(old: int, skill: str, port: int) -> None:
    """Home and every page it opens, drawn here, then the server `old` ended: its port is this one's next."""
    # The old one answers meanwhile: a server started cold under load kept home waiting 18 seconds.
    end, draw = time.time() + DRAWS, one_list(TABLE.route)
    for path in [p["path"] for p in workstation.model()["pages"].values()] + ["/model"]:
        if time.time() < end:
            draw(path)
    serve.stop(skill, port)
    if not ports.gone([old], 5):
        sys.exit(f"{serve.stamp()} The old server, pid {old}, did not stop, so {port} stays its own.")


# How often the watch looks, in seconds.
EVERY = 2.0


def running() -> list:
    """The files this server runs: each one of the layer's it loaded, and whatever its pages load."""
    loaded = {getattr(m, "__file__", None) or "" for m in [*sys.modules.values(), *page.LOADED.values()]}
    return sorted(f for f in loaded if f.startswith(os.path.join(serve.ROOT, ".claude", ""))) + serve.OWN[-1:]


def watch(port: int, tool: str, patterns: list | None = None, every: float = EVERY) -> None:
    """The files 1100 runs, looked at every two seconds; one written restarts it in a program of its own."""
    # A timer, since I ruled a look every two seconds. A tool 1100 never loads restarts nothing.
    tried, said = BORN, None
    while True:
        time.sleep(every)
        try:
            if patterns is None and said != (now := running()):
                said = now
                with open(serve.runsfile(skill_of(port)), "w") as f:
                    f.write("\n".join(said) + "\n")
            at, f = serve.newest(patterns or said)
            if at <= tried:
                continue
            tried = at
            print(f"{serve.stamp()} watch: {os.path.relpath(f, serve.ROOT)} changed, so {port} restarts "
                  "once the new code loads.", file=sys.stderr, flush=True)
            with open(serve.logfile(skill_of(port)), "ab") as log:
                subprocess.run([sys.executable, tool, "restart", "--port", str(port)], stdout=log, stderr=log,
                               start_new_session=True)
        except Exception:
            traceback.print_exc()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="""\
  sessions-dashboard.py serve  [--port 1100]
  sessions-dashboard.py band
  sessions-dashboard.py status
  sessions-dashboard.py stop      band 00 and 1100, never a session's
  sessions-dashboard.py check     the code on disk draws, and its scripts parse, or it raises
  sessions-dashboard.py restart   1100 alone, on the code on disk
  sessions-dashboard.py reband    band 00 alone, on the code on disk, behind a stop

Band 00 belongs to no session; every page is drawn here. A session may serve
its own copy on 11NN to try new code. Home is the workstation, workstation.py's.
Every page is on lib/live.py's contract: each page tool states its LIVE, and
TABLE gathers them. An address named nowhere answers not found. Every address
under /proto/ but the prototype page passes to 1400; under /almanac/, to 1500.

One project runs at a time: while another project's 1100 answers, band, stop
and restart refuse, naming it. 1100 restarts itself when a file it runs is
written, once the new code loads: the new one draws every page home opens,
then takes the port from the old, `serve --over PID`. New code that fails
keeps the old one serving, and `status` says why. Its threads: lib/finish.py's watch and
asking, lib/page.py's colour watch, lib/warm.py's, lib/panes.py's freshen,
lib/stall_alarm.py's, and each page tool's READERS.""")
    ap.add_argument("verb", choices=["serve", "status", "stop", "band", "check", "restart", "reband"])
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--over", type=int, default=0, help="the pid of the server this one takes the port from")
    args = ap.parse_args()

    # One project at a time: another project's 1100 and band are never
    # stopped, started over or joined from here.
    refused = project.refusal(PORT) if args.verb in ("band", "stop", "restart", "reband") else ""
    if refused:
        print(refused)
    elif args.verb == "check":
        check()
        print("1100's code draws.")
    elif args.verb == "restart":
        print(restart(args.port))
    elif args.verb == "serve":
        # A copy tried on a session's own port keeps its pid in that
        # session's server folder, which its stop deletes.
        skill = skill_of(args.port)
        # iTerm's pane list is read on a thread of its own, so no draw ever
        # waits on iTerm: lib/panes.py's refresher. A copy runs it too.
        threading.Thread(target=panes.freshen, daemon=True).start()
        # So is the process list, lib/reader.py's way: no draw starts ps. And
        # so is what each page tool states as its own readers, READERS.
        ports.PROCESSES.start()
        for kept in gathered("READERS"):
            kept.start()
        # Home reloads when its own code moves, never on a restart alone.
        workstation.CODE[0] = workstation.code()
        # The old server ends before this one starts what only one may run.
        if args.over:
            take_over(args.over, skill, args.port)
        # A launch is a program of its own, which 1100 stopping never stops.
        # One whose program died left rows booting: resume hands them to a
        # new one. My own launch page's rows are 00's, and 00 is no session.
        # A copy on a session's port picks none up. A driving team lead capped on its own
        # account goes on at the reset, a team lead hears of a ruling
        # I made in a session I think with, every account is asked for its
        # windows, band 00's log is kept short, and the stall alarm passes.
        # A push whose watch is gone is watched again. Only 1100 does any.
        if args.port == PORT:
            for nn in [*registry.entries(), "00"]:
                views.launcher.resume(nn)
            threading.Thread(target=finish.watch, daemon=True).start()
            threading.Thread(target=finish.asking, daemon=True).start()
            threading.Thread(target=page.reddened, args=([views.plan_page.ruling],),
                             kwargs={"kept": os.path.join(serve.SERVERS, SKILL, "colours.json")},
                             daemon=True).start()
            threading.Thread(target=serve.keep_short, args=("band-00",), daemon=True).start()
            threading.Thread(target=warm.watch, daemon=True).start()
            threading.Thread(target=stall_alarm.watch, daemon=True).start()
            threading.Thread(target=page.tool("push-watch").mend, daemon=True).start()
            # My co-founder's answers reaching GitHub: no file carries them.
            threading.Thread(target=roads.ask, daemon=True).start()
            # Nor does Healthchecks.io's state: System reads it once a minute.
            threading.Thread(target=healthchecks.watch, daemon=True).start()
            # A file of 1100's own written restarts it, once the new code loads.
            threading.Thread(target=watch, args=(PORT, os.path.abspath(__file__)), daemon=True).start()
        # The table is asked first, and hears each open page's files. What
        # rides on is heard here: the app chat's panel, and show's
        # folder, made now so its first order is heard.
        os.makedirs(show.FOLDER, exist_ok=True)
        riding = TABLE.riding(take=take, route=contained(one_list(route)), keyof=keyof,
                              hears=lambda: [appwake.PANEL, show.FOLDER])
        riding.update(route=one_list(riding["route"]), keyof=one_list(riding["keyof"]))
        serve.run(skill, args.port, contained(one_list(front)), raw=lambda path: raw(path) or library.raw(path), through=passes(), **riding)
    elif args.verb == "band":
        print(start_band())
    elif args.verb == "reband":
        print(restart_band(time.time()))
    elif args.verb == "stop":
        print(stop_everything())
    else:
        print(f"http://127.0.0.1:{args.port} — "
              + ("up" if ports.answering(args.port) else "down"))
        if kept := serve.held(skill_of(args.port)):
            print(kept)
        if late := serve.behind(skill_of(args.port)) if ports.answering(args.port) else "":
            print(late)


if __name__ == "__main__":
    main()
