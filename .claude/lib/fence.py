"""fence.py — the mark a Claude program started by one of my own tools carries, so the memory guard never takes it for a stray.

tools/jury.py, tools/test-chat.py and lib/finish.py each start claude
with marked(): the mark holds the starting program's own pid. A Claude
program whose parent is not that pid carries no mark of its own, even
when it inherited one, so a copy of a copy is a stray. tools/memory-guard.py
ends every stray once more than its cap run.

Imported, never run. It runs on macOS's /usr/bin/python3, 3.9, too.
"""

import os

MARK = "FENCED_BY"


def marked(env=None) -> dict:
    """An environment for a claude this program starts: env, or this
    program's own, with the mark naming this program's pid."""
    out = dict(os.environ if env is None else env)
    out[MARK] = str(os.getpid())
    return out


def owned(env: dict, parent: int) -> bool:
    """Whether a Claude program's environment carries the mark of the parent that started it."""
    return env.get(MARK) == str(parent)
