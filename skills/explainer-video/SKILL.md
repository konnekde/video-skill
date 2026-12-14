---
name: explainer-video
description: Creates narrated, fully animated explainer videos (MP4) from a text, document or idea, optionally with the user's own pictures and video clips. Always delivers a landscape (16:9) and a portrait (9:16) version and checks them against the limits of YouTube, Instagram, Facebook, LinkedIn and TikTok. Covers script, natural-sounding AI voice, word-synchronised animation, quiet music, rendering and quality checks, all running locally. Use this skill whenever the user wants an explainer or explanatory video, a TED-talk-style or keynote-style video, a narrated animation, a video version of a document, article, concept or method, a voice-over video, a product or course intro, a Reel, Short or TikTok that explains something, or wants to change such a video (other voice, pace, wording, music, pictures), even if they only say "make a video out of this".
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

If a step fails, read `references/troubleshooting.md` first.

## Workflow

### 1. Understand the material

Read the source text completely. Open every supplied picture. For clips, extract and view a few frames. Only then plan.

Ask the user everything that is open in one go, leaving out what is already clear:

- **Platforms.** Ask where the video will be posted: YouTube, Instagram, Facebook, LinkedIn, TikTok, or all of them (default). The answer sets the length, and how much of the portrait picture must stay free for buttons and captions. Read `references/platforms.md`.
- **Use of each asset.** If you would leave a supplied picture or clip out, say so now and why. Users notice a missing asset and rightly ask about it.
- **Rights and consent**, if recognisable people or other people's material appear. See `references/rights.md`.
- **Language** and **voice** (male, female, mood).
- **Music**: none, soft pad, clave, or the user's own file.

If the user does not want questions, choose sensible defaults and name them in the hand-over. Never guess consent: leave the material out instead.

### 2. Create the project and write the script

```bash
$PY <skill>/scripts/new_project.py <folder> --title "…" --language German --platforms youtube,instagram
```

Leave out `--platforms` for all five. The new folder contains a small working example film about honeycombs. Replace its content in `script.md`, `voices.json` and `scenes.js`.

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
| `platforms` | Where the film will be posted |
| `voice` | Name of the file in `voice/` |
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

If the source is so short that the sample already covers all of it, say so and treat the sample as the first version.

Adapt the descriptions in `voices.json` before designing: language, age, mood. Its `text` must be in the video's language. Offer the user two or three voices to listen to, because you cannot judge the sound yourself. See `references/voice.md`.

Wait for the user's approval of the sample before recording the rest.

### 4. Build the full video

Write the remaining scenes in `scenes.js` (read `references/animation.md` for the functions), then run the same commands without `--sample`. Each scene is drawn in both formats. Arrange it for each one (`PORTRAIT`, `pick`, `SAFE`) instead of shrinking or cropping the landscape picture. `speak.py` only records scenes whose text changed.

After every change to `scenes.js`:

1. Run `render.py … --stills auto`.
2. Open the contact sheets of both formats and look at them. They show the end of each sentence. For moments in between, such as changes and camera moves, use `--stills 3,12.5,27`. The layout check finds cut-off text, overlaps, empty scenes and portrait text that buttons or captions may cover. It does not find cropped heads, weak contrast or a picture that contradicts the sentence.
3. Fix, then repeat until both are clean.

### 5. Render and check

```bash
$PY <skill>/scripts/render.py <project> --out talk                 # talk_landscape.mp4, talk_portrait.mp4
$PY <skill>/scripts/check_video.py <project> talk
```

Both `mix_audio.py` and `check_video.py` list every chosen platform with `ok`, `note` or `CHECK`. If the portrait version is slightly too long, shorten it with `adjust`: first pauses and closing titles, then `speed` up to about 1.05. If that is not enough, agree with the user which scenes to `skip`. Never drop content silently.

`check_video.py` listens to the finished file with speech recognition and compares it with the script. It also looks for black gaps, long silence and wrong levels. It also lists each passage that was heard differently (`LISTEN`). Judge these one by one with `references/voice.md`, even when the match is high: a single mispronounced word barely changes the score.

Use a new name for each version (`talk_v2`). The renderer refuses to overwrite, so the user can always compare or go back.

### 6. Hand over

Tell the user:

- where both versions are, with length and size
- which version suits which of their platforms, and every `note` from the check
- which sentences were added, and which assets were left out and why
- which rights or consents are still open before publishing
- that you checked pictures, levels and wording, but cannot hear the voice or music

Leave `subtitles.srt` in `build/full/<format>/` and mention it. A subtitle file with the video's name next to the video is switched on automatically by many players, which annoys people who did not ask for it.

## Changing an existing video

| Request | Do this |
|---|---|
| One sentence is wrong | Edit `script.md`, then `speak.py`, `mix_audio.py`, stills, render. Check that on-screen text uses the new wording too. |
| A take sounds odd | `speak.py --only s03 --force --seed 200` adds new takes. `mix_audio.py --take s03=101` picks the take `takes/s03_101.wav`. |
| Voice unnatural or rushed | Design a new voice, or change `pace` in `project.json`. See `references/voice.md`. |
| Music too loud or shrill | Lower `music.gain`, change `music.style`, or use `"none"`. |
| Other platforms | Change `platforms` in `project.json`, then run `mix_audio.py`, stills and render again: the safe area may differ. |
| Add a picture or clip | `references/animation.md`, sections on pictures and clips. |

Users may edit project files between turns, so read the current state before you change something.

## Reference files

- `references/animation.md`: functions for `scenes.js`, picture ideas, layout rules. Read before writing scenes.
- `references/platforms.md`: which version goes where, limits with sources, safe area. Read when planning the length and before the hand-over.
- `references/voice.md`: voice descriptions, pace, pronunciation, using a recorded voice.
- `references/rights.md`: consent, credits, labelling the AI voice. Read when people or other people's material appear, and before publishing.
- `references/troubleshooting.md`: known errors and their fixes.
