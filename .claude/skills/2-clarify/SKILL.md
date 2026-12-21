---
name: 2-clarify
description: Calls the one clarify shape that answers my ask. "Clarify …" means this skill.
allowed-tools: Skill, Read
argument-hint: "[the subject, the decisions, or the work ahead] — omit for my last message"
---

# 2 — Clarify

One door to every clarify shape. It writes one answer of its own: a word's one line.

Only this router combines them. A clarify skill never calls another.

## Read what I asked for

| My ask | It calls |
|---|---|
| Whether you understood my message | `clarify-understood` |
| My words ask for the edge cases | `clarify-edge-cases` |
| Where we stand, as a document | `clarify-document`, its sections `clarify-where-we-stand`'s five parts, in order |
| Where we stand | `clarify-where-we-stand` |
| I'm lost | `clarify-where-we-stand` |
| Every item I accepted in a session's waves, recapped | `clarify-recap-items` |
| A session's open wave explained, with your verdict on each item | `clarify-wave-document` |
| A thing explained to me | The smallest shape that holds it, below |
| A set of things to decide | `clarify-items` |
| What happens next, and in what order | `clarify-steps` |

A thing explained to me:

| I stopped at | It takes |
|---|---|
| One word | One line in chat, written here, as `.claude/moments/talking.md` "Defining a named thing" says |
| One idea, or a few building | Explaining items on my page, `clarify-items` Step 4b |
| A subject whole, or one I send | `clarify-document` |

Default: explaining items.

Unclear → a thing explained to me, at its default.

## Call it

My ask needs more than one → the first in the table's order.

Name it, in one line. Then invoke it with the `Skill` tool.

The rest follow my answer, one per turn. Then invoke `2-clarify` again with the `Skill` tool, on the rest of my ask. Never only name it.

## Open rulings a shape meets

| It meets | It does |
|---|---|
| Two or more open | `clarify-items` lays them out that turn |
| One open | Its Your move asks it |
| One it would open itself | Never: that is `clarify-items`' round |

