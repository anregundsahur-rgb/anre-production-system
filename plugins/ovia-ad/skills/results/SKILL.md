---
name: results
description: Read how the person's own launched Ovia ads are doing in Meta Ads Manager this month and put it on their page - spend, purchases, ROAS, a verdict and one lesson for each ad. Read only. Use for "check results", "how are my ads doing", "which ad is winning" or a results press.
argument-hint: "[nothing, or a batch number]"
---

# Results

Request: $ARGUMENTS

`desk` = `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/desk.py"` (`py -3` or `python` on Windows). No Kie credits.

1. Their ads: the launched batches on their page, as editor or as creative strategist. `desk who` has the name.
2. Open Meta Ads Manager in their own Chrome with the Claude in Chrome extension. Not signed in, no access, or a check page: stop, `desk fail`, say so in plain words. Never sign in for them.
3. Set the dates to **this month**. Search each batch number. One batch can have several ads: add them up, ROAS weighted by spend.
4. **Only look.** Never turn anything on or off, never change a budget or a name, never publish or discard a draft.
5. Write a JSON file:
   `{"note": "one line about the month", "rows": [{"batch": "1530", "title": "", "strategist": "", "editor": "", "spend": 0, "purchases": 0, "roas": 0.0, "verdict": "winner | promising | too early | losing", "lesson": "what the next ad should copy or avoid"}]}`
   A number you could not read is null. Under about $100 spent it is "too early". Never guess a number.
6. `desk results FILE`, then `desk done ID "..."`. The numbers stay on this computer: never send or post them.
