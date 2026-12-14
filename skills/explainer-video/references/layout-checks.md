# Layout checks

`measure_layout.py` draws both versions four times per second and measures them. `render.py --stills` runs it by itself. It can also run alone:

```bash
$PY <skill>/scripts/measure_layout.py <project> [--sample] [--format portrait] [--platforms tiktok,youtube]
```

Each finding gets a picture with the text framed in red and the safe area in blue, in `build/<full|sample>/<format>/layout/`, together with `report.json`.

## Findings and fixes

| Finding | Measured as | Usual fix |
|---|---|---|
| `outside` | Text leaves the picture or, in portrait, the safe area. Names platform, side and pixels. | Place it relative to `SAFE`. Make long words smaller. Centre in `SAFE`, not in `W`. |
| `overlap` | Two texts share more than 1 % of their area | End the old text 0.3 to 0.4 s before the new one starts, or move one |
| `edge` | Text lies partly on a picture | Put it fully on or fully beside the picture |
| `covered` | Something painted is in front of more than a tenth of the text | Keep moving pieces away from the text: smaller `spread`, more distance, or add the text after the picture |
| `contrast` | Letters against the pixels really behind them, below 3.0 (WCAG value for large text) | Dark gradient between picture and text, or move the text off the picture |
| `small` | Letters under 34 px | Make it larger, or shorten the text |
| `short` | Shown for less time than reading takes (3.5 words per second, at least 1 s) | Start earlier, stay longer, or use fewer words |
| `empty` | Nothing visible while the narrator speaks | Start the picture earlier, or let the old one stay longer |

Sentences built with `s.words` are exempt from `short`, because they follow the voice. Text dimmed on purpose is exempt from `contrast`. `overlap: true` and `outside: true` on an element switch off the matching check. Use them only for a real reason, not to silence a finding.

## What it cannot measure

Look at the contact sheets for these yourself:

- heads or hands cut off by the picture edge or the camera move
- hard edges in light cones and gradients
- a picture that contradicts the sentence, or shows the wrong thing for it
- captions, logos and frames inside supplied pictures and clips

## Arranging portrait scenes

These rules come from a real film whose first portrait version had its text under the captions:

- **Text on top, picture below.** Captions and buttons cover the lower third. A picture can lose its lower edge there, a text cannot. Picture first and text below looks natural while designing, but puts the text exactly under the captions.
- **Let pictures be large.** They may use the full width and run on below the safe area.
- **Rearrange, do not shrink.** Three books side by side become three rows, five cards become two columns, a list moves above its picture.
- **Text over a photo** needs a gradient: solid behind the text, clear where faces begin.
- **Flying and scattering pieces** need a text zone they never enter. Let them spread downwards.
- **Floors and ground patterns** belong below the text, not behind it.
- **Light cones and gradients** must fade out completely before they end. Even a faint hard edge is visible.
- **Long words** set the font size. In German or Finnish a single word can fill the line.
- **Closing titles** need the same care: the film title is often the widest text of all.
- **Length.** To get under a platform limit, shorten pauses and closing titles first, then speak up to 5 % faster. That is hard to notice, while missing content is not.
