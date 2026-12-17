---
name: prototype-rules
description: Proposes what my rounds on this prototype teach every screen like it, and writes what I agree into its subject's own rules.
allowed-tools: Skill, Read, Glob, Grep, Edit, Write, Bash
argument-hint: "omit — after a lock-in, or to fold my answers after Send"
---

# Prototype Rules

## Step 1 — Know my subject

Your number, as `CLAUDE.md` defines it. Run `python3 .claude/tools/prototype.py status NN`, and act on what it prints by the table in `.claude/skills/4-prototype/SKILL.md` Step 1.

## Step 2 — Know which round this is

Run `python3 .claude/tools/clarify-page.py answers NN`. It says `sent` → invoke `clarify-items` to fold it, then go to step 6.

Otherwise → step 3.

## Step 3 — Read the rounds

Run `python3 .claude/tools/transcript.py copy NN --into NN`. Read `.claude/state/sessions/NN/transcript-NN.md` whole.

My words about this subject are the rounds.

Read the winner, the one `code/prototypes/src/routes/<subject>/g<N>/v<M>.tsx` left.

Read its subject's own rules, whole, by the table in `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md`, section 11.

## Step 4 — Find the rules

A rule is one thing my words ruled about how any screen under the same rules looks, beyond this subject.

The winner obeys it. A rule the winner breaks is no rule.

A page or screen live today that breaks it → reword the rule until it holds there too. Never write the exception.

Each rule is one fact, in its rules' voice. A product screen's names its kind: a document in The Screen, or a new one. A rule holding for one side alone names its side's document instead, in its side's own area of the vault. A page's takes the next number.

A rule clashing with one already there → one item naming both.

No rule found → say so in one line, and stop.

## Step 5 — Propose them

Invoke `clarify-items`, with `then: /prototype-rules`.

One item per rule: "Does this rule join The Screen, under <kind>?", "Does this rule join <its side's document, Step 4>?", or "Does this rule join the page rules, as rule <N>?"

Its `from` quotes my words, with their turn in the transcript copy.

## Step 6 — Write what I agree

Read `knowledge/standard.md`.

Only `the-screen/` and `.claude/lib/page.py` go through the copy: they are my layer, and a live edit of one is refused. Write each of their rules in this session's copy, at the same path under it. A side's document is edited live. No copy yet → `python3 .claude/tools/fix.py copy NN`, NN my number. Once every rule is written there, `python3 .claude/tools/fix.py check NN`. Nothing refuses it → show its lines, and `python3 .claude/tools/fix.py land NN`. My agree in Step 5 is the ruling these standards wait for.

Each agreed rule goes into its kind's document, in `knowledge/0010-playbook/0015-coding/the-stack/the-screen/`, with the Edit tool.

A new kind takes its own document there, with the Write tool, and one line in `knowledge/0010-playbook/0015-coding/the-stack/the-screen/the-screen-MOC.md`.

A one-side rule goes into its side's document, Step 4, with the Edit tool.

A page's agreed rule joins the page rules, atop `.claude/lib/page.py`, under the next number, with the Edit tool. The line above the list keeps its count true.

Say each rule written, one line each.

## Never

Never edit the vault outside `knowledge/0010-playbook/0015-coding/the-stack/the-screen/` and its side's document, Step 4.

Never edit `.claude/lib/page.py` outside the page rules.

A rule names no subject, no turn and no session.
