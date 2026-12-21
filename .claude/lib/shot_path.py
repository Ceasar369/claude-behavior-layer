#!/usr/bin/env python3
"""shot_path.py — where every screenshot sits under a session's walk/, built and checked in one place."""

import os
import re
import sys

WALK = "walk"
# Why a picture was taken, as its first folder; shot_labels.KINDS names each the same, capitalised.
KINDS = ("ours", "prototype", "peer", "vendor", "platform")
# Our own sites, closed: any other kind's site is its company, a prototype's its subject.
OUR_SITES = ("web-console", "admin-console", "docs", "sandbox", "1100")
# Each size a picture is taken at, by its word, and its width: prototype-page.py's sizes, and each screen_shape.py measures.
SIZES = {"monitor-large": 2560, "wide": 1920, "mac": 1512, "laptop": 1366, "laptop-small": 1280, "tablet-land": 1024,
         "tablet": 768, "mac-zoomed": 756, "phone-land": 844, "phone": 390, "phone-small": 360, "phone-smallest": 320}
# The same, by width, as a browser's script names a picture.
WORDS = {str(px): w for w, px in SIZES.items()}
LANGUAGES = ("en", "es")
STATES = ("before", "after")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
GENERATION = re.compile(r"g\d+-v\d+")
# A word mixing letters and digits, five or more long, is a record's id, never a name a person reads.
ID = re.compile(r"(?=[a-z]*\d)(?=\d*[a-z])[a-z0-9]{5,}")
# Words naming what varies inside a picture: they live in its file name, never in a folder or a step.
VARIANTS = set(SIZES) | set(LANGUAGES) | set(STATES) | {"dark", "light", "desktop", "mobile"}
NAME = re.compile(r"(\d{2})-(?P<step>[a-z0-9-]+?)-(?P<size>" + "|".join(sorted(SIZES, key=len, reverse=True))
                  + r")-(?P<lang>en|es)(?P<dark>-dark)?(?:-(?P<state>before|after))?\.png")
# Each screen's two pictures its one reader opens. The others wait for a failed measure: it already checks every size.
READ = {("mac", "en"), ("phone", "es")}
# Beside a walk's pictures: the names its reader opens.
READ_FILE = "read.json"


def to_read(files: list, failed: set) -> list:
    """Of FILES, picture names, those a reader opens: each screen's READ pair, and every one of a FAILED step number."""
    out = []
    for f in files:
        m = NAME.fullmatch(f)
        if not m or (m["size"], m["lang"]) in READ or int(m.group(1)) in failed:
            out.append(f)
    return out


def size_of(width: int) -> str:
    """The size word of a picture WIDTH wide; '' when no size has that width."""
    return next((w for w, px in SIZES.items() if px == width), "")


def name(number: int, step: str, size: str, language: str, dark: bool = False, state: str = "") -> str:
    """A picture's file name, its parts in their one order; raises ValueError on a part that breaks the rule."""
    got = f"{number:02d}-{step}-{size}-{language}" + ("-dark" if dark else "") + (f"-{state}" if state else "") + ".png"
    faults = name_faults(got)
    if faults:
        raise ValueError("; ".join(faults))
    return got


def folder(base: str, kind: str, site: str, journey: str) -> str:
    """The folder under BASE, a session's folder, holding one journey's pictures; raises ValueError on a wrong part."""
    faults = folder_faults(kind, site, journey)
    if faults:
        raise ValueError("; ".join(faults))
    return os.path.join(base, WALK, kind, site, journey)


def _word_faults(what: str, slug: str) -> list:
    if not SLUG.fullmatch(slug):
        return [f"{what} '{slug}' is not lowercase words joined by dashes"]
    words = slug.split("-")
    # Only a last word: 'add-a-phone-number' names a step, 'docs-home-phone' a size.
    out = [f"{what} '{slug}' ends on '{words[-1]}', which belongs in the file name"] if words[-1] in VARIANTS else []
    out += [f"{what} '{slug}' carries an id, '{w}'" for w in words if ID.fullmatch(w)]
    if "fix" in words:
        out.append(f"{what} '{slug}' names a fix; name what a person does")
    return out


def folder_faults(kind: str, site: str, journey: str) -> list:
    """What breaks the rule in a journey's three folders: kind, site, journey."""
    if kind not in KINDS:
        return [f"kind '{kind}' is none of {', '.join(KINDS)}"]
    out = []
    if kind == "ours" and site not in OUR_SITES:
        out.append(f"our site '{site}' is none of {', '.join(OUR_SITES)}")
    elif kind != "ours":
        out += _word_faults("site", site)
    if kind == "prototype":
        if not GENERATION.fullmatch(journey):
            out.append(f"a prototype's journey '{journey}' is its generation and variation, like g1-v1")
    else:
        out += _word_faults("journey", journey)
    return out


def name_faults(file: str) -> list:
    """What breaks the rule in a picture's file name."""
    m = NAME.fullmatch(file)
    if not m:
        return [f"'{file}' is not number-step-size-language[-dark][-before|-after].png, "
                f"size one of {', '.join(SIZES)}"]
    return _word_faults("step", m["step"])


def faults(path: str) -> list:
    """What breaks the rule in PATH, a picture or a file under some walk/ folder; [] when it holds."""
    parts = os.path.normpath(path).split(os.sep)
    if WALK not in parts:
        return []
    inside = parts[len(parts) - 1 - parts[::-1].index(WALK) + 1:]
    if len(inside) != 4:
        return [f"walk/{'/'.join(inside)} is not walk/kind/site/journey/picture"]
    kind, site, journey, file = inside
    if not file.endswith(".png") and file not in ("labels.json", READ_FILE):
        return [f"walk/{'/'.join(inside)}: walk/ holds pictures, labels and its reading list alone"]
    return folder_faults(kind, site, journey) + (name_faults(file) if file.endswith(".png") else [])


def label(path: str) -> dict:
    """The kind and site a picture's folders give it, as shot_labels reads a label; {} off the rule."""
    parts = os.path.normpath(path).split(os.sep)
    if faults(path) or WALK not in parts:
        return {}
    at = len(parts) - 1 - parts[::-1].index(WALK)
    kind, site = parts[at + 1], parts[at + 2]
    return {"kind": kind.capitalize(), "site": site}


def stray(base: str) -> list:
    """Every file under BASE's walk/ off the rule, with its faults: a session's stop lists them."""
    out = []
    for root, _, files in os.walk(os.path.join(base, WALK)):
        for f in sorted(files):
            p = os.path.join(root, f)
            if faults(p):
                out.append((os.path.relpath(p, base), faults(p)))
    return out


if __name__ == "__main__":
    # shot_path.py PATH ...: each path's faults, exit 1 when any; a folder is read whole.
    bad = 0
    for arg in sys.argv[1:]:
        found = stray(arg) if os.path.isdir(arg) else [(arg, faults(arg))]
        for p, fs in found:
            for f in fs:
                bad += 1
                print(f"{p}: {f}")
    sys.exit(1 if bad else 0)
