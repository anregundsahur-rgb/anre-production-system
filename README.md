# Anre production system

A Claude plugin that makes Ovia **soap opera** ads from a script. More formats come later.

## Install (once)
In Claude Code:
1. `/plugin marketplace add anregundsahur-rgb/anre-production-system`
2. `/plugin install ovia-ad@anre-production-system`
3. Type `/ovia-ad:soap`. The first time, Claude shows you a file called `KIE_KEY.txt`. Paste your own Kie key in it. Never paste it in the chat.

You need Python 3.9 or newer (python.org) and access to this private repo.

## Make an ad
Type `/ovia-ad:soap` and paste the script. You say yes twice: to the director's script, then to the cast. You get one body file and each hook as its own file, in `OviaAds/<batch>/deliver`.

## Good to know
- Every take is rendered once. Name what is wrong and only that take is redone.
- A batch stops at $100 (about 22,000 Kie credits, 7 min 45 s of video in all), counted on your own computer. Only Anre raises it.
- 45 seconds of video is about 2,100 credits.
- Nobody checks the takes before you. Watch everything before it goes out.

## Change a rule (Anre)
Edit the files in `plugins/ovia-ad/skills/soap`, raise `version` in `plugins/ovia-ad/.claude-plugin/plugin.json`, push. The team gets it when their plugin updates.

Test without spending credits: `python3 plugins/ovia-ad/tests/test_engine.py`
