"""prototype_walk.py — a round's walk, from its record alone: each step opened, its button pressed, and where that lands."""
# The record says what can happen on a step, the button pressed and where it leads: so nobody writes a walk by hand.

import glob
import json
import re

import screen_shape
import trial
from flow_paths import listed, walk

# One walk ends itself before tools/capped.py would cut it, and says what it left.
SECONDS = 240
# The two sizes I look at, my phone's then my Mac's.
SHOWN = [s for s in screen_shape.SIZES if s[0] in (390, 1512)]
# A window of a size; and what breaks a page's shape in it, named once a second look holds it: one still filling reads off centre.
ROOM = r"""
const room = ([width, height]) => ({viewport: {width, height}, ...(width < 500 && {hasTouch: true, isMobile: true})});
async function shaped(p, shape) { const read = () => p.evaluate(`(${shape})()`); return (await read()).length ? (await wait(1500), read()) : []; }
"""
# What a button is, and how its words are compared, in a page as outside it.
WORDS = r"""
const BUTTONS = 'button, a, summary, [role=button], [role=radio], [role=option], [role=tab]';
const flat = s => s.replace(/[‘’]/g, "'").replace(/\s+/g, ' ').trim(), low = s => flat(s).toLowerCase();
"""
# The hands of any walk, a round's here and a real screen's in screen_walk.py: what a page says, and a button pressed by its words.
HANDS = WORDS + r"""
const now = p => p.evaluate(() => ({step: new URL(location.href).searchParams.get('step') || '', text: document.body.innerText,
  title: [...document.querySelectorAll('h1, h2')].find(h => h.getClientRects().length && h.innerText.trim())?.innerText || ''}));
async function until(ok, ms) { for (const end = Date.now() + ms; Date.now() < end; await wait(60)) if (await ok()) return true; return false; }
// In the page or a window it frames; PLACE, where the same one stood in English; ROW, words of the one row holding it.
async function find(p, words, place, row = '', tries = 16) {
  let faded = '', shown = [];
  for (let i = 0; i < tries; i++, await wait(120)) {
    shown = [];
    for (const [f, frame] of p.frames().entries()) {
      const all = (row ? frame.locator('tr, li, [role=row], section', {hasText: row}).last() : frame).locator(BUTTONS).locator('visible=true');
      const says = (await all.evaluateAll(es => es.map(e => e.innerText || e.getAttribute('aria-label') || '')).catch(() => [])).map(flat);
      shown.push(...says.map(s => s.slice(0, 40)));
      const n = place ? (place[0] === f && says[place[1]] !== undefined ? place[1] : -1)
        : [s => s === low(words), s => s.startsWith(low(words)), s => s.includes(low(words))].map(is => says.findIndex(s => is(low(s)))).find(x => x >= 0) ?? -1;
      if (n < 0) continue;
      if (!await all.nth(n).isDisabled().catch(() => false)) return {button: all.nth(n), place: [f, n]};
      faded = says[n];
    }
    // A countdown holds it: its time passes at once.
    if (faded && i === 8) await p.clock.fastForward(60000).catch(() => {});
  }
  throw new Error(faded ? `"${faded}" stays faded: nothing that can happen there fills what it needs`
    : `no button "${words}". It shows: ${[...new Set(shown.filter(Boolean))].slice(0, 8).join(' · ') || 'none'}`);
}
async function press(p, words, place, row, tries) {
  const {button, place: at} = await find(p, words, place, row, tries), was = await now(p);
  await button.click({timeout: 5000});
  return {at, was};
}
"""

