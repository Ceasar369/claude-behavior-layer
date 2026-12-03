# Keep-warm, told in pictures: one picture per question

For you. Every picture an explanation can use, on one real subject.

## Summary

Each section answers one kind of question with one picture.

```mermaid
flowchart LR
  %% blue: A question you ask
  %% violet: The picture that answers it
  q1["What happens next?"]:::blue --> p1["A flowchart"]:::violet
  q2["Who asks whom?"]:::blue --> p2["A sequence diagram"]:::violet
  q3["What states can it be in?"]:::blue --> p3["A state diagram"]:::violet
  q4["How do options compare?"]:::blue --> p4["A comparison table"]:::violet
  q5["Where do files live?"]:::blue --> p5["A folder tree"]:::violet
```
Figure: Pick the picture by the question it answers.

## A flowchart answers what happens next

Use it for a path with choices. Each diamond is one question.

```mermaid
flowchart TD
  %% blue: A question
  %% green: A line is typed
  %% slate: Nothing happens
  quiet{"Quiet 50 minutes?"}:::blue
  open{"Waiting at its prompt?"}:::blue
  limit{"Account past its limit?"}:::blue
  type["The timer types its line"]:::green
  skip["No line this minute"]:::slate
  quiet -- "yes" --> open
  quiet -- "no" --> skip
  open -- "yes" --> limit
  open -- "no" --> skip
  limit -- "no" --> type
  limit -- "yes" --> skip
```
Figure: One minute's check, for one session.

## A sequence diagram answers who asks whom

Use it when several parties pass messages in order.

```mermaid
sequenceDiagram
  participant T as 1100's timer
  participant P as Session 06's pane
  participant S as Session 06
  T->>P: Types the keep-warm line
  P->>S: Delivers it as a message
  S->>P: Answers one word, Warm
  Note over S: Its cache lives one more hour
```
Figure: One keep-warm exchange, at 11:29.

## A state diagram answers what states it can be in

Use it when one thing moves between named states.

```mermaid
stateDiagram-v2
  [*] --> Warm: it answers
  Warm --> Quiet: 50 minutes pass
  Quiet --> Warm: the line is answered
  Quiet --> Failed: iTerm refuses the line
  Failed --> Warm: the next line goes through
  Quiet --> Cold: 60 minutes pass
```
Figure: A session's cache, from warm to cold.

## A comparison table answers how options compare

Use it for two or more options, judged on the same points.

| Option | Lines a night | Cost | Your effort |
|---|---|---|---|
| Keep warm while open | About 19 | One read each | None |
| Three quiet hours | 3 | One read each | None |
| Let it go cold | 0 | One full reread later | None |
Figure: Three ways to handle a quiet session overnight.

## A key-facts list answers what one thing is

Use it for one thing's fixed facts, one row each.

- **Runs in** — 1100, once a minute
- **Types after** — 50 quiet minutes
- **Stops at** — 60 minutes: the cache is gone
- **Shows in** — each Transcript tab's Info panel

## A folder tree answers where files live

Use it when files move, appear or go. Marks show the change.

```text
.claude/
├── lib/
│   └── warm.py              ~ no time limit
├── tools/
│   └── keep-warm.py         ~ night and day removed
└── state/keep-warm/
    ├── typed.log
    └── failed.json          + new
```
Figure: Where keep-warm lives, and what changed today.

## Pictures combine: overview first, then each part zoomed

One overview chart frames the subject. Each part then gets its own picture.

> **Example** — Keep-warm's overview is the flowchart. Its states zoom into one session. Its tree shows the files.

## Sources

- `.claude/lib/warm.py`
- `.claude/tools/keep-warm.py`
- `.claude/tools/explanation-page.py`
