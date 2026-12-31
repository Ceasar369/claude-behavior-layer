"""prototype_site.py — a round of a built screen, kept whole: Today from my local site, Proposed from a copy holding the change."""
# tools/prototype.py's `site` runs first, for a session that may log in: it records the site's answers, and keeps Today.
# Its `keep` runs after, for whoever made the change, with no login: it keeps Proposed, then opens both as I will.

import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.parse

import ais
import prototype_proof
import prototype_reach
import prototype_shown
import registry
import trial
from prototype_walk import slug
from prototypes import APP, BASE, PORT, ROUTES, SIZES

# Each site a round may show: its frontend's folder, and the login it opens with.
SITES = {"customer": ("code/web-console/frontend", "customer@example.com"),
         "operator": ("code/admin-console/frontend", "operator@example.com")}
# The settings a site's own dev server gives its pages, each one public: never its seed's password.
PUBLIC = ("DOCS_URL", "SANDBOX_URL", "VITE_CAPTCHA_SITE_KEY")
LANGUAGES = {"en": "English", "es": "Spanish"}
# A picture's share, in percent, that may differ and still read the same: a letter's edge, never a word.
SAME = 0.01
# How a refusal ends when only another session's save stopped it: lib/prototype_ask.py keeps the page again.
AGAIN = "Run this again."
# What a drawing's file holds for a round kept whole: code/prototypes/kept-site.ts answers its address instead.
STUB = """// {direction}: my real site, kept whole by prototype.py keep.
import {{ createFileRoute }} from "@tanstack/react-router";

export const Route = createFileRoute("/{subject}/g{g}/{v}")({{
  component: () => null,
}});
"""

