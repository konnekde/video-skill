# Rights, consent and honesty

This is practical guidance, not legal advice. Rules differ between countries.

## Licences to clarify

| What | Ask | Record |
|---|---|---|
| Source text | Who wrote it, and may it be turned into a video? | `source` in `project.json` |
| Fonts | Own fonts: does the licence allow use in videos? Catalogue fonts are free, most under the SIL Open Font License. | `fonts`, filled by `get_fonts.py` |
| Pictures, clips, music | Who owns them, and what is allowed? | Closing titles |
| The finished video | Under which licence should it appear? | `video_licence` and closing titles |

Material under a share-alike or non-commercial licence can limit the licence of the video. Point this out instead of deciding it.

## Before using material

- **People:** Ask whether recognisable people agreed to appear in this video. Consent to a photo or a social media post does not automatically cover a new video.
- **Other people's work:** Pictures, clips, music and texts need permission, even when they are publicly visible online. Note who owns what.
- **Social media clips:** Ask the user for the original file first. It has better quality and no overlays. Download only what the user has the right to use.
- **Music inside clips** has its own rights. `prepare_clip.py` drops the sound.
- **Online voice:** With `"voice_engine": "mistral"` the script goes to Mistral's servers. Ask first, above all for unpublished or confidential texts.
- If something is unclear, leave the material out, say so, and list it as an open point. Do not decide silently in either direction.

## In the video

- Credit sources in the closing titles: "Photos: © …".
- Show the licence of the video, for example "© 2026 Name, CC BY 4.0".
- Label the voice: "Voice: AI-generated". In some places this is required, for example for certain synthetic media under the EU AI Act.
- Do not make a real person appear to say or do something they did not.
- Quote only what the source says, and name the source.

## Before publishing

Rendering a file for the user is not publishing it. Never upload the video yourself unless the user asks for it. Remind them of the open consents when you hand it over. Platforms also have their own rules for AI labels and music, see `platforms.md`.
