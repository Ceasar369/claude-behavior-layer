# Clarify Items — pictures

`clarify-items` Step 4 reads this file: how a picture in an item is drawn.

A picture is a fence or table in its field. ` ```mermaid ` is a chart. A table draws as rows, its first row the heading. Any other fence is text.

A chart is `flowchart TB`. It tags each node `:::you`, `:::session`, `:::done` or `:::today`. `{}` is a condition, `[()]` a file. `-->` means then, `-.->` reads. Labels stay short.

A trouble, something going wrong on the way, is the same box in double bars: `T1[["`…`"]]`. A box holds no other backtick.

Every picture carries its title, as `clarify-document` rules: `Figure: …`, the first line under its fence, indented alike. `wave` refuses a picture with none.

A comparison table takes one row per point, a few words a cell. Each cell reads alone, in words. Its first column is Point. The others, left to right:

| Column | It stands when |
|---|---|
| Today | Something exists today |
| Peers | Peers were read: one column for all, or one each, by name |
| My co-founder | My co-founder answered the point |
| Instead | Nothing exists today, or a rival way differs point by point |
| Proposed | Always, last |

What the table says, no line repeats: `decision` keeps what it cannot hold. A row where every cell agrees is dropped.

A tree marks changed lines, two spaces past the name. `+` is new, `~` changes, `-` goes: `└── retry.ts   + new`.

The page draws the legend. Never write a style.
