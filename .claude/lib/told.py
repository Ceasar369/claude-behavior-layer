#!/usr/bin/env python3
"""told.py — a turn's end, told by Claude Code's own stop moment and the turn's last line.

Claude Code closes each turn with one record in the session's transcript,
its turn_duration, written at its stop moment, once every stop hook let
the turn end. A turn a hook held carries none: the session answers again.
The closed turn's last line then says which finish it is, as
lib/finish.py words them.

Nothing still running on the machine is read here. A server, an agent or
a command a session left up never hides its report from the session
above it:

    15:11:23  session 22 ends its turn on "Wait: session 20, my team's
              lead, checks B2.", its two servers still up
    15:11:23  finish_of() reads done, and session 20's wait wakes

lib/finish.py's read() asks here first, and tells what reaches(): a
report, a Wait naming a session, or an ask of me.

Imported, never run.
"""

import transcripts


def finish_of(path: str, since: str = "") -> dict | None:
    """The finish the closed turn of the session writing this transcript
    tells, as lib/finish.py's found() shapes one: done, asking or waits,
    with when its last words were written, and its move.

    None while a turn runs, held turns among them, and when its last
    words are no newer than the bookmark `since`: nothing new is told.
    """
    import finish  # finish reads this file, so it loads here, at the call
    if transcripts.closed_at(path) is None:
        return None
    said, at, move = transcripts.last_said(path)
    if not said or transcripts.stamp(at) <= since:
        return None
    kind = "done" if finish.DONE.search(move) else "waits" if finish.WAIT.search(move) else "asking"
    return finish.found(kind, transcripts.stamp(at), move=move)


def reaches(f: dict) -> bool:
    """Whether a told finish speaks to somebody: a report, a Wait naming a
    session, or a Ruling, an Action or an Answer. A Wait naming nobody
    waits on the session's own work, and a turn with no such move is a
    note on work still running: neither is told while that work runs."""
    import follow
    import wake
    move = f.get("move") or ""
    return (f["kind"] == "done" or bool(wake.ASKS.match(move))
            or f["kind"] == "waits" and bool(follow.sessions(move)))
