# Anre production system

A Claude plugin that makes Ovia ads from a script.

| Type | You get |
|---|---|
| `/ovia-ad:soap` | a soap opera ad |
| `/ovia-ad:pixar` | a 3D animated ad: acted, narrated, or silent clips for a song |
| `/ovia-ad:ugc` | a talk-to-camera phone ad |
| `/ovia-ad:board` | your production page in the browser: it asks your name, shows your Asana batches, and has every ad's script, characters, clips, cost and a box for revisions |

## Install (once)
**Claude desktop app:** Settings, Plugins, Add, Add marketplace. Paste `anregundsahur-rgb/anre-production-system`, leave the token box empty, press Sync. Then install **ovia-ad**.

**Claude Code in a terminal:**
1. `/plugin marketplace add anregundsahur-rgb/anre-production-system`
2. `/plugin install ovia-ad@anre-production-system`

You need Python 3.9 or newer (python.org) and your own Kie key. The first time you make an ad, Claude shows you a file called `KIE_KEY.txt` on your computer. Paste your key in it. Never paste it in the chat, and never put it in this repo.

## Make an ad
Type the command for your format and paste the script. You say yes twice: to the director's script, then to the cast. You get one body file and each hook as its own file, in `OviaAds/<batch>/deliver`. A narrated ad also gives you the voice as its own file.

## Good to know
- Every take is rendered once. Name what is wrong and only that take is redone.
- A batch stops at $100 (about 22,000 Kie credits, 7 min 45 s of video in all), counted on your own computer. Only Anre raises it.
- 45 seconds of video is about 2,100 credits.
- Nobody checks the takes before you. Watch everything before it goes out.

## Change a rule (Anre)
- For every format: `plugins/ovia-ad/shared`. For one format: `plugins/ovia-ad/skills/<soap, pixar or ugc>`.
- Raise `version` in `plugins/ovia-ad/.claude-plugin/plugin.json` and push. The team gets it when their plugin updates.
- This repo is public. No keys, no unreleased scripts.

Test without spending credits: `python3 plugins/ovia-ad/tests/test_engine.py`
