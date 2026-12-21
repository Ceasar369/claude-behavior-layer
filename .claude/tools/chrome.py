#!/usr/bin/env python3
"""chrome.py — which Chrome profile a session on Chrome's account can drive, and how."""

import argparse
import glob
import json
import os
import sqlite3
import subprocess
import sys
import time
from urllib.parse import quote, urlsplit

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import accounts  # noqa: E402
import chrome_sites  # noqa: E402
import sessions_window  # noqa: E402

USAGE = """  chrome.py for slate.com               the profile holding a site, its server, and the tools to load
  chrome.py for me+tag@example.com      the same, for the inbox receiving an address
  chrome.py address                     a new test address, and its inbox
  chrome.py account                     the account that drives my Chrome
  chrome.py profiles                    every profile holding the extension
  chrome.py profile "Work"              one profile, by label or directory
  chrome.py key "Work"                  whether one profile keeps its Playwright key; never prints it
  chrome.py logins "Work" slate.com     each account a profile saved for a site; never reads a password
  chrome.py show "Work" https://a.com/b the sessions' tab on that address, brought in front of me
  chrome.py turn "Work" https://a.com/b the same tab, shown in its window wherever I put it
  chrome.py check "Work"                why a session cannot reach a profile: each step of
                                        its connection in order, the first failing named,
                                        and what the session does next. It opens one blank
                                        tab in the window for sessions, then closes it

Any session, on any account, drives a profile through Microsoft's
Playwright Extension instead: chrome-servers.json's chrome-* servers, one per
profile. A session carries one only when launched with launch.py's --chrome.
Each connects with its profile's key, which the extension keeps
in its own local storage. browser-start.py reads it here, through key(),
the first time a session drives that profile.

Each line names a profile's directory, its label, its browser ID and the
Claude account its extension is signed into. The browser ID is the
deviceId that list_connected_browsers shows and select_browser takes.

`profile` refuses any profile the account driving my Chrome cannot reach,
and says why. Otherwise it adds the line that opens that profile's window,
which connects its extension. Everything is read from Chrome's own files,
and nothing is written."""

# Each profile's extension store is LevelDB, read here as LevelDB reads it: the
# .log record by record, each .ldb block by block. A block is Snappy compressed,
# and keeps each key as only what differs from the key before it, so
# bridgeDeviceId can sit on disk as viceId. A key's newest write wins.
CHROME = os.path.expanduser("~/Library/Application Support/Google/Chrome")
EXTENSION = "fcoeoabgfenejglbffodgkkbkcdhcgfn"
PLAYWRIGHT = sessions_window.EXTENSION
# Where the Playwright Extension keeps its key, in a profile's local storage.
KEY = f"_chrome-extension://{PLAYWRIGHT}\x00\x01auth-token".encode()
# A .log is written in blocks of this size.
LOG_BLOCK = 32768
# The last eight bytes of every finished .ldb.
TABLE_END = (0xdb4775248b80fb57).to_bytes(8, "little")
# Every new test address is this one with a plus tag: its mail lands in this one's inbox.
TEST_ADDRESS = "me@example.com"
# What opens a session's tab in my Chrome, as each chrome-* server of chrome-servers.json starts it.
DOOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chrome-new-window")
# The tab `check` opens, then closes. It carries background=true, so the door adds nothing.
CHECK_PAGE = "about:blank#chrome-check&background=true"
CLOSE = """
function run([pid, page]) {
  for (const w of Application(Number(pid)).windows()) {
    w.tabs().filter(t => t.url() === page).reverse().forEach(t => t.close());
  }
}
"""
# What a session does next, by the kind of fault `check` finds.
NEXT = {"": "Next: connect again.",
        "passing": "It passes. Next: connect again, once.",
        "tools": "Our tools' fault. Next: tell my behaviour lead, with the error above.",
        "hands": "Only my hands mend it. Next: ask me, naming the fault above.",
        "allow": "Next: ask me to press Allow there. Only now is that button on my screen."}
# What most work in a profile calls. A server's whole list costs a session over three times this.
TOOLS = ("tabs", "find", "click", "type", "run_code_unsafe", "take_screenshot", "close")


def varint(b: bytes, i: int) -> tuple:
    """The number packed at I, seven bits to a byte, and where it ends."""
    n = shift = 0
    while True:
        c, i = b[i], i + 1
        n |= (c & 0x7F) << shift
        if c < 0x80:
            return n, i
        shift += 7


