"""prototype_check.py — the one check of a prototype's round, the same for every AI, behind tools/prototype.py check."""

import glob
import json
import os
import re
import shutil
import sys
import urllib.parse

import ais
import prototype_kept
import prototype_proof
import prototype_reach
import prototype_shown
import prototype_switches
import prototype_walk
import prototypes
import registry
import screen_shape
import shot_labels
import shot_path
import trial
from flow_paths import gaps, listed
from prototype_shown import imports
from prototypes import APP, BASE, CHECKS, LOCKED, PORT, ROUTES, SIZES, generations, looks

# A variation is checked twice at most, then shown: CHECKS, beside its generations, counts it. Its lock-in opens
# one more count. A browser that never opened counts for nothing.
MOST = 2
# The screens I judge a variation by, each on my Mac and my phone: what I see first, then the part that changed.
JUDGED = 2
# What an AI may have done in a drawing, before its picture: a word, a part, as Playwright names one, and the rest.
ACTS = ("click", "type", "drag", "read")
# What the app's router draws, served 200, at an address no drawing's file answers: some words, yet nothing drawn.
MISSING = "missing: the app answered Not Found"

SCRIPT = prototype_walk.ROOM + prototype_walk.FAULTS + prototype_reach.READ + r"""
const {shots, acts, narrow, shape, words, faults, read, prove, rules, spec, missing} = JSON.parse(fs.readFileSync(0, 'utf8'));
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
// Each menu the app's own pages draw, opened then shut by a press: what breaks, and what stays shut.
async function menus(p, ours) {
  const out = [], broke = [], heard = e => broke.push(e.message.split('\n')[0].slice(0, 200));
  const open = b => b.evaluate(e => e.tagName === 'SUMMARY' ? !!e.parentElement.open : e.ariaExpanded === 'true', null, {timeout: 1000});
  p.on('pageerror', heard);
  for (const f of ours) {
    const all = f.locator('details > summary, button[aria-expanded], [role=button][aria-expanded], [role=combobox][aria-expanded]').locator('visible=true');
    for (let i = 0; i < Math.min(20, await all.count()); i++) {
      const b = all.nth(i), was = broke.length;
      let words = '';
      try {
        if (await b.isDisabled() || await open(b)) continue;
        words = JSON.stringify((await b.evaluate(e => e.innerText || e.ariaLabel || e.title || '')).trim().split('\n')[0].slice(0, 40));
        await b.click({timeout: 3000}); await wait(150);
        if (broke.length === was) {
          if (await open(b)) await b.click({timeout: 3000}); else out.push(`its menu ${words} does not open`);
          await wait(150);
        }
      } catch (e) { if (words && broke.length === was) out.push(`its menu ${words} takes no press: ${e.message.split('\n')[0]}`); }
      // A page that broke is never pressed again.
      if (broke.length > was) { p.off('pageerror', heard); return [...out, `its menu ${words} breaks when pressed: ${broke[was]}`]; }
    }
  }
  p.off('pageerror', heard);
  return out;
}
async function look(browser, shot) {
  const c = await browser.newContext({...room(shot.size), locale: shot.spanish ? 'es-ES' : 'en-US'}), p = await c.newPage(), said = [];
  let switches = null, told = 0, shut = [], holds;
  const proved = [], wrong = s => said.includes(s) || said.push(s);
  p.on('pageerror', e => wrong('error: ' + e.message.slice(0, 300)));
  // A frozen 1100 frames tabs of its own, which this app never serves.
  p.on('console', m => m.type() === 'error' && !/favicon|:\d+\/p\//.test(m.location().url) && wrong(`error: ${m.text().slice(0, 300)} ${m.location().url}`));
  // Pictures each fault not yet pictured; FILE shows them already, when this size has a picture of its own.
  const tell = async (size, file, cut = []) => {
    const found = [...said.slice(told).filter(x => x.startsWith('error: ')), ...cut.map(([name]) => `cut: ${JSON.stringify(name)}`)];
    told = said.length;
    await faulty(p, shot, size, shot.spanish, found, file);
  };
  const measured = async (size, file) => {
    (await shaped(p, shape)).forEach(x => wrong(size === shot.size ? x : `${x}, at ${size[0]} wide`));
    const seen = await p.evaluate(`(${prove})(${JSON.stringify(rules[shot.v])})`);
    proved.push({...seen, size});
    if (file) await p.screenshot({path: file, fullPage: true, clip: await page(p, size)});
    await tell(size, file, seen.cut);
  };
  try {
    await p.goto(shot.url, {timeout: 15000});
    await p.waitForFunction(() => document.body.innerText.trim() || document.querySelector('iframe, svg, img, canvas'), null, {timeout: 8000})
      .catch(() => wrong('error: nothing drew'));
    if (await p.evaluate(() => document.body.innerText.trim() === 'Not Found')) wrong(missing);
    await wait(900);
    holds = await reads(p);
    if (shot.read) switches = [];
    // A drawing speaking no Spanish was read whole in English.
    else if (shot.spanish && await p.evaluate(() => !document.documentElement.lang.startsWith('es'))) switches = [];
    else {
      for (const a of shot.bare ? [] : acts) {
        const got = await act(p, a).catch(e => `error: ${a.join(' ').trim()}: ${e.message.split('\n')[0]}`);
        if (got) wrong(got);
      }
      if (shot.size[0] === 1512) (await p.evaluate(`(${narrow})()`)).forEach(wrong);
      await measured(shot.size, shot.file);
      // One window then takes every other size: no page is loaded again.
      for (const size of shot.sizes) {
        await p.setViewportSize({width: size[0], height: size[1]}); await wait(150);
        await measured(size);
      }
      await p.setViewportSize({width: shot.size[0], height: shot.size[1]});
      // Last, for these press. A drawing may frame a page of this app's own.
      const errors = said.length, ours = p.frames().filter(f => f.url() && new URL(f.url()).pathname.startsWith(spec.base));
      if (shot.size[0] === 1512 && !shot.spanish) {
        shut = await menus(p, ours);
        await faulty(p, shot, shot.size, false, shut);
      }
      switches = shot.spanish ? [] : (await Promise.all(ours.map(f => f.evaluate(`(${read})(${JSON.stringify(spec)})`)))).flat();
      said.length = errors;
    }
  } catch (e) { wrong('error: ' + e.message.split('\n')[0]); await tell(shot.size); }
  await c.close();
  console.log(JSON.stringify({...shot, said, switches, proved, shut, reads: holds}));
}
(async () => {
  const browser = await chromium.launch(), left = [...shots];
  await Promise.all([1, 2, 3, 4].map(async () => { while (left.length) await look(browser, left.shift()); }));
  await browser.close();
  console.log(JSON.stringify({faults}));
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
                        "A built screen is imported whole, never redrawn: the prototyping recipe's step 3. Import it, "
                        'or name its path under "redrawn" when this round changes it on purpose.')
        return ""
    built = gen.get("built")
    if built is None:
        return (f"{subject} g{g}.json names no `built`. List each real screen file it shows, from the project's root, "
                'as "built": ["code/…/index.tsx"], or "built": [] for a screen never built.')
    for path in built:
        if not imported(os.path.normpath(os.path.join(registry.ROOT, path))):
            return (f"{subject} g{g} shows {path}, yet no file of it imports that screen. A built screen is imported "
                    "whole, never redrawn: the prototyping recipe's step 3. A variation holds only its changes.")
    return ""


def unchanged(subject: str, g: int, gen: dict) -> str:
    """Why a later round names too little of what it changed to be checked, or ""."""
    if gen.get(LOCKED) or not any(n < g for n, _ in generations(os.path.join(APP, subject))):
        return ""
    steps, changed = [s["name"] for s in listed(gen, "steps")], gen.get("changed")
    lost = [str(c) for c in changed if c not in steps] if isinstance(changed, list) else []
    if changed and isinstance(changed, list) and not lost:
        return ""
    return (f"{subject} g{g} names {'no step of it' if lost else 'nothing'} in `changed`{': ' + ', '.join(lost) if lost else ''}. Name "
            f"each step this round changed, as \"changed\": {json.dumps(steps[:1], ensure_ascii=False)}: the check opens them alone. "
            f"Its steps: {', '.join(steps)}.")


def replaced(subject: str, g: int) -> None:
    """Every older round's pictures of SUBJECT, gone from each session's folder this one may write."""
    for nn in registry.listing(registry.WORK):
        home = os.path.join(registry.folder(nn), shot_path.WALK, "prototype", subject)
        for n in registry.listing(home):
            if shot_path.GENERATION.fullmatch(n) and int(n[1:].split("-")[0]) < g:
                shutil.rmtree(os.path.join(home, n), ignore_errors=True)


def signed(nn: str, record: str, gen: dict) -> None:
    """Each drawing of seat NN's company naming no session takes NN, so my tab shows who drew it."""
    # The holder writes the record before its drawer has a number. The drawer checks its own round.
    co = ais.company(registry.entries().get(nn))
    mine = [v for v in gen.get("variations") or [] if v.get("by") == ais.COMPANIES[co] and not v.get("session")]
    if co == "claude" or not mine:
        return
    for v in mine:
        v["session"] = nn
    registry.rewrite(record, json.dumps(gen, indent=2, ensure_ascii=False) + "\n")


