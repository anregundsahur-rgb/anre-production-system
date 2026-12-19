# Put an approved script in the team's system

Only for a script with a press that says `upload`: the person pressed "Approve and put it in Asana". That is their yes for this one script and for nothing else. Everything happens in their own Chrome, under their own logins, and in their Asana connector.

**The person on this computer is BOTH creative strategist and editor.** `desk who` gives the name. Never anybody else, never a name from the script, an email or an older row.

1. **Already there?** `desk script show ID`. If it has a batch number, continue from the first step that is missing. Never make a second row.
2. **Growth Guide**, tab Creative Roadmap. Find the sheet by its name in their Google Drive. They cannot open it: stop, `desk fail`, tell them to ask for access. Never ask for access or change sharing yourself.
3. **Their name there.** It can be shorter than in Asana. Look at the options in the Strategist column and in the Editor column and pick the one that is clearly this person in each. No clear match in either: stop, `desk fail ID "Your name is not an option in the Growth Guide. Ask for it to be added."` Never type a new option, never guess. Save it: `desk who --sheet "NAME"`.
4. **Number.** The next free batch number. Look again right before you write: others add rows too. Never overwrite a row.
5. **Name.** `BATCH#<number>-<NAME>_<NAME>_<TitleNoSpaces>_IMIT`, the name exactly as step 3 found it, strategist first, editor second. `_ITER` when the script is based on one of Ovia's own ads.
6. **Save it at once:** `desk script set ID --batch <number> --naming "<name>"`.
7. **Brief.** In Drive open the brief of a recent filled batch from the Growth Guide, File, Make a copy, into the same briefs folder, named `Batch #<number>`, with "Share it with the same people" ticked. Never change who it is shared with. Replace everything from the old batch: Organized Brief gets the reference ad link and the naming scheme, Free Scripting gets the whole script word for word, with a **Plain copy** at its top: only the words that are spoken or sung, in order, under Hook 1, Hook 2 ..., Body, CTA; "Name: line" only when two or more people speak; no directions, brackets, camera, timings or notes. Then a line, then the full script. Then `desk script set ID --brief URL`.
8. **The row.** Strategist and editor both this person. Concept, avatar, awareness, format, ad type, angle from the options that are there. Status "Being Edited". Brief cell: the link to the brief. Read the row back.
9. **Asana.** The sheet makes the task by itself at 46 minutes past the hour. Look for it after 48, twice, before you think it did not come. Do not make one by hand: it would be there twice. Do not sit and wait for it: run `desk next` again for the next press and come back to this one when it is time. Not there after two hours: `desk fail` and say so.
10. **Check the task.** Assignee must be this person. Empty: assign this task to them (`desk who` has the Asana id) and read it back. Somebody else: do not change it, say so. Strategist field = this person. Fill in NAMING SCHEME if it is empty. Touch no other task.
11. `desk script set ID --asana URL`, read their batches from Asana once (`skills/board/SKILL.md`), then `desk done PRESS "It is batch B<number>, with you as creative strategist and editor."`

**Never set "Ready For Launch"** as part of this. It starts spending real ad money. Only a Ready to launch press does that, by `launch.md`.
