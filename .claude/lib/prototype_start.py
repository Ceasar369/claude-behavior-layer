"""prototype_start.py — a small piece's first round, or a new page's, ready to draw: its drawing's opening file, its record, and all it is drawn from."""

import json
import os
import re
import sys

import registry
from prototypes import APP, ROUTES, generations

STACK = os.path.join("knowledge", "0010-playbook", "0015-coding", "the-stack")
FRONTEND = re.compile(r"code/[\w-]+/frontend/src/(?:[\w.-]+/)*[\w.-]+\.tsx")
# A new page's frame, by its console: its shell's file, and the rail group its row joins.
SHELLS = {"customer": ("web-console", "records"), "operator": ("admin-console", "across")}
DRAWING = """// {step}: {titles}.
import {{ createFileRoute }} from "@tanstack/react-router";
{imports}
import {{ useSituation }} from "../../../situation.ts";

export const Route = createFileRoute("/{subject}/g1/v1")({{ component: Drawing }});

function Drawing() {{
  const show = useSituation().show || "1";
  return (
    <{opens}>
{looks}
    </{closes}>
  );
}}
"""
UP = "../" * 5


def styles(frontend: str, source: str) -> str:
    """Each rule of a frontend's look that dresses SOURCE: its classes, whole or by the opening a template gives them."""
    openings = tuple(re.findall(r"([\w-]+-)\$\{", source))
    mine = lambda c: c.startswith(openings) or re.search(rf"[\"'`\s]{re.escape(c)}[\"'`\s]", source)
    out = []
    for folder, _, names in os.walk(os.path.join(registry.ROOT, frontend, "base")):
        for name in sorted(n for n in names if n.endswith(".css")):
            with open(os.path.join(folder, name)) as f:
                css = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)
            out += [f"{' '.join(to.split())} {{{body.rstrip()}\n}}" for to, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
                    if any(mine(c) for c in re.findall(r"\.([\w-]+)", to))]
    return "\n".join(out)


def start(subject: str, part: str, who: str, titles: list) -> str:
    """SUBJECT's generation 1, written from the real PART, or a new page's console, one look a title; all it is drawn from, as words."""
    shell, group = SHELLS.get(part, ("", ""))
    part = f"code/prototypes/src/shells/{shell}.tsx" if shell else part
    path = os.path.join(registry.ROOT, part)
    if not (shell or FRONTEND.fullmatch(part)) or not os.path.isfile(path):
        sys.exit(f"{part!r} is no part of a frontend. Name its file, as code/web-console/frontend/src/parts/button.tsx, or the "
                 f"console a new page joins: {' or '.join(SHELLS)}.")
    # One claimed for its drawer, by my own words or a mission, stands already, with nothing drawn.
    if os.path.exists(os.path.join(ROUTES, subject)) or generations(os.path.join(APP, subject)):
        sys.exit(f"{subject} already exists. Name a new subject.")
    with open(path) as f:
        source = f.read()
    names = re.findall(r"^export (?:function|const) ([A-Z]\w*[a-z]\w*)", source, re.M)
    if not names:
        sys.exit(f"{part} exports no part to draw. Name the file that does.")
    step, frontend = subject.replace("-", " ").capitalize(), part.split("/src/")[0] + "/src"
    numbered = [(str(n), title) for n, title in enumerate(titles or ["As asked"], 1)]
    drawing = os.path.join(ROUTES, subject, "g1", "v1.tsx")
    record = {"subject": subject, "generation": 1, "built": [part] if "/src/routes/" in part else [],
              "who": [{"name": who, "steps": [step]}],
              "steps": [{"name": step, "ways": [{"name": "As drawn", "screens": [step], "press": ""}]}], "unknowns": [],
              "variations": [{"id": "v1", "direction": "First look", "from": "", "route": f"/{subject}/g1/v1",
                              **({"looks": [{"n": n, "title": t, "group": "A"} for n, t in numbered]} if len(numbered) > 1 else {})}]}
    if shell:
        imports = f'import {{ {names[0]} }} from "../../../shells/{shell}.tsx";'
        row = f'{{ key: "{subject}", icon: "file", label: "{step}", href: "/{subject}" }}'
        opens = (f'{names[0]} screen="/{subject}" extraLinks={{false}}\n'
                 f'      newRows={{[{{ group: "{group}", tab: {row} }}]}}')
    else:
        imports = (f'import look from "{UP}{frontend.removeprefix("code/")}/base/styles.css?inline";\n'
                   f'import {{ {", ".join(names)} }} from "{UP}{part.removeprefix("code/")}";')
        opens = 'main style={{ display: "grid", placeItems: "center", minHeight: "100dvh" }}'
    # A part's look shows the part, bare. A page's is empty, for its drawer to fill.
    bare = "<></>" if shell else f"<{names[0]} />"
    looks = "\n".join(f'      {{/* {n} · {t} */}}\n      {{show === "{n}" && {bare}}}' for n, t in numbered)
    for to, text in {
            drawing: DRAWING.format(step=step, titles=", ".join(t for _, t in numbered), subject=subject, imports=imports, opens=opens,
                                    closes=names[0] if shell else "main", looks=looks if shell else f"      <style>{{look}}</style>\n{looks}"),
            os.path.join(APP, subject, "g1.claim"): os.environ.get("LAYER_SESSION", ""),
            os.path.join(APP, subject, "g1.json"): json.dumps(record, indent=2, ensure_ascii=False) + "\n"}.items():
        os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(to, "w") as f:
            f.write(text)
    with open(os.path.join(registry.ROOT, STACK, "the-look.md")) as f:
        rules = f.read()
    its_look = "" if shell else f"---- its look\n{styles(frontend, source)}\n\n"
    return (f"{subject} g1 is yours. In {os.path.relpath(drawing, registry.ROOT)}, give each look its own words and shape: each is "
            f"{'empty, in the real frame' if shell else 'the real part, bare'}. Its record is whole: leave it.\n\n"
            f"---- {part}\n{source}\n{its_look}---- its rules\n{rules}\n"
            f"A control, a word or data in it: {os.path.join(STACK, 'the-screen', '')} holds one file for each.")
