"""ties.py — which session launched a session, kept by session id, so a reused number never inherits a launch."""
# A launched session's record keeps its launcher under KEY: {"seat": "04", "session": "<its session id>"}.
# Numbers are reused, so a new, unrelated session taking an old launcher's number must not inherit its launches.
# launcher() reads the tie through follow.same(): it holds while that session, or its handover's successor,
# holds the seat, and follows the session to a number it moved to. A fresh claim of the seat holds no tie.
# Only this module reads or writes KEY; tools/ties-test.py refuses any other file naming it.

# A tie also keeps "with_me": whether that launch opened a session to work with me, and "draws": whether to draw a
# prototype for its launcher.

import os
import re

import follow
import transcripts

KEY = "launched_by"

# The rows of System's chart whose work is done with me.
WITH_ME = ("Thinking with me", "Advising me", "A second opinion", "A prototype session")
# A first message opening work with me: "Think my recipes through with me", "through /4-prototype",
# "Run /thinker-almanac first", "Done when: I agree your wave".
MESSAGE = re.compile(r"^(?:think|research|discuss|prototype|rework|work)\b[^.]*\bwith me\b|\bthrough with me\b"
                     r"|(?:^|\b(?:through|run|by)\s+(?:the\s+skill\s+)?)[`/]+(?:2-clarify|3-thinker|4-prototype|thinker-[a-z-]+)"
                     r"|\bI agree (?:your|the|its) wave\b", re.I)


def for_me(message: str, work: str = "", purpose: str = "") -> bool:
    """Whether a launch opens a session to work with me, by its first message, its chart row and its --for."""
    return purpose == "me" or not purpose and (work in WITH_ME or bool(MESSAGE.search(message.strip())))


def tie(seat: str, held: dict, with_me: bool = False, draws: bool | None = None) -> dict:
    """The record fields tying a launch to the session holding SEAT now; {} when none holds it."""
    sid = (held.get(seat) or {}).get("session_id", "")
    said = {} if draws is None else {"draws": draws}
    return {KEY: {"seat": seat, "session": sid, "with_me": with_me, **said}} if seat and sid else {}


def with_me(nn: str, held: dict) -> bool:
    """Whether session NN was launched to work with me; one launched before its tie said so reads its first message."""
    rec = held.get(nn) or {}
    got = rec.get(KEY) or {}
    if "with_me" in got:
        return bool(got["with_me"])
    # A successor's own first message only takes the seat: the work's sits in the seat's oldest conversation.
    import launch  # launch imports this
    for path in [*transcripts.handed(nn), transcripts.of(rec)]:
        said = next((m for d in transcripts.records(path) if (m := transcripts.mine(d))), "") \
            if os.path.isfile(path) else ""
        if said and not launch.TAKES_SEAT.match(said):
            return for_me(said)
    return False


def draws(nn: str, held: dict) -> bool | None:
    """Whether session NN was launched to draw a prototype; None when its tie does not say."""
    return ((held.get(nn) or {}).get(KEY) or {}).get("draws")


def kept(rec: dict | None) -> dict:
    """The tie a record holds, as fields to carry into that session's next record."""
    got = (rec or {}).get(KEY)
    return {KEY: got} if isinstance(got, dict) and got.get("session") else {}


def launcher(nn: str, held: dict) -> str:
    """The seat now holding the session that launched session NN; "" once it ended."""
    got = (held.get(nn) or {}).get(KEY) or {}
    seat, sid = got.get("seat", ""), got.get("session", "")
    if not sid:
        return ""
    if seat in held and follow.same({"session": sid}, held[seat], seat):
        return seat
    return next((n for n, r in held.items() if r.get("session_id") == sid), "")
