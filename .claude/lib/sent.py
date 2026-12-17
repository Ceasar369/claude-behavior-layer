#!/usr/bin/env python3
"""sent.py — a file I hand a session from one of its pages, kept in its own folder, under sent/."""
# A picture pasted or attached in a feedback box is kept here at once, and my words name it, as [image-2.png],
# where I put it, so it is saved, proposed, redrawn and sent as my words are, with no list of its own.
# Whoever hands my words to the session calls whole(), which gives each picture's path in place of its name.

import base64
import os
import re

import page
import registry
import serve

KINDS = ("png", "jpg", "jpeg", "gif", "webp")
NAMED = re.compile(rf"\[([\w.-]+\.(?:{'|'.join(KINDS)}))\]", re.I)


def keep(nn: str, name: str, data: str) -> str:
    """A file, kept in session NN's own folder, under sent/; a name already there takes a number."""
    folder = os.path.join(registry.folder(nn), "sent")
    os.makedirs(folder, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", os.path.basename(name)).strip("-.") or "file"
    stem, ext = os.path.splitext(safe)
    path, i = os.path.join(folder, safe), 2
    while os.path.exists(path):
        path, i = os.path.join(folder, f"{stem}-{i}{ext}"), i + 1
    with open(path, "wb") as f:
        f.write(base64.b64decode(data))
    return path


def picture(nn: str, form: dict) -> str:
    """A picture pasted or attached under a feedback box: kept, its name the answer."""
    name, data = ((form.get(k) or [""])[0] for k in ("name", "data"))
    if not NAMED.fullmatch(f"[{re.sub(r'[^A-Za-z0-9._-]+', '-', name)}]"):
        return "Only a picture goes here: PNG, JPEG, GIF or WebP."
    try:
        return serve.Said(os.path.basename(keep(nn, name, data)))
    except (OSError, ValueError):
        return "That picture could not be kept."


def whole(nn: str, words: str) -> str:
    """My words, each picture they name as its path from the project's root."""
    folder = os.path.join(registry.folder(nn), "sent")

    def path(m: re.Match) -> str:
        at = os.path.join(folder, m.group(1))
        return os.path.relpath(at, registry.ROOT) if os.path.isfile(at) else m.group(0)
    return NAMED.sub(path, words)


def row() -> str:
    """What sits under a feedback box: the paperclip, then each picture its words name."""
    return (f'<div class="att"><button type="button" class="b0 clip" aria-label="Attach a picture" '
            f'title="Attach a picture, or paste one">{page.icon("clip", 16)}</button></div>')
