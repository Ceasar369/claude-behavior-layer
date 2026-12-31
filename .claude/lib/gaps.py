"""gaps.py — which files a tree's code imports and does not hold, for the save and the morning count."""
# Sessions' files are saved apart, so a save can hold code whose import still waits outside it.
# Only git's own objects are read: a file on disk and unsaved is the very gap.

import posixpath
import re
import subprocess

# Code whose imports are read, and every file one can name.
CODE = re.compile(r"\.(?:[cm]?[jt]s|[jt]sx)$")
FILE = re.compile(r"\.(?:[cm]?[jt]s|[jt]sx|json|css)$")
# An import naming its file whole. One with no ending is a generated route list's, which its own tool remakes.
NAMED = rb"""["'](\.{1,2}/[^"'\n?]+\.(?:[cm]?[jt]s|[jt]sx|json|css))(?:\?[^"'\n]*)?["']"""
IMPORT = re.compile(rb"""^[ \t]*(?:import|export)\b[^;'"]*?\bfrom\s*""" + NAMED + rb"""|^[ \t]*import\s*""" + NAMED
                    + rb"""|\b(import)\(\s*""" + NAMED, re.M)
# Text no import runs from: a comment, a pattern, or the code a test holds as words.
WORDS = re.compile(rb"""(?<=[(,=:\[!&|?;])[ \t]*/(?![*/])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/|//[^\n]*|/\*.*?\*/|`(?:\\.|[^`\\])*`|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", re.S)


def git(root: str, *words: str, given: bytes = b"") -> bytes:
    return subprocess.run(["git", "-C", root, *words], input=given, capture_output=True, check=True).stdout


def rows(said: bytes, at: int) -> dict:
    # A nested repository, 160000, is a folder: its id names no content here.
    return {path: meta.split()[at] for meta, path in (row.split("\t", 1) for row in said.decode().split("\0") if row)
            if not meta.startswith("160000")}


def tree(root: str, commit: str, *folders: str) -> dict:
    """Each file COMMIT holds, under FOLDERS alone when named, with its content's id."""
    return rows(git(root, "ls-tree", "-r", "-z", commit, *folders), 2)


def staged(root: str) -> dict:
    """Each file the next commit holds, with its content's id."""
    return rows(git(root, "ls-files", "-s", "-z"), 1)


def imports(text: bytes, late: bool = True) -> set:
    """Each file TEXT imports, as it names it; those it loads only as it runs, with LATE alone."""
    found = list(IMPORT.finditer(text))
    words = [m.span() for m in WORDS.finditer(text)] if found else []
    return {m[m.lastindex].decode(errors="replace") for m in found if (late or not m[3])
            and not any(a < m.start(m.lastindex) - 1 < b for a, b in words)}


def read(root: str, *trees: dict, late: bool = True) -> dict:
    """What each code file of TREES imports, by its content's id."""
    ids = sorted({one for held in trees for path, one in held.items() if CODE.search(path)})
    said, found, at = git(root, "cat-file", "--batch", given="\n".join(ids).encode() + b"\n") if ids else b"", {}, 0
    for one in ids:
        line = said.index(b"\n", at)
        at = line + 2 + int(said[at:line].split()[2])
        found[one] = imports(said[line + 1:at - 1], late)
    return found


def missing(held: dict, said: dict) -> set:
    """Each (code file, file it imports) of the tree HELD, the second one not in it."""
    # A .js name may stand for its .ts source. An import leaving the project is never git's to hold.
    return {(path, to) for path, one in held.items() if CODE.search(path) for name in said[one]
            if (to := posixpath.normpath(posixpath.join(posixpath.dirname(path), name))) not in held
            and not to.startswith("../") and re.sub(r"js(x?)$", r"ts\1", to) not in held}
