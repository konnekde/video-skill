---
name: explainer-video
description: Creates narrated, fully animated explainer videos (MP4) from a text, document or idea, optionally with the user's own pictures and video clips. Always delivers a landscape (16:9) and a portrait (9:16) version and checks them against the limits of YouTube, Instagram, Facebook, LinkedIn and TikTok. Covers script, natural-sounding AI voice, word-synchronised animation, quiet music, rendering and quality checks, all running locally, or with a voice from Mistral Studio if the user prefers. Use this skill whenever the user wants an explainer or explanatory video, a TED-talk-style or keynote-style video, a narrated animation, a video version of a document, article, concept or method, a voice-over video, a product or course intro, a Reel, Short or TikTok that explains something, or wants to change such a video (other voice, pace, wording, music, pictures), even if they only say "make a video out of this".
---

# Explainer video

Turns source text and optional pictures or clips into a narrated, animated video. The voice is recorded first. Its measured word times then drive the animation, so pictures land on the words they belong to.

Every film is made twice from one script and one recording: **landscape 1920x1080 and portrait 1080x1920**. Deliver both, even if the user mentions only one. They rarely know in advance where a video will end up, and the second version costs little when it is planned from the start.

## Setup

```bash
bash <skill>/scripts/setup.sh        # once; prints the Python path to use
PY=~/.cache/explainer-video/venv/bin/python   # or the path that setup printed
```

`<skill>` is the folder of this file. Setup needs about 8 GB, and the two voice models another 9 GB on first use, so tell the user before starting. An NVIDIA card with 8 GB or more is the tested path. Without one, speech works but is many times slower.

If the user wants the voice from **Mistral Studio** (question in step 1), run `setup.sh --mistral` instead. It needs only about 1 GB and no graphics card.

If a step fails, read `references/troubleshooting.md` first.

## Workflow

### 1. Understand the material

Read the source text completely. Look at all pictures and clips before you plan: `import_assets.py` (step 2) makes an overview of them.

Ask the user everything that is open in one go, leaving out what they have already answered. The first seven are always needed, so never settle them silently:

- **Material folder.** In which folder are the pictures, clips, logos and music? Or is there no material?
- **Work folder.** Where shall the project and the finished videos go? Suggest a place, for example `<source folder>/video`, but let the user decide.
- **Source text.** Which text is the video based on? If one was supplied, name it and confirm that nothing else counts as a source. If there is none, ask for it instead of writing the content yourself.
- **Fonts.** Which fonts does the user want for headings and body text? They may have brand fonts (ask for the files and what the licence allows). If they have no preference, suggest two or three pairs that suit the topic, and let them choose. None are bundled.
- **Licence.** Who owns the text and the other material, and may it be used in a video? Under which licence should the finished video appear, for example all rights reserved or CC BY 4.0?
- **Platforms.** Ask where the video will be posted: YouTube, Instagram, Facebook, LinkedIn, TikTok, or all of them (default). The answer sets the length, and how much of the portrait picture must stay free for buttons and captions. Read `references/platforms.md`.
- **Who speaks.** Let the user choose: the **local model** (free, no voice service involved, about 17 GB, ideally an NVIDIA card) or **Mistral Studio** (API key, a few cents, no big download, but the script is sent to Mistral). Other services are not supported yet. If the user names one, say so, and see `references/voice.md`.
- **Use of each asset.** If you would leave a supplied picture or clip out, say so now and why. Users notice a missing asset and rightly ask about it.
- **Rights and consent**, if recognisable people or other people's material appear. See `references/rights.md`.
- **Language** and **voice** (male, female). With Mistral Studio also the **delivery**: calm, warm, lively, like a documentary narrator? These are settings (`delivery` in `project.json`, see `references/voice.md`), not a property of the voice. Offer two or three variants to listen to.
- **Music**: none, soft pad, clave, or the user's own file.

If the user does not want questions, choose sensible defaults (material from the folder of the source text, work in a new subfolder `video` there, the local voice, Cormorant Garamond with Lato) and name them in the hand-over. Never guess consent or licences: leave the material out, or list the licence as open.

### 2. Create the project and write the script

```bash
$PY <skill>/scripts/new_project.py <folder> --title "…" --language German --platforms youtube,instagram
```

`<folder>` is the work folder the user named, new or empty. Leave out `--platforms` for all five. Then import the material, record the answers and install the chosen fonts:

