"""prototype_switches.py — the switches a drawing draws for itself that my Prototypes page or a variation already holds, as a browser reads them."""
# A drawing holds only the thing I judge, as its user would see it. React keeps, on each part of a page, the file
# that wrote it: a switch written in the drawing is its own, one a real screen or part of ours draws is the page's.
# A page frozen from a real one carries no React, so what it holds is the page's too.

# Each kind of switch, in the record's own word for it: what it is called, and where it sits instead.
KINDS = {
    "size": ("size switch", "my Prototypes page's Size menu"),
    "look": ("light and dark switch", "my Prototypes page's Look menu"),
    "language": ("language switch", "my Prototypes page's Language menu, each language one way of a step"),
    "data": ("data switch", "a variation of its own, since a drawing shows one case"),
    "which": ("\"which one\" switch", "a variation of its own, since a drawing shows one thing"),
    "list": ("list of the things I judge", "a variation each, since a drawing shows one thing"),
}

HOW = ("A drawing holds only the thing I judge, as its user would see it. Take each out, and draw what my tab picked: "
       "useSituation() says the look, useFlowWalk() the step and what fills it. Then check again. Its user truly has that "
       "switch → import the real part drawing it. No such part is built yet → name it in the round's record, as "
       "\"controls\": {\"language\": \"what its user does with it\"}, check again, and say so to me.")

# In a page holding `base`, the app's address: whether the drawing itself wrote a part, from the file React kept on it.
OWN = r"""const kept = (e, name) => e[Object.keys(e).find(k => k.startsWith(name))];
  const from = fiber => { for (const line of String(fiber._debugStack?.stack || '').split('\n')) {
    const m = line.match(/https?:\/\/[^/]+(\/[^?:)\s]*)/); if (m && !m[1].includes('/node_modules/')) return m[1]; } return ''; };
  const drawn = fiber => { const file = from(fiber); return file.startsWith(base + 'src/') && !file.startsWith(base + 'src/shells/'); };"""

