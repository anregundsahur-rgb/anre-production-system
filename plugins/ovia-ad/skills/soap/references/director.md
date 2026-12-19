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

## 4. The product, the wording and the files
Read `shared/product-and-files.md`.

## 5. The take prompt: these blocks, in this order
Model to follow: `example-long-take.txt`, a take locked as the team standard.

1. **Sound**: who is heard, the action sounds, the room. "No music of any kind."
2. **Format**: "Vertical 9:16 live-action TV soap opera scene, 45 seconds, filmed on a cinema camera, N locations: A (0-7s), B (7-15s). N hard cuts inside this one video, exactly at the seconds stated; every cut changes the camera angle and framing; two neighbouring shots never share an angle."
   Right after it, one **SHOTS** line: each shot's seconds, in order ("SHOTS: 1) 0-3.6 s, 2) 3.6-8.4 s, 3) 8.4-11.4 s, 4) 11.4-15 s").
3. **Reference media**: "N images, zero audio, zero video." Then `Image1 is ...` to `ImageN is ...`, in the same order as `refs`. Places: what to keep, the light, its seconds. People: "the large portrait is the face", body, outfit per location. End with "the blank oval on the standing figure is never drawn".
4. **Characters**: one line each, who they are in this scene.
5. **Voices**: accent, age, texture per person. "Each voice stays the same voice for the whole video."
6. **Acting task** per person: SCENE / MOTIVE / GOAL / OBSTACLE / TACTIC.
7. "Every face shot says where the eyes look; nobody looks into the lens." (Not in the CTA.)
8. **FIRST FRAME**: exactly what the first frame shows.
9. **Beats**: `(0-1s): ...`, then `HARD CUT at 1s - (1-3s): ...`. Shot size, angle, who is in frame, what they do, then `NAME (how they say it): "line"`. The last word ends half a second before the take does.
   In each beat also write: where the shot starts and where it ends; the framing with the view angle and the head on the top third line ("medium close, eye level, her head on the top third line"); and one **LIGHT** line (source, direction, quality: "low sun behind her, rim on her hair, soft bounce on faces").
10. **Order**: "Each line is spoken once, by the person named, in this order. No line is repeated, added or left out. Lips move only while their own line is spoken."
11. **Style**: real live-action American TV soap opera, natural colour, true skin with pores, shallow depth of field. "Two hands with five fingers each. No subtitles, no captions, no on-screen text, no logos, no watermark."
   Add one **COLOUR** line for the whole take in the 70/20/10 form ("70% warm late-afternoon gold, 20% deep teal shadows, 10% accents: the pink cup and her red scarf") and one **WORLD** line: what keeps moving behind the people the whole time, also while they talk ("people pass behind, steam off the coffee, leaves shift in the light").
12. **Audio**: only the lines, breaths and named sounds. "Lip sync is exact. No music, score or drone. No narration." (Leave out "no narration" when the take has a voice-over.)

**Keep it short.** Each of these is one line. Every character keeps their body and size words in every take; a name or tag alone lets a heavy lead come out thinner. Keep the eyelines and the acting task. Longer prompts did not give better lines or eyelines in our test.
