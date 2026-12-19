---
name: pixar
description: Make an Ovia PIXAR-style 3D animated ad from a script, start to finish, in the team's style. Acted (dialogue), narrated (voice-over) or song (silent clips for music made separately). Use when someone wants to make, continue or fix a Pixar, 3D or animated story ad. Writes the director's script, makes the 3D cast from real photos, renders each clip once on Kie, and delivers one body file plus each hook as its own file. Soap operas use soap, talk-to-camera ads use ugc.
argument-hint: "[script link, pasted script, or batch name]"
---

# Pixar ad

You run the whole production in this chat. The editor only does three things: gives the script, says yes twice, and watches the finished ad. Speak plainly and briefly. Never ask them to open a terminal or edit a file, except to paste their own Kie key once.

Request: $ARGUMENTS

Engine: `${CLAUDE_PLUGIN_ROOT}/scripts/ovia.py`

**Read first:** `${CLAUDE_PLUGIN_ROOT}/shared/steps.md`. It is the whole production, step by step, with the hard rules. Follow it exactly.

**Read for the director's script:**
- `${CLAUDE_PLUGIN_ROOT}/shared/product-and-files.md`
- `${CLAUDE_PLUGIN_ROOT}/skills/pixar/references/director.md`
- `${CLAUDE_PLUGIN_ROOT}/shared/prompt-structure.md` (the block order of every clip prompt)
- `${CLAUDE_PLUGIN_ROOT}/skills/pixar/references/example-acted.txt` for acted scenes, `${CLAUDE_PLUGIN_ROOT}/skills/pixar/references/example-silent.txt` for songs and narration
- `${CLAUDE_PLUGIN_ROOT}/skills/pixar/references/cast.md`

**Ask before the director's script, if the script does not make it plain:** is it acted (people talk on camera), narrated (a voice tells it over the pictures), or a song (the music is made separately)? Write the answer in `batch.json` as `"style": "acted"`, `"narrated"` or `"song"`.

Soap rules never change a Pixar ad, and Pixar rules never change a soap.