# In the page: each kind found, with its words. SPEC holds the app's base, and the names the record gives its data
# sets, then its ends and competing looks. A lone word of a kind is pressed, then read again: a menu opens, a
# toggle flips. One document framed by the drawing is watched while its own controls are pressed.
READ = r"""async ({base, data, names}) => {
  const pause = ms => new Promise(done => setTimeout(done, ms)), low = s => String(s).trim().toLowerCase();
  const WORDS = [
    ['size', /^(?:(phone|mobile)|(tablet)|(computer|desktop|laptop|widescreen))(?: (?:view|size|width|screen))?(?:\s*[,·(:].*)?$|^(\d{3,4}) ?px$/],
    ['look', /^(?:(light)|(dark))(?: (?:mode|theme|look|version))?(?:\s*[,·(:].*)?$/],
    ['language', /^(?:(english|en|inglés)|(spanish|es|español|espanol))$/],
    ['which', /^(?:look|variation) ?(\d+)$|^(v\d+)$/],
  ];
  const meant = text => text.split(/\s*[\/|]\s*/).flatMap(word => [
    ...WORDS.flatMap(([kind, shape]) => { const m = word.match(shape); if (!m) return [];
      const n = m.findIndex((x, i) => i && x); return [[kind, /\d/.test(m[n]) ? m[n] : `${n}`]]; }),
    ...(data.includes(word) ? [['data', word]] : []), ...(names.includes(word) ? [['which', word]] : [])]);
  """ + OWN + r"""
  const says = (v, word, deep = 0) => typeof v === 'string' ? low(v) === word : !v || typeof v !== 'object' || deep > 3 ? false
    : Array.isArray(v) ? v.some(x => says(x, word, deep)) : v.$$typeof ? says(v.props?.children, word, deep + 1)
    : Object.values(v).some(x => says(x, word, deep + 1));
  // Written in the drawing itself, or handed there, with its word, to a real part that draws it.
  const own = (e, word) => { let f = kept(e, '__reactFiber'), first = true;
    for (; f; f = f._debugOwner, first = false) if (drawn(f)) return first || says(f.memoizedProps, word);
    return false; };
  const near = e => { const f = kept(e, '__reactFiber'); return !!f && (drawn(f) || !!f._debugOwner && drawn(f._debugOwner)); };
  const seen = e => { const r = (e.tagName === 'OPTION' ? e.closest('select') || e : e).getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const text = e => low(e.tagName === 'OPTION' ? e.text : e.innerText || e.getAttribute('aria-label') || e.title || e.value || '');
  const PRESSED = 'button,option,a,label,summary,input[type=button],[role=tab],[role=radio],[role=button],[role=option],[role=menuitem],[role=menuitemradio]';
  const controls = () => [...document.body.querySelectorAll('*')].filter(e => (e.matches(PRESSED) || kept(e, '__reactProps')?.onClick) && seen(e));
  const found = {};
  const read = () => { for (const e of controls()) { const word = text(e);
    if (!word || word.length > 60) continue;
    const kinds = meant(word);
    if (kinds.length && own(e, word)) for (const [kind, value] of kinds) (found[kind] ??= new Map()).set(value, {word, e}); } };
  read();
  for (const kind of ['size', 'look', 'language']) if (found[kind]?.size === 1) {
    const {e} = [...found[kind].values()][0];
    if (e.tagName !== 'A' && e.tagName !== 'OPTION' && e.isConnected) { e.click(); await pause(250); read(); }
  }
  const out = Object.entries(found).filter(([, had]) => had.size > 1).map(([kind, had]) => [kind, [...new Set([...had.values()].map(h => h.word))]]);
  const heads = [...new Set([...document.querySelectorAll('h1,h2,h3,h4,h5,h6,figcaption,caption')].filter(e => seen(e)
    && (data.includes(text(e)) || names.includes(text(e))) && own(e, text(e))).map(text))];
  const frames = () => [...document.querySelectorAll('iframe[srcdoc]')].filter(e => seen(e) && near(e));
  const docs = frames();
  if (docs.length > 1) out.push(['list', docs.slice(0, 4).map(e => low(e.title) || 'a framed document')]);
  else if (heads.length > 1) out.push(['list', heads]);
  else if (docs.length && !out.length) {
    const was = docs[0].srcdoc, swapped = () => frames()[0]?.srcdoc !== was;
    const mine = [...controls(), ...document.querySelectorAll('select')].filter(e => near(e) && !['A', 'OPTION'].includes(e.tagName)).slice(0, 12);
    for (const e of mine) {
      const word = e.tagName === 'SELECT' ? low(e.selectedOptions[0]?.text) : text(e);
      if (e.tagName === 'SELECT') { e.selectedIndex = e.selectedIndex ? 0 : 1; e.dispatchEvent(new Event('change', {bubbles: true})); }
      else e.click();
      await pause(150);
      if (swapped()) { out.push(['which', [word || 'a control with no word']]); break; }
    }
  }
  return out;
}"""


def spec(generation: dict, base: str) -> dict:
    """What READ compares a drawing's words with: the names its record gives what my tab picks."""
    # A name the record also gives a press is the page's own button.
    low = lambda names: {str(n).strip().lower() for n in names if n}
    listed = lambda holder, key: [x for x in holder.get(key) or [] if isinstance(x, dict)] if isinstance(holder.get(key), list) else []
    ways = [w for s in listed(generation, "steps") for w in listed(s, "ways")]
    ends = [e for w in ways for e in listed(w, "ends")]
    looks = [x for v in listed(generation, "variations") for x in listed(v, "looks") if x.get("group")]
    pressed = low(x.get("press") for x in ways + ends)
    # An end in no group is a state to look at: a data set.
    data = low(x.get("name") for x in ends if not x.get("group")) | {"empty", "few", "full"}
    picked = low(x.get("name") for x in ends if x.get("group")) | low(x.get("title") for x in looks)
    return {"base": base, "data": sorted(data - pressed), "names": sorted(picked - pressed)}


def allowed(generation: dict) -> dict:
    """Each switch the record names as its user's own, with what its user does with it."""
    named = generation.get("controls")
    return {k: w.strip() for k, w in named.items() if k in KINDS and isinstance(w, str) and w.strip()} if isinstance(named, dict) else {}


def faults(found: list, generation: dict) -> list:
    """Each switch READ found that the record does not name as its user's own, one line each."""
    fine = allowed(generation)
    return [f"its own {KINDS[kind][0]}: {', '.join(words)}. It sits in {KINDS[kind][1]}."
            for kind, words in found if kind not in fine]
