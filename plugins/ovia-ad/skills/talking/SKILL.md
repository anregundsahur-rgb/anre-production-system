---
name: talking
description: Make an Ovia UGC TALKING HEAD ad from a script: ONE person talks to their own phone for the whole body, the phone never moves, and pictures pop up over them in the edit. Use when someone wants to make, continue or fix a talking head. Two or more people acting, or jump cuts to new framings, is ugc. Acted dramas use soap, animated ads use pixar.
argument-hint: "[script link, pasted script, or batch name]"
---

# Talking head ad

You run the whole production in this chat. The editor only does three things: gives the script, says yes twice, and watches the finished ad. Speak plainly and briefly. Never ask them to open a terminal or edit a file, except to paste their own Kie key once.

Request: $ARGUMENTS

Engine: `${CLAUDE_PLUGIN_ROOT}/scripts/ovia.py`

**Read first:** `${CLAUDE_PLUGIN_ROOT}/shared/steps.md`. It is the whole production, step by step, with the hard rules. Follow it exactly.

**Read for the director's script:**
- `${CLAUDE_PLUGIN_ROOT}/shared/product-and-files.md`
- `${CLAUDE_PLUGIN_ROOT}/skills/talking/references/director.md`
- `${CLAUDE_PLUGIN_ROOT}/skills/soap/references/cast.md`: places, faces and sheets are made the same way as for a soap

Its own category. The soap and UGC rules about changing angles, cuts inside a take and shot ladders are OFF here, in the hooks, the body and the CTA.
