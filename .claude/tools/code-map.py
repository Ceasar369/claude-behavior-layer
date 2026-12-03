#!/usr/bin/env python3
"""code-map.py — prints one layer's code files, each beside its folder and its job line.

    code-map.py backend

One line per .ts, .tsx, .js or .mjs file git sees under code/<layer>/:
<path> · <its folder> · <its first-line job>, or "no job line" when the
file opens with no comment. A shebang line is passed over. Tests,
generated files and node_modules are left out, as the first-line rule
leaves them out. An unknown layer names the folders under code/, and exits 1.
"""

import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEP = " · "
CODE = re.compile(r"\.(ts|tsx|js|mjs)\Z")
LEFT_OUT = re.compile(r"(\.test\.\w+|\.gen\.\w+)\Z|(^|/)(node_modules|generated)/")


def layers(root):
    code = os.path.join(root, "code")
    return sorted(d for d in os.listdir(code) if os.path.isdir(os.path.join(code, d)) and not d.startswith("."))


def job_line(path):
    """The job a file's first line says, or None."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    if lines and lines[0].startswith("#!"):
        lines = lines[1:]
    if not lines:
        return None
    first = lines[0].strip()
    if first.startswith("//"):
        return first[2:].strip() or None
    if first.startswith("/*"):
        text = first.lstrip("/*").removesuffix("*/").strip()
        if not text and len(lines) > 1:
            text = lines[1].strip().lstrip("*").removesuffix("*/").strip()
        return text or None
    return None


def files(root, layer):
    listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "--", f"code/{layer}"],
                            cwd=root, capture_output=True, text=True).stdout.splitlines()
    return sorted(p for p in listed if CODE.search(p) and not LEFT_OUT.search(p)
                  and os.path.isfile(os.path.join(root, p)))


def main(argv, root=ROOT):
    known = layers(root)
    if len(argv) != 1 or argv[0] not in known:
        print(f"Unknown layer. The layers are: {', '.join(known)}.", file=sys.stderr)
        return 1
    for path in files(root, argv[0]):
        folder = os.path.basename(os.path.dirname(path))
        print(f"{path}{SEP}{folder}{SEP}{job_line(os.path.join(root, path)) or 'no job line'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
