"""prototype_check.py — the one check of a prototype's round, the same for every AI, behind tools/prototype.py check."""

import concurrent.futures
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import urllib.parse

import prototype_shown
import prototype_switches
import prototype_walk
import registry
import screen_shape
import shot_labels
import trial
from flow_paths import gaps
from prototype_shown import imports
from prototypes import APP, BASE, CHECKS, LOCKED, PORT, ROUTES, looks

# A variation is checked twice at most, then shown: CHECKS, beside its generations, counts it. Its lock-in opens
# one more count. A browser that never opened counts for nothing.
MOST = 2
# What an AI may have done in a drawing, before its picture: a word, a part, as Playwright names one, and the rest.
ACTS = ("click", "type", "drag", "read")
# What the app's router draws, served 200, at an address no drawing's file answers: some words, yet nothing drawn.
MISSING = "missing: the app answered Not Found"

SCRIPT = prototype_walk.ROOM + r"""
const {shots, acts, narrow, shape, others, read, spec, missing} = JSON.parse(fs.readFileSync(0, 'utf8'));
// A part may sit in a page a drawing frames, as 1100's tabs do.
async function part(p, name) {
  for (let i = 0; i < 10; i++) {
    for (const f of p.frames()) { const l = f.locator(name).locator('visible=true').first(); if (await l.count().catch(() => 0)) return l; }
    await wait(200);
  }
  throw new Error('no such part');
}
async function act(p, [word, name, rest]) {
  const l = await part(p, name);
  if (word === 'click') await l.click({timeout: 3000});
  else if (word === 'type') { await l.click({timeout: 3000}); await p.keyboard.type(rest); }
  else if (word === 'drag') {
    const b = await l.boundingBox(), [x, y] = rest.split(',').map(Number), at = [b.x + b.width / 2, b.y + b.height / 2];
    await p.mouse.move(...at); await p.mouse.down(); await p.mouse.move(at[0] + x, at[1] + y, {steps: 8}); await p.mouse.up();
  } else return `${name} reads: ${(await l.evaluate(e => e.value ?? e.innerText)).slice(0, 300)}`;
  await wait(150);
}
async function look(browser, shot) {
  const c = await browser.newContext(room(shot.size)), p = await c.newPage(), said = [];
  let switches = null;
  const wrong = s => said.includes(s) || said.push(s);
  p.on('pageerror', e => wrong('error: ' + e.message.slice(0, 300)));
  // A frozen 1100 frames tabs of its own, which this app never serves.
  p.on('console', m => m.type() === 'error' && !/favicon|:\d+\/p\//.test(m.location().url) && wrong(`error: ${m.text().slice(0, 300)} ${m.location().url}`));
  try {
    await p.goto(shot.url, {timeout: 15000});
    await p.waitForFunction(() => document.body.innerText.trim() || document.querySelector('iframe, svg, img, canvas'), null, {timeout: 8000})
      .catch(() => wrong('error: nothing drew'));
    if (await p.evaluate(() => document.body.innerText.trim() === 'Not Found')) wrong(missing);
    await wait(900);
    for (const a of shot.bare ? [] : acts) {
      const got = await act(p, a).catch(e => `error: ${a.join(' ').trim()}: ${e.message.split('\n')[0]}`);
      if (got) wrong(got);
    }
    // A later step is opened for its switches alone: no picture, no measure.
    if (!shot.probe) {
      const [width, tall] = shot.size, height = Math.min(3000, await p.evaluate(() => Math.max(innerHeight, document.documentElement.scrollHeight)));
      await p.screenshot({path: shot.file, fullPage: true, clip: {x: 0, y: 0, width, height}});
      (await shaped(p, shape)).forEach(wrong);
      if (width === 1512) (await p.evaluate(`(${narrow})()`)).forEach(wrong);
      // My Mac's window then takes every other size: no page is loaded again.
      for (const [w, h] of width === 1512 ? others : []) {
        await p.setViewportSize({width: w, height: h}); await wait(150);
        (await shaped(p, shape)).forEach(s => wrong(`${s}, at ${w} wide`));
      }
      await p.setViewportSize({width, height: tall});
    }
    // Last, for it presses what it doubts. A drawing may frame a page of this app's own.
    const errors = said.length, ours = p.frames().filter(f => new URL(f.url(), shot.url).pathname.startsWith(spec.base));
    switches = (await Promise.all(ours.map(f => f.evaluate(`(${read})(${JSON.stringify(spec)})`)))).flat();
    said.length = errors;
  } catch (e) { wrong('error: ' + e.message.split('\n')[0]); }
  await c.close();
  console.log(JSON.stringify({...shot, said, switches}));
}
(async () => {
  const browser = await chromium.launch(), left = [...shots];
  await Promise.all([1, 2, 3, 4].map(async () => { while (left.length) await look(browser, left.shift()); }));
  await browser.close();
})().catch(e => { console.error(e.message); process.exit(1); });
"""
# Each later screen, its picture alone: the walk already presses and measures it. A window a size keeps the drawing's
# files cached, so each opens at once, side by side.
PICTURED = prototype_walk.ROOM + r"""
const {shots} = JSON.parse(fs.readFileSync(0, 'utf8'));
(async () => {
  const browser = await chromium.launch(), left = [...shots];
  await Promise.all([1, 2, 3, 4].map(async () => {
    const pages = {};
    for (let shot; shot = left.shift();) {
      const said = [], p = pages[shot.size] ??= await (await browser.newContext(room(shot.size))).newPage();
      try {
        await p.goto(shot.url, {timeout: 15000});
        await p.waitForFunction(() => document.body.innerText.trim() || document.querySelector('iframe, svg, img, canvas'), null, {timeout: 8000});
        await wait(900);
        const [width] = shot.size, height = Math.min(3000, await p.evaluate(() => Math.max(innerHeight, document.documentElement.scrollHeight)));
        await p.screenshot({path: shot.file, fullPage: true, clip: {x: 0, y: 0, width, height}});
      } catch (e) { said.push('error: ' + e.message.split('\n')[0]); }
      console.log(JSON.stringify({...shot, said}));
    }
  }));
  await browser.close();
})().catch(e => { console.error(e.message); process.exit(1); });
"""


