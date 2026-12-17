#!/usr/bin/env python3
"""typed.py — which prompts I typed, and which Claude Code or a timer queued in my place."""
# NOTICES is what a task's notice and an agent's report open with: Claude Code queues both as prompts, nobody typed them.
# A session's message, SESSION, arrives as mine by design: the page keeps it as my line.
# mine() is what the UserPromptSubmit hooks answer: it drops NOTICES, a session's message, and the keep-warm line.

import warm

NOTICES = ("<task-notification", "<agent-message")
SESSION = "Another Claude session sent a message"


def mine(prompt: str) -> bool:
    """Whether I typed this prompt, never a notice, a session's message or the timer's line."""
    prompt = (prompt or "").strip()
    return bool(prompt) and not prompt.startswith(NOTICES + (SESSION,)) and prompt != warm.LINE
