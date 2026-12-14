# video-skill

[![CI](https://github.com/konnekde/video-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/konnekde/video-skill/actions/workflows/ci.yml)

A Claude Code plugin that turns a text and, if you like, your own pictures and clips into a narrated, animated explainer video. Everything runs on your computer. No cloud service or API key is needed for voice or rendering.

## What you get

- **Two versions of every film:** landscape (16:9) and portrait (9:16), each with its own layout
- **Platform check** for YouTube, Instagram, Facebook, LinkedIn and TikTok: length, file size, and text kept clear of buttons and captions
- **Script** based on your text, with added sentences marked
- **Natural AI voice** designed from a description, in ten languages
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
| Disk space | About 17 GB for tools and voice models |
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

Claude asks for the folder with your material, the folder for the results, the source text, the platforms, the fonts you want and the licence of the video, shows a short sample, and makes the full video once you approve it.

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
