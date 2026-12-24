# Sound: cinematic, real recordings, CC0
Levels are handled by `finish.py`: voice first, music about 12 dB under it and ducking while he speaks, final mix -14 LUFS.

`sound.json`: `{"music": "tension-1", "music_db": -27, "music_from": 0, "ambience": "amb-garden-1", "ambience_db": -34, "caption_y": 1395, "sfx": [{"name": "impact", "t": 12.4, "gain": 0, "len": 3}]}`

- `scene.py` already logs an effect for every drop, pop and whip (`sfx-auto.json`). Add the rest by hand: digging, pouring, splashes, engines, cracks, the big failure, the final reveal.
- A name without a number picks a variation automatically. Library: `assets/sfx/`, `assets/music/`.
- Shape: hook hits at once (impact + whoosh); a dip in the music just before each failure; `impact` + low `thunder` for the two or three biggest moments only; a warmer or bigger track feel for the payoff. 35-60 effects in a minute is normal; keep pops quiet.
- Ambience fits the place. Change of place = change of ambience (add it as a long `sfx` with `len`).
- I cannot listen. Check levels by measurement, and ask the user to judge the music choice by ear on the first short.

More sounds: `python $S/get_sound.py sfx NAME "search words" MIN MAX COUNT` (Openverse, has a daily limit; respect it), bigsoundbank.com (`/UPLOAD/mp3/<number>.mp3`, check that the page says CC0), opengameart.org (CC0 filter). Add every file to `assets/SOUND-LICENSES.csv`.
