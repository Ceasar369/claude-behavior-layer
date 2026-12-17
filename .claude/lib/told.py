#!/usr/bin/env python3
"""told.py — a turn's end, told by Claude Code's own stop moment and the turn's last line."""
# Claude Code closes each turn with one turn_duration record, once every stop hook let the turn end.
# A turn a hook held carries none: the session answers again. The closed turn's last line says which finish it is.
# Nothing still running on the machine is read here: a server, agent or command left up never hides a report
# from the session above it.

import transcripts


def finish_of(path: str, since: str = "") -> dict | None:
    """The finish the closed turn of the session writing this transcript tells, as finish.found() shapes one."""
    # None while a turn runs, held turns among them, and when its last words are no newer than `since`.
    import finish  # finish reads this file, so it loads here, at the call
    if transcripts.closed_at(path) is None:
        return None
    said, at, move = transcripts.last_said(path)
    if not said or transcripts.stamp(at) <= since:
        return None
    kind = "done" if finish.DONE.search(move) else "waits" if finish.WAIT.search(move) else "asking"
    return finish.found(kind, transcripts.stamp(at), move=move)


def reaches(f: dict) -> bool:
    """Whether a told finish speaks to somebody: a report, a Wait naming a session, or a Ruling, Action or Answer."""
    # A Wait naming nobody waits on the session's own work, and a turn with no such move is a note on work
    # still running: neither is told while that work runs.
    import follow
    import wake
    move = f.get("move") or ""
    return (f["kind"] == "done" or bool(wake.ASKS.match(move))
            or f["kind"] == "waits" and bool(follow.sessions(move)))