def acted(line: str) -> list:
    """One act, as the AI names it, like "drag .grip 0,120", as [its word, its part, the rest]."""
    word, _, rest = line.strip().partition(" ")
    cut = {"type": r"(.+?)=([^=]*)$", "drag": r"(.+) (-?\d+,-?\d+)$"}.get(word, r"(.+)()$")
    m = re.match(cut, rest, re.S)
    if word not in ACTS or not m:
        sys.exit(f"{line!r} is no act. Write \"click text=Held 2\", \"type textarea=Some words\", \"drag .grip 0,120\" "
                 "or \"read .why\".")
    return [word, *m.groups()]


TYPES = re.compile(r"""^\s*(?:import|export)\s+type\b[^;"']*?from\s+["'][^"']+["']""", re.M)
SCREENS = "/frontend/src/routes/"
# A file drawing whole screens: a route's own page, never a "-" part beside it, or the almanac's drawing of a flow.
WHOLE = re.compile(rf"{SCREENS}(?!(?:.*/)?-)[^?]+\.tsx$|/almanac/flows/[^/]+/screens[^/]*\.tsx$")


def run_by(files: list) -> set:
    """Each file these import, and each screen a whole one among them runs, however deep."""
    # A shared shell runs a real page for its drawing. A type alone runs nothing: no screen is reached through one.
    files = [*files, *(p for f in files for p in imports(f, TYPES) if "/prototypes/src/shells/" in p)]
    seen = set().union(*map(imports, files))
    left = [p for f in files for p in imports(f, TYPES) if WHOLE.search(p)]
    while left:
        new = {p for p in imports(left.pop(), TYPES) if SCREENS in p or WHOLE.search(p)} - seen
        seen |= new
        left += new
    return seen


def real_screens(flows: list) -> set:
    """Every built screen file the almanac's drawing of these flows imports."""
    found = set()
    for flow in flows:
        for chart in glob.glob(os.path.join(registry.ROOT, "code", "almanac", "flows", "*", f"{glob.escape(str(flow))}-*.ts")):
            for drawing in glob.glob(os.path.join(os.path.dirname(chart), "screens*.tsx")):
                found |= {p for p in imports(drawing) if p.endswith(".tsx") and SCREENS in p}
    return found


