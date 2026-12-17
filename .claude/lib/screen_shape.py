"""screen_shape.py — whether a page holds its shape at each window size: centred, nothing cut, scrolled to its end."""

# One measure for every reader: SHAPE runs inside a page, whoever opened it, so a walk, a prototype and my iPhone's
# Safari name one fault one way. shapes() opens the pages itself, in a hidden browser.

# From a phone to a wide screen, as [width, height]. The first is the page Safari leaves on my iPhone, its glass 844 tall.
SIZES = [[390, 699],[768, 1024], [1024, 768], [1280, 720], [1512, 860], [1920, 1080]]

# Every part narrower than a page's column, beside its white on each side: the-screen/width.md's measure.
NARROW = r"""() => {
  const column = document.querySelector('.page-column');
  if (!column) return [];
  const box = column.getBoundingClientRect(), pad = getComputedStyle(column);
  const left = box.left + parseFloat(pad.paddingLeft), right = box.right - parseFloat(pad.paddingRight), found = [];
  for (const part of column.querySelectorAll('*')) {
    const cap = getComputedStyle(part).maxWidth, r = part.getBoundingClientRect();
    if (cap === 'none' || cap === '100%' || r.width < 200) continue;
    if (r.width >= part.parentElement.getBoundingClientRect().width - 4) continue;
    found.push(`narrow: ${part.getAttribute('class')}, ${Math.round(r.width)} wide, white ${Math.round(r.left - left)} left, ${Math.round(right - r.right)} right`);
  }
  return found;
}"""

# A page wider than its window.
OVER = "() => document.documentElement.scrollWidth > innerWidth + 1 ? ['error: it runs past the right edge'] : []"

