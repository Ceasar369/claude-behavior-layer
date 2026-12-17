#!/usr/bin/env python3
"""outside.py — who the outside door lets in: its one-time codes, its passes and its switch."""
# The login is OAuth's: I make a one-time code on this Mac for one agent; the agent opens the door's login page
# and I type the code; the page hands it a grant (good once, a minute); it trades the grant for a pass (an hour)
# and a renewal (90 days).
# A code lives ten minutes, works once, and dies after five wrong tries. Only digests are kept, so the file opens
# nothing for whoever reads it. Shut, the switch refuses every pass.
# A client's id is its own redirect addresses, signed: registering stores nothing, so nobody fills the file from outside.

import base64
import contextlib
import fcntl
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
import urllib.parse

import door

KEPT = os.path.join(door.STATE, "outside.json")
SHUT = os.path.join(door.STATE, "outside-shut")
AGENTS = ("chatgpt", "muse", "grok")
# Where a login may send its grant: each agent's own sites, and no other.
HOMES = ("chatgpt.com", "openai.com", "muse.ai", "meta.ai", "meta.com", "grok.com")
CODE_LIFE, TRIES, GRANT_LIFE, PASS_LIFE, RENEWAL_LIFE = 600, 5, 60, 3600, 90 * 86400
# No 0, 1, I, L or O: a code is read on one screen, and typed on another.
LETTERS = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
ONE = threading.Lock()


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


@contextlib.contextmanager
def kept():
    """The file's content, locked, and written back as changed. Read by me alone."""
    os.makedirs(door.STATE, exist_ok=True)
    with ONE, open(os.open(KEPT, os.O_RDWR | os.O_CREAT, 0o600), "r+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        text = f.read()
        held = json.loads(text) if text else {}
        held.setdefault("key", secrets.token_hex(32))
        for name in ("grants", "passes", "renewals"):
            held[name] = {k: v for k, v in held.get(name, {}).items() if v["until"] > time.time()}
        yield held
        now = json.dumps(held)
        if now != text:
            f.seek(0)
            f.truncate()
            f.write(now)


# ---- the switch -----------------------------------------------------------------------

def shut() -> bool:
    return os.path.exists(SHUT)


def switch(on: bool) -> None:
    if on:
        with contextlib.suppress(FileNotFoundError):
            os.remove(SHUT)
    else:
        os.makedirs(door.STATE, exist_ok=True)
        open(SHUT, "w").close()


def forget(agent: str = "") -> None:
    """End one agent's logins, or every agent's."""
    with kept() as held:
        for name in ("grants", "passes", "renewals"):
            held[name] = {k: v for k, v in held[name].items() if agent and v["agent"] != agent}
        held.pop("code", None)


# ---- the login ------------------------------------------------------------------------

def make_code(agent: str) -> str:
    """A fresh one-time code for one agent. It replaces any code before it."""
    code = "".join(secrets.choice(LETTERS) for _ in range(10))
    with kept() as held:
        held["code"] = {"is": digest(code), "agent": agent, "until": time.time() + CODE_LIFE, "tries": TRIES}
    return code


def home(address: str) -> bool:
    """Whether a redirect address is one of the agents' own sites, over https."""
    try:
        u = urllib.parse.urlsplit(address)
        port = u.port
    except ValueError:
        return False
    host = (u.hostname or "").lower()
    return (u.scheme == "https" and port in (None, 443) and not u.username and not u.fragment
            and any(host == h or host.endswith("." + h) for h in HOMES))


def signed(body: str) -> str:
    with kept() as held:
        return hmac.new(held["key"].encode(), body.encode(), hashlib.sha256).hexdigest()


def register(addresses) -> str:
    """A client's id for its redirect addresses, or "" when one is refused."""
    if not (isinstance(addresses, list) and 0 < len(addresses) <= 10
            and all(isinstance(a, str) and len(a) < 500 and home(a) for a in addresses)):
        return ""
    body = base64.urlsafe_b64encode(json.dumps(addresses).encode()).decode().rstrip("=")
    return f"{body}.{signed(body)}"


def client(cid: str) -> list:
    """The redirect addresses a client's id holds, or [] for an id the door never signed."""
    body, _, mark = cid.partition(".")
    if not mark.isascii() or not hmac.compare_digest(mark, signed(body)):
        return []
    return json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))


def grant(code: str, cid: str, address: str, challenge: str) -> str:
    """The grant a right code buys, once, or "". A wrong one costs a try."""
    said = digest("".join(code.upper().split()).replace("-", ""))
    with kept() as held:
        c = held.get("code")
        if not c or c["until"] < time.time():
            held.pop("code", None)
            return ""
        if not hmac.compare_digest(said, c["is"]):
            c["tries"] -= 1
            if c["tries"] <= 0:
                held.pop("code")
            return ""
        held.pop("code")
        got = secrets.token_urlsafe(32)
        held["grants"][digest(got)] = {"agent": c["agent"], "client": digest(cid), "address": address,
                                       "challenge": challenge, "until": time.time() + GRANT_LIFE}
        return got


def new_pass(held: dict, agent: str) -> str:
    got = secrets.token_urlsafe(32)
    held["passes"][digest(got)] = {"agent": agent, "until": time.time() + PASS_LIFE}
    return got


def trade(got: str, cid: str, address: str, verifier: str) -> tuple:
    """A grant traded for (pass, renewal), by the client it was made for, or ("", "")."""
    proof = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    with kept() as held:
        g = held["grants"].pop(digest(got), None)
        if not g or g["client"] != digest(cid) or g["address"] != address or not hmac.compare_digest(
                proof, g["challenge"]):
            return "", ""
        renewal = secrets.token_urlsafe(32)
        held["renewals"][digest(renewal)] = {"agent": g["agent"], "client": g["client"],
                                             "until": time.time() + RENEWAL_LIFE}
        return new_pass(held, g["agent"]), renewal


def renew(renewal: str, cid: str) -> str:
    """A fresh pass for a renewal, by its own client, or ""."""
    with kept() as held:
        r = held["renewals"].get(digest(renewal))
        return new_pass(held, r["agent"]) if r and r["client"] == digest(cid) else ""


def who(bearer: str) -> str:
    """The agent a pass belongs to, or ""."""
    with kept() as held:
        return held["passes"].get(digest(bearer), {}).get("agent", "") if bearer else ""


def let_in() -> list:
    """Each agent holding a login."""
    with kept() as held:
        return sorted({r["agent"] for r in held["renewals"].values()})
