# Prototype Generation — who walks, and their steps

`prototype-generation` Step 10 reads this file, for every generation. There is one shape: `who`, then `steps`, each with its `ways`. The Steps tab draws it, and `.claude/lib/flow_paths.py` says what each key means.

One look of one thing is one person, one step, one way:

```json
"who": [{"name": "Team member", "steps": ["Save button"]}],
"steps": [{"name": "Save button", "ways": [{"name": "As drawn", "screens": ["Save button"], "press": ""}]}]
```

- Two viewers are two in `who`, each listing the steps they see.
- Each thing judged is a step: each email, each page. Its languages are its ways, English and French.
- `screens` names what the drawing opens on, as its address's `step`.
- `press` is the words of a button that moves the drawing, as drawn. `""` says none does: a page with no button, or a button shown for its look alone.
- A button in a vendor's window adds whose: `"Go on, in the vendor's window"`. Several, in order: `"Send a new code, then Email me a code"`. One pressed three times: `"Confirm, three times"`.
- Each button a step offers is an end, with its own `press`: three choices are three ends. A field to fill first is filled by that end's name, or its `fill`.
- An end says where its button leads: `to`, a step's name, another person's too, or `"stays": true` for the same screen. Neither → the person's next step. The check presses each, and compares.

A screen's data sets are its way's `ends`, each a name alone. The first shows as it opens:

```json
"ends": [{"name": "Empty"}, {"name": "Few"}, {"name": "Full"}]
```

A menu its user truly has, with no real part built yet, is named, or the check refuses it: `"controls": {"language": "They pick English or French"}`. Its kinds: `size`, `look`, `language`, `data`, `which`, `list`.

A flow's generation also names its `flows`, and each end its `group`: `well`, `fails`, `rejected` or `hold`. `python3 .claude/tools/prototype.py happens 35 28` prints what each flow's chart holds, as the record cites it:

```json
"flows": ["35"],
"who": [{"name": "Team", "steps": ["Your team", "Profile", "The end"]}],
"steps": [{"name": "Your team", "ways": [
  {"name": "In the directory", "screens": ["Your team"], "press": "Continue", "chart": ["35 QL · found"],
   "ends": [{"group": "well", "name": "Happy path", "then": "The directory finds it"},
            {"group": "fails", "name": "The directory lacks it", "then": "They send its invite",
             "to": "Your team/By invite", "chart": "35 QL · nothing found"}]}]}],
"unknowns": [{"id": "u1", "text": "Who sends the invite.", "step": "Your team"}],
"changed": ["Your team"]
```

A sequence not built yet has no `flows` and no `chart`: its ends are stand-ins, grouped the same way.

The check reads each flow's `screens*.tsx` under `code/almanac/flows/`, and finds every built screen it imports from a `frontend/src/routes/` folder. The round's files import each one whole, or the record names its path from the project's root under `"redrawn": ["code/…/details-screen.tsx"]`, for a screen this round changes on purpose. It needs no `built`.

Each unknown names the step it sits beside. `changed` names each step this round changed: See all steps marks them gold, and the check walks them. Left out → it walks every step. `[]` → each happy path alone.
