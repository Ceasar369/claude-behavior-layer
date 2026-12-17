"""chrome_sites.py — the browser map's rows: which Chrome profile holds a site, and which inbox receives an address."""

# tools/chrome.py answers a session from it, and tools/page-opener/open a command: one reading, so both pick alike.
# It runs on macOS's own Python 3.9: tools/browser-start.py imports chrome.py.

import os
import re
from urllib.parse import urlsplit

LIST = "knowledge/0010-playbook/0019-targeted/the-map/the-browser.md"
MAP = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), LIST)


def rows() -> list:
    """Each row of the map's tables that names an address and a directory, by its table's own header."""
    found, header = [], None
    with open(MAP, encoding="utf-8") as f:
        for line in f:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not line.startswith("|"):
                header = None
            elif "Address" in cells and "Directory" in cells:
                header = cells
            elif header and len(cells) == len(header):
                row = dict(zip(header, cells))
                hosts = [a.lower() for a in re.findall(r"`([^`]+)`", row["Address"])]
                if hosts:
                    found.append({"name": cells[0], "hosts": hosts, "directory": row["Directory"].strip("`"),
                                  "label": row.get("Chrome label", ""),
                                  "receives": [a.strip().lower() for a in row.get("Receives", "").split(",") if a.strip()]})
    return found


def holding(what: str) -> list:
    """The rows holding WHAT: an email address's inbox, its plus tag dropped, a site's longest address, or its name."""
    what = what.strip().lower()
    if "@" in what and "/" not in what:
        name, _, domain = what.rpartition("@")
        bare = f"{name.split('+')[0]}@{domain}"
        return [r for r in rows() if bare in r["receives"]]
    host = urlsplit(what if "//" in what else f"//{what}").hostname or ""
    found = [(h, r) for r in rows() for h in r["hosts"] if host == h or host.endswith("." + h)]
    if not found and not re.search(r"[./]", what):
        # A name's account follows its comma: Grok, then a Gmail address, is no Gmail.
        return [r for r in rows() if set(what.split()) <= set(re.findall(r"\w+", r["name"].split(",")[0].lower()))]
    longest = max((len(h) for h, _ in found), default=0)
    return [r for h, r in found if len(h) == longest]
