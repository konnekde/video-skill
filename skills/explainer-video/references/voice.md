# Voice

## How it works

1. `design_voice.py` creates a synthetic voice from a written description (Qwen3-TTS VoiceDesign).
2. `speak.py` uses that file as the reference for every scene (Qwen3-TTS Base), so the voice stays the same throughout.

Describing the voice again for each scene would give a slightly different speaker every time.

Languages: English, German, French, Spanish, Italian, Portuguese, Russian, Chinese, Japanese, Korean. German is the one tested at full length.

## Describing a voice

Write the description in English and cover age, sex, pitch, accent, situation and pace. This one worked well for a talk:

> A native German male speaker in his forties with a warm, resonant baritone voice. Standard German pronunciation without accent. He speaks like an experienced conference speaker on stage: calm, engaging, unhurried, clearly articulated, with natural sentence melody and smoothly connected words.

Name the language of the video in the description, otherwise an accent can slip in. Do not name real people. The reference text should contain a question and a statement, last 8 to 12 seconds, and be in the video's language.

## Pace

- Natural for a talk is 115 to 140 words per minute. `pace.target` guides the choice of take. Takes above `pace.max` are slowed down by at most 12 %, because more becomes audible.
- "Words too fast, pauses too long" is the typical complaint about synthetic speech. It comes from recording sentences separately and adding fixed pauses. Do not go back to that: record whole scenes.
- If a scene still feels rushed, shorten its text.

## Pronunciation

Abbreviations, names and foreign words can go wrong. Give the spoken form: `- The WHO {say: The W H O} was founded in 1948.` Only the voice uses it. The screen and subtitles show the normal text.

`mix_audio.py` prints how well each take matches the script. It also names every passage that was heard differently, for example `Fäulnis -> Vollnis`.

- **Same sound, other spelling** (`Fäulnis -> Feulnis`) or a name: normal, nothing to do.
- **Another word:** probably mispronounced, even when the score is 0.97, because one word hardly changes the score. Record more takes with `speak.py --only s02 --force --seed 200`. They are added to the existing ones. If every take fails, use `{say: …}` with a spelling that sounds right, or choose another word.

Tell the user about words that stay doubtful, so they can listen to exactly those.

## A recorded voice

A user can have the film spoken in their own voice. Put a clean recording of about 10 seconds at `voice/<name>.wav`, add its exact wording to `voices.json` under `"recordings": {"<name>": "…"}`, and set `"voice": "<name>"`.

Do this only with the clear consent of the person whose voice it is. Do not copy the voice of a public figure or of anyone who has not agreed.

## Music

`"pad"` and `"clave"` are generated, so they are free of third-party rights. A path such as `"assets/song.mp3"` uses the user's file. Music drops while the narrator speaks, and fades far back in the middle of longer films. High, sharp sounds are tiring under speech even when quiet, so keep it dull and low.
