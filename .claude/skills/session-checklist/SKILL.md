---
name: session-checklist
description: Clear work (review, test, document, report). Before tools, write understanding and criteria in chat, then call this. Never small asks, thinking with me, `coder-checklist` code.
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Skill, Agent
argument-hint: "[the work] — omit for the work in hand"
---

# Session Checklist

Code `5-coder` sizes for `coder-checklist` → run that one instead, and stop here.

1. Your criteria say what done well means for this work, five lines at most.
   Not in chat yet → write them there now, with what you understood.
   Go on in the same turn. I correct one → change your list.
2. Count every thing to cover where it lives, never from memory.
   Write `objectives.md` in your folder, in the shape `coder-checklist` gives under "The list".
   Your criteria stand above its first line. Each thing counted is one line.
   It is your own note: work told to change no file still writes it.
3. Take the first open line, finish lines last.
4. Each criterion it answers to gets its own `Shown:` under it.
   A command proves it → its `Run:`, and its output.
   None can → the file and line, source or quote, you opened.
   Mark it alone, before you touch the next.
5. `coder-checklist`'s steps 5 and 6 rule a wrong list, and a hand-over.
6. Every line closed → send one agent that did none of the work, to read it all, once.
   Give it my words whole, your criteria, and where the work sits.
   Never your list, nor what you concluded. It changes nothing, and proves each fault it names.
7. Each fault it proves joins the list. Fix it, by steps 3 and 4.
   One older than the work goes as `knowledge/0010-playbook/0011-teams/the-mission-rules.md` rules.
   Nobody reads again. Report.

`mission-close.py` closes you → every line needs a `Run:`. A quote takes `grep -c "<its words>" <its file>` → at least `1`.
