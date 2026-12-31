"""prototype_proof.py — a round's checklist: its colours and fonts mine, its components my real ones, its words fitting, my notes answered."""
# lib/prototype_check.py runs it on each drawing, and refuses one failing a line: only a proven round reaches my tab.

import glob
import json
import os
import re

import page
import prototype_shown
import prototypes
import registry
import stylesheet

# A page 1100 draws wears 1100's own look; any other, my product's: its tokens, and what its sites style with them.
PAGES = os.path.join(registry.ROOT, ".claude", "pages", "styles")
TOKENS = os.path.join(registry.ROOT, "code", "tokens", "tokens.css")
SITES = os.path.join(registry.ROOT, "code", "*", "frontend", "src", "base", "styles.css")
# What says a drawing is a page of 1100's: its styles imported, or one of its pages frozen.
OURS, RAIL = ".claude/pages/styles/", '<header class="top '
# The almanac borrows both looks whole: a drawing importing its look wears either.
ALMANAC = os.path.join(registry.ROOT, "code", "almanac", "src", "look.ts")

PAINTS = re.compile(r"(?:border|outline|background)(?:-[a-z]+)*|(?:text-|box-)?shadow|color|fill|stroke|caret-color"
                    r"|accent-color|text-decoration(?:-color)?|filter|column-rule")
# One colour as written: a mix whole, a typed one, a name of mine, or one of CSS's own names.
MIX = r"color-mix\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)"
TYPED = r"#[0-9a-fA-F]{3,8}\b|(?:rgba?|hsla?|oklch|oklab|lab|lch)\([^)]*\)"
NAMED = (r"(?<![\w-])(?:white|black|red|green|blue|gr[ae]y|silver|yellow|orange|purple|pink|brown|navy|teal|maroon|olive|lime|aqua"
         r"|fuchsia|gold|(?:light|dark|dim|slate|royal|steel|sky)[a-z]+)(?![\w-])")
COLOURS = re.compile(rf"{MIX}|{TYPED}|var\(\s*--[\w-]+|{NAMED}")
DEFINES = re.compile(r"""(?<![\w-])["']?(--[\w-]+)["']?\s*:\s*([^;}\n]+)""")
NAME = re.compile(r"--[\w-]+")
SIZE = re.compile(r"-?\d*\.?\d+(?:px|rem|pt|vw|vh)\b")
# My look writes these two as shades.
WORDS = {"white": "#fff", "black": "#000"}
# Words that take a size or a face from what stands around them.
TAKEN = {"inherit", "initial", "unset", "revert", "smaller", "larger", "100%", "1em"}

