#!/usr/bin/env python3
"""agent-grant.py — refuses an agent never granted: to a plan's mission, a brief, a build, or any other session."""

# Agents launched unasked or unpriced cost dollars in minutes, so every one needs a grant or my word.

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import missions  # noqa: E402
import models  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import transcripts  # noqa: E402

# The first message of a session launched from a brief, naming the brief's file or folder.
BRIEF = re.compile(r"Read `?(\.claude/state/sessions/\d{2}/[^\s`]+?)/?`? whole")
# A session building through 5-coder: its Skill call, or my typed command.
CODER = re.compile(r'"skill":\s*"5-coder"|<command-name>/5-coder</command-name>')

GRANT = re.compile(r"^[-*\s]*Agents granted: (\d+) ([\w-]+) at once, on (\w+)\.?\s*$", re.M | re.I)
LINE = "Agents granted: <how many> <agent type> at once, on <model>."
DRAWS = re.compile(r"\b(redraw|recheck)", re.I)
# A background agent's launch answers its call at once; it ends at its task-notification.
BACKGROUND = "agent launched successfully"
# The most agents a whole team runs at once, as .claude/rules/thinking.md rules.
TEAM_CAP = 6
# What a session held to no grant runs at once, unless my latest message names agents.
ALONE = 1
# A build's standing grant: how many agents at once, on which model family.
BUILD, BUILD_MODEL = 3, "sonnet"
BUILD_FULL = ("Refused: session {nn}'s build already runs {n} agents on Sonnet, its standing grant. "
              "Wait for one to end, then call again.")
NAMES_AGENTS = re.compile(r"(?<!\bno )(?<!\bnot )(?<!\bnever )\b(?:sub)?agents?\b", re.I)
UNPRICED = ("Refused: session {nn} already runs an agent, and no grant lets it run more. "
            "A second needs my latest message to name agents, or my yes to your Ruling pricing them: "
            "how many agents, on which model, and their cost.")


def family(model: str) -> str:
    """A model's family, sonnet for claude-sonnet-5-5 or Sonnet, or "" when the catalog knows neither."""
    return models.family((model or "").lower())


def grants(text: str) -> dict:
    """Each kind a mission file grants: (type, model family) to how many at once."""
    return {(t.lower(), family(m)): int(n) for n, t, m in GRANT.findall(text) if family(m)}


def kind(call: dict) -> tuple:
    """An Agent call's (type, model family): its own model, else its agent file's."""
    kind_ = str(call.get("subagent_type") or "general-purpose")
    model = str(call.get("model") or "")
    if not model:
        try:
            with open(os.path.join(hook.ROOT, ".claude", "agents", f"{kind_}.md")) as f:
                head = f.read(2000)
        except OSError:
            head = ""
        said = re.search(r"^model:\s*(\S+)", head, re.M)
        model = said.group(1) if said else ""
    return kind_.lower(), family(model)


def running(path: str, me: str) -> list:
    """Each other Agent call still running in this transcript, as its (type, model family)."""
    calls = {}
    try:
        with open(path, "rb") as f:
            lines = f.readlines()
    except OSError:
        return []
    for line in lines:
        if b'"Agent"' not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        for b in content(d):
            if b.get("type") == "tool_use" and b.get("name") == "Agent" and b.get("id") != me:
                calls[b["id"]] = kind(b.get("input") or {})
    ended = set()
    for line in lines:
        if not any(i.encode() in line for i in calls):
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        for b in content(d):
            if b.get("type") == "tool_result" and b.get("tool_use_id") in calls \
                    and (b.get("is_error") or BACKGROUND not in json.dumps(b.get("content"))):
                ended.add(b["tool_use_id"])
        ended.update(i for i in transcripts.TOLD.findall(json.dumps(d)) if i in calls)
    return [k for i, k in calls.items() if i not in ended]


def content(d: dict) -> list:
    """A transcript line's content blocks, or none."""
    c = (d.get("message") or {}).get("content") if isinstance(d, dict) else None
    return [b for b in c if isinstance(b, dict)] if isinstance(c, list) else []


def read(path: str) -> str:
    """A file's text, its path from the project's root, or "" when unread."""
    try:
        with open(os.path.join(registry.ROOT, path)) as f:
            return f.read()
    except OSError:
        return ""


def brief_text(path: str) -> str:
    """A brief's own text: a file's, or a folder's documents, 00-read-me.md first, never sources/."""
    if os.path.isfile(os.path.join(registry.ROOT, path)):
        return read(path)
    try:
        names = sorted(n for n in os.listdir(os.path.join(registry.ROOT, path)) if n.endswith(".md"))
    except OSError:
        return ""
    return "\n".join(read(os.path.join(path, n)) for n in names)


def builds(path: str) -> bool:
    """Whether the transcript at PATH ran 5-coder: a session building."""
    try:
        with open(path, "rb") as f:
            return any(b"5-coder" in line and CODER.search(line.decode("utf-8", "replace")) for line in f)
    except OSError:
        return False


def helpers(mm: str, held: dict) -> list:
    """Each session seat MM launched --for help and drives, still held."""
    import successor  # loaded only for a session on no plan
    return successor.launched(mm, held, ("help",))