def opens(v: dict, at: str, folder: str, screens: list, changed, whole: bool, data: str, step: str, who: str) -> list:
    """Each page variation V is opened on: the first two I judge pictured, on my Mac and my phone; none when WHOLE."""
    small, mac = prototype_walk.SHOWN
    # Every size my tab's Size menu holds, beside the widths where our screens change.
    every = [s for s in [*screen_shape.SIZES, *([x["w"], x["h"]] for x in SIZES if x["w"] != small[0])] if s != mac]
    every = [s for i, s in enumerate(every) if s not in every[:i]] if whole else [small]
    numbers = [str(l["n"]) for ls in looks(v)[0].values() for l in ls] or [""]
    pages = [(n, *s, i > 0) for n in numbers for i, s in enumerate(screens)]
    # A later round's changed part comes second; a first round's is its second look, which opens beside the first.
    judged = [p for p in pages if changed or not p[4]][:JUDGED]
    out = []
    for page in pages:
        n, screen, walker, steps, later = page
        query = urllib.parse.urlencode({k: x for k, x in (("show", n), ("data", data), ("step", screen if later else step),
                                                          ("who", who or (walker if later else ""))) if x})
        one = {"v": v["id"], "what": f"{v['id']}{f' look {n}' if n else ''}{f' on {screen}' if later else ''}", "look": n,
               "screen": screen, "steps": steps, "url": f"{at}?{query}", "bare": later, "dir": folder,
               "stem": prototype_walk.fault_stem(screen), "size": mac, "sizes": []}
        if whole:
            # A --do act is done on the screen it opens on alone: another screen may lack its part.
            out += [{**one, "sizes": every}, {**one, "sizes": every, "spanish": True, "bare": True, "what": one["what"] + " in Spanish"}]
        elif page in judged:
            name = f"{one['stem']}{f'-look-{n}' if n else ''}"
            out += [{**one, "size": size, "file": os.path.join(folder, shot_path.name(
                judged.index(page) + 1, name, shot_path.size_of(size[0]), "en"))} for size in (mac, small)]
        else:
            out.append({**one, "sizes": every})
    return out