def redrawn(subject: str, g: int, gen: dict) -> str:
    """Why round G redraws a built screen it should import whole, or "" when it imports each one it shows."""
    files = [p for p in (os.path.join(ROUTES, subject, f"g{g}", n) for n in registry.listing(os.path.join(ROUTES, subject, f"g{g}")))
             if p.endswith((".tsx", ".ts"))]
    files += [os.path.join(ROUTES, subject, n) for n in registry.listing(os.path.join(ROUTES, subject)) if n.endswith((".tsx", ".ts"))]
    seen = run_by(files)
    imported =lambda whole: whole in seen or os.path.splitext(whole)[0] in seen
    flows = gen.get("flows")
    if isinstance(flows, list) and flows:
        on_purpose = {os.path.normpath(os.path.join(registry.ROOT, p)) for p in gen.get("redrawn") or []}
        # A flow crosses layers: an end user's round never owes our staff's screen. One touching no layer drawn owes them all.
        layer = lambda p: os.path.relpath(p, os.path.join(registry.ROOT, "code")).split(os.sep)[0]
        owed = real_screens(flows) - on_purpose
        shown = {layer(p) for p in owed} & {layer(p) for p in seen}
        for whole in sorted(owed):
            if not imported(whole) and (not shown or layer(whole) in shown):
                return (f"{subject} g{g} never imports {os.path.relpath(whole, registry.ROOT)}, a screen its flows' drawing shows. "
                        "A built screen is imported whole, never redrawn: section 3 of the prototyping axioms. Import it, "
                        'or name its path under "redrawn" when this round changes it on purpose.')
        return ""
    built = gen.get("built")
    if built is None:
        return (f"{subject} g{g}.json names no `built`. List each real screen file it shows, from the project's root, "
                'as "built": ["code/…/index.tsx"], or "built": [] for a screen never built.')
    for path in built:
        if not imported(os.path.normpath(os.path.join(registry.ROOT, path))):
            return (f"{subject} g{g} shows {path}, yet no file of it imports that screen. A built screen is imported "
                    "whole, never redrawn: section 3 of the prototyping axioms. A variation holds only its changes.")
    return ""


def called(shot: dict, beside: dict) -> str:
    """How a picture repeating BESIDE is named: by what differs, its variation, its screen, then its look."""
    return " · ".join(filter(None, (shot["v"] if shot["v"] != beside["v"] else "",
                                    shot["screen"] if shot["screen"] != beside["screen"] else "",
                                    f"look {shot['look']}" if shot["look"] else "")))


def tidied(shots: list, faulty: set, done: bool, sections: list) -> dict:
    """Each screen's picture kept once, to the shots it stands for, its own first; once DONE, no other but a fault's."""
    # The pictures of each press are the check's, to find faults. I look at each screen once, and press the real buttons myself.
    first, stands = {}, {}
    for s in shots:
        try:
            with open(s["file"], "rb") as f:
                same = hashlib.sha1(f.read()).hexdigest()
        except OSError:
            continue
        if same in first and s["file"] not in faulty:
            os.remove(s["file"])
            stands[first[same]].append(s)
        else:
            first.setdefault(same, s["file"])
            stands[s["file"]] = [s]
    left = []
    for section in sections:
        for here, _, names in os.walk(section, topdown=False):
            for n in (n for n in names if n.endswith(".png")):
                if done and os.path.join(here, n) not in stands.keys() | faulty:
                    os.remove(os.path.join(here, n))
                else:
                    left.append(os.path.join(here, n))
            if not any(n.endswith(".png") or os.path.isdir(os.path.join(here, n)) for n in os.listdir(here)):
                shutil.rmtree(here)
    # My Screenshots tab shows the folder holding the oldest picture first.
    if kept := [f for f in faulty if os.path.exists(f)]:
        then = min(os.stat(f).st_mtime for f in left) - 1
        for f in kept:
            os.utime(f, (then, then))
    return stands