SCRIPT = ROOM + HANDS + r"""
const {runs, paths, sizes, shape, seconds} = JSON.parse(fs.readFileSync(0, 'utf8')), ends = Date.now() + seconds * 1000, speaks = {};
async function opened(browser, r, size, locale) {
  const c = await browser.newContext({...room(size), locale, reducedMotion: 'reduce'}), p = await c.newPage(), wrong = [];
  p.on('pageerror', e => wrong.push(e.message.slice(0, 300)));
  p.on('console', m => m.type() === 'error' && !/favicon/.test(m.location().url) && wrong.push(m.text().slice(0, 300)));
  await p.clock.install();
  await p.goto(`${r.url}?${new URLSearchParams({who: r.who, step: r.open, ...(r.fill && {data: r.fill})})}`, {timeout: 15000});
  await until(async () => (await now(p)).text.trim(), 12000); await wait(350);
  return {c, p, wrong};
}
async function one(browser, r, size, french, places = []) {
  const {c, p, wrong} = await opened(browser, r, size, french ? 'fr-CA' : 'en-CA'), out = {...r, size, french, places: []};
  const shot = async k => { if (!french) await p.screenshot({path: `${r.file}${k}-${size[0]}.png`, fullPage: true});
    for (const said of await shaped(p, shape)) wrong.push(said.replace('error: ', '')); };
  try {
    if (french && await p.evaluate(() => !document.documentElement.lang.startsWith('fr'))) { speaks[r.url] = false; return null; }
    await shot(`A-${r.name}`);
    let was;
    for (const [i, words] of r.presses.entries()) { const done = await press(p, words, places[i]); out.places.push(done.at); was = done.was;
      if (i < r.presses.length - 1) await wait(400); }
    if (was) {
      const want = r.stays ? [] : r.want;
      await until(async () => { const n = await now(p); return want.length ? want.includes(n.step) : n.step !== was.step || n.text !== was.text; }, 2500);
      await until(async () => (await now(p)).title, 3000); await wait(300);
      const n = await now(p); out.title = flat(n.title) || n.step; await shot(`B-${r.pressed}`);
      if (want.length && !want.includes(n.step)) throw new Error(`"${r.presses.at(-1)}" lands on ${n.step || 'the same screen'}, where its record says ${want.join(' or ')}`);
      if (n.step === was.step && n.text === was.text) throw new Error(`"${r.presses.at(-1)}" changes nothing`);
    }
  } catch (e) { out.wrong = e.message.split('\n')[0]; } finally { await c.close(); }
  if (!out.wrong && wrong.length) out.wrong = wrong[0];
  return out;
}
async function whole(browser, r, size) {
  const {c, p, wrong} = await opened(browser, r, size, 'en-CA'), out = {...r, size, met: []};
  try {
    for (;;) {
      const {step} = await now(p), [fill, presses] = r.by[step] || ['', []];
      if (out.met.includes(step)) break;
      out.met.push(step);
      if (!presses.length) break;
      if (fill) { await p.evaluate(situation => window.postMessage({proto: 'fill', situation}, location.origin), fill); await wait(250); }
      for (const words of presses) { await press(p, words); await wait(200); }
      await until(async () => (await now(p)).step !== step, 2500); await wait(300);
    }
  } catch (e) { out.wrong = `on ${out.met.at(-1)}: ${e.message.split('\n')[0]}`; } finally { await c.close(); }
  if (!out.wrong && wrong.length) out.wrong = wrong[0];
  return out;
}
(async () => {
  const browser = await chromium.launch(), said = [];
  const left = sizes.flatMap(size =>[...paths.map(r => () => whole(browser, r, size)), ...runs.map(r => async () => {
    const got = await one(browser, r, size, false).catch(e => ({...r, size, wrong: e.message.split('\n')[0]}));
    said.push(got);
    return !got.wrong && got.places?.length && speaks[r.url] !== false ? one(browser, r, size, true, got.places) : null; })]);
  let cut = 0;
  await Promise.all([1, 2, 3, 4].map(async () => { for (let job; job = left.shift();) {
    if (Date.now() > ends) { cut++; continue; }
    const got = await job().catch(e => ({wrong: e.message.split('\n')[0]})); if (got) said.push(got); } }));
  await browser.close();
  console.log(JSON.stringify({said, cut}));
})().catch(e => { console.error(e.message); process.exit(1); });
"""


def slug(words: str) -> str:
    """Words as a picture's name."""
    return re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")[:50].strip("-") or "screen"


def presses(words) -> list:
    """The buttons a record's `press` names, in order: "Go on, in the bank's window", "Confirm, three times"."""
    out = []
    for one in re.split(r",? then ", words or ""):
        one, again = re.subn(r", three times$", "", one)
        out += [re.sub(r", in [^,]*window$", "", one).strip()] * (3 if again else 1)
    return [one for one in out if one]


