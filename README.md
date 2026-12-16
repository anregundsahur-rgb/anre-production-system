# Ovia Production System

A Claude plugin for the Ovia team. From an ad you swipe on your phone to a finished Ovia ad, on your own computer, with your own accounts and your own name.

**What you get**
- **Your page** in the browser: your Asana batches, scripts to review, every clip, the cost, and a box for revisions.
- **A swipe app** on your phone with winning US ads. Like one, and Claude writes our version.
- **Your name on it.** A script you approve is made in the Growth Guide and Asana with you as creative strategist and editor.
- **A Claude chat for every batch**, named with the batch's naming scheme.
- **Soap opera, Pixar and UGC ads** made from the script: one body file and each hook as its own file.

## Set it up (once, about 15 minutes)

You need: the Claude desktop app, Google Chrome, a Kie account with credits, and access to Ovia's Asana and the Growth Guide.

1. **Python.** Install Python 3.12 or 3.13 from python.org. Any version from 3.9 works, but on the very newest ones Claude may not be able to read the spoken words of an ad. On Windows tick "Add Python to PATH".
2. **The plugin.** In the Claude desktop app: Settings, Plugins, Add, Add marketplace. Paste `anregundsahur-rgb/anre-production-system`, leave the token box empty, press Sync. Then install **ovia-ad**.
3. **Asana.** Settings, Connectors, Asana, Connect. Sign in as yourself.
4. **Chrome.** Install the Claude extension and sign in. Be signed in to the Google account that can open the Growth Guide.
5. **Start.** Open a new chat in the **Code** tab and type `/ovia-ad:run`.
6. **Your name.** Claude asks for it. Type it the way it is in Asana.
7. **Your Kie key.** Claude names a file on your computer, `KIE_KEY.txt`. Paste your key in it and save. Never paste a key in a chat, and never put one in this repo.
8. **Your phone.** On the page: Swipe app, Turn it on. Phone on the same Wi-Fi, point the camera at the square, then Share, Add to Home Screen. Windows may ask about the firewall: allow private networks.

## Every day

1. Type `/ovia-ad:run` in a chat and leave that chat open. It listens to your page.
2. **New idea:** Swipe app, Find new ads. Swipe. Tap Add to system on a good one, pick the type, then Save and write our script now.
3. **Scripts to review:** ask for changes, or press Approve and put it in Asana. It gets a batch number, a brief, a Growth Guide row and an Asana task. The task can take up to an hour.
4. **Make it:** open the batch, check the format, press Start. It gets its own chat. Say yes twice there: to the director's script, then to the characters.
5. **Fix it:** watch every clip on the page, write what is wrong, press Fix. The chat shows the cost and waits for your yes.
6. **Edit it:** download the files under Delivered.

## The commands

| Type | It does |
|---|---|
| `/ovia-ad:run` | opens your page and listens to its buttons |
| `open 3 spare chats` | in that chat: gets chats ready, so Start needs no click |
| `/ovia-ad:ads` | the swipe app, or `find new ads` |
| `/ovia-ad:script` | a script from a real ad |
| `/ovia-ad:soap`, `:pixar`, `:ugc` | one ad, straight from a script you paste |
| `/ovia-ad:board` | only opens the page |

In a terminal: `/plugin marketplace add anregundsahur-rgb/anre-production-system`, then `/plugin install ovia-ad@anre-production-system`. Chats cannot be opened for you there: paste the line the batch shows into a new one.

## Good to know
- Every clip is made once. Name what is wrong and only that clip is redone.
- A batch stops at $100 (about 22,000 Kie credits, 7 min 45 s of video), counted on your own computer. Only Anre raises it. 45 seconds of video is about 2,100 credits.
- Nobody checks the clips before you. Watch everything before it goes out.
- Nothing here launches an ad. "Ready For Launch" is set by a person.
- Your page, likes, scripts and videos stay on your computer, in the folder `OviaAds`. The swipe app works while your computer is on.

## If something does not work
- **"Claude is not listening"** on the page: type `/ovia-ad:run` in Claude.
- **No batches:** the Asana connector is signed in as somebody else, or the name is spelled differently. Press Change name.
- **The phone does not open it:** same Wi-Fi? Some office and guest Wi-Fi keep devices apart; use another one.
- **"Your name is not an option in the Growth Guide":** ask for it to be added to the Strategist and Editor lists.

## Change a rule (Anre)
- For every format: `plugins/ovia-ad/shared`. For one: `plugins/ovia-ad/skills/<name>`.
- Raise `version` in `plugins/ovia-ad/.claude-plugin/plugin.json` and push. The team gets it when their plugin updates.
- This repo is public. No keys, no unreleased scripts, no private links.

Test without spending credits: `python3 plugins/ovia-ad/tests/test_engine.py` and `python3 plugins/ovia-ad/tests/test_system.py`
