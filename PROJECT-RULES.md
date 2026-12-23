# PROJECT-RULES: the rules/ folder every project keeps

One small folder per project, same shape everywhere: `rules/`. Shape follows iron's roadmap: cards with ids and acceptance tests.

## Files

### rules/ROADMAP.md (the map, changes rarely)
A list of cards. Each card:
- `- [ ] A7` id (letter group + number) and checkbox, ticked when landed.
- one line: what it builds.
- `files:` the files or folders it touches.
- `done when:` one or two observable acceptance tests.
A card is about 1 to 2 hours of work. A night of work should hold about 10 hours of cards (merge-tracker: a shorter list).
At the top: `Goal:` one line, and `Hours: X of Y done`.

### rules/TASKS.md (the short list, changes every step)
The tiny steps for the CURRENT card only. 10 to 20 lines, not more.
- `- [ ] step` next todo, ticked as it goes.
One line at the top: `Now: A7 <card name>`.

### rules/RULES.md (how agents work here)
Short: freecode first on work, tests before commit, small commits, tick tasks, land a card then edit the roadmap, do not invent scope, ask when unsure. Point to the project's README or docs as the spec.

## Order of use
1. Read RULES.md and TASKS.md first. Open ROADMAP.md only when the card ends.
2. Do the top unchecked step. Tick it.
3. When the card's acceptance tests pass, tick the card in ROADMAP.md, move the next card's steps into TASKS.md.

## Night mode
- Night work only touches code in these projects. No open source at night.
- 1 or 2 projects at a time per box. One card at a time.
