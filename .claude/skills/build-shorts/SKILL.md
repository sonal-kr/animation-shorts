---
name: build-shorts
description: Make a 60-second vertical 3D "how it's built / why it's built that way" animation short, end to end, in the user's SelfBuilt style. Use in this folder whenever the user asks for shorts topics, locks a topic, wants a voiceover script, uploads a voiceover, or asks to render, fix or finish a short.
---

# Build shorts

The user locks a topic, records the voiceover, and gets back a finished 1080x1920 MP4. The bar is **equal to the reference shorts**, not a simpler version of them. Quality beats speed: cloud renders may take hours.

Each short lives in `videos/<slug>/`. Work out which step it is on from the files there, then continue.

| Step | Do | Read first | Stop for the user? |
|---|---|---|---|
| 1 Topics | Give exactly 5 topics | `references/script.md` | Yes: they lock one |
| 2 Script | Write and fact-check the script | `references/script.md` | Yes: they record it |
| 3 Timing | `words.py` | below | No |
| 4 Scene | Storyboard, assets, `scene.py`, local stills | `references/style.md`, `references/scene.md` | No |
| 5 Cloud stills | 8-12 stills, fix, repeat | `references/scene.md` | Show them once, then go on |
| 6 Full render | 20 machines, no idle ones | below | No |
| 7 Finish | Sound, captions, check, deliver | `references/sound.md` | Deliver |

All commands run from the project root. `S=.claude/skills/build-shorts/scripts`

**2 Script.** Save `script.txt` with yellow caption words marked `*like *this` (one star per word) and `voiceover-text.txt`, the same text without stars. Show the clean text in chat, ready to paste into ElevenLabs. Ask for the audio file, any name; copy it to `videos/<slug>/voiceover.mp3` (or .wav).

**3 Timing.** `python $S/words.py videos/<slug>`. Under 85% matched means the recording differs from the script: read what was heard, correct `script.txt` to what is really spoken, run again. The voice is never re-timed or cut; the picture follows it.

**4 Scene.** Write `storyboard.md`: one row per sentence with word cue, what the viewer sees, camera, sound. Then `assets.json`, `python $S/get_asset.py sync videos/<slug>`, `scene.py`. Check quickly here (about 40 s a frame):
`tools/blender/blender.exe -b --factory-startup -P .claude/skills/build-shorts/blender/render.py -- videos/<slug> --list 50,200 --samples 16 --percent 25 --out videos/<slug>/look`
Run local renders in the background, one at a time: the PC has 4 GB of memory.

**5-6 Cloud.** `python $S/cloud.py busy` first. The 20 machines are shared with the user's other videos; never cancel their runs. No machine may stand idle while shorts are waiting: start several finals with `cloud.py queue <slug> <slug> ...`, in that order. Each short starts the next one by itself when its last piece starts, also with the PC off; the waiting shorts are only in the `next` list of the running one, not in `gh run list`. Never start a final that is running or in that list. Test frames and drafts use 10 machines and wait for free machines: `cloud.py stills <slug> 30,400,900`, `cloud.py draft <slug>` (small moving preview). Then `cloud.py full <slug>`, `cloud.py get <slug> RUN_ID`. Only scene code, asset names and word timings are uploaded, never the voiceover. If pieces fail, `gh run rerun RUN_ID --failed` repeats only those.
If this folder is not connected to GitHub yet, ask before creating the repo: it must be public for enough free machine time, so the scene code and the words of the script are visible to anyone.

**7 Finish.** Write `sound.json`, then `python $S/finish.py videos/<slug> --clip videos/<slug>/cloud/picture/picture.mp4`. Then `python $S/check.py videos/<slug>/<slug>.mp4`, fix every FIX line, open `sheet.jpg` and check:
- every spoken noun or action is visible within 0.3 s of its word; captions match the voice and never cover the subject
- no frozen stretch over 1 s, no floating, clipping, flicker, black frames or empty backgrounds
- side by side with `references/look/*.jpg`, it holds up in detail, light and colour
- 1080x1920, 30 fps, length = voiceover + 0.6 s, about -14 LUFS, peak at or below -0.5 dB
- every sound used is in `assets/SOUND-LICENSES.csv`

Then add the topic to `videos/TOPICS.md` and send the MP4 with a title, a one-line description and 3-5 hashtags. Report plainly anything that falls short of the references.

## Fixed choices
- Character: the original builder in the kit (white hard hat, orange stripe, moustache, teal sweater, navy dungarees). Never the hard-hat figure or "Selbstgebaut" shirt from the references.
- Music and effects are real recordings, cinematic, CC0. Never synthesise them in code.
- 3D assets come from Poly Haven (CC0) or are modelled in `scene.py`.
