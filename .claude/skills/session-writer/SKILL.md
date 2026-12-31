---
name: session-writer
description: Starts one session that writes the words I agreed, exactly, and nothing else. "Launch a writer" means this skill.
allowed-tools: Read, Write, Glob, Grep, Bash, Skill
argument-hint: "[the agreed words to write] — omit for those agreed in this conversation"
---

# Session Writer

NN is your own session number.

1. Put the agreed words in `.claude/state/sessions/NN/agreed/`. Each part names its page and its place. An open question could change a part: leave it out, and say so.
2. A writer of yours still runs: send it the file, through `session-message`. None: launch one, driven by nobody, so with no `--for` and no `--itself`:

```
python3 .claude/tools/launch.py session --name "<the section> writer" --work "Docs: sentences ruled" --from NN --message '<its message, one paragraph>'
```

3. Its message names the file by its path, and says: write these words exactly, propose nothing, open each page you changed, then stay idle. Words that fit nowhere: ask me, session NN.
4. Never follow it, drive it, or think with it. Its finish wakes you. Keep it open until I lock its section.
5. Compare every word with the file. Then give me the pages.
