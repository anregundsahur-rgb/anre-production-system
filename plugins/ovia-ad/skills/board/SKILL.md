---
name: board
description: Open the Ovia board, a page in the browser that shows the ads made on this computer - steps, characters, clips, finished videos, cost, and a box to write a revision on any clip. Use when someone wants to open the board, the website, the page or the production system, or see all their ads.
argument-hint: "[stop]"
---

# The board

Request: $ARGUMENTS

Run this with whichever Python works on this computer (`python3` on Mac, `py -3` or `python` on Windows):

`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/board.py"`

It starts the page, opens it in the browser and prints the link. It comes back by itself, so do not run it in the background. Give the editor the link, in one line. It is free and uses no Kie credits.

- Asked to close it: the same command with `stop` after it.
- The page shows only the ads on this computer, not the rest of the team's.
- Notes written there wait for you: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/ovia.py" notes BATCH` lists them. "Fix the notes on BATCH" means step 7 of `${CLAUDE_PLUGIN_ROOT}/shared/steps.md`.
