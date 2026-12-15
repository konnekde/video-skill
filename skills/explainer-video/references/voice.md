# Voice

Contents: local or Mistral, Mistral Studio, delivery settings (Mistral), another voice service, how the local voice works, describing a voice, pace, pronunciation, recorded voice, music.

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
6. **Delivery.** Ask for the wanted style and set `delivery` (next section). Try it on the sample first.
7. **Record.** `record_scenes` with the absolute project path and `sample: 3`, later without `sample`. Then `mix_audio.py` as usual.

Many languages have a single ready-made voice. German, for example, has only a female one, but the user's account may hold own voices: `list_voices` shows them. For another voice, use a reference recording: design one with `design_voice.py` (needs the full setup) or take a recording as described below, and set `"voice": "voice/warm.wav"`. The ending `.wav` or `.mp3` makes it a reference. It must lie inside the project.

More takes: `record_scenes` with `only: ["s03"]` and `force: true`. Files are called `s03_m100.wav`, so `mix_audio.py --take s03=m101` picks one. Takes of the local voice stay on disk when you switch.

## Delivery settings (Mistral)

How the voice sounds is set by more than the voice. Mistral offers settings that change mood, strength and pace, and a voice that sounds flat or lifeless is usually solved here, not by another voice. Never tell the user the voice has no style settings. Ask for the wanted style (for example calm and warm, like a documentary narrator, or lively), offer two or three variants as samples, and let the user listen. They go into `project.json`:

```json
"delivery": {
  "expressiveness": 2.5,
  "tags": "[emotion=warm][pace=moderate]",
  "scenes": {"s02": "[emotion=confident][pace=moderate]"},
  "pronunciation": {"konnek": ["k", "ɔ", "n", "ɛ", "k"]}
}
```

- **`expressiveness`**: 1.0 to 5.0. Higher values give stronger delivery but trade away voice similarity and stability. Start with the default, raise it if the emotion does not come through, lower it if the speech sounds forced. Very high values made takes differ from each other in a test, so keep it moderate (2 to 3) for a calm, professional style.
- **`tags`**: one `[emotion=...]` and one `[pace=...]` tag, written before the text of every scene. They are not spoken. Emotions: amused, angry, anxious, apologetic, appreciative, assertive, bored, calm, confident, confused, critical, curious, determined, disappointed, disgusted, excited, frustrated, grateful, happy, hopeful, playful, proud, reflective, resigned, sad, sarcastic, skeptical, somber, surprised, tense, tired, urgent, warm, wistful. Pace: very-slow, slow, moderate, fast, very-fast. Mistral ignores unknown values without a word, so `record_scenes` refuses them.
- **`scenes`**: tags for single scenes, replacing the project tags. Use it when a scene does not sound like the others, for example when the middle of a film turns "dreamy" or louder than the opening. Settings that fit the first scene do not always fit the others.
- **`pronunciation`**: one list of phonemes (IPA, one string per phoneme) per word, sent only with scenes that contain the word. One invalid phoneme makes Mistral reject the whole request. Diphthongs and affricates are one entry (`oʊ`, `tʃ`), use ASCII `g`, and stress or length marks are not accepted. The user can also keep a list in Mistral Studio; a word there can be refused by the content filter (below), so test it.

The tags are documented as tested for English only, and as untested but expected to work in French, German, Spanish, Italian, Portuguese and Hindi. For other languages, listen before recording everything. Source: docs.mistral.ai/studio/audio/text-to-speech (emotion tags, custom pronunciation), checked 2026-12-15. `instruction` (free-text style) and `conversation_history` are not available for these voices or need a preset voice, so they are not offered.

Changing any of this records the affected scenes again. Takes of the old settings stay on disk.

What was learned when tuning a voice:

- Takes of the same settings still differ. Record several takes per scene and let the user choose by ear. Play each take right after the scene it has to match, because a scene can be good alone and still sound like another speaker next to the others.
- Do not slow takes down much to sound calmer. A take slowed by about 7 % sounded washed out and dreamy. Set `pace.max` high enough that nothing is slowed, and use the `pace` tag instead.
- Mistral's content filter can refuse harmless text (HTTP 403 with `guardrail_violation`, sometimes a "jailbreaking" category). Report it to the user. Do not send disguised variants without telling them. A changed spelling that the user agrees to (`{say: ...}`) is fine.
- `{say: ...}` replaces the spoken text of the whole sentence, not just a word.
- A brand name in the user's own spelling can be read in English. Test the name with `{say: ...}` or a pronunciation entry and listen.
- `list_voices` shows the user's own voices as type custom. Offer those first, not only the ready-made voice.
- Keep a short `CLAUDE.md` in the project folder with the chosen voice, model and delivery settings, so the next film sounds the same.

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
