# Clarify Items — pictures

`clarify-items` Step 4 reads this file: how a picture in an item is drawn.

A picture is a fence or table in its field. ` ```mermaid ` is a chart. A table draws as rows, its first row the heading. Any other fence is text.

A pair is a ` ```pair ` fence of two lines, the old page then the new, or a peer's then ours:

```
.claude/state/sessions/NN/walk/ours/docs/<journey>/01-introduction-mac-en-before.png at 350,630,800
.claude/state/sessions/NN/walk/ours/docs/<journey>/01-introduction-mac-en-after.png at 350,610,800
```

After `at` comes the part that changed, in the picture's own pixels: its left, its top, its width. The page shows that part, four wide by three high. My press opens the whole page. Both pictures sit in a session's `walk/`, as `.claude/moments/talking.md` rules.

A chart is `flowchart TB`. It tags each node `:::you`, `:::session`, `:::done` or `:::today`. `{}` is a condition, `[()]` a file. `-->` means then, `-.->` reads. Labels stay short.

A trouble, something going wrong on the way, is the same box in double bars: `T1[["`…`"]]`. A box holds no other backtick.

Every picture carries its title, as `clarify-document` rules: `Figure: …`, the first line under its fence, indented alike. `wave` refuses a picture with none.

A comparison table takes one row per point, a few words a cell. Each cell reads alone, in words. Its first column is Point. The others, left to right:

| Column | It stands when |
|---|---|
| Before | It once differed |
| Today | Something exists today |
| Peers | Peers were read: one column for all, or one each, by name |
| My co-founder | My co-founder answered the point |
| Instead | Nothing exists today, or a rival way differs point by point |
| Proposed | Always, last |

Several sessions' opinions each take their own last column, by name: `Session 99 proposes`, then `Session 97 proposes`. The writer's own view joins, as `Session 98's view`, when it differs.

Each proposal cell ends on the column it sits closest to, in braces, judged row by row: `{Today}`, `{Peers}`, `{My co-founder}`, or `{New}`. Equally close ones are all named: `{Today, My co-founder}`. The page draws its chip, and underlines that column's cell, in that column's colour.

A table of dates: one row per change, its day, who answered, what.

What the table says, no line repeats: `decision` keeps what it cannot hold. A row where every cell agrees is dropped.

A tree marks changed lines, two spaces past the name. `+` is new, `~` changes, `-` goes: `└── retry.ts   + new`.

The page draws the legend. Never write a style.
