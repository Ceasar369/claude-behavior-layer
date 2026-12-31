"""stylesheet.py — the files a site's stylesheet is made of: a site keeps its rules in files its styles.css only imports."""

import os
import re

# A package's own file, as tokens/tokens.css, is imported by no path: its reader names it.
IMPORT = re.compile(r"""^@import\s+["'](\.[^"']+)["']\s*;""", re.M)


def files(path: str) -> list:
    """Each file the stylesheet at PATH imports, in order, then PATH itself, as a browser reads them."""
    try:
        with open(path, encoding="utf-8") as f:
            near = IMPORT.findall(f.read())
    except OSError:
        return [path]
    home = os.path.dirname(path)
    return [*(one for name in near for one in files(os.path.normpath(os.path.join(home, name)))), path]