def unsnappy(b: bytes) -> bytes:
    """A Snappy block, unpacked: runs of bytes, and copies of what came before."""
    i = varint(b, 0)[1]
    out = bytearray()
    while i < len(b):
        tag, i = b[i], i + 1
        if tag & 3 == 0:
            n = tag >> 2
            if n >= 60:
                n, i = int.from_bytes(b[i:i + n - 59], "little"), i + n - 59
            out += b[i:i + n + 1]
            i += n + 1
            continue
        if tag & 3 == 1:
            n, back, i = ((tag >> 2) & 7) + 4, ((tag >> 5) << 8) | b[i], i + 1
        else:
            width = 2 if tag & 3 == 2 else 4
            n, back, i = (tag >> 2) + 1, int.from_bytes(b[i:i + width], "little"), i + width
        # A copy longer than its distance back repeats itself.
        start = len(out) - back
        out += (out[start:start + n] * (n // back + 1))[:n]
    return bytes(out)


def block(data: bytes, handle: bytes) -> bytes:
    """The block HANDLE points at, by its offset and size, unpacked."""
    at, j = varint(handle, 0)
    size = varint(handle, j)[0]
    raw = data[at:at + size]
    return unsnappy(raw) if data[at + size] == 1 else raw


def entries(b: bytes):
    """Each key and value a block holds, each key rebuilt from the one before it."""
    end = len(b) - 4 - 4 * int.from_bytes(b[-4:], "little")
    i, key = 0, b""
    while i < end:
        shared, i = varint(b, i)
        own, i = varint(b, i)
        size, i = varint(b, i)
        key, i = key[:shared] + b[i:i + own], i + own
        yield key, b[i:i + size]
        i += size


def table(path: str):
    """Each write an .ldb holds: its key, number, kind and value."""
    with open(path, "rb") as f:
        data = f.read()
    if data[-8:] != TABLE_END:  # Chrome still writes it
        return
    footer = data[-48:]
    index = block(data, footer[varint(footer, varint(footer, 0)[1])[1]:])
    for _, handle in entries(index):
        for key, value in entries(block(data, handle)):
            stamp = int.from_bytes(key[-8:], "little")
            yield key[:-8], stamp >> 8, stamp & 0xFF, value


def log(path: str):
    """Each write a .log holds, as table() yields them."""
    with open(path, "rb") as f:
        data = f.read()
    i, record = 0, b""
    while i + 7 <= len(data):
        room = LOG_BLOCK - i % LOG_BLOCK
        size, kind = int.from_bytes(data[i + 4:i + 6], "little"), data[i + 6]
        if room < 7 or not kind:  # the rest of the block is padding
            i += room
            continue
        piece, i = data[i + 7:i + 7 + size], i + 7 + size
        if len(piece) < size:  # a record Chrome still writes
            return
        record = piece if kind in (1, 2) else record + piece
        if kind in (1, 4):
            yield from batch(record)


def batch(b: bytes):
    """Each write one .log record carries, numbered on from its first."""
    first, count, i = int.from_bytes(b[:8], "little"), int.from_bytes(b[8:12], "little"), 12
    for k in range(count):
        kind, i = b[i], i + 1
        n, i = varint(b, i)
        key, i = b[i:i + n], i + n
        value = b""
        if kind == 1:
            n, i = varint(b, i)
            value, i = b[i:i + n], i + n
        yield key, first + k, kind, value


def newest(store: str, wanted=None) -> dict:
    """Each key's newest write at STORE, (number, kind, value), or WANTED's alone."""
    out = {}
    for path in glob.glob(os.path.join(store, "*.ldb")) + glob.glob(os.path.join(store, "*.log")):
        try:
            writes = list((table if path.endswith(".ldb") else log)(path))
        except (OSError, ValueError, IndexError):  # gone since the glob, or damaged
            continue
        for key, number, kind, value in writes:
            if (wanted is None or key == wanted) and number > out.get(key, (-1,))[0]:
                out[key] = (number, kind, value)
    return out


def stored(store: str) -> dict:
    """What the extension keeps in STORE: each key's newest value, as JSON."""
    out = {}
    for key, (_, kind, value) in newest(store).items():
        if kind != 1:  # a delete
            continue
        try:
            out[key.decode()] = json.loads(value)
        except ValueError:
            continue
    return out


def key(directory: str) -> str:
    """The Playwright Extension's key in profile DIRECTORY, empty when it keeps none."""
    got = newest(os.path.join(CHROME, directory, "Local Storage", "leveldb"), KEY).get(KEY)
    if not got or got[1] != 1 or not got[2]:
        return ""
    value = got[2]
    # Chrome stores a local storage value with one byte first: 1 for Latin-1, 0 for UTF-16.
    return value[1:].decode("latin-1" if value[0] == 1 else "utf-16-le")


def logins(directory: str, site: str) -> list:
    """Each account profile DIRECTORY saved for SITE and its subdomains, never a password."""
    found = set()
    for name in ("Login Data", "Login Data For Account"):
        path = os.path.join(CHROME, directory, name)
        if not os.path.exists(path):
            continue
        # Chrome holds its list locked, so it is opened as a file nothing changes.
        db = sqlite3.connect(f"file:{quote(path)}?mode=ro&immutable=1", uri=True)
        try:
            rows = db.execute("SELECT origin_url, username_value FROM logins WHERE blacklisted_by_user = 0").fetchall()
        finally:
            db.close()
        for address, account in rows:
            host = (urlsplit(address).hostname or "").lower()
            if host == site or host.endswith("." + site):
                found.add(account or "(no name saved)")
    return sorted(found)


def profiles() -> list:
    """Every profile, in Chrome's order, with what its extension holds."""
    with open(os.path.join(CHROME, "Local State"), encoding="utf-8") as f:
        cache = json.load(f).get("profile", {}).get("info_cache", {})
    known = accounts.logins()
    rows = []
    for directory, info in cache.items():
        store = os.path.join(CHROME, directory, "Local Extension Settings", EXTENSION)
        held = os.path.isdir(store)
        kept = stored(store) if held else {}
        rows.append({"directory": directory,
                     "label": info.get("name", ""),
                     "extension": held,
                     "browser": str(kept.get("bridgeDeviceId", "")),
                     "account": known.get(str(kept.get("accountUuid", "")), ("", ""))[0]})
    return sorted(rows, key=lambda r: (r["directory"] != "Default", r["directory"]))


def found(what: str) -> str:
    """Each map row holding WHAT, a site or an email address, with what a session does next."""
    rows = chrome_sites.holding(what)
    if not rows:
        sys.exit(f"Refused: no row of {chrome_sites.LIST} holds {what}. "
                 "Ask me which Chrome profile holds it, then add its row.")
    said = []
    for row in rows:
        server = "chrome-" + row["directory"].lower().replace(" ", "-")
        inbox = f", {', '.join(row['receives'])}, at https://{row['hosts'][0]}" if row["receives"] else ""
        said.append(f"{row['name']}{inbox}: profile {row['directory']}, {row['label']}. Server {server}.\n"
                    f"Load: select:{','.join(f'mcp__{server}__browser_{t}' for t in TOOLS)}")
    return "\n".join(said)


def enabled(directory: str) -> bool:
    """Whether profile DIRECTORY holds the Playwright Extension, switched on."""
    if not os.path.isdir(os.path.join(CHROME, directory, "Extensions", PLAYWRIGHT)):
        return False
    for name in ("Secure Preferences", "Preferences"):
        try:
            with open(os.path.join(CHROME, directory, name), encoding="utf-8") as f:
                kept = json.load(f).get("extensions", {}).get("settings", {}).get(PLAYWRIGHT)
        except (OSError, ValueError):
            continue
        if kept:
            return not kept.get("disable_reasons") and kept.get("state") != 0
    return False


def checked(row: dict) -> tuple:
    """Each step a connection to ROW's profile takes, in order, until one fails: (lines, (its fault's kind, why))."""
    label, directory = row["label"], row["directory"]
    if not sessions_window.running():
        return ["1. Chrome open: no."],("passing", "Chrome is closed. Connecting again opens it.")
    lines = ["1. Chrome open: yes."]
    if sessions_window.ask(directory, "find") != "done":
        return lines + [f"2. {label}'s window for sessions: none."], (
            "passing", f"{label} has no window for sessions. Connecting again makes it.")
    lines.append(f"2. {label}'s window for sessions: there.")
    try:
        done = subprocess.run([DOOR, f"--profile-directory={directory}", CHECK_PAGE], capture_output=True, text=True,
                              timeout=30)
        said = (done.stderr.strip().splitlines() or [f"it ended with code {done.returncode}, saying nothing"])[-1]
    except (OSError, subprocess.TimeoutExpired) as e:
        done, said = None, str(e)
    if not done or done.returncode:
        return lines + ["3. A tab opened there: no."], (
            "tools", f"{os.path.basename(DOOR)}, our own program opening the tab, failed: {said}")
    subprocess.run(["osascript", "-l", "JavaScript", "-e", CLOSE, str(sessions_window.running()), CHECK_PAGE],
                   capture_output=True, check=False)
    lines.append("3. A tab opened there: yes, and closed again.")
    if not enabled(directory):
        return lines + ["4. The extension answers: no."], (
            "hands", f"{label} has no Playwright Extension switched on. Your hands add it, or switch it on.")
    if not key(directory):
        return lines + ["4. The extension answers: only once Allow is pressed."], (
            "allow", f"{label}'s extension keeps no key, so its page in the window for sessions shows Allow.")
    return lines + ["4. The extension answers: switched on, holding its key."], ("", "All is well. Connect again.")


def line(row: dict) -> str:
    account = f"account {row['account']}" if row["account"] else "no account"
    return f"{row['directory']:<11} {row['label']:<17} {row['browser'] or '-':<37} {account}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=USAGE,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("for").add_argument("what")
    sub.add_parser("address")
    sub.add_parser("account")
    sub.add_parser("profiles")
    one = sub.add_parser("profile")
    one.add_argument("name")
    has = sub.add_parser("key")
    has.add_argument("name")
    saved = sub.add_parser("logins")
    saved.add_argument("name")
    saved.add_argument("site")
    for name in ("show", "turn"):
        tab = sub.add_parser(name)
        tab.add_argument("name")
        tab.add_argument("address")
    sub.add_parser("check").add_argument("name")
    args = parser.parse_args()

    if args.cmd == "account":
        print(accounts.CHROME)
        return
    if args.cmd == "for":
        print(found(args.what))
        return
    if args.cmd == "address":
        # The clock makes each tag new, so no address waits on a list of those used.
        print(f"{TEST_ADDRESS.replace('@', time.strftime('+%m%d-%H%M%S@'))}\nIts inbox:\n{found(TEST_ADDRESS)}")
        return

    rows = profiles()
    if args.cmd in ("key", "logins", "show", "turn", "check"):
        wanted = args.name.strip().lower()
        row = next((r for r in rows if wanted in (r["directory"].lower(), r["label"].lower())), None)
        if not row:
            sys.exit(f"Refused: no Chrome profile is named {args.name}.")
        if args.cmd == "check":
            lines, (kind, why) = checked(row)
            print("\n".join([*lines, why, NEXT[kind]]))
            sys.exit(1 if kind else 0)
        if args.cmd in ("show", "turn"):
            got = sessions_window.ask(row["directory"], args.cmd, args.address)
            if got != "done":
                sys.exit(f"Refused: {got} on {args.address} for sessions in {row['label']}.")
            print(f"{row['label']}'s window for sessions shows {args.address}.")
            return
        if args.cmd == "logins":
            print("\n".join(logins(row["directory"], args.site.lower())) or f"{row['label']} saved none for {args.site}.")
            return
        if not key(row["directory"]):
            sys.exit(f"Refused: {row['label']} keeps no Playwright key. Add the Playwright Extension "
                     f"there, then press its icon once.")
        print(f"{row['label']} keeps its Playwright key.")
        return
    if args.cmd == "profiles":
        for row in rows:
            if row["extension"]:
                print(line(row))
        return

    wanted = args.name.strip().lower()
    row = next((r for r in rows if wanted in (r["directory"].lower(), r["label"].lower())), None)
    if not row:
        sys.exit(f"Refused: no Chrome profile is named {args.name}.")
    if not row["extension"]:
        sys.exit(f"Refused: {row['label']} has no Claude extension. Install it there first.")
    # A session reaches a profile only through an extension signed into its own Claude
    # account, and only lib/accounts.py's one account drives my Chrome.
    if row["account"] != accounts.CHROME:
        email = next((e for n, e in accounts.logins().values() if n == accounts.CHROME), f"account {accounts.CHROME}")
        held = f"account {row['account']}" if row["account"] else "no Claude account"
        sys.exit(f"Refused: {row['label']}'s extension is signed into {held}. "
                 f"Sign it into {email}'s Claude login.")
    print(line(row))
    print(f'open -na "Google Chrome" --args --profile-directory="{row["directory"]}"')


if __name__ == "__main__":
    main()
