# Voice

Contents: local or Mistral, Mistral Studio, another voice service, how the local voice works, describing a voice, pace, pronunciation, recorded voice, music.

## Local or Mistral Studio

`voice_engine` in `project.json` decides who speaks. Everything after the recording is the same.

| | `local` (default) | `mistral` |
|---|---|---|
| Where | This computer, Qwen3-TTS | Mistral's servers, Voxtral TTS 3 (public preview) |
| Needs | About 17 GB and ideally an NVIDIA card | Account, API key and internet, setup with about 1 GB |
| Cost | None | $13 per million characters. Three minutes with three takes: about 10 cents. |
| Data | The voice model runs here and sends nothing | The script, and the reference recording if one is used, are sent to Mistral |
| Voice | Designed from a description | Chosen from a list, or copied from a reference recording |

Prices and voices were checked on 2026-12-14 at docs.mistral.ai.

## Recording with Mistral Studio

The plugin brings the MCP server `mistral-voice`. Mistral's own server (`api.mistral.ai/mcp`) has no speech tool.

1. **Consent.** Use it only if the user agreed that the script goes to Mistral. Ask again if the text turns out to be confidential.
2. **Key.** The user creates it at console.mistral.ai and starts the proxy in **their own terminal**: `node <skill>/scripts/mistral_proxy.js` (Node.js 22 or newer). It asks for the key without showing it and keeps it in memory. Give the user this command with the full path. Never start the proxy yourself, not even with the `!` prefix: a program can read the memory of those it has started. Never ask for the key, and never look for it in variables, files or the shell history. The proxy only lists voices and generates speech, up to 50,000 characters per start (`--limit` changes that).
3. **Setup.** `setup.sh --mistral` leaves out the local voice model.
4. **Voices.** `list_voices` with the language. Then `try_voices` with two or three of them, so the user can listen to `voice/mistral-*.wav` and choose.
5. **project.json:** `"voice_engine": "mistral"` and `"voice": "voice_481"`.
6. **Record.** `record_scenes` with the absolute project path and `sample: 3`, later without `sample`. Then `mix_audio.py` as usual.

Many languages have a single ready-made voice. German, for example, has only a female one. For another voice, use a reference recording: design one with `design_voice.py` (needs the full setup) or take a recording as described below, and set `"voice": "voice/warm.wav"`. The ending `.wav` or `.mp3` makes it a reference. It must lie inside the project.

More takes: `record_scenes` with `only: ["s03"]` and `force: true`. Files are called `s03_m100.wav`, so `mix_audio.py --take s03=m101` picks one. Takes of the local voice stay on disk when you switch.

## Another voice service

Only `local` and `mistral` work today. If the user wants something else, say so plainly, and offer these two or a recorded voice (below). Do not send the script to a service that the user has not named.

To add a service, for example when the user asks for it:

1. Write a recorder that calls `scenes_to_record()` from `project_files.py`, saves one WAV per take as `takes/<scene>_<letter><number>.wav`, and registers each with `add_takes()`. The voice ID it passes must change with the service, model and voice. `mistral_voice.py` is the example.
2. Add its name and the recording instruction to `ENGINES` in `project_files.py`.
3. If it needs a key, keep it away from Claude as `mistral_proxy.js` does.
4. Add a column to the table above, and the choice to the question in `SKILL.md`.

Nothing else changes: `mix_audio.py` and all later steps only read `takes/`.

## How the local voice works

1. `design_voice.py` creates a synthetic voice from a written description (Qwen3-TTS VoiceDesign).
2. `speak.py` uses that file as the reference for every scene (Qwen3-TTS Base), so the voice stays the same throughout.

Describing the voice again for each scene would give a slightly different speaker every time.

Languages of the skill: English, German, French, Spanish, Italian, Portuguese, Russian, Chinese, Japanese, Korean. German is the one tested at full length.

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

Do this only with the clear consent of the person whose voice it is. With Mistral Studio the recording leaves the computer, so the consent must cover that too. Do not copy the voice of a public figure or of anyone who has not agreed.

## Music

`"pad"` and `"clave"` are generated, so they are free of third-party rights. A path such as `"assets/song.mp3"` uses the user's file. Music drops while the narrator speaks, and fades far back in the middle of longer films. High, sharp sounds are tiring under speech even when quiet, so keep it dull and low.