def team(nn: str, held: dict, owned: dict) -> tuple:
    """Session NN's team as (its lead, its running sessions, lead first), or ("", [])."""
    # A session on no plan and its helpers are a team of their own, led by it.
    lead = nn if plans.plan(nn).get("stages") else (owned.get(nn) or ("",))[0]
    live = registry.claude_records()
    if lead:
        seats = [lead] + sorted(n for n, (by, _) in owned.items() if by == lead)
    else:
        lead = next((mm for mm in held if mm != nn and nn in helpers(mm, held)), nn)
        seats = helpers(lead, held)
        if not seats:
            return "", []
        seats = [lead] + seats
    return lead, [n for n in seats if n == nn or (n in held and registry.pid_of(held[n], live))]


def team_running(nn: str, held: dict, owned: dict, event: dict) -> tuple:
    """Session NN's team lead, and how many other agents its team runs now; ("", 0) on no team."""
    lead, seats = team(nn, held, owned)
    me = str(event.get("tool_use_id") or "")
    return lead, sum(len(running(str(event.get("transcript_path") or "") if n == nn
                                 else str(held[n].get("transcript") or ""), me)) for n in seats)


def holder(nn: str, held: dict, owners: dict) -> tuple:
    """What holds session NN to a grant: (its name, its grants, where a line goes, a redraw), or ()."""
    owned = owners.get(nn)
    if owned:
        lead, k = owned
        file = missions.mission_file(lead, k)
        return (f"mission {k}", grants(read(file) if file else ""),
                f"its `## Your folder`, in {file or f'mission {k} of session {lead}'}",
                bool(DRAWS.search(f"{k} {plans.mission(lead, k).get('name', '')}")))
    said = BRIEF.search(missions.first_ask(nn, held))
    granted = grants(brief_text(said.group(1))) if said else {}
    if not granted:
        return ()
    path = said.group(1)
    if os.path.isfile(os.path.join(registry.ROOT, path)):
        return f"the brief {path}", granted, f"its {path}", False
    return f"the brief {path}/", granted, f"its {path}/00-read-me.md", False


def verdict(event: dict) -> str:
    """The refusal for this Agent call, or "" when it passes."""
    held = registry.entries()
    nn = registry.number_of(str(event.get("session_id") or ""), held)
    if not nn:
        return ""
    owners = plans.owners(held)
    held_to = holder(nn, held, owners)
    said = granted_verdict(event, held_to)
    if said:
        return said
    lead, now = team_running(nn, held, owners, event)
    if lead and now >= TEAM_CAP:
        who = f"team {lead}'s sessions" if plans.plan(lead).get("stages") else f"session {lead} and its helpers"
        return (f"Refused: {who} run {now} agents at once, and a team runs {TEAM_CAP} at most. "
                f"Wait for one of the team's agents to end, then call again.")
    if held_to:
        return ""
    if builds(str(event.get("transcript_path") or "")):
        return build_verdict(nn, event)
    return alone_verdict(nn, event)


def build_verdict(nn: str, event: dict) -> str:
    """The refusal for a build's Agent call past its standing grant of BUILD on Sonnet, or ""."""
    want = kind(event.get("tool_input") or {})
    if want[1] != BUILD_MODEL:
        return alone_verdict(nn, event)
    now = sum(1 for r in running(str(event.get("transcript_path") or ""), str(event.get("tool_use_id") or ""))
              if r[1] == BUILD_MODEL)
    if now < BUILD:
        return ""
    return alone_verdict(nn, event) and BUILD_FULL.format(nn=nn, n=now)


def alone_verdict(nn: str, event: dict) -> str:
    """The refusal for a session held to no grant calling a second agent at once, or ""."""
    import yes
    path = str(event.get("transcript_path") or "")
    now = len(running(path, str(event.get("tool_use_id") or "")))
    if now < ALONE:
        return ""
    said = yes.said(transcripts.back(path, yes.said)) if path else []
    return "" if said and NAMES_AGENTS.search(said[-1]) else UNPRICED.format(nn=nn)


def granted_verdict(event: dict, held_to: tuple) -> str:
    """The refusal a session's own grant gives this Agent call, or "" when it passes."""
    if not held_to:
        return ""
    who, granted, where, draws = held_to
    if draws:
        return (f"Refused: {who} is a redraw or recheck mission. It draws itself, on Sonnet, "
                f"with no agent, as its mission rules.")
    call = event.get("tool_input") or {}
    want = kind(call)
    name = f"{call.get('subagent_type') or 'general-purpose'} on {want[1] or 'no named model'}"
    if not granted:
        return (f"Refused: {who} grants no agent. A mission names each agent it grants, "
                f"one line per kind, in {where}: \"{LINE}\" Your lead writes it.")
    if want not in granted:
        allowed = "; ".join(f"{n} {t} on {f}" for (t, f), n in granted.items())
        return (f"Refused: {who} grants no {name}. It grants: {allowed}, at once. "
                f"Name a granted agent type and its model, or ask for a line in {where}.")
    now = sum(1 for r in running(str(event.get("transcript_path") or ""),
                                 str(event.get("tool_use_id") or "")) if r == want)
    if now >= granted[want]:
        return (f"Refused: {who} grants {granted[want]} {name} at once, and {now} run now. "
                f"Wait for one to end, then call again.")
    return ""


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(event, dict) or event.get("tool_name") != "Agent":
        return
    said = verdict(event)
    if said:
        hook.answering = "PreToolUse"
        hook.done(said)


if __name__ == "__main__":
    main()
