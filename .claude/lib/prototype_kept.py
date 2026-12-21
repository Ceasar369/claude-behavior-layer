"""prototype_kept.py — a drawn round kept whole: a finished copy of each drawing, opened as my tab opens it before I see it."""
# lib/prototype_check.py runs it once a round reads clean. code/prototypes/kept-site.ts then answers the drawing's
# address with that copy, so another session's save never changes what I look at.

import os
import shutil
import subprocess
import urllib.parse

import heavy
import prototype_site
import registry
from prototypes import APP, BASE, PORT, SIZES, looks


def record(subject: str, g: int, v: str) -> str:
    return os.path.join(APP, subject, "kept", f"g{g}", f"{v}.json")


def from_site(subject: str, g: int, v: str) -> bool:
    """Whether this drawing is my real site, kept by prototype.py keep."""
    return "looks" in (registry.loaded(record(subject, g, v)) or {})


def live(subject: str, g: int, v: str) -> None:
    """Its address answers with its file again, as a check reads it."""
    if not from_site(subject, g, v):
        shutil.rmtree(record(subject, g, v).removesuffix(".json"), ignore_errors=True)
        if os.path.exists(record(subject, g, v)):
            os.remove(record(subject, g, v))


def whole(subject: str, g: int, variation: dict, sizes: list = SIZES) -> list:
    """Keep one drawing whole; each fault its copy shows at SIZES, and then no copy stays."""
    v = variation["id"]
    with heavy.turn("a round kept whole"):
        built = subprocess.run(["node", os.path.join(APP, "keep-drawn.ts"), subject, f"g{g}/{v}"], capture_output=True, text=True)
        if built.returncode:
            live(subject, g, v)
            return [f"g{g}/{v} does not build: " + " ".join(x for x in built.stderr.splitlines() if x.strip())[:400]]
        registry.write_whole(record(subject, g, v), f'{{"drawn": "g{g}/{v}"}}\n')
        numbers = [str(l["n"]) for ls in looks(variation)[0].values() for l in ls] or [""]
        address = f"http://localhost:{PORT}{BASE}{subject}/g{g}/{v}?"
        opens = [prototype_site.asked(f"look-{n}" if n else "whole", "opens", {"language": "en"}, size,
                                      address + urllib.parse.urlencode({"show": n} if n else {})) for n in numbers for size in sizes]
        try:
            wrong = [f"g{g}/{v}, {x}" for x in prototype_site.faults(prototype_site.opened(opens, [], ""))]
        except SystemExit as why:
            wrong = [str(why)]
    if wrong:
        live(subject, g, v)
    return wrong
