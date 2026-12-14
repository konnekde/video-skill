# Animation

Contents: how it works, functions, picture ideas, clips, layout rules, look.

## How it works

`scenes.js` has one `scene(id, options, build)` per heading in `script.md`. `build(s)` runs once and places elements with a start time. The engine then draws any moment `t` on its own, in any order and in parallel.

Everything must therefore depend only on `t`. Do not use CSS transitions, timers, `Date` or `Math.random`. Use `random(seed)` for repeatable chance.

`options.stage: true` gives a spotlight background. 

Every scene is built twice, for landscape (1920x1080) and portrait (1080x1920):

| Name | Meaning |
|---|---|
| `W`, `H` | Picture size |
| `PORTRAIT` | `true` in the portrait version |
| `pick(a, b)` | `a` in landscape, `b` in portrait. Works for numbers and whole option objects. |
| `SAFE.x`, `.y`, `.w`, `.h` | Area that no chosen platform covers with buttons or captions |

Landscape usually puts text on the left and the picture on the right. Portrait puts the text at the top of `SAFE` and the picture below it, because captions cover the lower third in most apps. Rows of three or more become columns or a grid. More rules are in `layout-checks.md`.

## Times

| Call | Returns |
|---|---|
| `s.at(1)` | start of the second sentence (counting starts at 0) |
| `s.at(1, 'hexagon')` | moment the first word starting with "hexagon" is spoken |
| `s.at(1, 'less', 1)` | the same for its second occurrence |
| `s.until(1)` | end of the sentence |
| `s.sentences[1].words` | all words with their times |
| `s.in`, `s.start`, `s.end`, `s.out` | scene visible, speech begins, speech ends, next scene fades in |

Times can be shifted: `s.at(1, 'hexagon') - 0.2`. Starting 0.1 to 0.3 s early looks natural, because an element needs a moment to appear.

An unknown word is an error on purpose: it shows that script and animation have drifted apart.

## Functions

An element begins to appear at `at` and is fully there about 0.5 s later. It begins to leave at `until` and is gone 0.4 s later. To swap two elements, give the new one the same `at` as the old one's `until`. They then cross-fade without an empty picture. If both are text in the same place, let the old one leave about 0.3 s earlier.

Common options: `x, y, w, h, size` (pixels), `at`, `until`, `rise` (pixels travelled while appearing), `color`, `align`, `css`, `overlap: true` (intended overlap, skipped by the layout check), `outside: true` (text that may lie outside `SAFE`).

| Function | Use |
|---|---|
| `s.text(html, o)` | Headline or keyword. `<span class="accent">` for emphasis. Does not wrap unless `w` is set. |
| `s.words(i, o)` | Sentence `i` building up word by word as it is spoken |
| `s.list(lines, {x, y, gap, step, light})` | Lines in turn. `light: [t0, t1, …]` highlights each when spoken. |
| `s.card(html, o)` | Light card with a heading |
| `s.image(src, {x, y, w, h, zoom, focus, move})` | Picture with camera move. Without a size it fills the screen. |
| `s.clip(name, {x, y, w, at})` | Video clip, see below |
| `s.tiles(src, {x, y, w, h, apart, together})` | Picture breaks into pieces and comes together again |
| `s.svg(markup, {x, y, w, h, view, at, time, draw})` | Drawing. Shapes with `class="line" pathLength="1"` draw themselves in `time` seconds (default 1.5). Without a size it covers the screen and uses its pixel coordinates. `view` is the SVG `viewBox`. `draw: (t, el) => …` runs per frame. |
| `s.credits([[text, size, color], …])` | Closing titles after the last sentence. They cover the scene by themselves, so its elements need no `until`. Needs an `outro` of 3.5 to 5.5 s. |
| `s.onDraw(t => …)` | Own code per frame. Runs after the elements, so it can adjust `item.el.style`. |

Helpers: `ramp(t, start, duration)` gives 0 to 1, `smooth` eases in and out, `arrive` lands softly, `mix(a, b, x)` blends.

Own canvas drawing: create a `<canvas>` inside `s.el`, and clear and redraw it completely in `s.onDraw`.

## Picture ideas

Choose a movement that has the same shape as the thought.

| The sentence says | The picture does |
|---|---|
| A question opens the talk | Dark stage, words appear one by one, one object in the light |
| Take apart, then reorder | `tiles` breaks and comes together |
| Not a heap but a system | Loose dots arrange themselves into a connected network |
| A path, map or process | A line draws itself around the diagram, a dot runs ahead |
| Several parts of one whole | Books, pillars or cards rise one after another |
| A catalogue or order | Scattered cards fly into a grid |
| A list of terms | `list` with the spoken line lit |
| What something looks like | Slow camera move over the user's picture |
| Same question, new view | The opening picture returns at the end, changed |

Never leave a scene empty while the voice speaks, and never show a text long before it is spoken. Viewers read ahead and stop listening. On-screen text is a keyword, not the whole sentence, except for the opening and closing.

## Pictures

- Import material with `import_assets.py` and use the names it prints: `s.image('assets/couple.jpg', …)`. `assets/index.json` lists sizes, lengths and originals.
- `focus` is where the camera looks, as a share of the picture: `[[0.5, 0.3], [0.5, 0.4]]`. Put it on faces. The camera cannot leave the picture, but it can cut off a head.
- For text over a picture, put a dark gradient between them with `s.add(element, o, 'background')`.
- Supplied pictures often contain frames, captions or logos. Crop them with a separate copy, and never change the original.

## Clips

```bash
$PY <skill>/scripts/prepare_clip.py <project> clip.mp4 steps --start 12 --length 8 --crop 700:480:10:200
```

Then use `s.clip('steps', {x, y, w, at})`. The clip has no sound. Look at its frames before you place it: crop away captions and platform logos, and check that nothing cuts abruptly. A clip holds its last frame, so make it as long as it stays visible.

## Layout rules

- Keep all text inside `SAFE`, in both formats. `measure_layout.py` checks this and seven other things.
- Text sizes in both formats: headline 84 to 130, keyword 56 to 96, small text at least 34.
- Give a text `until` when another one takes its place. Overlaps happen mostly at these changes.
- Translated text is often a third longer. Check the widest line.
- In serif fonts with old-style figures, a "1" can look like a Roman "I". Use `css: 'font-family:var(--body)'` for numbers.

## Look

Set the colours in `film.html` under `:root`. Take background and accent from the user's pictures, so that they look at home. One accent colour is enough.

Fonts are the user's choice and are installed with `get_fonts.py`. Use them as `var(--head)` and `var(--body)`. The script picks the letters for the video's language and stops if a font has none for it. Pairs you can suggest, all under the SIL Open Font License:

| Headings | Body | Effect |
|---|---|---|
| Cormorant Garamond | Lato | Elegant, cultural |
| Playfair Display | Source Sans 3 | Editorial, classic |
| Space Grotesk | Inter | Technical, modern |
| Poppins | Nunito | Friendly, round |

The example scenes are sized for narrow fonts such as Cormorant Garamond. Wider fonts need smaller sizes, which the layout check will show.
