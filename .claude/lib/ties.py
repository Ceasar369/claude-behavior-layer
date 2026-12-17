"""ties.py — which session launched a session, kept by session id, so a reused number never inherits a launch."""
# A launched session's record keeps its launcher under KEY: {"seat": "04", "session": "<its session id>"}.
# Numbers are reused, so a new, unrelated session taking an old launcher's number must not inherit its launches.
# launcher() reads the tie through follow.same(): it holds while that session, or its handover's successor,
# holds the seat, and follows the session to a number it moved to. A fresh claim of the seat holds no tie.
# Only this module reads or writes KEY; tools/ties-test.py refuses any other file naming it.

import follow

KEY = "launched_by"


def tie(seat: str, held: dict) -> dict:
    """The record fields tying a launch to the session holding SEAT now; {} when none holds it."""
    sid = (held.get(seat) or {}).get("session_id", "")
    return {KEY: {"seat": seat, "session": sid}} if seat and sid else {}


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