# Each fault, as `error: …`. It leaves the page scrolled where it stood.
SHAPE = r"""() => {
  const said = (%s)(), doc = document.scrollingElement, W = doc.clientWidth, H = innerHeight, style = e => getComputedStyle(e);
  const DRAWN = ['INPUT', 'BUTTON', 'IMG', 'SVG', 'SELECT', 'TEXTAREA', 'HR', 'IFRAME', 'CANVAS'];
  const name = e => JSON.stringify((e.innerText || e.getAttribute('aria-label') || e.getAttribute('class') || e.tagName).trim().split('\n')[0].slice(0, 40));
  const rolls = (e, way) => /auto|scroll/.test(style(e)[way === 'X' ? 'overflowX' : 'overflowY']);
  // What a person sees: its own words, a control, a picture or a line. A part read by a screen reader alone is none.
  const seen = e => {
    const r = e.getBoundingClientRect(), s = style(e);
    return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.opacity !== '0' && !e.closest('.sr-only, [inert], [aria-hidden=true]')
      && (DRAWN.includes(e.tagName.toUpperCase()) || parseFloat(s.borderTopWidth) > 0 || parseFloat(s.borderBottomWidth) > 0
        || [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
  };
  // A row that scrolls sideways by design holds what it hides.
  const inRow = e => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) if (rolls(p, 'X') && p.scrollWidth > p.clientWidth + 1) return true; return false; };
  // A bar that stays on the glass is never a page's end: it is what may hide it.
  const fixed = e => { for (let p = e; p && p !== document.body; p = p.parentElement) if (style(p).position === 'fixed') return true; return false; };
  // A button drawing no edge is as wide as what it holds: the room around it is for a finger, never for the eye.
  const clear = c => c === 'transparent' || /, 0\)$/.test(c);
  const box = e => {
    const s = style(e), r = e.getBoundingClientRect(), held = document.createRange();
    if (e.tagName !== 'BUTTON' || !clear(s.backgroundColor) || s.backgroundImage !== 'none' || s.boxShadow !== 'none' || (parseFloat(s.borderLeftWidth) && !clear(s.borderLeftColor))) return r;
    held.selectNodeContents(e);
    return held.getBoundingClientRect().width ? held.getBoundingClientRect() : r;
  };
  const main = document.querySelector('main') || document.body;
  const parts = [...document.body.querySelectorAll('*')].filter(seen), kept = parts.filter(e => !inRow(e));

  const cut = kept.filter(e => { const r = box(e); return (r.right > W + 1 && r.left < W) || (r.left < -1 && r.right > 0); });
  for (const e of cut.filter(e => !cut.some(o => o !== e && e.contains(o))).slice(0, 3)) {
    const r = box(e);
    said.push(`error: cut: ${name(e)}, ${Math.round(Math.max(r.right - W, -r.left))} past the ${r.right > W + 1 ? 'right' : 'left'} edge`);
  }
  for (const e of kept.filter(e => /hidden|clip/.test(style(e).overflowX) && style(e).textOverflow !== 'ellipsis' && e.innerText && e.scrollWidth > e.clientWidth + 1).slice(0, 3))
    said.push(`error: cut: ${name(e)}, ${e.scrollWidth - e.clientWidth} of its words hidden`);

  // A `main` with no box of its own hands the page to what it holds: panes side by side, each centred in its own width.
  const boxes = e => style(e).display === 'contents' ? [...e.children].flatMap(boxes) : [e];
  const inner = boxes(main).filter(e => box(e).width > 1 && !fixed(e)).sort((a, b) => box(a).left - box(b).left);
  let whole = main;
  while (style(whole).display === 'contents') whole = whole.parentElement;
  const panes = inner.length > 1 && inner.every((e, i) => !i || box(e).left >= box(inner[i - 1]).right - 1) ? inner : [whole];
  for (const pane of cut.length ? [] : panes) {
    const z = pane.getBoundingClientRect(), held = kept.filter(e => main.contains(e) && pane.contains(e) && e !== pane && !e.closest('footer')).map(box);
    if (!held.length) continue;
    const left = Math.round(Math.min(...held.map(r => r.left)) - z.left), right = Math.round((pane === document.body ? z.right : z.left + pane.clientWidth) - Math.max(...held.map(r => r.right)));
    if (Math.abs(left - right) > 2) said.push(`error: off centre: ${left} white on the left, ${right} on the right${panes.length > 1 ? `, in the pane of ${name(pane)}` : ''}`);
  }

  const tall = [doc, ...document.body.querySelectorAll('*')].filter(e => e.scrollHeight > e.clientHeight + 1 && e.clientHeight > H / 2 && e.clientWidth > W / 2 && (e === doc ? !/hidden|clip/.test(style(doc).overflowY + style(document.body).overflowY) : rolls(e, 'Y')));
  if (tall.length > 1 && tall.some(a => tall.some(b => a !== b && a.contains(b)))) said.push('error: two scrollbars, one inside the other');
  const roll = tall[tall.length - 1], inside = parts.filter(e => (!roll || roll.contains(e)) && !fixed(e));
  const was = roll && roll.scrollTop, low = es => es.reduce((a, b) => b.getBoundingClientRect().bottom > a.getBoundingClientRect().bottom ? b : a, es[0]);
  if (roll) roll.scrollTo({top: roll.scrollHeight, behavior: 'instant'});
  const floor = roll && roll !== doc ? Math.min(H, roll.getBoundingClientRect().bottom) : H, last = inside.length && low(inside);
  if (last) {
    const r = last.getBoundingClientRect(), over = document.elementFromPoint(Math.max(1, Math.min(W - 2, (Math.max(0, r.left) + Math.min(W, r.right)) / 2)), Math.min(floor - 1, r.bottom - 2));
    if (r.bottom > floor + 1) said.push(`error: its end is out of reach: ${name(last)}, ${Math.round(r.bottom - floor)} below the window`);
    else if (over && !last.contains(over) && !over.contains(last)) said.push(`error: its end hides under ${name(over)}`);
  }
  if (roll) roll.scrollTo({top: was, behavior: 'instant'});
  return said;
}""" % OVER


def shapes(pages: list, cookies=(), languages=("",), sizes=SIZES) -> list:
    """Each page at each size, in each language, as {url, width, language, said}; COOKIES log it in."""
    import screen_walk  # it stands on this module
    done = screen_walk.walked([screen_walk.job([[1, "open", url, ""]], url, cookies, languages=[x for x in languages if x], sizes=sizes)
                               for url in pages])
    # A page that never opened was never looked at, in any of its sizes.
    return [{"url": url, "width": width, "language": language, "said": said}
            for url, one in zip(pages, done)
            for language, width, said in one["seen"] or [["", 0, [f"unread: {one['wrong'][0]}"]]]]
