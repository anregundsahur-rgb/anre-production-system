---
name: results
description: Read how the person's own launched Ovia ads are doing in Meta Ads Manager this month and put it on their page - spend, purchases, ROAS, a verdict and one lesson for each ad. Read only. Also gives each batch its day-7 verdict and saves the lesson. Use for "check results", "how are my ads doing", "which ad is winning", "day-7 verdicts" or a results press.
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

## Day-7 verdicts

Seven days after a launch each of their batches gets a verdict and leaves a lesson. The page asks for this once a day by itself; "Check day-7 results" asks for it now.

1. `desk verdicts due` lists the batches to read (at most 12, newest launches first), the start of each ad set name, and their average ROAS. Nothing due: `desk done ID "nothing due"` and stop.
2. In Ads Manager, **only look**, as above. Find each batch's ad sets: the name starts with the batch number and ends with their own name. Read the whole lifetime: spend, purchases, ROAS, cost per purchase, and hook rate and CTR if those columns are there. Several ad sets for one batch: add them up. One you cannot find: skip it and say so. Never guess a number.
3. Read that batch's script and hooks, then write one plain line on what the result says about the script, the hook or the format. Say when it is a guess.
4. `desk verdicts save --batch N --spend S --purchases P --roas R [--cpa C] [--hook-rate H] [--ctr T] --why "the numbers in a few words" --lesson "the one line"`. The tool picks the verdict:
   - **Too early:** under $50 spent. No lesson; it is read once more on day 14.
   - **Loser:** $150 or more spent with no purchase, or ROAS far under their average.
   - **Winner:** $300 or more spent and ROAS above their average.
   - **Promising:** everything else.
5. The lesson goes into their own learnings on this computer, which every script and clip reads. It is never a team lock. `desk done ID "..."` with each batch, its verdict and its lesson.