def labelled(section: str, g: int, address: str, shots: list) -> list:
    """Every picture in SECTION, each labelled for my Screenshots tab with the screen it shows."""
    names = sorted(n for n in registry.listing(section) if n.endswith(".png"))
    if names:
        own = {os.path.basename(s["file"]): {"screen": ", ".join(filter(None, (
            f"Generation {g}", s["screen"], f"look {s['look']}" if s["look"] else "")))} for s in shots if s.get("file")}
        own |= {n: {"screen": f"Generation {g}, a fault on {re.sub(r'^..-|-fault-.*$', '', n).replace('-', ' ')}"}
                for n in names if "-fault-" in n}
        shot_labels.write(section, {shot_labels.ALL: {"screen": f"Generation {g}", "address": shot_labels.plain(address)}, **own})
    return [os.path.join(section, n) for n in names]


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
    prototypes.hold(nn, subject)
    signed(nn, os.path.join(home, f"g{g}.json"), gen)
    if "subject" in gen and (old := prototype_shown.outdated(gen)):
        sys.exit(f"{subject} g{g}: {old}")
    if lost := prototype_reach.unreached(gen):
        sys.exit(f"{subject} g{g}: no press of mine opens its page {', '.join(lost)}: nobody in `who` walks it.\n{prototype_reach.HOW}")
    if "subject" in gen and (why := redrawn(subject, g, gen)):
        sys.exit(why)
    todo =[v for v in gen["variations"] if only in ("", v["id"])]
    if not todo:
        sys.exit(f"{subject} g{g} holds no {only}.")
    if site := [v["id"] for v in todo if prototype_kept.from_site(subject, g, v["id"])]:
        sys.exit(f"{subject} g{g}/{site[0]} is my real site, kept whole. Its check is the keeping itself: "
                 f"python3 .claude/tools/prototype.py keep {nn} {subject} g{g}/{site[0]}.")
    if why := unchanged(subject, g, gen) or prototype_shown.crowded(nn, subject, g):
        sys.exit(why)
    # A round is checked whole once, when I lock it: every screen, size and language. Drafted, what it changed alone.
    whole = bool(gen.get(LOCKED))
    name =lambda v: f"g{g}/{v['id']}" + (" locked" if whole else "")
    checks = prototype_shown.kept(home)
    read = checks.setdefault(prototype_shown.READ, {})
    digest = {v["id"]: prototype_shown.drawn(subject, g, v["id"], gen) for v in todo}
    held = {v["id"]: read.get(f"g{g}/{v['id']}") or {} for v in todo}
    same = [got for v, got in held.items() if got.get("as") == digest[v]]
    # A refusal stands until its drawing changes: opened on another step, the same file could read clean.
    if refused := [got["said"] for got in same if got.get("said")]:
        sys.exit("\n".join(refused))
    if whole and same and all(got.get("whole") for got in same):
        return f"{subject} g{g} was checked whole already, as it stands. Build it.", True
    # One read before its checklist stood is read once more.
    same = [got for got in same if "proof" in got]
    over = [v["id"] for v in todo if checks.get(name(v), 0) >= MOST]
    enough = f"{', '.join(over)} of g{g} was checked twice. Check no more: show it now, and say what is still wrong."
    # One edited since its last check is read once more, for its switches and its checklist.
    if over and len(same) == len(todo):
        sys.exit(enough)
    # Mended after its whole check, a winner is checked again where it failed alone.
    changed = next((got["left"] for got in held.values() if "left" in got), None) if whole else gen.get("changed")
    address = lambda v: f"http://localhost:{PORT}{BASE}{subject}/g{g}/{v['id']}"
    screens = prototype_walk.screens(gen) or [("", "", [])]
    screens = [(step, "", [])] if step else screens[:1] + [s for s in screens[1:] if changed is None or set(s[2]) & set(changed)]
    # One folder a variation: shot_path.py says where a prototype's pictures sit.
    try:
        section = {v["id"]: shot_path.folder(registry.folder(nn), "prototype", subject, f"g{g}-{v['id']}") for v in todo}
        shots = [s for v in todo for s in opens(v, address(v), section[v["id"]], screens, changed, whole, data, step, who)]
        shots += [{"v": v["id"], "what": v["id"], "look": n, "screen": s, "steps": [], "url": f"{address(v)}?{urllib.parse.urlencode({'show': n} if n else {'step': s})}",
                   "size": prototype_walk.SHOWN[1], "sizes": [], "read": True}
                  for v in todo for n, s in prototype_reach.alone(gen, v, [s[0] for s in screens])]
    except ValueError as wrong:
        sys.exit(f"{subject} g{g}: {wrong}")
    # English first: a fault both languages share is pictured in it.
    shots.sort(key=lambda s: s.get("spanish", False))
    for v in todo:
        # The check reads the file that wrote each part, which a finished copy no longer says.
        prototype_kept.live(subject, g, v["id"])
        shutil.rmtree(section[v["id"]], ignore_errors=True)
        os.makedirs(section[v["id"]])
    faults = {v["id"]: {"had": [], "files": []} for v in todo}
    r = trial.browsers(SCRIPT, stdin=json.dumps({"shots": shots, "acts": acts, "narrow": screen_shape.NARROW, "shape": screen_shape.SHAPE,
                                                  "words": shot_path.WORDS, "faults": faults, "read": prototype_switches.READ,
                                                  "prove": prototype_proof.reading(prototype_switches.OWN),
                                                  "rules": {v["id"]: prototype_proof.rules(subject, g, v["id"]) for v in todo},
                                                  "spec": prototype_switches.spec(gen, BASE), "missing": MISSING}))
    results = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    faults = next((x["faults"] for x in results if "faults" in x), faults)
    results = [x for x in results if "v" in x]
    # A drawing never drawn was never read: no check is spent on it.
    if missing := sorted({d["v"] for d in results if MISSING in d["said"]}):
        for v in missing:
            shutil.rmtree(section[v], ignore_errors=True)
        sys.exit("\n".join(f"{subject} g{g}/{v} draws nothing: no drawing stands at its address. Write "
                           f"{os.path.relpath(os.path.join(ROUTES, subject, f'g{g}', v + '.tsx'), registry.ROOT)}, "
                           "exporting its Route, then check again." for v in missing))
    opened = len(results) == len(shots)
    if opened:
        replaced(subject, g)
    found, proofs = [], []
    for v in todo:
        mine = [d for d in results if d["v"] == v["id"]]
        drew = [d["switches"] for d in mine]
        wrong = [f"{subject} g{g}/{v['id']} draws {x}"
                 for x in dict.fromkeys(prototype_switches.faults([s for d in drew for s in d or []], gen))]
        wrong += [prototype_switches.HOW] if wrong else []
        wrong += list(dict.fromkeys(f"{subject} g{g}/{v['id']}: {x}" for d in mine for x in d["shut"]))
        lost = prototype_reach.faults(v, screens[0][0], [d for d in mine if d.get("reads") and d["size"] == prototype_walk.SHOWN[1] and not d.get("spanish")])
        wrong += [f"{subject} g{g}/{v['id']}: {x}" for x in lost] + ([prototype_reach.HOW] if lost else [])
        missed, proof = prototype_proof.proof(subject, g, v["id"], gen, [s for d in mine for s in d["proved"]])
        # A winner I locked has passed my own eye: its words alone are asked of it again, at each size no draft tried.
        missed = [x for x in missed if x.startswith(prototype_proof.CUT)] if whole else missed
        wrong += [f"{subject} g{g}/{v['id']}: {x}" for x in missed] + ([prototype_proof.HOW] if missed else [])
        # A page that never opened was never read. No browser at all is no fault of the drawing.
        if None not in drew:
            read[f"g{g}/{v['id']}"] = {"as": digest[v["id"]], "said": "\n".join(wrong), "proof": proof}
        found += wrong
        proofs += [f"{v['id']} · {proof}"] if proof else []
        # Refused, it was never shown: its two checks stay whole.
        if opened and not wrong and not over:
            checks[name(v)] = checks.get(name(v), 0) + 1
    prototype_shown.keep(home, checks)
    pictures = lambda: [f"fault pictured: {os.path.relpath(p, registry.ROOT)}" for v in todo
                        for p in labelled(section[v["id"]], g, address(v), shots) if "-fault-" in p]
    # A whole check goes on past a refusal: it runs once, so it names every fault at once.
    if found and not (whole and opened):
        sys.exit("\n".join([*found, *pictures()]))
    if not opened:
        sys.exit(f"The hidden browser did not open: {(r.stderr.strip() or 'no reason given').splitlines()[-1][:300]}\n"
                 "Try nothing else. Show the round now, and say you never saw it.")
    if over:
        sys.exit("\n".join([*proofs, enough]))
    walk, astray, faults = prototype_walk.walked(gen, {address(v): (v["id"], section[v["id"]]) for v in todo}, changed, whole, faults)
    astray += [s for d in results if any(x.startswith("error: ") for x in d["said"]) or any(p["cut"] for p in d["proved"]) for s in d["steps"]]
    bad = bool(found) or any(x.startswith("error: ") for x in [*walk, *(x for d in results for x in d["said"])])
    last = max(checks.get(name(v), 0) for v in todo) >= MOST
    if whole:
        read.setdefault(f"g{g}/{todo[0]['id']}", {}).update({"left": list(dict.fromkeys(astray))} if bad else {"whole": True})
        prototype_shown.keep(home, checks)
    if found:
        sys.exit("\n".join([*found, *walk, *pictures()]))
    # What I open is the finished copy: one that fails leaves the round unread, so my tab hides it.
    if not bad or last:
        sizes = SIZES if whole else [s for s in SIZES if s["key"] in ("wide", "phone")]
        if broken := {v["id"]: said for v in todo if (said := prototype_kept.whole(subject, g, v, sizes))}:
            for v in todo:
                checks[name(v)] -= 1
                if v["id"] in broken:
                    read.pop(f"g{g}/{v['id']}")
                    shutil.rmtree(section[v["id"]], ignore_errors=True)
            prototype_shown.keep(home, checks)
            sys.exit("\n".join([*(x for said in broken.values() for x in said), f"{subject} g{g} is refused, and never "
                                "shown: its finished copy, the one I open, is broken. Mend it, then check again."]))
    lines = pictures()
    for d in results:
        if d.get("file") or d["said"]:
            lines.append(" · ".join([d["what"], str(d["size"][0]), *([os.path.relpath(d["file"], registry.ROOT)] if d.get("file") else [])]))
            lines += [f"  {x}" for x in d["said"]]
    lines += walk + proofs
    lines += [f"gap: {x}" for x in gaps(gen)]
    lines += [f"kept: its own {prototype_switches.KINDS[k][0]}, as its user's: {why} Say so to me."
              for k, why in prototype_switches.allowed(gen).items()]
    shown = sum(n.endswith(".png") for v in todo for n in os.listdir(section[v["id"]]))
    lines.append((f"Open the {shown} picture{'s' if shown > 1 else ''} named above, and no other." if shown else "No picture: nothing to open.")
                 + (" That was the last check: show it now." if last and not whole else
                    " Something wrong → fix it once, then check once more." if bad or not whole else " Checked whole: build it."))
    return "\n".join(lines), not bad