# Opens each page at each size, says what went wrong on it, and compares the pairs asked.
SCRIPT = r"""
const {opens, pairs, cookies, record, folder} = JSON.parse(fs.readFileSync(0, 'utf8')), answers = {}, asked = {}, shots = {}, said = {};
const STILL = '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}';
(async () => {
  const browser = await chromium.launch(), left = [...opens], memories = {};
  // One memory a language: a console follows its login's saved one, and no round may change a login.
  const memory = async language => {
    const c = await browser.newContext({locale: language === 'es' ? 'es-ES' : 'en-US', reducedMotion: 'reduce'});
    if (cookies.length) await c.addCookies(cookies.map(([name, value]) => ({name, value, domain: 'localhost', path: '/', secure: true, httpOnly: true, sameSite: 'Lax'})));
    if (record) await c.route(u => u.pathname.startsWith('/api/'), async route => {
      // Asked once, then answered the same on every page: my local data changes while a round is kept.
      const r = route.request(), u = new URL(r.url()), key = `${r.method()} ${u.pathname}${u.search}`;
      const heard = async () => { const res = await route.fetch(); return {status: res.status(), type: res.headers()['content-type'] || 'application/json', body: await res.text().catch(() => '')}; };
      const got = await (r.method() === 'GET' ? asked[key] ??= heard() : heard()).catch(() => null);
      if (!got) { delete asked[key]; return route.abort().catch(() => {}); }
      // A login never yet offered a second step opens every page on that offer, once. Passed here, the login keeps it.
      if (u.pathname === '/api/me' && got.status === 200 && !opens.some(o => o.page === '/two-step-setup')) {
        const me = JSON.parse(got.body);
        if (me?.member?.two_step_offer) { me.member.two_step_offer = false; got.body = JSON.stringify(me); }
      }
      answers[key] = got;
      let {status, type, body} = got;
      if (u.pathname === '/api/me') { const me = JSON.parse(body); for (const who of ['member', 'operator']) if (me?.[who]) me[who].language = language; body = JSON.stringify(me); }
      await route.fulfill({status, contentType: type, body}).catch(() => {});
    });
    return c;
  };
  await Promise.all([1, 2].map(async () => { for (let one; one = left.shift();) {
    const c = await (memories[one.language] ??= memory(one.language)), p = await c.newPage(), wrong = said[one.name] = [];
    p.on('pageerror', e => wrong.push(`error: ${e.message.slice(0, 200)}`));
    // A part that breaks is caught by the site's own failure screen, which draws whole: React's word alone says it broke.
    p.on('console', m => m.type() === 'error' && /The above error occurred in/.test(m.text()) && wrong.push(`it broke, and shows its failure screen: ${(m.text().match(/\w*Error: [^\n]*/)?.[0] ?? 'React names no reason').slice(0, 200)}`));
    try {
      await p.setViewportSize({width: one.size[0], height: one.size[1]});
      if (record) await p.addInitScript(() => localStorage.setItem('project-look', 'light'));
      const got = await p.goto(one.url, {timeout: 20000});
      if (!got.ok()) wrong.push(`answered ${got.status()}`);
      await p.waitForFunction(() => document.body.innerText.trim(), null, {timeout: 10000}).catch(() => wrong.push('nothing drew'));
      await p.waitForLoadState('networkidle', {timeout: 15000}).catch(() => {});
      const at = new URL(p.url()).pathname;
      if (one.page && at !== one.page) wrong.push(`it opened ${at}, never ${one.page}`);
      if (await p.evaluate(() => /^not found$/i.test(document.body.innerText.trim()))) wrong.push('it reads Not Found');
      if (await p.evaluate(() => innerWidth) !== one.size[0]) wrong.push(`it is not ${one.size[0]} wide`);
      for (const ask of await p.evaluate(() => window.keptMissing || [])) wrong.push(`no recorded answer: ${ask}`);
      await p.addStyleTag({content: STILL}); await p.evaluate(() => document.fonts.ready);
      // Two pictures alike, one after the other: the page stands still. No folder, nothing to compare: none is taken.
      if (folder) {
        let was = await p.screenshot(), now;
        for (let i = 0; i < 10; i++, was = now) { now = await p.screenshot(); if (now.equals(was)) break; await wait(150); }
        shots[one.name] = was;
        fs.writeFileSync(`${folder}/${one.name}.png`, was);
      }
    } catch (e) { wrong.push('error: ' + e.message.split('\n')[0]); }
    await p.close();
  } }));
  const judge = await (await browser.newContext()).newPage(), far = {};
  const shot = name => shots[name] || (fs.existsSync(`${folder}/${name}.png`) ? fs.readFileSync(`${folder}/${name}.png`) : null);
  for (const [a, b] of pairs) {
    const x = shot(a), y = shot(b);
    far[a] = !x || !y ? null : await judge.evaluate(async ([a, b]) => {
      const px = async s => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode(); const k = document.createElement('canvas'); k.width = i.width; k.height = i.height; const c = k.getContext('2d'); c.drawImage(i, 0, 0); return [i.width, i.height, c.getImageData(0, 0, i.width, i.height).data]; };
      const [w, h, x] = await px(a), [w2, h2, y] = await px(b); if (w !== w2 || h !== h2) return 100;
      let n = 0;
      for (let i = 0; i < x.length; i += 4) if (Math.abs(x[i] - y[i]) + Math.abs(x[i + 1] - y[i + 1]) + Math.abs(x[i + 2] - y[i + 2]) > 30) n++;
      return n / (x.length / 4) * 100;
    }, [x.toString('base64'), y.toString('base64')]);
  }
  await browser.close();
  console.log(JSON.stringify({answers, said, far}));
})().catch(e => { console.error(e.message); process.exit(1); });
"""


def opened(opens: list, pairs: list, folder: str, cookies=(), record: bool = False) -> dict:
    """What a hidden browser saw of OPENS, each pictured in FOLDER when it names one, and how far each of PAIRS differs, in percent."""
    r = trial.browsers(SCRIPT, stdin=json.dumps({"opens": opens, "pairs": pairs, "cookies": list(cookies), "record": record,
                                                 "folder": folder}))
    if r.returncode:
        sys.exit(f"The hidden browser did not open: {(r.stderr.strip() or 'no reason given').splitlines()[-1][:300]}")
    return json.loads(r.stdout.splitlines()[-1])


def asked(look: str, step: str, at: dict, size: dict, url: str, page: str = "") -> dict:
    """One page to open: LOOK on STEP, at one size."""
    return {"name": named(look, step, size), "url": url, "language": at["language"], "size": [size["w"], size["h"]], "page": page}


def named(look: str, step: str, size: dict) -> str:
    return f"{look}--{slug(step)}--{size['key']}"


def source(root: str, site: str) -> str:
    """The digest of the files a site is drawn from, under ROOT: its own, and the colours every site shares."""
    h, front = hashlib.sha256(), os.path.join(root, SITES[site][0])
    for top in (os.path.join(front, "src"), os.path.join(front, "public"), os.path.join(root, "code", "tokens")):
        for here, folders, names in os.walk(top):
            folders[:] = sorted(f for f in folders if f != "node_modules")
            for n in sorted(names):
                with open(os.path.join(here, n), "rb") as f:
                    h.update(f"{os.path.relpath(os.path.join(here, n), root)}\0".encode() + f.read())
    return h.hexdigest()[:12]


