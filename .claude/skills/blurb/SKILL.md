---
name: blurb
description: Writes a file I paste into another reader: ChatGPT, Muse, or a session holding my Chrome. "Blurb GPT …" means this skill.
allowed-tools: Read, Glob, Grep
argument-hint: "gpt [what GPT does, and the files it needs] · muse [what I talk through with Muse, and the documents it needs] · browser [what the session does in Chrome, and its pages] — no reader named → gpt"
---

# Blurb

One file I paste into another reader. It holds the blurb alone.

NN is this session's number, as `CLAUDE.md` defines it.

| Reader | Who reads it | What it holds | Its command | Named in chat |
|---|---|---|---|---|
| `gpt` | GPT, in ChatGPT. It holds nothing of this machine, and opens no path. | The ask, and every file the work needs, in full. | `python3 .claude/tools/blurb.py NN gpt <file> <file>` | The file's path, and the code word GPT's reply takes as its Title |
| `muse` | Muse, Meta's AI agent, in a conversation with me. It reads my GitHub repository, only where I point it. | The ask, the tool's pointers, and each document the talk needs, in full. | `python3 .claude/tools/blurb.py NN muse <file> <file>` | The file's path |
| `browser` | A session holding my Chrome. It reads no vault, and has not seen this session. | Every fact the work needs: its sites, then its pages in order. | `python3 .claude/tools/blurb.py NN browser` | The file's path |

Unsaid, the reader is `gpt`.

## Step 1 — Take my line as the instruction

1. Read what the reader does from my line, and the files or pages it names.
2. Trust it.

## Step 2 — Gather what the reader needs

`gpt`:

1. Leave my rules out. The tool adds them first.
2. Add every file the work touches: vault documents, code, session files.
3. Order them as you give them. Files I named lead.
4. Pick through the vault's MOCs and the code's tree. Read only what picking needs.
5. Never add a `.env` file. The tool refuses one.

`muse`:

1. Leave my rules out. The tool adds the pointers.
2. Add each document the talk needs, in full, on GitHub or not. Muse reads it there, and never fetches it.
3. A session's explanation document I name: its file under `.claude/state/sessions/NN/explanations/`.
4. A session's decisions I name: run `clarify-recap-items` for that session, then add its recap file.
5. Never add a `.env` file. The tool refuses one.

`browser`:

1. Read the file holding each route or port before naming it.
2. Derive a local address by `knowledge/0010-playbook/0019-targeted/the-map/running-locally.md`.
3. List every site the work touches first, one per line. A site I have not granted holds the work.
4. Then one line per page, in order: its address, then what happens there.
5. A page that only looks says look. A page that types names the field and the value.
6. Say what the session reports back: a verdict in words, a console line, or a page's text.

## Step 3 — Write it as me

1. Follow `.claude/rules/talking.md`, under "Writing for another reader".
2. Ground every fact in a file opened this session, or in my words.
3. Name each Chrome site's profile by its Chrome label, from its row in `knowledge/0010-playbook/0019-targeted/the-map/the-browser.md`.
4. `gpt`: say what GPT does, and what it hands back.
5. `gpt` and `muse`: name a file by its absolute path, as its header shows it.
6. `muse`: say what we talk through. Muse talks with me, and never ends the talk itself.

- ❌ "I am already logged in to the host in this browser."
- ✅ "The host's login sits in my Chrome profile named Work."

## Step 4 — Write the file

Run the reader's command. The blurb alone goes on stdin:

```
python3 .claude/tools/blurb.py NN gpt <file> <file> <<'EOF'
<the ask>
EOF
```

Each file is repo-relative, or absolute outside the repo. It prints the file's path, and for `gpt` its code word.

## Step 5 — Name it in chat

One line, as the table's last column says.

## Never

Never put the blurb in chat.

Never write the blurb file with Write or Edit. The tool writes it.

Never name an address you have not read.

Never send a browser session at an element that opens a dialog. A dialog blocks the extension, and nothing reaches it afterwards.

Never commit or push. `/8-ship` owns that.
