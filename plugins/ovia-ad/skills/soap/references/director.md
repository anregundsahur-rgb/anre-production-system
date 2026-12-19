# Director's script: from the writer's words to filmable takes

The script says what happens. The director's script says exactly how it is filmed. **The writer's words stay unchanged. Their visual notes are intent, not instructions**: keep the feeling they want, then direct it so the video model can film it.

## 1. Group the lines into takes
- One take = 2 to 45 seconds, filmed in one go with hard cuts inside. Aim for about 45 s in the body.
- About 110 spoken words at most in 45 s. The check warns above 2.5 words a second and refuses above 2.9.
- At most 3 locations in a take. Group neighbouring scenes that share people.
- Open and close loops: every line answers the question the last one opened and opens a new one; a hook ends on an open question; only the CTA closes everything. Spoken lines are never changed here: a flat line goes back to the script writer as a note.
- Each hook is its own take, 10 to 20 s. The CTA is its own take.
- A time jump ("Two months ago", "Week 4") is a black card between takes, never text inside a clip.

## 2. What you add to the script
- **Camera by mood.** A push-in on a hurt, a crash-in on a shock, a wide when the room turns on her, a close-up of the villain reacting. Two neighbouring shots never share an angle, also from one take to the next.
- **The camera follows the energy.** Calm moments (talking, setup, quiet): a locked-off tripod or a slow push-in. Tension rising (an argument starts, a cold look): "subtle handheld, small natural shake". Action or shock (a slap, a glass smashing, storming out, a fall, the betrayal revealed): "handheld, natural shake, the operator follows the action", with a whip pan or crash zoom on the hit, like a documentary. The payoff reveal (her transformation walk-in): smooth again, a slow dolly or orbit, so the stillness after the shake feels powerful. Never write just "shaky".
- **Her body.** The lead starts FAT (double chin, belly) and it shows in medium and full shots. After, she is THIN and stunning: about 125 pounds, US size 2 to 4, glamorous. Never average or soft. Say it in every take she is in.
- **Listeners stay alive.** Every beat says what the person not talking does.
- **An outfit line for each person at every location.** Clothes bleed between places otherwise.
- **Story beats that always land:**
  - Cheating-husband hook: open on his hot scene, her reaction comes second.
  - The reveal: the villain freezes, stares, and walks to her mesmerized; the others stare too. Only then her line.
  - "You were bigger than me" / "I used to be": right after it, a short close-up of her alone, at the old size.
  - Whoever asks about the drink, or is handed it, is clearly overweight.
  - CTA: she talks to the camera like a phone selfie, not cinema. Add a take of the pink drink being made in the same room.

## 3. Voice-over or spoken?
- Dialogue is acted on camera, one speaker per line, each line once.
- **Voice-over plays over the picture and nobody's lips move.** Write it as `NAME (voice-over, lips closed): "line"`, over hands, a back, a wide or an object. Never over a shot where she faces the camera talking.

## 4. The product, the wording and the files
Read `shared/product-and-files.md`.

## 5. The take prompt: the base structure
Follow `${CLAUDE_PLUGIN_ROOT}/shared/prompt-structure.md`, block by block: REFERENCES, CRITICAL, SCENE, FORMAT, a SHOT block per shot (START, ACTION, OPTICS, CAMERA, LIGHT, END), STYLE, LOCATION, AUDIO, CONSTRAINTS. `example-long-take.txt` still shows how we word the people, voices and lines, but its block order is replaced by this one.

For a soap take also:
- **REFERENCES**: places say what to keep and the light. People say "the large portrait is the face", their body and their outfit for this location. End with "the blank oval on the standing figure is never drawn".
- **CRITICAL**: C1 gives the shot lengths in order; every cut changes the angle and framing, and two neighbouring shots never share an angle. Every person gets a body and size line. All lines are listed once, in order.
- **SHOT ACTION**: who looks at whom while speaking and listening. The line goes in its shot as `NAME (how they say it, eyes on X): "line"`. The last word ends half a second before the take does.
- **SHOT CAMERA and STYLE S2**: each shot's CAMERA line says handheld or locked for that moment's energy, and S2 names which shots are handheld, e.g. "shots 1-2 locked tripod; shot 3 subtle handheld; shots 4-5 handheld, the operator follows the action, whip pan on the slap; shot 6 smooth slow dolly."
- **STYLE S6** is the acting task for each person: wants, because, against, plays it as. Nobody plays to the camera; nobody looks into the lens (except in the CTA).
- **AUDIO**: accent, age and texture for each voice. "Each voice stays the same voice for the whole video. Lip sync is exact. No music, score or drone. No narration." (Leave out "no narration" when the take has a voice-over.)
- **CONSTRAINTS**: "Two hands with five fingers each. No subtitles, no captions, no on-screen text, no logos, no watermark."

The prompt can be long: a 15-second take with four shots runs about 8,000 to 13,000 characters.