def built(root: str, site: str, subject: str, name: str, values: dict) -> None:
    """One site of ROOT built whole, as SUBJECT's kept folder NAME."""
    out = os.path.join(APP, subject, "kept", name)
    r = subprocess.run(["node", os.path.join(APP, "keep-site.ts"), os.path.join(root, SITES[site][0]), out,
                        f"{BASE}{subject}/kept/{name}/"], capture_output=True, text=True,
                       env={**os.environ, "KEPT_VALUES": json.dumps(values)})
    if r.returncode:
        shutil.rmtree(out, ignore_errors=True)
        said = [x for x in r.stderr.splitlines() if x.strip()]
        sys.exit("This site does not build: " + "\n".join(said[:6])[:900])


def stepped(pages: list) -> dict:
    """Each step a round shows, its page in each language: "Support=/help" is two steps."""
    out = {}
    for one in pages:
        name, _, at = one.partition("=")
        if not name.strip() or not at.startswith("/"):
            sys.exit(f"{one!r} names no page. Write it as \"Support=/help\": its step's name, then its address.")
        for language, word in LANGUAGES.items():
            out[f"{name.strip()} {word}"] = {"page": at, "language": language}
    return out


def site(subject: str, which: str, pages: list, login: str = "") -> str:
    """Keep Today: my local site built whole, its answers recorded, matched with the site at every size."""
    home = os.path.join(APP, subject, "kept")
    if which not in SITES:
        sys.exit(f"{which!r} is no site a round keeps. It is {' or '.join(SITES)}.")
    if not os.path.isdir(os.path.join(APP, subject)):
        sys.exit(f"No prototype is named {subject}. Claim its first generation.")
    steps = stepped(pages)
    # Mine alone, and never public: a round of a drawing runs without them.
    import screen_walk
    from logins_file import read_env
    env = read_env(os.path.join(registry.ROOT, SITES[which][0], ".env"))
    values, was = {k: env[k] for k in PUBLIC if env.get(k)}, source(registry.ROOT, which)
    try:
        at = screen_walk.base(which)
        cookies = list(screen_walk.session(which, login or SITES[which][1]).items())
    except screen_walk.Said as why:
        sys.exit(str(why))
    today, pictures = f"today-{was}", os.path.join(home, "pictures")
    shutil.rmtree(pictures, ignore_errors=True)
    os.makedirs(pictures)
    live = [asked("site", step, s, size, at + s["page"], s["page"].split("?")[0]) for step, s in steps.items() for size in SIZES]
    # One heavy step at a time: my Mac runs many sessions at once.
    built(registry.ROOT, which, subject, today, values)
    saw = opened(live, [], pictures, cookies, record=True)
    if wrong := faults(saw):
        sys.exit("My local site itself is not right, so no Today is kept:\n" + "\n".join(wrong[:12]))
    if source(registry.ROOT, which) != was:
        sys.exit(f"Another session changed this site while it was kept. {AGAIN}")
    said = json.dumps(saw["answers"], sort_keys=True)
    answers = f"answers-{hashlib.sha256(said.encode()).hexdigest()[:12]}.json"
    registry.write_whole(os.path.join(home, answers), said)
    record = {"site": which, "today": today, "source": was, "answers": answers, "values": values, "steps": steps}
    # Read through the same door as a round, as a variation nobody sees.
    wrong, far = matched(subject, record, "g0", "v0", {"1": today}, {"1": "site"})
    shutil.rmtree(os.path.join(home, "g0"), ignore_errors=True)
    if wrong := wrong + unlike(far, "1"):
        sys.exit("Today differs from my local site, so it is not kept:\n" + "\n".join(wrong[:14]))
    registry.write_whole(os.path.join(home, "site.json"), json.dumps(record, indent=2) + "\n")
    return (f"Today is kept: {', '.join(dict.fromkeys(s['page'] for s in steps.values()))}, the same as my local site at "
            f"{len(SIZES)} sizes, in each language. Its steps: {', '.join(steps)}.")


def faults(saw: dict) -> list:
    return [f"{name}: {x}" for name, said in sorted(saw["said"].items()) for x in dict.fromkeys(said)]