# In the page: each control the drawing wrote itself, each real part it draws, and each of its own words cut.
# OWN is lib/prototype_switches.py's: React keeps, on each part, the file that wrote it.
READ = r"""known => {
  %s
  const base = %s, W = document.documentElement.clientWidth, style = e => getComputedStyle(e);
  const file = e => { const f = kept(e, '__reactFiber'); return f ? from(f) : ''; };
  const mine = e => { const f = kept(e, '__reactFiber'); return !!f && drawn(f); };
  const shows = e => { const r = e.getBoundingClientRect(), s = style(e); return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.opacity !== '0'; };
  const says = e => (e.innerText || e.getAttribute('aria-label') || e.title || e.value || e.tagName).trim().split('\n')[0].slice(0, 40);
  const CONTROL = 'button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=tab],[role=switch],[role=checkbox],[role=radio]';
  const every = [...document.body.querySelectorAll('*')].filter(shows);
  // A control is mine once a rule of my look styles it, by its own class or its holder's.
  const fits = (e, rule) => { try { return e.matches(rule); } catch { return false; } };
  const controls = every.filter(e => e.matches(CONTROL) && mine(e)).map(e => [e.tagName.toLowerCase(), [...e.classList], says(e), known.find(rule => fits(e, rule)) || '']);
  const parts = [...new Set(every.map(file).filter(f => f && !f.startsWith(base + 'src/') && !f.includes('node_modules')).map(f => f.split('/').pop()))];
  const rolls = e => /auto|scroll/.test(style(e).overflowX) && e.scrollWidth > e.clientWidth + 1;
  // How far a part's own words run past what holds them, sideways or down: a row that scrolls holds what it hides.
  const past = e => {
    const held = document.createRange(), words = [...e.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim());
    if (!words.length || e.closest('.sr-only, [inert], [aria-hidden=true]')) return 0;
    held.setStartBefore(words[0]); held.setEndAfter(words.at(-1));
    const r = held.getBoundingClientRect();
    if (!r.width || !r.height) return 0;
    for (let p = e; p && p !== document.documentElement; p = p.parentElement) {
      const s = style(p), b = p.getBoundingClientRect();
      if (rolls(p)) return 0;
      if (/hidden|clip/.test(s.overflowX) && s.textOverflow !== 'ellipsis' && Math.max(r.right - b.right, b.left - r.left) > 1) return Math.round(Math.max(r.right - b.right, b.left - r.left));
      if (/hidden|clip/.test(s.overflowY) && s.webkitLineClamp === 'none' && b.height > 4 && r.top < b.bottom - 1 && r.bottom > b.bottom + 2 && !/auto|scroll/.test(s.overflowY) && p !== document.body) return Math.round(r.bottom - b.bottom);
      if (s.position === 'fixed') break;
    }
    return Math.max(r.right - W, -r.left) > 1 ? Math.round(Math.max(r.right - W, -r.left)) : 0;
  };
  const cut = every.filter(mine).map(e => [says(e), past(e)]).filter(([, far]) => far);
  return {controls, parts, cut};
}"""

# How a line of words cut opens: a locked winner's check keeps these alone.
CUT = "its words are cut"


def plain(css: str) -> str:
    """CSS with no comment, each gap one space, so one value reads one way."""
    return re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", " ", css, flags=re.S))


def squeezed(value: str) -> str:
    return re.sub(r"\s+", "", value).lower()


