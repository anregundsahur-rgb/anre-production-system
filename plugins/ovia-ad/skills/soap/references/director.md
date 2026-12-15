# Director's script: from the writer's words to filmable takes

The script says what happens. The director's script says exactly how it is filmed. **The writer's words stay unchanged. Their visual notes are intent, not instructions**: keep the feeling they want, then direct it so the video model can film it.

## 1. Group the lines into takes
- One take = 2 to 45 seconds, filmed in one go with hard cuts inside. Aim for about 45 s in the body.
- About 110 spoken words at most in 45 s. The check warns above 2.5 words a second and refuses above 2.9.
- At most 3 locations in a take. Group neighbouring scenes that share people.
- Each hook is its own take, 10 to 20 s. The CTA is its own take.
- A time jump ("Two months ago", "Week 4") is a black card between takes, never text inside a clip.

## 2. What you add to the script
- **Camera by mood.** A push-in on a hurt, a crash-in on a shock, a wide when the room turns on her, a close-up of the villain reacting. Two neighbouring shots never share an angle, also from one take to the next.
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

## 4. The product
- **Pink drink**: tall clear plastic cup, flat clear lid, dark green straw, translucent red-pink iced drink. No logo, never a glass. Reference `plugin:PINK_DRINK_LOCK.png`; say "take only the cup and the drink; the hand, bracelet and wall of that image do not appear".
- **Dry Ovia powder is PINK** in every pour, stick and spoon shot. Write "pink powder".
- **Show the real product** with `plugin:STICK_FRONT_NO_TEAR.png`, `plugin:STICK_FRONT_TORN.png`, `plugin:STICK_BACK_NO_TEAR.png`, `plugin:JAR_FRONT.png`, `plugin:JAR_OPEN_WITH_STICK_CLEAN.png`. `plugin:DETAILS_STICK_FRONT.png` and `plugin:DETAILS_JAR_LABEL.png` are for clear print only.
- **Hands really hold things.** "The cup stands flat on the counter, one hand wrapped around its side." "Her whole hand wraps the middle of the cup, four fingers in front, thumb behind."

## 5. The take prompt: these blocks, in this order
Model to follow: `example-long-take.txt`, a take Anre locked as the standard.

1. **Sound**: who is heard, the action sounds, the room. "No music of any kind."
2. **Format**: "Vertical 9:16 live-action TV soap opera scene, 45 seconds, filmed on a cinema camera, N locations: A (0-7s), B (7-15s). N hard cuts inside this one video, exactly at the seconds stated; every cut changes the camera angle and framing; two neighbouring shots never share an angle."
3. **Reference media**: "N images, zero audio, zero video." Then `Image1 is ...` to `ImageN is ...`, in the same order as `refs`. Places: what to keep, the light, its seconds. People: "the large portrait is the face", body, outfit per location. End with "the blank oval on the standing figure is never drawn".
4. **Characters**: one line each, who they are in this scene.
5. **Voices**: accent, age, texture per person. "Each voice stays the same voice for the whole video."
6. **Acting task** per person: SCENE / MOTIVE / GOAL / OBSTACLE / TACTIC.
7. "Every face shot says where the eyes look; nobody looks into the lens." (Not in the CTA.)
8. **FIRST FRAME**: exactly what the first frame shows.
9. **Beats**: `(0-1s): ...`, then `HARD CUT at 1s - (1-3s): ...`. Shot size, angle, who is in frame, what they do, then `NAME (how they say it): "line"`. The last word ends half a second before the take does.
10. **Order**: "Each line is spoken once, by the person named, in this order. No line is repeated, added or left out. Lips move only while their own line is spoken."
11. **Style**: real live-action American TV soap opera, natural colour, true skin with pores, shallow depth of field. "Two hands with five fingers each. No subtitles, no captions, no on-screen text, no logos, no watermark."
12. **Audio**: only the lines, breaths and named sounds. "Lip sync is exact. No music, score or drone. No narration." (Leave out "no narration" when the take has a voice-over.)

Wording that matters:
- Write every spoken line exactly as `NAME (how): "line"` with straight quotes. The check reads those lines against the script.
- Never write "slow" for a camera or body move. Name the move and how far it goes.
- Hard words keep their real spelling inside the quote, with a note right after it: `She says Estrogen clearly, ESS-tro-jen.` / `She says yerba mate as two clear words, YER-bah MAH-tay.` For serotonin use this locked note, word for word: `Pronunciation: serotonin is the brain chemical, said slowly and clearly in four syllables like the words Sarah, toe, nin run together, stress on TOE, the second vowel a clear oh sound, never serotinin.`
- No hyphen inside a spoken term: write `GLP one` and `five HTP` in the quote.
- No readable numbers on clocks or screens.

## 6. batch.json
```json
{
  "name": "BATCH#1530_LeftAtTheAltar",
  "format": "soap",
  "cast": [
    {"key": "KITCHEN", "aspect": "9:16", "refs": []},
    {"key": "DANA_FACE", "aspect": "3:4", "refs": ["refs/dana_clothes.png"]},
    {"key": "DANA", "aspect": "16:9", "refs": ["cast/DANA_FACE.png", "refs/dana_clothes.png"]}
  ],
  "takes": [
    {"key": "H1", "seconds": 15, "refs": ["cast/KITCHEN.png", "cast/DANA.png"]},
    {"key": "LT1", "seconds": 45, "refs": ["cast/KITCHEN.png", "cast/DANA.png", "plugin:PINK_DRINK_LOCK.png"]}
  ],
  "body": [{"card": "TWO MONTHS AGO"}, "LT1"],
  "hooks": {"Hook1_Altar": ["H1"]}
}
```
- Every cast item and every take has its prompt in `prompts/<KEY>.txt`.
- `refs` order is the Image1, Image2 ... order in that prompt.
- A hook holds only its own take and its own cards, never the body.

## 7. director_script.md
Title, then one table row per take (`| Take | Sec | Places | People | What we see |`), the cards and where they go, and the order of the body and hooks. This is what the editor says yes to.
