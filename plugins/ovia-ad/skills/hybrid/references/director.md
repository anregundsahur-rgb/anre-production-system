# Hybrid UGC: director's script

Two looks, cut against each other, never mixed inside one picture:
1. **Phone clips, most of the ad.** They look like videos from strangers' phones: ordinary rooms with clutter, flat colour, everything sharp.
2. **Premium animation, only where the words explain how it works.** A glass-like body on dark navy with glowing organs.
If a phone clip looks lit, posed or cinematic, it looks like a soap and it is wrong.

## Pace, measured from a finished team edit
- 89 pictures in 114 seconds: about 1.1 seconds each, most between 0.8 and 1.9. Animation and before/after stay about 2 seconds.
- A new picture for each short phrase; 2 or 3 for a key line. About 3 of every 100 pictures were animation; use more only when more lines explain the body.
- Clips are made 4 seconds long (Muse 2's shortest) and the editor keeps the best second. One clip is about 24 credits and its start picture about 20, so plan 60 to 80 clips, hooks included. The editor can use two moments of a good clip.

## The narrator
1. Their words go in `prompts/VO_BODY.txt` and one file per hook, plain text, numbers written the way they are said.
2. In `batch.json`: `"narration": [{"key": "VO_BODY", "for": "body", "voice": "Matilda", "speed": 1.0}]`. Voices: Sarah, Matilda, Jessica, Laura (women), Brian (man).
3. Right after the yes to the director's script run `voice BATCH`; it prints how long the voice is. Then make the pictures.
4. `join` gives the silent clips in script order and the voice as its own file. The editor cuts them together.

## The shot list
One row per phrase in `director_script.md`: the words, phone or animation, what we see, whose eyes. Key = line and letter (`L04A`). Rules:
- Show what the words say, plainly: jeans that will not button, food pushed away at a desk, a full pantry at night, jeans in the trash, the pink drink from her own eyes.
- **A different woman in every phone clip**, 44 to 57, all kinds of skin and hair, normal faces. Heavy where the line is about the problem, slim where it is about the result. One returning woman is fine for the result and the end.
- Two neighbours never share an angle or a room. Mix: her own hands, a belly or waistband close-up, a mirror picture, filmed by a friend, across a table.
- The pink drink only on lines about the product. Jar and stick at the end.
- A hook line gets a staged gag, not a plain picture.

## Start pictures (`cast` in batch.json, one per shot, aspect 9:16)
A phone clip starts from a REAL phone video frame. Search gridbank.io in the editor's Chrome by what is seen ("woman taking out trash outdoor bin"), one page at a time, and save one frame per shot in `refs/`. Never take pages in bulk. No GridBank: ask the editor for frames from their own phone. Never invent one from text.
```
Image 1 is a real frame of someone's phone video, and it is the picture to reproduce exactly: keep its place and every object in it, its camera position, height and angle, its framing and crop, its light, and its image quality, the same ordinary, unfiltered phone-video look. Keep the clothes exactly as worn in image 1. Change ONLY what is listed.
The person in image 1 is replaced by a different, invented woman: <age, skin, hair>; <build>. She is in the same position and pose. <The prop in her hand and what it does.> She looks at <something in the room>, never at the camera.
Any caption, sticker or logo on the picture is gone. Ordinary real-looking woman with natural skin; the face of the real person is never kept. Natural five-finger hands.
```
With the drink: image 2 = `plugin:PINK_DRINK_LOCK.png`.
Before/after: one picture, a straight line down the middle, same woman, same room, a different outfit on each side. Left clearly heavy, right clearly slim.

An animation shot starts from `plugin:MEDICAL_FIGURE.png`, so it is the same glass figure in the whole ad:
```
Image 1 is a frame from a premium 3D medical animation: it is the authority on the style and on the figure. Make a NEW frame of the same animation, vertical 9:16, from a different camera position: <a close-up of the stomach, the pink drink flowing in, tiny golden lights rising out of it>. Crisp fine detail, soft rim light, deep navy background. One brain, one stomach, one coil of intestine, each in its right place. No text, labels, arrows or numbers.
```

## Clip prompts
Phone clip, 3 seconds, refs = its own start picture:
```
One short vertical 9:16 clip filmed on a phone, from a real woman's camera roll. 3 seconds, one continuous shot, no cuts.
Image1 is the exact first frame: keep its people, place, clothes, props and framing. Nothing new appears.
The phone is held still by a friend or propped up. <Or: seen from her own eyes, her hands in front.>
Raw phone video: no filter, no colour grade, no beauty smoothing, no background blur, a little sensor noise, real-time speed.
ACTION: <one small physical action with a payoff: she pulls the two sides of the waistband together, they stay a hand apart, she lets go and drops her head back.>
Nobody looks at the camera. Nobody speaks; mouths stay closed. Every body keeps its build.
SOUND: the phone's own microphone: <two object sounds>. No words, no music.
```
Animation clip, 4 or 5 seconds, refs = its own start picture: "One shot from a premium 3D medical animation. Image1 is the exact first frame. The camera pushes in a hand's width, perfectly steady. The figure stays still like glass. ACTION, in order: <what flows, where it arrives, what lights up>. Organs keep their number and place. No text. Only soft room tone."

## Ask before the first yes
Put all start pictures side by side. Could each phone picture be a stranger's real video? Is one woman there twice? Are two neighbours the same angle? Is the after body clearly smaller than the before? Change the picture first; a still costs about 20 credits, a clip about 141.

## Honest ads
The women are AI actors, not customers. Animation shows an idea, not proof: no cure, no drug name, no health promise. Point out a risky line with the director's script; do not change it yourself.