```bash
$PY <skill>/scripts/import_assets.py <folder> <material folder>    # then look at <folder>/assets/overview-*.png
# project.json: "source": {"text": "concept.md by …", "licence": "own work"}, "video_licence": "CC BY 4.0"
$PY <skill>/scripts/get_fonts.py <folder> --heading "Cormorant Garamond" --body "Lato"
```

`import_assets.py` copies, so the originals stay as they are. It reports files it cannot use and lists texts that may be the source. Run it again when the user adds material.

`get_fonts.py` accepts any name from fontsource.org or the path of a font file. It saves the licence texts next to the fonts. Rendering does not start without fonts.

The new folder contains a small working example film about honeycombs. Replace its content in `script.md`, `voices.json` and `scenes.js`.

`script.md` holds one heading per scene and one `- ` line per spoken sentence:

```markdown
## s01: The question
- What do we see when a couple dances? [added]
- The UN {say: The U N} was founded in 1945.

Picture: what is on screen and what moves.
```

- **Stay true to the source.** Do not invent claims, numbers or praise. Mark bridging sentences that are not in the source with `[added]` so the user can check them.
- **Write for the ear.** Use short main clauses, one idea per sentence, and a question to open. About 125 words make one minute.
- **Mind the length.** For Shorts the portrait version must stay within 3 minutes, and Instagram recommends only reels up to 3 minutes to new viewers. That is about 340 words including pauses.
- **Keep scenes between 8 and 25 seconds.** Each scene is recorded in one go, and the voice drifts in long ones.
- **Give every scene its own picture idea** that explains the sentence instead of decorating it. Ideas are in `references/animation.md`.

`project.json` holds the settings:

| Key | Meaning |
|---|---|
| `source`, `video_licence` | Text the film is based on, its licence, and the licence of the film. `check_video.py` reports them as open while they are empty. |
| `fonts` | Written by `get_fonts.py` |
| `platforms` | Where the film will be posted |
| `voice_engine` | `local`, or `mistral` if the user agreed to send the script to Mistral |
| `voice` | Local: name of the file in `voice/`. Mistral: voice ID, or a reference such as `voice/warm.wav`. |
| `delivery` | Mistral only: `expressiveness`, emotion and pace `tags`, tags per scene, `pronunciation`. See `references/voice.md`. |
| `pace` | Desired and highest words per minute |
| `music` | `style` (`none`, `pad`, `clave` or a file path) and `gain` |
| `intro`, `gap`, `outro` | Seconds before the first word, between scenes, after the last word. The defaults add about 8 s in total, so shorten them for very short videos. |
| `adjust` | Differences for one format, for example `{"portrait": {"gap": 0.55, "outro": 4, "speed": 1.03, "skip": ["s07"]}}` |

Show the user the script, with the added sentences pointed out. Continue to the sample without waiting unless the wording is sensitive or the user asked to approve it.

### 3. Make a sample first

Make the first two or three scenes (30 to 40 seconds) complete, with voice and animation. Voice, pace, music and look are matters of taste, and changing them after the full film means doing the work twice.

```bash
$PY <skill>/scripts/design_voice.py <project>              # voices from voices.json -> voice/*.wav
# choose one: set "voice" in project.json
$PY <skill>/scripts/speak.py <project> --sample 3          # three takes per scene
$PY <skill>/scripts/mix_audio.py <project> --sample 3      # best take, word times, music
$PY <skill>/scripts/render.py <project> --sample --stills auto
$PY <skill>/scripts/render.py <project> --sample --out sample      # sample_landscape.mp4, sample_portrait.mp4
$PY <skill>/scripts/check_video.py <project> sample --sample
```

With Mistral Studio, the tools of the `mistral-voice` server replace the first two scripts: `list_voices` and `try_voices` instead of `design_voice.py`, `record_scenes` instead of `speak.py`. Everything from `mix_audio.py` on is the same. They need a small proxy that the user starts in their own terminal, so that you never see the API key. Read `references/voice.md` first.

If the source is so short that the sample already covers all of it, say so and treat the sample as the first version.

Adapt the descriptions in `voices.json` before designing: language, age, mood. Its `text` must be in the video's language. Offer the user two or three voices to listen to, because you cannot judge the sound yourself. See `references/voice.md`.

Wait for the user's approval of the sample before recording the rest.

### 4. Build the full video