def check(nn: str, subject: str, g: int, only: str, acts: list, data: str, step: str, who: str = "") -> tuple:
    """Round G's check, or one variation's, `only`: (what it found, one line a picture, whether all is well)."""
    # A hidden Playwright browser, asking nobody: an AI with no browser of its own never waits on 1100 for a
    # picture. It runs inside an outside AI's own lock, where my Chrome is refused and Playwright's is not.
    home = os.path.join(APP, subject)
    gen = registry.loaded(os.path.join(home, f"g{g}.json"))
    # A round several AIs share gets its record last: each checks its own variation before.
    if not gen and only and os.path.exists(os.path.join(ROUTES, subject, f"g{g}", f"{only}.tsx")):
        gen = {"variations": [{"id": only}]}
    if not gen:
        sys.exit(f"{subject} holds no generation {g}. Write its g{g}.json first.")
    if "subject" in gen and (old := prototype_shown.outdated(gen)):
        sys.exit(f"{subject} g{g}: {old}")
    if "subject" in gen and (why := redrawn(subject, g, gen)):
        sys.exit(why)
    todo =[v for v in gen["variations"] if only in ("", v["id"])]
    if not todo:
        sys.exit(f"{subject} g{g} holds no {only}.")
    name = lambda v: f"g{g}/{v['id']}" + (" locked" if gen.get(LOCKED) else "")
    checks = prototype_shown.kept(home)
    read = checks.setdefault(prototype_shown.READ, {})
    digest = {v["id"]: prototype_shown.drawn(subject, g, v["id"], gen) for v in todo}
    same = [got for v in todo if (got := read.get(f"g{g}/{v['id']}") or {}).get("as") == digest[v["id"]]]
    # A refusal stands until its drawing changes: opened on another step, the same file could read clean.
    if refused := [got["said"] for got in same if got.get("said")]:
        sys.exit("\n".join([*refused, prototype_switches.HOW]))
    over = [v["id"] for v in todo if checks.get(name(v), 0) >= MOST]
    enough = f"{', '.join(over)} of g{g} was checked twice. Check no more: show it now, and say what is still wrong."
    # One edited since its last check is read once more for its switches alone.
    if over and len(same) == len(todo):
        sys.exit(enough)
    shots = []
    address = lambda v: f"http://localhost:{PORT}{BASE}{subject}/g{g}/{v['id']}"
    # The Screenshots tab draws walk/<area>/<section>/<journey>/: one section a variation, its older pictures gone.
    section = lambda v: os.path.join(registry.folder(nn), "walk", "prototype", f"{subject}-g{g}-{v['id']}")
    # Every screen of each look: the one it opens on bare, as my Prototype tab opens it, then each other its record names.
    screens = [(step, "")] if step else prototype_walk.screens(gen) or [("", "")]
    for v in todo:
        shutil.rmtree(section(v), ignore_errors=True)
        os.makedirs(os.path.join(section(v), "as-drawn"))
        groups, _ = looks(v)
        for n in [str(l["n"]) for ls in groups.values() for l in ls] or [""]:
            for at, (screen, walker) in enumerate(screens, 1):
                later = at > 1
                query = urllib.parse.urlencode({k: x for k, x in (("show", n), ("data", data), ("step", screen if later else step),
                                                                  ("who", who or (walker if later else ""))) if x})
                for size in prototype_walk.SHOWN:
                    file = os.path.join(section(v), "as-drawn",
                                        f"{at}-{prototype_walk.slug(screen or 'whole')}{f'-look-{n}' if n else ''}-{size[0]}.png")
                    # A --do act is done on the screen it opens on alone: another screen may lack its part.
                    shots.append({"what": f"{v['id']}{f' look {n}' if n else ''}{f' on {screen}' if later else ''}", "size": size,
                                  "url": f"{address(v)}?{query}", "file": file, "bare": later, "v": v["id"], "look": n, "screen": screen})
        # A menu drawn only on a later step is one all the same: every step is read for it, once, as the first
        # viewer walking it sees it. Each viewer's every step was 94 pages on our hosted page, its 10 processors full.
        for at, who_ in {s: w["name"] for w in reversed([] if step else gen.get("who") or [])
                         for s in w.get("steps") or []}.items():
            query = urllib.parse.urlencode({k: x for k, x in (("data", data), ("step", at), ("who", who_)) if x})
            shots.append({"what": v["id"], "size": prototype_walk.SHOWN[-1], "probe": True, "url": f"{address(v)}?{query}"})
    later = [s for s in shots if s.get("bare")]
    # The later screens are pictured while the first ones are read: neither waits on the other, and the walk runs alone.
    with concurrent.futures.ThreadPoolExecutor(1) as aside:
        drawing = aside.submit(lambda: trial.browsers(PICTURED, stdin=json.dumps({"shots": later})).stdout if later else "")
        r = trial.browsers(SCRIPT, stdin=json.dumps({"shots": [s for s in shots if not s.get("bare")], "acts": acts,
                                                      "narrow": screen_shape.NARROW, "shape": screen_shape.SHAPE,
                                                      "others": [s for s in screen_shape.SIZES if s not in prototype_walk.SHOWN],
                                                      "read": prototype_switches.READ, "spec": prototype_switches.spec(gen, BASE),
                                                      "missing": MISSING}))
        drawn = drawing.result()
    results = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    # A drawing never drawn was never read: no check is spent on it.
    if missing := sorted({d["what"].split(" ")[0] for d in results if MISSING in d["said"]}):
        sys.exit("\n".join(f"{subject} g{g}/{v} draws nothing: no drawing stands at its address. Write "
                           f"{os.path.relpath(os.path.join(ROUTES, subject, f'g{g}', v + '.tsx'), registry.ROOT)}, "
                           "exporting its Route, then check again." for v in missing))
    got = {(d["what"], d["size"][0]): d for d in results if not d.get("probe")}
    opened = len(got) == len([s for s in shots if not s.get("probe") and not s.get("bare")])
    found = []
    for v in todo:
        drew = [d["switches"] for d in results if d["what"].split(" ")[0] == v["id"]]
        wrong = [f"{subject} g{g}/{v['id']} draws {x}"
                 for x in dict.fromkeys(prototype_switches.faults([s for d in drew for s in d or []], gen))]
        # A page that never opened was never read. No browser at all is no fault of the drawing.
        if None not in drew:
            read[f"g{g}/{v['id']}"] = {"as": digest[v["id"]], "said": "\n".join(wrong)}
        found += wrong
        # Refused, it was never shown: its two checks stay whole.
        if opened and not wrong and not over:
            checks[name(v)] = checks.get(name(v), 0) + 1
    prototype_shown.keep(home, checks)
    if found:
        sys.exit("\n".join([*found, prototype_switches.HOW]))
    if not opened:
        sys.exit(f"The hidden browser did not open: {(r.stderr.strip() or 'no reason given').splitlines()[-1][:300]}\n"
                 "Try nothing else. Show the round now, and say you never saw it.")
    if over:
        sys.exit(enough)
    pictured = [s for s in shots if not s.get("probe")]
    walk, fine, faulty = prototype_walk.walked(gen, {address(v): section(v) for v in todo})
    got |= {(d["what"], d["size"][0]): d for d in (json.loads(x) for x in drawn.splitlines() if x.startswith("{"))}
    got |= {(s["what"], s["size"][0]): {"said": ["error: the hidden browser never pictured it"]}
            for s in later if (s["what"], s["size"][0]) not in got}
    faulty |= {s["file"] for s in pictured if any(x.startswith("error: ") for x in got[s["what"], s["size"][0]]["said"])}
    bad = not fine or any(x.startswith("error: ") for d in got.values() for x in d["said"])
    last = max(checks[name(v)] for v in todo) >= MOST
    stands = tidied(pictured, faulty, not bad or last, [section(v) for v in todo])
    lines = [f"fault pictured: {os.path.relpath(f, registry.ROOT)}" for f in sorted(faulty) if os.path.exists(f)]
    for file, (s, *others) in stands.items():
        said = [x for o in (s, *others) for x in got[o["what"], o["size"][0]]["said"]]
        lines.append(f"{s['what']} · {s['size'][0]} · {os.path.relpath(file, registry.ROOT)}"
                     + (f" · the same as {', '.join(called(o, s) for o in others)}" if others else ""))
        lines += [f"  {x}" for x in dict.fromkeys(said)]
    lines += walk
    for v in todo:
        said = {"kind": "Prototype", "site": subject.replace("-", " ").capitalize(), "screen": f"Generation {g}",
                "address": shot_labels.plain(address(v))}
        for here, _, names in os.walk(section(v)):
            if any(n.endswith(".png") for n in names):
                own = {os.path.basename(f): {"screen": ", ".join(filter(None, (
                    f"Generation {g}", s["screen"], f"look {s['look']}" if s["look"] else "",
                    f"the same as {', '.join(called(o, s) for o in others)}" if others else "")))}
                    for f, (s, *others) in stands.items() if os.path.dirname(f) == here}
                shot_labels.write(here, {shot_labels.ALL: said, **own})
    lines += [f"gap: {x}" for x in gaps(gen)]
    lines += [f"kept: its own {prototype_switches.KINDS[k][0]}, as its user's: {why} Say so to me."
              for k, why in prototype_switches.allowed(gen).items()]
    lines.append("Open each picture, and look." + (" That was the last check: show it now." if last else
                                                   " Something wrong → fix it once, then check once more."))
    return "\n".join(lines), not bad
