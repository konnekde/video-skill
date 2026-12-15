# video-skill

[![CI](https://github.com/konnekde/video-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/konnekde/video-skill/actions/workflows/ci.yml)

A Claude Code plugin that turns a text and, if you like, your own pictures and clips into a narrated, animated explainer video. Claude writes the script and the animation. The voice comes from a model on your computer or from Mistral Studio, and the video is rendered on your computer.

**Contents:** [What you get](#what-you-get) · [Requirements](#requirements) · [Install](#install) · [Step by step](#from-text-to-video-step-by-step) · [Choose the voice](#choose-who-speaks) · [Local model](#option-1-local-model) · [Mistral Studio](#option-2-mistral-studio) · [Other voices](#other-voices) · [Change a video](#change-a-finished-video) · [Without Claude](#without-claude) · [Contributing](#contributing)

## What you get

- **Two versions of every film:** landscape (16:9) and portrait (9:16), each with its own layout
- **Platform check** for YouTube, Instagram, Facebook, LinkedIn and TikTok: length, file size, and text kept clear of buttons and captions
- **Script** based on your text, with added sentences marked
- **Natural AI voice** in ten languages, local or from Mistral Studio
- **Animation in step with the voice**, timed to single words
- **Your pictures and clips** with camera moves and effects
- **Optional quiet music** that steps back while the narrator speaks
- **Layout measurement** that finds covered, unreadable, colliding, tiny or too briefly shown text, with a marked picture for each finding
- **Checks** for black gaps, sound level and spoken wording

## Requirements

| | Local model | Mistral Studio |
|---|---|---|
| System | Linux tested. macOS and Windows (WSL) untested. | The same |
| Graphics card | NVIDIA with 8 GB or more recommended. Works without, but speech is many times slower. | Not needed |
| Disk space | About 17 GB | About 1 GB |
| Software | Python 3.9 or newer with `venv` | Also Node.js 22 or newer (tested with 26) |
| Account | None | Mistral account with an API key |

Everything else is installed into `~/.cache/explainer-video`.

## Install

In Claude Code:

```
/plugin marketplace add konnekde/video-skill
/plugin install explainer-video@video-skill
```

## From text to video, step by step

```mermaid
flowchart LR
  A[Script] --> B{Who<br>speaks?}
  B -->|Local model| C[Recording]
  B -->|Mistral Studio| C
  C --> D[Animation]
  D --> E[Checks]
  E -->|Findings| D
  E --> F[Two<br>videos]
```

You talk to Claude, and Claude runs the scripts. You decide in steps 1, 2, 4 and 6.

### 1. Say what you want

> Make a two-minute explainer video in German from concept.md. Use the pictures in assets/. Calm male voice.

Claude reads your text and then asks what is still open:

| Question | Why it matters |
|---|---|
| Material folder | Where your pictures, clips, logos and music are. They are copied, the originals stay untouched. |
| Work folder | Where the project and the finished videos go |
| Source text | The film says only what is in it |
| Fonts | None are included. Choose from [fontsource.org](https://fontsource.org), or use your own files. |
| Licence | Whether the material may be used, and under which licence the video appears |
| Platforms | They set the length and the area that must stay free for buttons and captions |
| Who speaks | [Local model or Mistral Studio](#choose-who-speaks) |

It also asks about language, kind of voice and music, and about consent if people can be recognised.

### 2. Check the script

Claude creates the project and writes `script.md`: one heading per scene, one line per spoken sentence, and a note on what is shown.

```markdown
## s01: The question
- Look inside a beehive. [added]
- Every cell has six sides.

Picture: dark stage, one large cell draws itself.
```

Sentences marked `[added]` are not in your text. Check these above all. About 125 words make one minute.

### 3. The voice is recorded

Each scene is spoken in one go, three times. Speech recognition then picks the best take and measures when each word is spoken. These times drive the animation, so a picture appears with the word it belongs to.

### 4. Approve the sample

You get the first 30 to 40 seconds complete, in both formats. Listen and look closely: Claude cannot hear the voice. Voice, pace, music, fonts and style are easy to change now and costly later.

### 5. The full film is made

Claude records and animates the remaining scenes. Each scene is arranged separately for landscape and portrait. Then the layout is measured four times per second, and Claude corrects until no finding is left.

### 6. Receive both videos

A last check compares the spoken words with the script and looks at black gaps, sound level, length and the limits of your platforms. You receive:

| File | For |
|---|---|
| `<name>_landscape.mp4` | YouTube, LinkedIn, Facebook, presentations |
| `<name>_portrait.mp4` | Instagram Reels, YouTube Shorts, TikTok, Facebook Reels |
| `build/full/<format>/subtitles.srt` | Subtitles to upload separately |

Claude also tells you what was added or left out, and which rights are still open. It does not publish anything.

### What is in the project folder

| File | Content |
|---|---|
| `project.json` | Settings: language, platforms, voice, delivery (Mistral: mood, pace, expressiveness, pronunciation), pace, music, pauses |
| `script.md` | Spoken text and picture ideas |
| `voices.json` | Descriptions of designed voices and the sample text |
| `scenes.js` | The animation |
| `assets/`, `fonts/` | Your material and fonts |
| `voice/`, `takes/` | Voice samples and recordings |
| `build/` | Intermediate results, can be made again |

## Choose who speaks

| | Local model | Mistral Studio |
|---|---|---|
| Model | Qwen3-TTS | Voxtral TTS 3 (public preview) |
| Your script | The voice model runs on your computer | Is sent to Mistral |
| Cost | None | [$13 per million characters](https://docs.mistral.ai/models/voxtral-mini-tts-3-0), about 10 cents for three minutes with three takes per scene |
| Voice | Designed from a description | Chosen from a list, or from a reference recording |
| Good for | Private texts, a voice made to measure | Computers without a strong graphics card |

Prices as of December 2026. `project.json` holds the choice, and you can change it at any time. Both kinds of recordings are kept.

**Privacy:** in both cases Claude itself reads your text and looks at your pictures, so these go to Anthropic as in every Claude Code session.

### Option 1: local model

1. **Set up once.** Claude does this on first use. By hand, in a clone of this repository:

   ```bash
   bash skills/explainer-video/scripts/setup.sh
   ```

   This installs about 8 GB. The two voice models, another 9 GB, are downloaded when they are first used.
2. **Choose in `project.json`:** `"voice_engine": "local"` (the default).
3. **Design a voice.** Describe it in `voices.json`, or let Claude do it:

   > A native German male speaker in his forties with a warm, resonant baritone voice. Standard pronunciation without accent. Calm, engaging, unhurried.

   `design_voice.py` turns each description into a sample, `voice/<name>.wav`.
4. **Listen and choose:** `"voice": "<name>"`.
5. **Record:** `speak.py` speaks all scenes in this voice.

### Option 2: Mistral Studio

The plugin talks to Mistral through a small proxy that you start yourself, so **Claude never gets your API key**:

```mermaid
flowchart LR
  A[Claude] -->|MCP| B[mistral-voice<br>in the plugin]
  B -->|localhost, no key| C[mistral_proxy.js<br>knows the key]
  C -->|HTTPS with key| D[Mistral Studio]
```

1. **Create an API key** at [console.mistral.ai](https://console.mistral.ai).
2. **Start the proxy in your own terminal** and leave it open. Never start it through Claude, not even with `!`.

   ```bash
   node skills/explainer-video/scripts/mistral_proxy.js
   ```

   This is the path in a clone. For an installed plugin, Claude tells you the full path. The proxy asks for the key, which stays invisible, and answers `Key accepted`.
3. **Set up once, without the local model** (about 1 GB). Claude does this, or by hand:

   ```bash
   bash skills/explainer-video/scripts/setup.sh --mistral
   ```
4. **Choose a voice.** Ask Claude: *"List the German voices from Mistral and record a sample."* Samples are saved as `voice/mistral-<voice>.wav`.
5. **The choice in `project.json`**, for example for the German voice Heidi:

   ```json
   "voice_engine": "mistral",
   "voice": "voice_481"
   ```
6. **Record.** Claude does this with the tool `record_scenes`. Everything after that is the same as with the local model.
7. **Stop the proxy** with Ctrl+C when the video is done. It then forgets the key.

**Few ready-made voices in your language?** Design a voice with the local model and use it as a reference: `"voice": "voice/<name>.wav"`. This needs the full setup.

<details>
<summary>How the proxy protects your key</summary>

- It keeps the key in memory only and writes it to no file.
- It lists voices and generates speech. All other requests are refused, also those from web pages.
- It stops after 50,000 characters per start, about $0.65. Change this with `--limit`. Another port: `--port`, and start Claude Code with `MISTRAL_PROXY_PORT` set to the same number.
- Do not put the key into an environment variable or a command line. Other programs can read it there.

This protects against a program that looks around. It is no protection against one that attacks your user account, for example by changing the proxy file before you start it.

</details>

### Other voices

- **Your own voice:** put a clean recording of about 10 seconds into `voice/`. Claude sets up the rest. Use another person's voice only with their consent. With Mistral Studio, the recording is sent to Mistral.
- **Another model or service:** not supported yet, but prepared. A new recorder only has to save its takes in `takes/` and be registered. [voice.md](skills/explainer-video/references/voice.md#another-voice-service) explains it in four steps.

## Change a finished video

Tell Claude what to change. Only what is affected is made again, and earlier versions are kept.

| You say | What happens |
|---|---|
| "Sentence two in scene 3 is wrong" | Scene 3 is recorded again, both videos are rendered |
| "The voice is too fast" | New pace, or another voice |
| "The voice sounds flat" or "more like a documentary" | With Mistral: other `delivery` settings (emotion, pace, expressiveness), see `references/voice.md` |
| "Use Mistral instead of the local voice" | All scenes are recorded again, the animation follows the new word times |
| "The music is annoying" | Quieter, another style, or none |
| "I also want it on TikTok" | Length and layout are checked for TikTok |

## Without Claude

With the local model, the scripts also work by hand. This builds the included example film:

```bash
cd skills/explainer-video
bash scripts/setup.sh                                  # once
PY=~/.cache/explainer-video/venv/bin/python

$PY scripts/new_project.py ~/honeycomb                 # project with the example script and animation
$PY scripts/get_fonts.py ~/honeycomb --heading "Cormorant Garamond" --body Lato
$PY scripts/design_voice.py ~/honeycomb --only warm    # voice/warm.wav
$PY scripts/speak.py ~/honeycomb                       # three takes per scene
$PY scripts/mix_audio.py ~/honeycomb                   # best takes, word times, music
$PY scripts/render.py ~/honeycomb --stills auto        # preview pictures and layout check
$PY scripts/render.py ~/honeycomb --out honeycomb      # honeycomb_landscape.mp4, honeycomb_portrait.mp4
$PY scripts/check_video.py ~/honeycomb honeycomb       # final check
```

The final check reports one open point for the example: the source and licences in `project.json` are still empty. For your own film, fill them in and change `script.md` and `scenes.js`. Add pictures with `import_assets.py`, and clips with `prepare_clip.py`. Each script explains itself with `--help`. Recording with Mistral Studio needs Claude Code or another MCP client.

More detail: [animation](skills/explainer-video/references/animation.md) · [voice](skills/explainer-video/references/voice.md) · [layout checks](skills/explainer-video/references/layout-checks.md) · [platform limits](skills/explainer-video/references/platforms.md) · [rights](skills/explainer-video/references/rights.md) · [troubleshooting](skills/explainer-video/references/troubleshooting.md)

## Your responsibility

Use only material you have the rights to, ask the people shown, and label the voice as AI-generated. Copy a real voice only with that person's consent.

## Contributing

Install [gitleaks](https://github.com/gitleaks/gitleaks), then switch on the pre-commit hook once per clone. It refuses commits that contain API keys, tokens, passwords or private keys:

```bash
ln -s ../../.githooks/pre-commit .git/hooks/pre-commit
```

The same scan runs on GitHub over the whole history, and nothing is released if it finds something.

The tests need no key and no setup: `python3 -m unittest discover tests` and `node --test tests/`.

### Releases

Every push to `main` that passes the checks is released. The release job bumps the version in `.claude-plugin/plugin.json` from the commit messages since the last tag, commits it, tags `vX.Y.Z` and creates a GitHub release:

| Commits since the last release | Bump |
|---|---|
| `feat!:` or `BREAKING CHANGE` | major |
| `feat:` | minor |
| anything else | patch |

Installed copies get the new version with `/plugin marketplace update video-skill`. The checks refuse videos, sounds and fonts. Pictures are allowed only in `docs/`, for this README.

## Licence

Apache License 2.0, see [LICENSE](LICENSE). No fonts are included. Those you choose are downloaded with their licence texts. The voice models (Qwen3-TTS), the speech recogniser and Chromium are downloaded separately and have their own licences.
