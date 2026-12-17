# 05 — Clarify

How a session asks you something, and how you answer it, on 1100.

## What clarify is

Clarify is how a session lays something out for you. It has several shapes, one job each. `/2-clarify` picks the shape your ask needs. Each shape also answers by its own name.

Most other skills end in one of its shapes, so it comes first.

## Your first try

In session 02, type:

```
/2-clarify what is 1100, in this layer?
```

It names the shape it picked. A thing to understand takes the smallest one: a word gets one line in chat, an idea gets explaining items on 1100, a whole subject gets a document. I have not walked this route since it changed.

## A decision, answered on 1100

Type into 02:

```
I want a short welcome note at this project's root, for whoever opens it next. Two decisions are mine: the file's name, and whether it says this folder is only a trial of the layer. Lay them out for me to rule, then write it.
```

02 lays out two items, in chat and on 1100: a wave. Open `http://localhost:1100/p/clarify/02`.

On each item, press Agree, or type your own words. Then press Send. Send types your answers into 02's pane, and 02 writes the note, `README.md`.

Every decision a session needs from you waits on 1100 like this, under the session's number. Answers typed in chat count too.

## Each shape, by its own name

Each ran in my walk with these words, each in under a minute and a half.

**Understood** says back each instruction, then acts only on your word:

```
/clarify-understood Add a last line to README.md naming the commit this folder was walked on, from git log, and keep the file under twelve lines.
```

It said back two items. I typed `Agree both.`, and it added the line.

**Summary** says what is agreed, what is left to do, and what is still open:

```
/clarify-where-we-stand the README at this folder's root
```

**Steps** says what happens next, in order, each step with its owner:

```
/clarify-steps saving this folder's README in git, with /8-ship
```

**Full picture** steps back in three sections, each zooming into the one before:

```
/clarify-where-we-stand I'm lost in this folder's work so far
```

**Items** is the one you met above. An explaining item shows one idea, and rules nothing: it is the route above.

**Recap**, `/clarify-recap-items`, writes every item you agreed in a session's waves into one file, each as its question and final answer.

**Wave document**, `/clarify-wave-document`, explains another session's open wave in one document, on its Explanation tab. Each item carries its verdict. Say "Explain session 02's wave". It places nothing: you answer the wave yourself.

A move that waits on you says so, under Your move. Say nothing, and nothing runs.

## Unproven here

- macOS asking to let Python control iTerm2, at your first Send. My Mac allowed it long ago.
- `/clarify-where-we-stand`, which replaced the two I walked.
- `/clarify-recap-items`, `/clarify-wave-document`, `/clarify-edge-cases` and explaining items. No walk ran them here.

## Check

- `README.md` sits at your project's root.
- `http://localhost:1100/p/clarify/02` reads "This wave is sent."
