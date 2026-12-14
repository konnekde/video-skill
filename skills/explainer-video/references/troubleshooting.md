# Troubleshooting

| Problem | Cause and fix |
|---|---|
| `Executable doesn't exist` from Playwright | No matching browser. Run `$PY -m playwright install --only-shell chromium`, or set `CHROMIUM=/path/to/chrome-headless-shell`. |
| Chromium misses system libraries (Linux) | The user has to run `playwright install-deps chromium` with administrator rights. |
| CUDA out of memory | Close other programs that use the card. The models need about 6 GB. Do not run two voice scripts at once. |
| Messages about SoX, flash-attn, `pad_token_id`, `TRITON_…` or `_POSIX_C_SOURCE` | Harmless. |
| `No module named 'torch'` or `'qwen_tts'` | Installed with `setup.sh --mistral`. Run `setup.sh` without it to add the local voice model. |
| `The Mistral proxy is not running` | The user starts `mistral_proxy.js` in their own terminal and leaves it open. With another `--port`, Claude Code must be started with `MISTRAL_PROXY_PORT` set to the same number. |
| `The limit of … characters is used up` | Protection against unexpected cost. The user restarts the proxy, if needed with a higher `--limit`. |
| `mistral-voice` does not start | It needs `python3` 3.9 or newer on the `PATH`. |
| `Mistral answered 429` | Rate limit of the account. The server already waits and repeats. Call `record_scenes` again later, finished takes are kept. |
| `The source image cannot be decoded` | Wrong path in `scenes.js`, or a file type that browsers cannot show (HEIC, TIFF). Convert it to JPG or PNG. |
| `"word" is not in sentence` | The script changed. Adapt `s.at(…)` to the new wording. |
| `clip "…" not found` | Run `prepare_clip.py`. Deleting `build/` also deletes the prepared clips. |
| Low match for every take | Wrong `language` in `project.json`, or abbreviations without `{say: …}`. |
| Words appear slightly off | The recogniser missed a word and its time was estimated. Use another take, or add a small offset to `s.at(…)`. |
| A scene ends abruptly | Raise `gap` in `project.json`. |
| `No fonts yet` | Ask the user for the fonts, then run `get_fonts.py`. |
| `is not in the catalogue` | Check the spelling at fontsource.org, or use a font file. |
| Closing titles are cut off | Raise `outro`. |
| Rendering uses too much memory | Lower `--workers`. Each worker is one browser. |
| Colours look washed out | Use `render.py`. It converts the colour range that players expect. |

## Long-running steps

Recording takes roughly one and a half times the length of the speech per take on a mid-range graphics card. Run it in the background and wait for that process itself. Do not wait for it with `pgrep -f speak.py`: the pattern also matches the waiting command, which then never ends.

`speak.py` saves after every scene. After an interruption, run it again and it continues.
