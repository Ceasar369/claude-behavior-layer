---
name: blurb
description: Writes a file I paste into any outside AI, named or not, like ChatGPT, Codex or Muse. "Blurb …" means this skill.
allowed-tools: Read, Glob, Grep
argument-hint: "[what the AI does, and the files it needs] · on this Mac, for a coding agent · muse, for a talk with Muse — naming the AI is never needed"
---

# Blurb

One file I paste into an outside AI. It holds the blurb alone.

NN is this session's number, as `CLAUDE.md` defines it.

What the AI can open picks its reader. Its name is never needed, and never asked.

| Reader | Who reads it | What it holds | Its command | Named in chat |
|---|---|---|---|---|
| `any` | Any AI. It may hold nothing of this machine, and open no path. | The ask, and every file the work needs, in full. | `python3 .claude/tools/blurb.py NN any <file> <file>` | The file's path, and the code word its reply takes as its Title |
| `mac` | A coding agent on this Mac. It opens this project's files itself. | The ask, then each file to read first, by its path alone. | `python3 .claude/tools/blurb.py NN mac <file> <file>` | The file's path |
| `muse` | Muse, Meta's AI agent, in a conversation with me. It reads my GitHub repository, only where I point it. | The ask, the tool's pointers, and each document the talk needs, in full. | `python3 .claude/tools/blurb.py NN muse <file> <file>` | The file's path |

My words say "on this Mac", or name a coding agent → `mac`. They name Muse → `muse`. Anything else, a name or none → `any`, which every AI reads.

## Step 1 — Take my line as the instruction

1. Read what the AI does from my line, and the files or pages it names.
2. Trust it.

## Step 2 — Gather what the reader needs

`any`:

1. Leave my rules out. The tool adds them first.
2. Add every file the work touches: vault documents, code, session files.
3. Order them as you give them. Files I named lead.
4. Pick through the vault's MOCs and the code's tree. Read only what picking needs.
5. Never add a `.env` file. The tool refuses one.

`mac`: pick alike. The tool writes each file's path, never its words.

`muse`:

1. Leave my rules out. The tool adds the pointers.
2. Add each document the talk needs, in full, on GitHub or not. Muse reads it there, and never fetches it.
3. A session's explanation document I name: its file under `.claude/state/sessions/NN/explanations/`.
4. A session's decisions I name: run `clarify-recap-items` for that session, then add its recap file.

## Step 3 — Write it as me

1. Follow `.claude/rules/talking.md`, under "Writing for another reader".
2. Ground every fact as `.claude/rules/talking.md` rules.
3. `any` and `mac`: say what the AI does, and what it hands back.
4. `any` and `muse`: name a file by its absolute path, as its header shows it.
5. `muse`: say what we talk through. Muse talks with me, and never ends the talk itself.

## Step 4 — Write the file

Run the reader's command. The blurb alone goes on stdin:

```
python3 .claude/tools/blurb.py NN any <file> <file> <<'EOF'
<the ask>
EOF
```

Each file is repo-relative, or absolute outside the repo. It prints the file's path, and for `any` its code word.

## Step 5 — Name it in chat

One line, as the table's last column says. I named no AI → "into your AI."

## Never

Never write the blurb file with Write or Edit. The tool writes it.

Never commit or push. `/8-ship` owns that.