Write the remaining scenes in `scenes.js` (read `references/animation.md` for the functions), then run the same commands without `--sample`. Each scene is drawn in both formats. Arrange it for each one (`PORTRAIT`, `pick`, `SAFE`) instead of shrinking or cropping the landscape picture. `speak.py` only records scenes whose text changed.

After every change to `scenes.js`:

1. Run `render.py … --stills auto`.
2. Open the contact sheets of both formats and look at them. They show the end of each sentence. For moments in between, such as changes and camera moves, use `--stills 3,12.5,27`.
3. Read the layout findings. The same command runs `measure_layout.py`, which measures both versions four times per second: text that buttons or captions may cover, overlaps, weak contrast, text behind something, text that is too small or shown too briefly, and empty moments. Open the marked pictures in `build/…/layout/`. `references/layout-checks.md` explains each finding and its usual fix.
4. Look yourself for what cannot be measured: cropped heads, hard edges in light or gradients, a picture that contradicts the sentence.
5. Fix, then repeat until there are 0 findings and the sheets look right. If you keep a finding on purpose, tell the user.

### 5. Render and check

```bash
$PY <skill>/scripts/render.py <project> --out talk                 # talk_landscape.mp4, talk_portrait.mp4
$PY <skill>/scripts/check_video.py <project> talk
```

Both `mix_audio.py` and `check_video.py` list every chosen platform with `ok`, `note` or `CHECK`. If the portrait version is slightly too long, shorten it with `adjust`: first pauses and closing titles, then `speed` up to about 1.05. If that is not enough, agree with the user which scenes to `skip`. Never drop content silently.

`check_video.py` listens to the finished file with speech recognition and compares it with the script. It looks for black gaps, long silence and wrong levels, and complains if the layout was not measured since the last change. It also lists each passage that was heard differently (`LISTEN`). Judge these one by one with `references/voice.md`, even when the match is high: a single mispronounced word barely changes the score.

Use a new name for each version (`talk_v2`). The renderer refuses to overwrite, so the user can always compare or go back.

### 6. Hand over

Tell the user:

- where both versions are, with length and size
- which version suits which of their platforms, and every `note` from the check
- which sentences were added, and which assets were left out and why
- the fonts used, the licence of the video, and which rights or consents are still open before publishing
- that you checked pictures, levels and wording, but cannot hear the voice or music

Leave `subtitles.srt` in `build/full/<format>/` and mention it. A subtitle file with the video's name next to the video is switched on automatically by many players, which annoys people who did not ask for it.

## Changing an existing video

| Request | Do this |
|---|---|
| One sentence is wrong | Edit `script.md`, then `speak.py`, `mix_audio.py`, stills, render. Check that on-screen text uses the new wording too. |
| A take sounds odd | `speak.py --only s03 --force --seed 200` adds new takes. `mix_audio.py --take s03=101` picks the take `takes/s03_101.wav`. |
| Voice unnatural, lifeless or rushed | Mistral: change `delivery` first (emotion, pace, expressiveness). Local: design a new voice, or change `pace` in `project.json`. See `references/voice.md`. |
| Local voice instead of Mistral, or the other way round | Change `voice_engine` and `voice`, record again, then `mix_audio.py`, stills, render. Older takes stay on disk. |
| Music too loud or shrill | Lower `music.gain`, change `music.style`, or use `"none"`. |
| Other fonts | `get_fonts.py` again, then stills: other fonts need other widths. |
| Other platforms | Change `platforms` in `project.json`, then run `mix_audio.py`, stills and render again: the safe area may differ. |
| Is it ready for another platform? | `measure_layout.py <project> --platforms tiktok` measures without changing the project. |
| Add a picture or clip | `import_assets.py` again, then `references/animation.md`, sections on pictures and clips. |

Users may edit project files between turns, so read the current state before you change something.

## Reference files

- `references/animation.md`: functions for `scenes.js`, picture ideas, layout rules. Read before writing scenes.
- `references/layout-checks.md`: what `measure_layout.py` finds, how to fix it, and how to arrange portrait scenes. Read before writing portrait scenes and when there are findings.
- `references/platforms.md`: which version goes where, limits with sources, safe area. Read when planning the length and before the hand-over.
- `references/voice.md`: local voice or Mistral Studio, delivery settings, voice descriptions, pace, pronunciation, using a recorded voice.
- `references/rights.md`: consent, credits, labelling the AI voice. Read when people or other people's material appear, and before publishing.
- `references/troubleshooting.md`: known errors and their fixes.
