"""in_line.py — which sessions' own commands only wait their turn in this Mac's one line for heavy work."""
# code/checks/test-limit.ts keeps the line: each run waiting holds one file in LINE, named by when it asked, then its
# process. A rank opens the name of one that goes first: "0-" a push's proof, "1-" a team's run. It goes as its turn
# starts. A tool's test file takes its own turn instead, one at a time, and keeps no place: tools/tool-tests.py.

import os
import re

import ports
import registry
import transcripts
import wake

PLACE = re.compile(r"(?:\d-)?(\d+)-(\d+)")

# Each session's answer as a page last drew it, by number, as awaited.LAST keeps its own.
LAST: dict = {}


def folder() -> str:
    import page  # page loads this module, so it is named at the first ask
    return os.path.join(os.path.dirname(page.tool("tests-page").place("LIMIT_LOG")), "queue")


def line() -> tuple:
    """Each process waiting in the line and when it asked, first come first."""
    return tuple((int(m[2]), int(m[1]) // 1000) for name in sorted(registry.listing(folder()))
                 if (m := PLACE.fullmatch(name)))


def above(procs: dict, pid: int) -> list:
    """A process, then each one over it, nearest first."""
    out = []
    while pid > 1 and pid in procs and pid not in out:
        out.append(pid)
        pid = procs[pid][0]
    return out


def commands(mine: dict, pid: int, procs: dict) -> set:
    """Each command session MINE, process PID, runs itself now, its wait on sessions aside."""
    # Another company's AI marks none of its children: what waits in the line is all it tells.
    return set() if mine.get("ai") else {p for p, (parent, said) in procs.items()
                                         if parent == pid and wake.TOOL in said and "transcript.py wait" not in said}


def held_up(rec, mine: dict) -> bool:
    """Whether a session does nothing itself: its turn over with no agent at work, or stopped on a command alone."""
    if wake.over(rec, mine):
        path = transcripts.of(mine)
        return not any(c["tool"] == "agent" for c in transcripts.thread(path).running(wake.started(rec))) if path else True
    if mine.get("ai"):
        return True  # it writes a command down only once it ended
    return registry.of_tail(mine.get("transcript", ""), unanswered) == {"Bash"}


def unanswered(records: list) -> set:
    """The name of each tool called in a transcript's records with no answer yet."""
    asked, answered = {}, set()
    for d in records:
        content = (d.get("message") or {}).get("content")
        for b in content if isinstance(content, list) else []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                asked[b.get("id")] = b.get("name")
            elif b.get("type") == "tool_result":
                answered.add(b.get("tool_use_id"))
    return {name for uid, name in asked.items() if uid not in answered}


def waits(rec, mine: dict) -> dict:
    """What a session waits for when all its own commands wait their turn: {"before", "at", "tops"}, else {}."""
    # `before` counts the runs ahead of it, None for a tool's test file, whose turn keeps no order.
    import page
    pid, tab = int((rec or {}).get("pid") or 0), page.tool("tests-page")
    if not pid:
        return {}
    procs = wake.shared("line's processes", lambda: {p: (parent, said) for p, parent, said in wake.table()})
    places = [(at, over) for at, over in enumerate(wake.shared("line", lambda: [
        (asked, above(procs, p)) for p, asked in line() if p in procs])) if pid in over[1]]
    turns = [p for p, (_, said) in procs.items() if tab.what(said) == "tools" and pid in above(procs, p)
             and not any(parent == p for parent, _ in procs.values())]
    if not places and not turns or not held_up(rec, mine):
        return {}
    chains = [over for _, (_, over) in places] + [above(procs, p) for p in turns]
    tops = {chain[chain.index(pid) - 1] for chain in chains}
    # A run of its own in its turn, under it or detached, or any other command of its, is work.
    started = set().union(*map(set, chains))
    if (pid in wake.detached(procs) or commands(mine, pid, procs) - tops
            or any(tab.what(said) and p not in started and pid in above(procs, p) for p, (_, said) in procs.items())):
        return {}
    if places:
        before, (asked, _) = places[0]
        return {"before": before, "at": asked, "tops": tops}
    began = ports.started(turns)
    return {"before": None, "at": min((tab.utc(at) for at in began.values()), default=0), "tops": tops}


def of(nn: str) -> dict:
    """What session NN waits its turn for, as a page last read it."""
    return LAST.get(nn, {})
