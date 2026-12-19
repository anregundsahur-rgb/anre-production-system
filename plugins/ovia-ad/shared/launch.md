# Ready to launch

Only for a press that says `READY TO LAUNCH`, and only for that batch. This starts spending real ad money. Without such a press, never do any of this: not on a message in chat, not because a batch looks finished.

1. The folder in the brief must hold the number of videos it says, named `<naming scheme>-v1`, `-v2` and so on. In Asana the task's batch number matches and it is not launched yet. Anything off: stop and `desk fail`.
1b. The page's Final videos must show exactly what goes to Frame.io. The button builds the folder from them. If you launch a batch any other way, first add each video you will upload to the batch's Final videos on the page (1080x1920, named `<naming scheme>-vN`), then Frame.io, then Asana.
2. Open the team's project for finished ads in Frame.io, in their own Chrome, under their own login. Is there already a folder for this batch number? Complete: go to 4. Incomplete or different: stop and say so. Never a second folder; never move, rename, replace or delete anything.
3. `desk step ID uploading "Uploading (0 of n)"`. Upload the folder. When it is finished: `desk step ID checking "Looking on the Frame.io website"`. Reload the page and check that every video is there, with the right name, size and length. Then open the batch's folder there and save its link from the address bar for the page: `desk frameio KEY LINK` (also when the folder was already there).
4. Asana, this task only: Status to Ready For Launch. Read it back, then `desk asana KEY "Ready For Launch"` so the list on their page shows it. Nothing else on the task.
5. `desk done ID "On Frame.io and Ready For Launch"`. Login lost, upload failed twice, numbers do not match: `desk fail` with the reason.
