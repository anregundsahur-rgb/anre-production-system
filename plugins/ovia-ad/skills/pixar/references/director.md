# Pixar director's script

Premium 3D animated film. The base is soap opera drama, **pushed more exaggerated**. The writer's words stay unchanged.

## 1. Break every line into shots
- A new shot about every 2 to 2.5 seconds: about 6 shots in 15 seconds. Every shot shows one clear action that acts the line out literally.
- One clip = 8 to 15 seconds in one prompt, hard cuts inside, at most 3 or 4 places. Each hook is its own clip or clips, the CTA too.
- The hook puts the stakes, the promise and the pink cup in the first 10 seconds.
- **A soap opera hook in the Pixar look.** When the story has a hot or betrayal scene, every hook opens on it, full screen from the first frame, never small on a TV or a phone. Then a smash cut or a fast pull-back to the one who is hurt and the room. Up to 2 seconds without words may come before the first line. No such scene in the story: open on its most shocking picture the same way. Never invent an affair.
- **How hot:** hungry kissing, kisses on the neck, hands on an open-shirt chest, pulled in by the waist. Both are clearly adults, clothes stay on, nothing explicit. When the same scene is in the body, write it at the same heat.
- A time jump is shown in the picture (other clothes, other light) or on a black card between clips. Her clothes change by day.

## 2. Acting
- Big and readable: tears that fall, a chin that quivers, a jaw that drops, a full double-take. Never a mild expression.
- **Medium and full shots carry the scenes** and SHOW the body, before and after. Close-ups only at the peaks, about 1 shot in 5. Between them, hands and props: a ring that will not fit, a trembling spoon.
- Listeners stay alive: they blink, breathe, react.
- **A voice-over line plays over closed lips.** Give her something to do. Never a shot where she faces the camera as if talking, and no open-mouth laugh into the lens.
- **Outfits and props per scene.** In `refs`, give a clip only the sheet of the outfit worn in that scene, and name the outfit in the shot: a second sheet leaks into the picture. At a party, write what every guest holds, or one person's drink spreads to all.
- The villain is attractive and truly a villain. Whoever asks about the drink, or is handed it, is clearly overweight.

## 3. The body
- **Before: very heavy**, about 230 pounds, double chin, big belly, in every early clip she is in.
- **After: extreme.** Thin, about 125 pounds, US size 2 to 4, glamorous, younger, restyled: another silhouette even in a thumbnail, shown in medium and full shots. Say in the prompt which one she is, and that the other body is a failed take.
- The reveal: the villain freezes, stares and walks to her mesmerized; the others stare too. Only then her line.
- "You were bigger than me" gets a flashback shot of her at the old size.

## 4. Camera
- Smooth and fluid on every shot; the mood picks the move. A short push-in or drift on a hurt; a whip, crash-in or orbit on a shock or a joke.
- Write the lens, the height and the move: "28 mm lens, low on the drive, craning up the steps". Two neighbouring shots never share an angle or a move, also from one clip to the next.
- **Object transitions**: end a scene pushing into an object (the pink cup, a door, a phone screen) until it fills the frame, and start the next one pulling back out of a matching one.
- **Bullet time** on the one or two biggest beats: "time is frozen, everything holds mid-motion, the camera arcs 180 degrees around her".
- Never write "slow" for camera or acting; it makes the clip look laggy. Say how far: "a steady push-in, half a step".
- Light: bright and motivated, faces brightest. Dark blue at the lowest point, gold at the payoff.

## 5. The three styles
**Acted.** Dialogue as `NAME (voice, how): "line"`, one speaker per line, each line once, the named person on camera. At most about 2.5 words a second.

**Narrated.** The narrator is recorded on their own, and every clip is silent: no quoted lines, "Nobody speaks; mouths stay closed."
1. Put the narrator's words in `prompts/VO_BODY.txt` (and one per hook), plain text, no names or notes, numbers written the way they are said. At most 4,500 letters a file.
2. In `batch.json`: `"narration": [{"key": "VO_BODY", "for": "body", "voice": "Brian", "speed": 1.0}, {"key": "VO_H1", "for": "Hook1_Name", "voice": "Brian"}]`. Voices: Brian (deep man), Sarah, Matilda, Jessica, Laura (women).
3. Right after the yes to the director's script, run `voice BATCH`. It prints how long the narration is next to how long the clips are. Set the clips' seconds so the clips are a little longer, run `check`, then show the cast.
4. `join` gives the silent body and the narration as separate files. The editor lays the voice on.
A character may still talk on camera in a narrated ad; then that line is acted, not narrated.

**Song.** The music is made separately. Never ask for the song. Every clip is silent: 2 or 3 shots for each sung phrase that act the words out literally. Put the sung lines of that clip in its SCENE line inside single quotes, word for word, so the check can see that no line was forgotten.

## 6. The clip prompt: these blocks, in this order
1. "A scene from a premium 3D animated feature film. 15 seconds, 6 shots with hard cuts between them. Vertical 9:16."
   Right after it, one **SHOTS** line: each shot's seconds, in order ("SHOTS: 1) 0-2.5 s, 2) 2.5-5 s ...").
2. **REFERENCES**: `Image1 is ...` to `ImageN is ...`, in the same order as `refs`. Place: "keep its layout, materials and light; it has no people in it". Person: who, body, clothes, "its large portrait is the only face; the blank-faced figures show the body, hair and clothes; the grey studio of the sheet never appears".
3. **SCENE**: what happens and the feeling.
4. **CHARACTERS**: how each one behaves here.
5. **LOOK** and **ANIMATION**: copy both blocks from the example as they are.
6. **CAMERA** and **LIGHT**. LIGHT includes one **COLOUR** line in the 70/20/10 form ("70% warm golden hour, 20% soft violet shadows, 10% accents: the pink cup and her yellow dress"). Then one **WORLD** line: what keeps moving behind the characters the whole clip, also while they talk (birds, leaves, people passing, light shifting).
7. **The shots**: `0.0s to 2.5s, SHOT 1: ...` then `2.5s: hard cut.` Each: who, where, the action, then `Camera: lens, height, move.`
   Each shot also says where it starts and ends, the framing with the view angle and the head on the top third line, and its own `Light:` line (source, direction, quality).
8. **SOUND**: the named sounds. Silent clip: "Nobody speaks, sings or talks aloud; mouths stay closed. No music, no voice-over."
9. **PHYSICS**: real weight, two hands with five fingers each, every prop stays one object.
10. **RULES**: "Everyone is fully dressed. No subtitles, no captions, no on-screen text, no numbers, no logos, no watermark." When the product is shown, the only writing is its real print.

## 7. CTA
She talks to the viewer, framed like a phone video, not cinema. Write "the picture is what her front camera sees; only her arm reaches toward the lens and leaves through the bottom corner". Never write that she holds her phone: it gets drawn into the picture. Name the pink drink in her hand in every shot, or it disappears.

**Plan the b-roll from the start**, silent, about 22 seconds in all (about $5), inside the $100. The same room as the CTA:
- Making the drink, from her own eyes: she tears the packet, the pink powder pours into ice water, she stirs, lid and green straw, a sip.
- The product alone, large, its label sharp.
- She holds the product at her chest, label to the camera, a whole hand around it.
In `batch.json` they are takes of their own. They are not in the body: give each its own row in `hooks`, named `Broll_...`, so `join` delivers it as its own file.

**Keep it short.** Each of these is one line. Every character keeps their body and size words in every clip; a name or tag alone makes a heavy character come out thinner. Keep the acting notes and eyelines.
