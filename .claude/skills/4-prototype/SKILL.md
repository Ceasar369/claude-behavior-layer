---
name: 4-prototype
description: Prototypes what I cannot yet picture, one generation of variations at a time. "Prototype …" means this skill.
allowed-tools: Skill, Read, Glob, Grep, Bash
argument-hint: "[words — what to prototype, or my feedback on it, with glance, compare or full to set its level · your pick · lock in g2/v3, or g2/v3 · A: look 1 · B: look 4 · save it for later · continue login-form · remove] — omit to go on with this session's prototype"
---

# 4 — Prototype

It prototypes what I am unsure of, in generations, until I lock one in.

## Step 1 — Know my subject

My page is 1100's, framed in my hub while I hold a subject not locked in. Every other subject shows on 1400's library. `.claude/lib/prototypes.py` holds both addresses.

`python3 .claude/tools/prototype.py status NN` says where this session stands. Every prototype skill's Step 1 follows this table.

| It prints | Do |
|---|---|
| A subject and a port | Go on |
| No number | Run `0-session` |
| No prototypes app | Say its line, and stop |
| The app down | `00-sessions-dashboard` brings band 00 up |
| No subject | A new subject: this skill's Step 5. Any other skill says so, and stops |

## Step 2 — What my words ask

| My words | Do |
|---|---|
| Name something to prototype, no subject held | Step 5. A mission of yours asks it, or they name a locked prototype to start from → Step 4 |
| Give feedback on this session's subject | Step 4 |
| Hold a doubt | Answer it in chat, by `.claude/moments/thinking.md`, under "A doubt of mine is named back, then checked". Nothing is drawn or mended until I answer |
| Name a variation, like `g2/v3` or `g2/v3 · A: look 1 · B: look 4`, with or without a note | Step 3 |
| Ask for your pick | `prototype-pick`, with the generation I name, or none |
| Delete this prototype | `prototype-remove`, with this session's subject |
| Keep it for later | `prototype-save`. Say what it printed |
| Continue a prototype, named or not | `prototype-continue`, with its exact kebab name, or none. Say what it printed. Any words left are feedback: Step 4 |
| Ask you to understand something | Say it back, through `clarify-understood`. Build nothing |

## Step 3 — Lock one in, or ask again

- A note asks for a change → Step 4, with the variation as its source and the note as my words. Pointed parts and hand edits, like `[the Example card · .pt-example] background surface`, are my words, exactly.
- The variation holds no groups, or every group names its look → `prototype-lock-in` with the variation and the looks I named, then `prototype-rules`. A note that asks for nothing rides on the lock-in.
- The note reads `I lock it in; this is my lock-in` → after the lock-in, mark each mission objective waiting on it, as `knowledge/0010-playbook/0011-teams/the-mission-rules.md` rules, under Objectives. No clarify wave asks it again.
- A group has no look → name that group in one line, and stop. Nothing is sent or locked before I pick.

## Step 4 — Make the next generation

Who drew the newest round hears my words. Its record names that session.

- You drew it, or my words say "with Claude" → draw it yourself, by `knowledge/0010-playbook/0014-prototyping/prototyping-protocols/protocol-the-prototyping-recipe.md`. Above one variation, "with Claude" sends one `general-purpose` agent each, on Sonnet or the model I name, four at once, each given the recipe's path and my words.
- Nothing drawn yet, for a mission → one Codex session draws it, unless my words name another AI. Name the subject, then claim its first round: `python3 .claude/tools/prototype.py claim <subject>`. Launch it through `session-launch` Step 3, with `--work "A prototype round"`. Its message holds my words exactly, its subject and its number, then: "Read `knowledge/0010-playbook/0014-prototyping/prototyping-protocols/protocol-the-prototyping-recipe.md`, whole, and follow it. Read nothing else but the page you change, unless your check fails on it. Done when: the round is drawn, and its check read clean · 2 minutes." Then wait, by `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md`.
- My words share a round between AIs → one session each, all given the same words, none told of another. Each draws the count I name. One leaves no drawing → its variation is left out, and you say why.
- Another session, still running → give it my words exactly, through `session-message`, with no brief. Then sleep until I lock a look. My Prototypes page sends them there by itself.
- Another session, closed → as for nothing drawn yet, its newest round named as the source.

## Step 5 — Open its drawer

`python3 .claude/tools/prototype.py ask NN`, in the background: keeping today's page can pass a minute. It takes my newest message, word for word. You write no brief, launch nobody, hold nothing and wait for nothing more.

- My message asks for more than the prototype → add `--mine "<the part that asks, quoted>"`.
- My words name an account, a model or an effort → add `--ai gemini-1`, `--model` or `--effort`.
- It lists pages → run it again with the `--page` my words mean. Unsure → ask me which, in one line.
- A real page went unmatched, as one project's own → `--page customer:<its address>`.

Say what it printed, in one line: which session draws, and that its rounds show on my page. Your part ends there.

## Never

Never keep a variation on your own.
