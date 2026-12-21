"""awaited.py — which other sessions a session whose turn is over waits on."""

import re

import registry
import transcripts
import wake

# A session's title, as 08-apply-flow-groups, its number caught.
TITLE = re.compile(r"(?<![\w-])(\d{2})-[a-z]", re.I)

# Each session's answer as a page last drew it, by number: a page naming them redraws as one changes.
LAST: dict = {}


def number(mine: dict) -> str:
    return mine.get("number") or mine.get("title", "")[:2]


def move(mine: dict) -> str:
    """A session's last move; another company's AI leaves its words in its folder, not in its transcript."""
    if not mine.get("ai"):
        return transcripts.last_said(mine.get("transcript", ""))[2]
    said = transcripts.last_kept(number(mine))
    return transcripts.move("\n".join(said[0][2])) if said else ""


def asks(mine: dict) -> bool:
    """Whether a session's last move waits on me."""
    import finish  # finish's own imports reach page, which loads this module
    said = move(mine)
    # Another company's AI handing in its work waits on the session that launched it.
    return wake.asks(said) and not (mine.get("ai") and finish.DONE.search(said))


def calls(rec, mine: dict) -> list:
    return transcripts.thread(mine.get("transcript", "")).running(wake.started(rec))


def works(rec, mine: dict) -> bool:
    """Whether work of its own still runs once its turn is over, asking me nothing: a wait on sessions is none."""
    if not rec or not wake.over(rec, mine) or asks(mine):
        return False
    return any(c.get("waits") is None for c in calls(rec, mine)) or wake.testing(rec)


def sessions(rec, mine: dict) -> list:
    """Each running session a session waits on, its turn over, in order; none while a question of its own waits on me."""
    if not rec or not wake.over(rec, mine) or asks(mine):
        return []
    import finish  # each of these reaches page, which loads this module
    import follow
    import successor
    import ties
    import waves
    nn, said = number(mine), move(mine)
    held, live = registry.entries(), registry.claude_records()
    runs = lambda found: sorted({n for n in found if n != nn and (held.get(n) or {}).get("session_id") in live})
    driver = wake.shared("drivers", successor.driven_all).get(nn, "")
    wave, _, head, _ = waves.newest(nn)
    if wave and not head.get("sent") and not driver:
        return []
    waits = [c["waits"] for c in calls(rec, mine) if c.get("waits") is not None]
    named = follow.sessions(said) + TITLE.findall(said) if finish.WAIT.match(said) else []
    if found := runs(named + [n for w in waits for n in w]):
        return found
    if [] in waits or wake.armed(int(rec.get("pid") or 0)):
        # One asking me is mine to answer, so its seat waits on the others first.
        seat = runs(successor.watching(nn, held))
        return [n for n in seat if not asks(held[n])] or seat
    if mine.get("ai"):
        return runs([ties.launcher(nn, held)])
    # A Wait naming nobody reaches its driver.
    return runs([driver]) if finish.WAIT.match(said) else []


def of(nn: str) -> list:
    """The sessions session NN waits on, as a page last read them."""
    return LAST.get(nn, [])


def drawn() -> tuple:
    """Every session's answer as last read, for a page that names them."""
    return tuple((nn, tuple(found)) for nn, found in sorted(LAST.items()) if found)
