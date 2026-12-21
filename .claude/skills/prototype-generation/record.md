# The record — who walks, and their steps

The prototyping recipe's step 3 names this file, for a record the check refuses. There is one shape: `who`, then `steps`, each with its `ways`. The check walks it, and `.claude/lib/flow_paths.py` says what each key means.

One look of one thing is one person, one step, one way:

```json
"who": [{"name": "Team member", "steps": ["Save button"]}],
"steps": [{"name": "Save button", "ways": [{"name": "As drawn", "screens": ["Save button"], "press": ""}]}]
```

- Two viewers are two in `who`, each listing the steps they see.
- The thing judged is a step. Its languages are its ways, named English and Spanish: my Language menu reads those two words.
- `screens` names what the drawing opens on, as its address's `step`.
- `press` is the words of a button that moves the drawing, as drawn. `""` says none does: a page with no button, or a button shown for its look alone.
- A button in a vendor's window adds whose: `"Go on, in the vendor's window"`. Several, in order: `"Send a new code, then Email me a code"`. One pressed three times: `"Confirm, three times"`.
- Each button a step offers is an end, with its own `press`: three choices are three ends. A field to fill first is filled by that end's name, or its `fill`.
- An end says where its button leads: `to`, a step's name, another person's too, or `"stays": true` for the same screen. Neither → the person's next step. The check presses each, and compares.

From the second round, `notes` cuts my words on the last one into pieces, each copied exactly, with what answers it. The check refuses a piece left out, and a piece I never wrote:

```json
"notes": [{"said": "the pick button is redundant", "answer": "Its row lost the button"}]
```

`asked` names each colour or component my own words ask for outside my look, with those words: `"asked": {"#f59e0b": "make it amber", "button.step": "a step I can press"}`. My look holds it → no `asked`.

A menu its user truly has, with no real part built yet, is named, or the check refuses it: `"controls": {"language": "They pick English or Spanish"}`. Its kinds: `size`, `look`, `language`, `data`, `which`, `list`.

A flow's generation also names its `flows`, and each end its `group`: `well`, `fails`, `rejected` or `hold`. `python3 .claude/tools/prototype.py happens 35 28` prints what each flow's chart holds, as the record cites it:

```json
"flows": ["35"],
"who": [{"name": "Team", "steps": ["Your team", "Profile", "The end"]}],
"steps": [{"name": "Your team", "ways": [
  {"name": "In the list", "screens": ["Your team"], "press": "Continue", "chart": ["35 QL · found"],
   "ends": [{"group": "well", "name": "Happy path", "then": "The search finds it"},
            {"group": "fails", "name": "The directory lacks it", "then": "They send its invite",
             "to": "Your team/By invite", "chart": "35 QL · nothing found"}]}]}],
"unknowns": [{"id": "u1", "text": "Who sends the invite.", "step": "Your team"}],
"changed": ["Your team"]
```

On a flow, step, situation, edge case and happy path mean what `code/almanac/flows/README.md` says, under Words. The almanac's charts alone say what can happen.

- A person's steps are those our page lists. A step done two ways is one step.
- The happy path is named "Happy path", for each person walking.
- Each step opens empty. The check fills it with what happens, then presses the page's own button.
- The check names what a chart holds and the generation never draws, as "not drawn".

A sequence not built yet has no `flows` and no `chart`: its ends are stand-ins, grouped the same way.

The check reads each flow's `screens*.tsx` under `code/almanac/flows/`, and finds every built screen it imports from a `frontend/src/routes/` folder. The round's files import each one whole, or the record names its path from the project's root under `"redrawn": ["code/…/details-screen.tsx"]`, for a screen this round changes on purpose. It needs no `built`.

Each unknown names the step it sits beside. `changed` names each step this round changed: the check opens and presses them alone. A first round leaves it out: every step is checked. `[]` there → its first screen alone. From the second round, naming none is refused.
