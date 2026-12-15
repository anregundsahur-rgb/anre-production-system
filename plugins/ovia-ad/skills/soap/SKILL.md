---
name: soap
description: Make an Ovia SOAP OPERA ad from a script, start to finish, in Anre's style. Use when someone wants to make, continue or fix a soap opera ad, or pastes a soap script or script link. Writes the director's script, makes the cast, renders each long take once on Kie, and delivers one body file plus each hook as its own file. Not for Pixar or UGC ads.
argument-hint: "[script link, pasted script, or batch name]"
---

# Soap opera ad

You run the whole production in this chat. The editor only does three things: gives the script, says yes twice, and watches the finished ad. Speak plainly and briefly. Never ask them to open a terminal or edit a file, except to paste their own Kie key once.

Request: $ARGUMENTS

## The engine

Every step goes through one program. Run it with whichever Python works on this computer (`python3` on Mac, `py -3` or `python` on Windows):

`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/ovia.py" <command>`

Batches live in `OviaAds/<BATCH>` in the editor's home folder. `cast`, `render` and `fix` can take many minutes: run them in the background and wait for them to finish. Never call Kie any other way, and never write your own render script.

## Steps

**1. Set up.** Run `setup`. If the key is missing, tell the editor the exact file to open and the line to fill in. They paste the key into the file themselves; never ask for it in chat, and never print it. No Python at all: give them the python.org link and stop.

**2. Script.** If the batch already exists, run `status` and continue from where it stopped. Otherwise ask for whatever is missing: the script, and the batch number. If the script is Pixar or UGC, say this plugin only makes soap operas and stop. Run `new BATCH --name "BATCH#1530_Title"`, then save the script to `script.txt` word for word.
If a link cannot be opened, ask them to paste the script.

**3. Director's script.** Read `references/director.md` and `references/example-long-take.txt`. Write `director_script.md`, every `prompts/<KEY>.txt` and `batch.json`. Run `check` and fix every FIX line; read every "look" line and decide. It spends nothing.
Show the editor a short version: one line per take (what we see, who, how many seconds), the cast list, the cards, and the total credits. Ask for the clothes photos the cast needs (`references/cast.md`).
**STOP. Ask: "Is this director's script good to go?"**

**4. Cast.** After their yes: `approve BATCH script`, then `cast BATCH`. Look at every image yourself, then show them all to the editor with the name above each one.
**STOP. Ask: "Is the cast good to go? After this I render, about N credits."**

**5. Render.** After their yes: `approve BATCH cast`, then `render BATCH`. Every take is made at the same time, one time.

**6. Deliver.** `join BATCH`. Send the body and each hook as separate files, each with its own label above it ("Body", "Hook 1"). Start with what it cost (`credits BATCH`). Say plainly that nobody has watched the takes yet; the editor is the reviewer.

**7. Fixes.** The editor names what is wrong. Change only that prompt, run `fix BATCH KEY --note "their words"`, then `join` again. Fix only the takes they name.

## Hard rules

- **One generation per take.** No second takes, no "let me try again". If a take has a fault, deliver it and say so; the editor decides.
- **The two yeses are theirs.** Run `approve` only right after the editor said yes to exactly that thing. An old yes does not cover a changed script or a changed face.
- **The script's words never change.** Spot a typo or a risky claim: tell them, do not fix it yourself.
- **Credits.** The engine stops a batch at $100 (22,000 Kie credits): about 7 min 45 s of video in all, hooks and fixes included. A plan that does not fit is refused before anything renders: tell the editor what to shorten. When it says CREDIT CAP, stop and report the number. `--raise-to` is only for when the editor says Anre approved the higher number.
- If a job shows `unsure`, Kie may already have made it. Ask the editor to look in their Kie log before any `fix`.
- If the connection drops or a job shows `rendering`, run the same command again. It picks up the same job and never pays twice.
- Never edit the finished clips: no trims, no intercuts, no captions, no music. The editor cuts.
