---
name: board
description: Open the Ovia production system in the browser - a page with the person's own Asana batches and the ads made on this computer, with steps, characters, clips, finished videos, cost, and a box to write a revision on any clip. Asks for their name once and reads their batches from Asana. Use when someone wants to open the board, the website, the page or the production system, see their ads or batches, or pull from Asana.
argument-hint: "[your name, pull, or stop]"
---

# The page

To work from the page with its buttons, use `/ovia-ad:run`: it opens the page and listens. This skill only opens it, or reads Asana.

Request: $ARGUMENTS

Run everything with whichever Python works on this computer (`python3` on Mac, `py -3` or `python` on Windows). The page is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/board.py"`, called `board` below. It is free and uses no Kie credits.

1. If they gave a name with the request, run `board name "THEIR NAME"` first.
2. Run `board`. It opens the page and prints the link, the name and when Asana was last read. Give them the link in one line.
3. If it printed `name: not set`, tell them to type their name on the page, then run `board wait` with a 10 minute timeout. It prints the name as soon as they type it. `no name yet`: ask for their name here and run `board name "..."`.
4. Read Asana when it printed `not read yet`, when the last read was not today, when they said pull, or when the name just changed. Otherwise you are done.

## Read their batches from Asana

Read only. Never change, comment on or complete anything in Asana. Use the Asana connector in this chat. If there is none, tell them to connect Asana in the Claude app under Settings, Connectors, then open a new chat and type `/ovia-ad:board` again. The page works without it, only without their batches.

1. Find the person by the name on the page (`search_objects`, type user; `desk.py who` has the Asana id when it was checked before). More than one match, or none: show them what you found and ask which one. Never guess.
2. Find the project `OVIA | CREATIVE ROADMAP` (`search_objects`, type project; an emoji in front of the name is fine). Not the roadmap of another brand.
3. **What they edit.** `search_tasks` with `assignee_any` = that person, `projects_any` = that project, `limit` 100, `sort_by` created_at, open and completed alike (leave `completed` out), and
   `opt_fields` = `name,completed,created_at,permalink_url,assignee.name,memberships.project.name,memberships.section.name,custom_fields.name,custom_fields.display_value`
   If 100 come back, ask again with `created_at_before` = the oldest `created_at` you got, until fewer come back.
   **What they wrote** (batches with them as Strategist, also when somebody else edits). Asana cannot search on Strategist (it ignores the filter and gives everybody's), so read the project itself: the same `search_tasks` without `assignee_any`, the newest 500 the first time (5 answers), the newest 200 after that. Never show or read through the others: step 4 keeps only this person's. It also prints strategist names that look like theirs, if theirs is written shorter. One clear match: `desk.py who --sheet "THAT NAME"` and run step 4 again. Not clear: ask them.
4. Save it: `board asana FILE` with every answer's file in one call. A long answer is already saved to a file by the app: pass that path as it is, do not read it or copy it. A short answer: write its JSON unchanged to a temporary file and pass that.
5. Tell them in one line how many batches were read. The page fills in by itself.

## Other things

- Close it: `board stop`.
- The page is locked with a passcode they chose on it. Never ask for it here. "I forgot my page passcode": `board forgot`, then `board`; they choose a new one on the page.
- The page shows only this person's Asana batches and the ads on this computer, not the rest of the team's ads.
- Buttons on the page wait in a line until `/ovia-ad:run` listens. Without it, a batch can be started by pasting the line it shows into a new chat.
- Revisions written there wait for you: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/ovia.py" notes BATCH` lists them. "Fix the notes on BATCH" means step 7 of `${CLAUDE_PLUGIN_ROOT}/shared/steps.md`.