def text_of(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def own_files(subject: str, g: int, v: str) -> list:
    """Variation V's file, then each file of its own round it draws with."""
    home = os.path.join(prototypes.ROUTES, subject, f"g{g}")
    left, seen = [os.path.join(home, f"{v}.tsx")], []
    while left:
        path = left.pop(0)
        if path not in seen and path.startswith(home + os.sep) and os.path.isfile(path) and path.endswith((".tsx", ".ts", ".css")):
            seen.append(path)
            left += sorted(prototype_shown.imports(path))
    return seen


def brought(files: list) -> list:
    """Each style file and frozen page FILES import, whatever asks Vite for it as text."""
    found = {re.sub(r"\?.*$", "", p) for f in files for p in prototype_shown.imports(f)}
    if ALMANAC in found:
        found |= {re.sub(r"\?.*$", "", p) for p in prototype_shown.imports(ALMANAC)}
    return sorted(p for p in found if p.endswith((".css", ".html")))


def my_look(ours: bool) -> dict:
    """What a drawing may wear: my colours' names, each mix and shade I wrote, my type sizes and my faces."""
    paths = sorted(glob.glob(os.path.join(PAGES, "*.css"))) if ours else [
        TOKENS, *(p for site in sorted(glob.glob(SITES)) for p in stylesheet.files(site))]
    css = plain("\n".join(text_of(p) for p in paths))
    sizes = re.findall(r"font(?:-size)?:[^;}]*?(\d*\.?\d+px)", css) if ours else re.findall(r"--type-[\w-]+:\s*(\d*\.?\d+px)", css)
    return {"names": {n for n, _ in DEFINES.findall(css)},
            "colours": {n for n, value in DEFINES.findall(css) if COLOURS.search(value)},
            "shades": {squeezed(c) for c in re.findall(rf"{MIX}|{TYPED}", css)} if ours
            else {squeezed(c) for c in re.findall(MIX, css)},
            "sizes": {float(s[:-2]) for s in sizes},
            "faces": {squeezed(f) for f in re.findall(r"font-family:([^;}]+)", css)}}


def worn(files: list, ours: bool, asked: dict, both: bool = False) -> tuple:
    """(each colour and font fault, as (file, line, words), how many of each were read): FILES against my look, or BOTH."""
    tool, look = page.tool("prototype"), my_look(ours)
    if both:
        look = {k: look[k] | more for k, more in my_look(not ours).items()}
    wrong, read = [], {"colours": 0, "fonts": 0}
    texts = {p: tool.uncommented(text_of(p)) for p in files}
    local = {n for lines in texts.values() for line in lines for n, _ in DEFINES.findall(line)}

    def paint(value: str, at: tuple) -> None:
        for colour in COLOURS.findall(value):
            read["colours"] += 1
            if WORDS.get(colour, squeezed(colour)) in look["shades"] or colour in asked:
                continue
            name = NAME.search(colour) if colour.startswith("var(") else None
            if name:
                if name.group() not in look["names"] | local:
                    wrong.append((*at, f"{name.group()} is no colour of mine"))
            else:
                wrong.append((*at, f"{colour} is {'a mix' if colour.startswith('color-mix') else 'a colour'} typed here, none of mine"))

    for path, lines in texts.items():
        for n, line in enumerate(lines, 1):
            at = (path, n)
            for name, value in DEFINES.findall(line):
                if name in look["colours"]:
                    read["colours"] += 1
                    wrong.append((*at, f"{name} is my colour, given another value: {value.strip()[:60]}"))
                elif COLOURS.search(value):
                    paint(value, at)
            for prop, value in tool.declarations(re.sub(r"@(?:media|container|supports)[^{]*", "", DEFINES.sub("", line))):
                if PAINTS.fullmatch(prop):
                    paint(value, at)
                size = SIZE.search(value) if prop in ("font-size", "font") else None
                # A size of nothing hides the words: it is no type size.
                if size and float(re.match(r"-?[\d.]+", size.group()).group()):
                    read["fonts"] += 1
                    px = size.group()
                    if not px.endswith("px") or float(px[:-2]) not in look["sizes"]:
                        wrong.append((*at, f"{px} is none of my type sizes"))
                face = value if prop == "font-family" else re.sub(r"^.*?(?:px|rem)\S*(?:\s*/\s*[\d.]+\w*)?\s*", "", value) if size and prop == "font" else ""
                if face := face.strip(" `'\""):
                    read["fonts"] += 1
                    if squeezed(face) not in look["faces"] | TAKEN and not re.match(r"var\(--font", face):
                        wrong.append((*at, f"{face[:40]} is none of my faces"))
    return wrong, read


def rules(subject: str, g: int, v: str) -> list:
    """Each rule of my look variation V brings that styles a part by a class, as a page can match it."""
    out = {}
    for p in brought(own_files(subject, g, v)):
        text = text_of(p)
        css = text if p.endswith(".css") else "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", text, re.S))
        for chosen in re.findall(r"([^{}]+)\{", plain(css)):
            if "." in chosen and not chosen.strip().startswith("@"):
                # A state or a drawn mark is the same part's: the part alone is matched.
                out[re.sub(r"::[\w-]+(?:\([^)]*\))?|:(?:hover|active|focus(?:-visible|-within)?|visited)\b", "", chosen).strip()] = None
    return list(out)


def folded(text: str) -> str:
    return re.sub(r"\W+", " ", text).strip().lower()


def unanswered(notes: list, listed) -> list:
    """Each piece of my notes the record lists no answer to; a listed note I never wrote."""
    out, left = [], " ".join(folded(n) for n in notes)
    whole = left
    for x in listed if isinstance(listed, list) else []:
        said = folded(str(x.get("said") or "")) if isinstance(x, dict) else ""
        if not said or not str(x.get("answer") or "").strip():
            out.append("a note listed with no words of mine, or no answer")
        elif notes and said not in whole:
            out.append(f"a note I never wrote: \"{x['said'][:60]}\"")
        left = left.replace(said, "|", 1) if said else left
    # A number opening a line of mine is no word to answer.
    out += [f"no answer to \"{piece.strip()[:80]}\"" for piece in left.split("|") if re.search(r"[^\W\d]{2}", piece)]
    return out


