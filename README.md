# video-skill

[![CI](https://github.com/konnekde/video-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/konnekde/video-skill/actions/workflows/ci.yml)

A Claude Code plugin that turns a text and, if you like, your own pictures and clips into a narrated, animated explainer video. Everything runs on your computer. No cloud service or API key is needed for voice or rendering. If you prefer, Mistral Studio can speak the text instead.

## What you get

- **Two versions of every film:** landscape (16:9) and portrait (9:16), each with its own layout
- **Platform check** for YouTube, Instagram, Facebook, LinkedIn and TikTok: length, file size, and text kept clear of buttons and captions
- **Script** based on your text, with added sentences marked
- **Natural AI voice** designed from a description, in ten languages
- **Or a voice from Mistral Studio**, through the MCP server that comes with the plugin
- **Animation in step with the voice**, timed to single words
- **Your pictures and clips** with camera moves and effects
- **Optional quiet music** that steps back while the narrator speaks
- **Layout measurement** that finds covered, unreadable, colliding, tiny or too briefly shown text, with a marked picture for each finding
- **Checks** for black gaps, sound level and spoken wording

## Requirements

| | |
|---|---|
| System | Linux tested. macOS and Windows (WSL) untested. |
| Graphics card | NVIDIA with 8 GB or more recommended. Works without, but speech is many times slower. |
| Disk space | About 17 GB for tools and voice models, or about 1 GB with Mistral Studio |
| Software | Python 3 with `venv`. Everything else is installed into `~/.cache/explainer-video`. |

## Install

In Claude Code:

```
/plugin marketplace add konnekde/video-skill
/plugin install explainer-video@video-skill
```

## Use

Describe what you want:

> Make a two-minute explainer video in German from concept.md. Use the pictures in assets/. Calm male voice.

Claude asks for the folder with your material, the folder for the results, the source text, the platforms, who should speak, the fonts you want and the licence of the video, shows a short sample, and makes the full video once you approve it.

## Voice from Mistral Studio

Use this if you have no strong graphics card, or like the voices better.

1. Create an API key at [console.mistral.ai](https://console.mistral.ai).
2. Start the proxy in your own terminal, not through Claude, and leave it open. It asks for the key without showing it. Needs Node.js 22 or newer.

   ```bash
   node skills/explainer-video/scripts/mistral_proxy.js      # in a clone; Claude tells you the path of an installed plugin
   ```
3. Tell Claude that Mistral Studio should speak. Stop the proxy with Ctrl+C when the video is done.

**Claude never gets the key.** The proxy keeps it in memory only, writes it to no file, and adds it to the encrypted connection to Mistral. Programs on your computer can use the proxy to list voices and generate speech, nothing else, and only up to 50,000 characters per start (about $0.65, change it with `--limit`). Do not put the key into an environment variable or a command line, because other programs can read it there.

This protects against a program that looks around. It is no protection against one that attacks your user account, for example by changing the proxy file before you start it.

Your script is then sent to Mistral, and Mistral charges you for it: [$13 per million characters](https://docs.mistral.ai/models/voxtral-mini-tts-3-0) in December 2026, so about 10 cents for a three-minute video with three takes per scene. Pictures and videos stay on your computer.

## Without Claude

The scripts also work by hand. This builds the included example film:

```bash
cd skills/explainer-video
bash scripts/setup.sh
PY=~/.cache/explainer-video/venv/bin/python
$PY scripts/new_project.py ~/honeycomb
$PY scripts/get_fonts.py ~/honeycomb --heading "Cormorant Garamond" --body Lato
$PY scripts/design_voice.py ~/honeycomb --only warm
$PY scripts/speak.py ~/honeycomb
$PY scripts/mix_audio.py ~/honeycomb
$PY scripts/render.py ~/honeycomb --out honeycomb      # honeycomb_landscape.mp4, honeycomb_portrait.mp4
$PY scripts/check_video.py ~/honeycomb honeycomb
```

## Contributing

Install [gitleaks](https://github.com/gitleaks/gitleaks), then switch on the pre-commit hook once per clone. It refuses commits that contain API keys, tokens, passwords or private keys:

```bash
ln -s ../../.githooks/pre-commit .git/hooks/pre-commit
```

The same scan runs on GitHub over the whole history, and nothing is released if it finds something.

The tests need no key and no setup: `python3 -m unittest discover tests` and `node --test tests/`.

## Releases

Every push to `main` that passes the checks is released. The release job bumps the version in `.claude-plugin/plugin.json` from the commit messages since the last tag, commits it, tags `vX.Y.Z` and creates a GitHub release:

| Commits since the last release | Bump |
|---|---|
| `feat!:` or `BREAKING CHANGE` | major |
| `feat:` | minor |
| anything else | patch |

Installed copies get the new version with `/plugin marketplace update video-skill`. The checks refuse videos, sounds and fonts. Pictures are allowed only in `docs/`, for this README.

## Your responsibility

Use only material you have the rights to, ask the people shown, and label the voice as AI-generated. Copy a real voice only with that person's consent.

## Licence

Apache License 2.0, see [LICENSE](LICENSE). No fonts are included. Those you choose are downloaded with their licence texts. The voice models (Qwen3-TTS), the speech recogniser and Chromium are downloaded separately and have their own licences.
