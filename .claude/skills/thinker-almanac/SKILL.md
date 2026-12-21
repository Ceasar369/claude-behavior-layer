---
name: thinker-almanac
description: Loads what a thinker needs to work my almanac's answers and open points with me, each sorted, ruled and moved aside. "Let's work on the almanac" means this skill.
allowed-tools: Read, Glob, Grep, Bash, Skill
argument-hint: "[a flow or a point] — omit for every answer and open point waiting"
---

# Thinker Almanac

1. Read `knowledge/0010-playbook/0013-thinking/the-thinking-axioms.md`.
2. Read `knowledge/0010-playbook/0017-walking/walking-protocols/protocol-folding-my-co-founders-answers.md`, and each protocol it names.
3. List what waits: `python3 .claude/tools/almanac-answers.py list`, then this project's almanac tool `open-points --unsorted`. It leaves out each point recorded with its end.
4. Lay them out through `clarify-items`, answers first, by that protocol's flow: one item each, your opinion on now or later. Each item says where it comes from, so I find it on the almanac:
   - An answer → its `question` opens on "Answer, " then its file and heading, as point 3 lists them: "Answer, answers/<date>.md · Flow <key> · point <id>". Its `decision` quotes its first line, and names the point it answers.
   - An open point → its `question` opens on "Open point, " then its flow and point: "Open point, Flow 12 · point 3". Its `decision` quotes its first words, its phase and who answers it, as the Open points page shows them.
   - Its `sources` names the almanac page I open it on: the Answers tab, or Open points, its flow.
   - Its `decision` carries your proposal for all it needs from me: now or later, and for later, the agenda item it joins or opens, by name. Never an open question in chat.
5. Carry out each ruling by the protocol, until each first-release point of mine reaches one of its five ends, and each thing left to settle with my co-founder is an open point. Only then do you propose your close. A point recorded with its end never comes back to me. A folded answer leaves through `almanac-answers.py fold`.
6. I end the thinking → its work goes out by `knowledge/0010-playbook/0013-thinking/the-hand-over.md`.