def notes_on(subject: str, g: int) -> list:
    """My words sent on the generation round G grows from: tools/prototype-page.py keeps them."""
    home = os.path.join(prototypes.APP, subject)
    before = [n for n, _ in prototypes.generations(home) if n < g]
    kept = registry.loaded(os.path.join(home, prototypes.NOTES)) or {}
    return [x["words"] for x in kept.get("sent") or [] if before and x.get("on") == before[-1]]


def proof(subject: str, g: int, v: str, generation: dict, seen: list) -> tuple:
    """(each line variation V fails, its checklist in one line); SEEN is what READ read at each size."""
    files = own_files(subject, g, v)
    styles = brought(files)
    ours = any(OURS in p for p in styles) or any(RAIL in text_of(p) for p in styles if p.endswith(".html"))
    notes = notes_on(subject, g)
    asked = {c: w for c, w in (generation.get("asked") or {}).items()
             if isinstance(w, str) and folded(w) and (not notes or folded(w) in " ".join(map(folded, notes)))} \
        if isinstance(generation.get("asked"), dict) else {}
    both = any(ALMANAC in prototype_shown.imports(f) for f in files)
    wrong, read = worn(files, ours, asked, both)
    out = [f"{os.path.basename(p)}:{n} {said}" for p, n, said in dict.fromkeys(wrong)]
    if ours and not both and any(p.startswith(os.path.join(registry.ROOT, "code") + os.sep) and p.endswith(".css") for p in styles):
        out.append("a page of 1100's wears my product's look: " + ", ".join(
            os.path.basename(p) for p in styles if p.startswith(os.path.join(registry.ROOT, "code") + os.sep) and p.endswith(".css")))
    made, named = {}, set()
    for tag, wears, says, rule in (c for s in seen for c in s["controls"]):
        which = f"{tag}{''.join(f'.{c}' for c in wears[:2])}"
        if rule:
            named.add(next((f".{c}" for c in wears if re.search(rf"\.{re.escape(c)}(?![\w-])", rule)), tag))
        elif which not in asked:
            made.setdefault(which, []).append(says)
    out += [f"{which} is no component of mine: \"{says[0]}\"" for which, says in made.items()]
    cut = {}
    for s in seen:
        for says, far in s["cut"]:
            cut.setdefault(says, (far, s["size"]))
    out += [f"{CUT}: \"{says}\", {far}px, at {size[0]} by {size[1]}" for says, (far, size) in cut.items()]
    listed = generation.get("notes")
    out += unanswered(notes, listed)
    if not listed and any(n < g for n, _ in prototypes.generations(os.path.join(prototypes.APP, subject))):
        out.append("its record lists no `notes`: each thing I said of the last round, and what answers it")
    parts = sorted({p for s in seen for p in s["parts"]}) + sorted(named)
    sizes = {tuple(s["size"]) for s in seen}
    off = {kind: sum(said.endswith(("type sizes", "faces")) == (kind == "fonts") for _, _, said in wrong) for kind in read}
    return list(dict.fromkeys(out)), (
        f"checklist: {read['colours'] - off['colours']} of {read['colours']} colours and {read['fonts'] - off['fonts']} of {read['fonts']} fonts from "
        f"{'1100’s look' if ours else 'my look'} · components: {', '.join(parts) or 'none drawn'} · words fit at {len(sizes)} sizes · "
        f"{len(listed or [])} of {len(listed or [])} notes answered" + "".join(
            f" · new, as I asked: {c}, \"{w}\"" for c, w in asked.items()))


HOW = ("No round reaches my tab before it proves my look. Mend each line, then check again. A colour or a component my own "
       "words ask for → name it in the round's record, as its line does, with those words: \"asked\": {\"#f59e0b\": \"my "
       "words, exactly\", \"button.step\": \"my words, exactly\"}. Each thing I said "
       "of the last round sits there too: \"notes\": [{\"said\": \"my words, exactly\", \"answer\": \"what answers it\"}].")


def reading(own: str) -> str:
    """READ, ready for a page: OWN is how a drawing's own part is told from a real one."""
    return READ % (own, json.dumps(prototypes.BASE))