def planned(generation: dict) -> tuple:
    """What a round walks: each press of each step it changed, or of every step when it names none; and each person's happy path."""
    people, runs, paths, seen, changed = walk(generation), [], [], set(), generation.get("changed")
    ways = [(s["name"], w) for s in listed(generation, "steps") for w in listed(s, "ways")]
    screens = lambda step, way="": list(dict.fromkeys(x for s, w in ways if s == step and way in ("", w["name"])
                                                      for x in w.get("screens") or [step])) or [step]
    for who, steps in people.items():
        happy = {}
        for step, after in zip(steps, [*steps[1:], None]):
            for way in step["ways"]:
                ends = [e for e in way["ends"] if e["drawn"]] or [{"name": "", "group": "", "to": "", "stays": False, "fill": "",
                                                                  "screen": "", "press": way["press"]}]
                best = min(ends, key=lambda e: (e["name"] != "Happy path", e["group"] != "well"))
                for screen in way["screens"]:
                    happy.setdefault(screen, [best["fill"], presses(best["press"])])
                for e in ends if changed is None or step["name"] in changed else []:
                    to, _, by = e["to"].partition("/")
                    # An end in no group is a state to look at: it is opened, and leads nowhere.
                    pressed = presses(e["press"]) if e["group"] or not e["name"] else []
                    want = screens(to, by) if to else screens(after["name"]) if after and e["group"] and not e["stays"] else []
                    run = {"who": who, "step": step["name"], "end": e["name"], "open": e["screen"] or way["screens"][0],
                           "fill": e["fill"], "presses": pressed, "want": want, "stays": e["stays"],
                           "name": slug(e["name"] or way["screens"][0]), "pressed": slug(pressed[-1]) if pressed else ""}
                    key = (run["open"], run["fill"], *pressed, "", *want)
                    if key not in seen:
                        seen.add(key)
                        runs.append(run)
        if steps and any(p for _, p in happy.values()):
            paths.append({"who": who, "open": steps[0]["ways"][0]["screens"][0], "fill": "", "by": happy})
    return runs, paths


def screens(generation: dict) -> list:
    """Every screen the record names, as (screen, the first person walking it, or ""): the one its first person opens on first."""
    people = walk(generation)
    walker = {s["name"]: who for who, steps in reversed(people.items()) for s in steps}
    named = {}
    for s in listed(generation, "steps"):
        for x in [x for w in listed(s, "ways") for x in w.get("screens") or [s["name"]]] or [s["name"]]:
            named.setdefault(x, walker.get(s["name"], ""))
    first = next((steps[0]["ways"][0]["screens"][0] for steps in people.values() if steps and steps[0]["ways"]), None)
    return list({**({first: named.get(first, "")} if first else {}), **named}.items())


def walked(generation: dict, drawings: dict) -> tuple:
    """Each drawing, its address to its pictures' folder, walked at both sizes: (one line a press, whether all is well, each picture of a fault)."""
    runs, paths = planned(generation)
    if not any(r["presses"] for r in runs) and not paths:
        return [], True, set()
    jobs, count = [], {}
    for url, folder in drawings.items():
        for r in runs:
            at = count[url, r["step"]] = count.get((url, r["step"]), 0) + 1
            jobs.append({**r, "url": url, "file": f"{folder}/{slug(r['step'])}/{at:02d}"})
    done = trial.browsers(SCRIPT, stdin=json.dumps({"runs": jobs, "seconds": SECONDS, "sizes": SHOWN, "shape": screen_shape.SHAPE,
                                                    "paths": [{**p, "url": url} for url in drawings for p in paths]}))
    if done.returncode:
        return [f"error: the walk did not run: {(done.stderr.strip() or 'no reason given').splitlines()[-1][:300]}"], False, set()
    got, fine, bad, pictured = json.loads(done.stdout.splitlines()[-1]), {}, {}, set()
    # English first: a press's line names where it lands in English, whatever else walked it.
    for r in sorted(got["said"], key=lambda r: (bool(r.get("met")), bool(r.get("french")))):
        size = f"{(r.get('size') or [''])[0]}{' in French' if r.get('french') else ''}"
        at = f"{r.get('step') or r.get('who', '')}{' · ' + r['end'] if r.get('end') else ''}"
        if r.get("wrong"):
            # One fault, said once: a whole walk stops where a step already failed.
            fault = r["wrong"].split(" It shows")[0].split(": ")[-1]
            if not r.get("met") or not any(fault == f for _, f in bad):
                bad.setdefault((at, fault), [r["wrong"], []])[1].append(size)
            # Only English is pictured: a fault in French has no picture of its own.
            if r.get("file") and not r.get("french"):
                pictured |= set(glob.glob(f"{glob.escape(r['file'])}[AB]-*-{r['size'][0]}.png"))
        elif r.get("met"):
            fine.setdefault(f"{at}, whole", [" → ".join(r["met"]), []])[1].append(size)
        elif r.get("places"):
            fine.setdefault(f"{at}: press \"{r['presses'][-1]}\"", [r["title"], []])[1].append(size)
    at_each = lambda sizes: ", ".join(sorted(set(sizes), key=lambda s: ("French" in s, s)))
    said = [f"walk: {what}: {to} ({at_each(sizes)})" for what, (to, sizes) in fine.items()]
    said += [f"error: walk: {at} ({at_each(sizes)}): {why}" for (at, _), (why, sizes) in bad.items()]
    said += [f"walk: {got['cut']} left unwalked, past {SECONDS} seconds. Name in `changed` the steps this round changed."] if got["cut"] else []
    return said, not bad, pictured
