#!/usr/bin/env python3
"""context.py — how full each session's context is, and System's handover threshold."""
# A context is the transcript's last usage over its model's window, as the status line's ctx: reads it.
# An answer calling the advisor adds every pass to its usage; its iterations list each pass, and only the last counts.
# A <synthetic> record carries no usage and is skipped.
# Right after /compact the status line reads 0, so a compact boundary newer than every usage counts its postTokens.
# The transcript is read from its end, as far back as a question needs.
# A seat's one number does both jobs: told to end its turn, and handed over; a second one at 98% was never told.

import json
import math
import os

import models
import registry
import transcripts

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FILE = os.path.join(ROOT, ".claude", "state", "context", "threshold.json")
# Stand-in: 70, until I set the threshold on System.
FALLBACK = 70
# A driven seat's, whatever System holds above it: past half, each step costs double. lib/successor.py's limit() picks.
DRIVEN = 50

CHUNK = 262_144

# Each question's answer, kept while its transcript's size and time hold.
KEPT: dict = {}


def share(tokens: int, model: str) -> int:
    """Tokens over the model's window, in whole percent, held to 0 to 100."""
    # A half rounds up, as Claude Code rounds it.
    return min(100, max(0, math.floor(tokens * 100 / models.window(model) + 0.5)))


def point(line: bytes):
    """One record's usage, as (tokens, model, when), or None; a compact boundary carries no model."""
    if b'"usage"' not in line and b'"compact_boundary"' not in line:
        return None
    try:
        d = json.loads(line)
    except ValueError:
        return None
    if not isinstance(d, dict):
        return None
    at = transcripts.moment(d)
    when = int(at.timestamp()) if at else 0
    if d.get("type") == "system" and d.get("subtype") == "compact_boundary":
        post = (d.get("compactMetadata") or {}).get("postTokens")
        return (int(post), "", when) if isinstance(post, int) else None
    message = d.get("message") if d.get("type") == "assistant" else None
    usage = message.get("usage") if isinstance(message, dict) else None
    if not isinstance(usage, dict) or message.get("model") == "<synthetic>":
        return None
    passes = [p for p in usage.get("iterations") or () if isinstance(p, dict)
              and p.get("type") == "message"]
    last = passes[-1] if passes else usage
    tokens = sum(last.get(k) or 0 for k in
                 ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return tokens, message.get("model") or "", when


def points(path: str):
    """Every usage in a transcript, newest first."""
    try:
        f = open(path, "rb")
    except OSError:
        return
    with f:
        end = f.seek(0, os.SEEK_END)
        cut = b""
        while end > 0:
            start = max(0, end - CHUNK)
            f.seek(start)
            lines = (f.read(end - start) + cut).split(b"\n")
            # A chunk starts mid-line, so its first piece joins the chunk before it.
            cut = lines.pop(0) if start else b""
            end = start
            for line in reversed(lines):
                if got := point(line):
                    yield got


def kept(path: str, question, answer):
    """A question about a transcript, answered once while it stands still."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    mark = (st.st_size, st.st_mtime_ns)
    if (got := KEPT.get((path, question))) and got[0] == mark:
        return got[1]
    found = answer()
    KEPT[(path, question)] = (mark, found)
    return found


def last(path: str):
    """The transcript's context now, as (tokens, model), or None before its first answer."""
    # A compact boundary's tokens take the model of the answer before it.
    def answer():
        tokens = None
        for got, model, _ in points(path):
            tokens = got if tokens is None else tokens
            if model:
                return tokens, model
        return None if tokens is None else (tokens, "")
    return kept(path, "last", answer)


def percent(record: dict, running: dict):
    """A registered session's context, in whole percent, or None; `running` is registry.claude_records()."""
    if record.get("session_id") not in running:
        return None
    got = last(record.get("transcript", ""))
    return share(*got) if got else None


def crossed(path: str, limit: int) -> int:
    """When the transcript's context last rose to `limit` percent, in epoch seconds; 0 under it."""
    def answer():
        got, at = last(path), 0
        for tokens, _, when in points(path) if got else ():
            if share(tokens, got[1]) < limit:
                break
            at = when
        return at
    return kept(path, ("crossed", limit), answer) or 0


def threshold() -> int:
    """The context percent past which a session is told to end its turn and handed over; FALLBACK until set."""
    try:
        with open(FILE) as f:
            got = json.load(f).get("threshold")
    except (OSError, ValueError, AttributeError):
        return FALLBACK
    return got if isinstance(got, int) and 1 <= got <= 99 else FALLBACK


def save(text: str) -> None:
    """Set the threshold. Anything but a whole percent, 1 to 99, is ignored."""
    s = str(text).strip()
    if s.isdigit() and 1 <= int(s) <= 99:
        registry.write_whole(FILE, json.dumps({"threshold": int(s)}) + "\n")