def matched(subject: str, kept: dict, g: str, v: str, looks: dict, against: dict) -> tuple:
    """A kept round opened at the address my tab frames: each fault, then how far each look is from the one AGAINST names."""
    home = os.path.join(APP, subject, "kept")
    os.makedirs(os.path.join(home, g), exist_ok=True)
    registry.write_whole(os.path.join(home, g, f"{v}.json"), json.dumps(
        {"looks": looks, "steps": kept["steps"], "answers": kept["answers"]}, indent=2) + "\n")
    address = lambda show, step: (f"http://localhost:{PORT}{BASE}{subject}/{g}/{v}?"
                                  + urllib.parse.urlencode({"show": show, "step": step}))
    opens = [asked(show, step, s, size, address(show, step)) for show in looks for step, s in kept["steps"].items() for size in SIZES]
    pairs = [(named(a, step, size), named(b, step, size)) for a, b in against.items() for step in kept["steps"] for size in SIZES]
    saw = opened(opens, pairs, os.path.join(home, "pictures"))
    return faults(saw), saw["far"]


def unlike(far: dict, look: str) -> list:
    """Each page of LOOK that differs from the one it is held against, or was never pictured."""
    return [f"{a}: {'never pictured' if d is None else f'{d:.2f}% of it differs'}" for a, d in far.items()
            if a.startswith(f"{look}--") and (d is None or d > SAME)]


def keep(nn: str, subject: str, g: int, v: str) -> str:
    """Keep Proposed, from session NN's copy of my code, beside the Today kept before; refused unless both are right."""
    home = os.path.join(APP, subject, "kept")
    kept = registry.loaded(os.path.join(home, "site.json"))
    if not kept:
        sys.exit(f"{subject} keeps no Today yet: its holder runs prototype.py site {subject} first.")
    generation = registry.loaded(os.path.join(APP, subject, f"g{g}.json")) or {}
    mine = next((x for x in generation.get("variations") or [] if x.get("id") == v), None)
    if not mine:
        sys.exit(f"{subject} holds no g{g}.json naming {v}. Write its record first.")
    if lost := prototype_reach.unreached(generation):
        sys.exit(f"{subject} g{g}: no press of mine opens its page {', '.join(lost)}: nobody in `who` walks it.\n{prototype_reach.HOW}")
    if left := prototype_proof.unanswered(prototype_proof.notes_on(subject, g), generation.get("notes")):
        sys.exit(f"{subject} g{g}/{v}: " + "\n".join([*left, prototype_proof.HOW]))
    copy = ais.build_copy(nn)
    if not os.path.isdir(copy):
        sys.exit(f"Session {nn} has no copy of my code. Make it: python3 .claude/tools/build-copy.py make {nn}.")
    if source(copy, kept["site"]) == kept["source"]:
        sys.exit("The copy holds no change of this site. Make the change there, then keep it.")
    name = f"g{g}/{v}"
    built(copy, kept["site"], subject, name, kept["values"])
    wrong, far = matched(subject, kept, f"g{g}", v, {"1": kept["today"], "2": name}, {"1": "site", "2": "1"})
    wrong += [f"Today is not my local site: {x}" for x in unlike(far, "1")]
    # A change no size shows is no change: my eyes would look for it in vain.
    if not wrong and not unlike(far, "2"):
        wrong = ["Proposed reads the same as Today, at every size."]
    if wrong:
        shutil.rmtree(os.path.join(home, name), ignore_errors=True)
        os.remove(os.path.join(home, f"{name}.json"))
        for p in os.listdir(os.path.join(home, "pictures")):
            if not p.startswith("site--"):
                os.remove(os.path.join(home, "pictures", p))
        sys.exit(f"{subject} {name} is refused, and never shown:\n" + "\n".join(wrong[:14]))
    stub = os.path.join(ROUTES, subject, f"{name}.tsx")
    os.makedirs(os.path.dirname(stub), exist_ok=True)
    registry.write_whole(stub, STUB.format(direction=mine.get("direction") or "A round", subject=subject, g=g, v=v))
    checks = prototype_shown.kept(os.path.join(APP, subject))
    checks.setdefault(prototype_shown.READ, {})[name] = {"as": prototype_shown.drawn(subject, g, v, generation), "said": ""}
    prototype_shown.keep(os.path.join(APP, subject), checks)
    return f"{subject} {name} is kept: Today is my local site, Proposed holds the change, each right at {len(SIZES)} sizes."
