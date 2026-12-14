'use strict';
// Animation engine. Every frame is a pure function of the time t, so frames can be rendered in any
// order and in parallel. Never use timers, CSS transitions, Date or Math.random here or in scenes.js.

const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const mix = (a, b, x) => a + (b - a) * x;
const ramp = (t, start, duration) => clamp((t - start) / duration);       // 0..1 over a time span
const smooth = x => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10); };  // ease in and out
const arrive = x => 1 - (1 - clamp(x)) ** 4;                              // fast start, soft landing
const random = seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647;     // repeatable
const px = v => typeof v === 'number' ? v + 'px' : v;

const FADE = 0.7;                 // cross-fade between scenes, seconds
const definitions = {};
const live = [];
let film, W, H;                   // timings, picture width and height
let PORTRAIT;                     // true for the 9:16 version
let SAFE;                         // {x, y, w, h}: no platform covers this area with buttons or captions
const pick = (landscape, portrait) => PORTRAIT ? portrait : landscape;

/** Registers a scene. id matches script.md; build(s) places the elements; options.stage adds a spotlight. */
function scene(id, options, build) {
  if (definitions[id]) throw Error('scene ' + id + ' is defined twice');
  definitions[id] = { options, build };
}

class Scene {
  constructor(timing, index, options) {
    const next = film.scenes[index + 1];
    Object.assign(this, { id: timing.id, start: timing.start, end: timing.end, sentences: timing.sentences });
    this.in = index ? timing.start - FADE : 0;                             // first moment on screen
    this.out = next ? next.start - FADE : film.duration;                   // moment the next scene begins to cover it
    this.last = !next;
    this.items = []; this.hooks = []; this.loading = [];
    this.el = document.createElement('div');
    this.el.className = 'scene' + (options.stage ? ' stage' : '');
    document.body.append(this.el);
  }

  /** Time at which a word is spoken: at(1, 'hexagon'). Without a word: start of the sentence. */
  at(sentence, word, occurrence = 0) {
    const s = this.sentences[sentence];
    if (!s) throw Error(`${this.id}: there is no sentence ${sentence}`);
    if (!word) return s.start;
    const plain = x => x.toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');
    const hits = s.words.filter(w => plain(w.text).startsWith(plain(word)));
    if (!hits[occurrence]) throw Error(`${this.id}: "${word}" is not in sentence ${sentence}: ${s.text}`);
    return hits[occurrence].start;
  }
  until(sentence) { return this.sentences[sentence].end; }

  add(el, o, kind) {
    const s = el.style;
    if (o.x !== undefined) s.left = px(o.x);
    if (o.y !== undefined) s.top = px(o.y);
    if (o.w !== undefined) s.width = px(o.w);
    if (o.h !== undefined) s.height = px(o.h);
    if (o.size) s.fontSize = px(o.size);
    if (o.align) s.textAlign = o.align;
    if (o.color) s.color = o.color;
    if (o.css) s.cssText += ';' + o.css;
    el.dataset.kind = kind;
    if (o.overlap) el.dataset.overlap = 1;                                 // intended overlap: skip in the layout check
    if (o.outside) el.dataset.outside = 1;                                 // may lie outside the safe area
    (o.parent || this.el).append(el);
    const item = { el, at: o.at ?? this.in, until: o.until, rise: o.rise ?? 45, draw: o.draw, start: this.in };
    this.items.push(item);
    return item;
  }

  /** Text that fades up at `at` and begins to leave at `until` (gone 0.4 s later). Body font: {css: 'font:400 38px/1.4 var(--body)'} */
  text(html, o = {}) {
    const el = document.createElement('div');
    el.className = 'text';
    el.innerHTML = html;
    if (o.w === undefined) el.style.whiteSpace = 'nowrap';
    return this.add(el, o, 'text');
  }

  /** A whole sentence, each word appearing as it is spoken. */
  words(sentence, o = {}) {
    const s = this.sentences[sentence];
    const item = this.text(s.words.map(w => `<span class="w">${w.text} </span>`).join(''),
      { w: pick(W * 0.45, SAFE.w), at: s.start - 0.3, rise: 0, ...o });
    const spans = [...item.el.children];
    item.draw = t => spans.forEach((e, i) => {
      const a = arrive(ramp(t, s.words[i].start - 0.08, 0.5));
      e.style.opacity = a;
      e.style.transform = `translateY(${(1 - a) * 28}px)`;
    });
    return item;
  }

  /** Lines that appear one after another; `light` (array of times) highlights a line when it is spoken. */
  list(lines, o) {
    const { gap = 70, step = 0.35, light = [], y = 0, at = this.start, ...rest } = o;
    return lines.map((line, i) => {
      const item = this.text(line, { css: 'font:400 38px/1.2 var(--body)', ...rest, y: y + i * gap, at: at + i * step });
      const base = item.el.style.color || 'var(--fg)';
      if (light[i]) item.draw = t => {
        const g = smooth(ramp(t, light[i] - 0.1, 0.4));
        item.el.style.color = `color-mix(in srgb, var(--accent) ${g * 100}%, ${base})`;
        item.el.style.transform += ` translateX(${18 * g}px)`;
      };
      return item;
    });
  }

  card(html, o) {
    const el = document.createElement('div');
    el.className = 'card';
    el.innerHTML = html;
    return this.add(el, { w: 320, size: 40, rise: 110, ...o }, 'text');
  }

  /** Picture with a slow camera move. zoom: [from, to] (1 = fills the box), focus: [[x, y], [x, y]] as 0..1
      of the picture. The camera never leaves the picture, so no empty edge can show. */
  image(src, o = {}) {
    const { zoom = [1, 1.08], focus = [[0.5, 0.5], [0.5, 0.5]], move = [this.in, this.out] } = o;
    const box = document.createElement('div'), img = new Image;
    box.className = 'media';
    img.src = src;
    box.append(img);
    this.loading.push(img.decode());
    const size = { x: 0, y: 0, w: W, h: H, rise: 0, ...o };
    if (typeof size.w !== 'number' || typeof size.h !== 'number') throw Error('image() needs w and h as numbers');
    const full = size.w >= W && size.h >= H;
    return this.add(box, {
      ...size,
      draw: t => {
        const p = smooth(ramp(t, move[0], move[1] - move[0]));
        const s = Math.max(size.w / img.naturalWidth, size.h / img.naturalHeight) * mix(zoom[0], zoom[1], p);
        const place = (box, length, k) => clamp(box / 2 - mix(focus[0][k], focus[1][k], p) * length, box - length, 0);
        img.style.transform = `translate(${place(size.w, img.naturalWidth * s, 0)}px,${place(size.h, img.naturalHeight * s, 1)}px) scale(${s})`;
      }
    }, full ? 'background' : 'media');
  }

  /** Video clip prepared with prepare_clip.py: plays build/clips/<name>/ from `at`, holds its last frame. */
  clip(name, o = {}) {
    const info = (window.CLIPS || {})[name];
    if (!info) throw Error(`clip "${name}" not found: run prepare_clip.py`);
    const box = document.createElement('div'), img = new Image, at = o.at ?? this.in;
    box.className = 'media';
    box.append(img);
    const w = o.w ?? 800, h = w * info.height / info.width;
    img.style.cssText = `width:${w}px;height:${h}px`;
    let shown = -1;
    const item = this.add(box, {
      ...o, w, h, draw: async t => {
        const n = 1 + clamp(Math.floor((t - at) * info.fps), 0, info.frames - 1);
        if (n === shown) return;
        img.src = `build/clips/${name}/${String(shown = n).padStart(5, '0')}.jpg`;
        await img.decode();                                                // otherwise the previous frame is captured
      }
    }, w >= W && h >= H ? 'background' : 'media');
    this.loading.push(item.draw(at));
    return item;
  }

  /** Picture that breaks into tiles at `apart` and comes together again at `together`. */
  tiles(src, o) {
    const { x, y, w, h, cols = 6, rows = 6, apart, together, spread = 1 } = o, rnd = random(7), list = [];
    const box = document.createElement('div');
    box.className = 'media';
    const img = new Image;
    img.src = src;
    this.loading.push(img.decode());
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      const e = document.createElement('div'), dx = c - (cols - 1) / 2, dy = r - (rows - 1) / 2;
      e.style.cssText = `position:absolute;left:${c * w / cols}px;top:${r * h / rows}px;width:${w / cols + .6}px;height:${h / rows + .6}px;` +
        `background:url("${src}") ${-c * w / cols}px ${-r * h / rows}px / ${w}px ${h}px`;
      box.append(e);
      list.push({ e, dx: dx * (40 + rnd() * 60) * spread, dy: dy * (30 + rnd() * 50) * spread, z: rnd() * 300, turn: rnd() * 80 - 40, late: rnd() * 0.5 });
    }
    return this.add(box, {
      rise: 0, ...o, css: 'overflow:visible;perspective:1500px;' + (o.css || ''),
      draw: t => list.forEach(p => {
        const k = smooth(ramp(t, apart + p.late, 1.4)) * (1 - smooth(ramp(t, together + p.late, 1.4)));
        p.e.style.transform = `translate3d(${p.dx * k}px,${p.dy * k + Math.sin(t * 1.5 + p.late * 20) * 8 * k}px,${p.z * k}px) rotate(${p.turn * k}deg)`;
      })
    }, 'media');
  }

  /** SVG markup in a box. Shapes with class "line" and pathLength="1" draw themselves from `at` on. */
  svg(markup, o = {}) {
    const { x = 0, y = 0, w = W, h = H, view = `0 0 ${w} ${h}`, at = this.in, time = 1.5, step = 0.15 } = o;
    const el = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    el.setAttribute('viewBox', view);
    el.style.opacity = 0;
    el.innerHTML = markup;
    const lines = [...el.querySelectorAll('.line')];
    return this.add(el, {
      rise: 0, ...o, x, y, w, h,
      draw: t => {
        lines.forEach((e, i) => e.style.strokeDasharray = `${smooth(ramp(t, at + i * step, time))} 2`);
        o.draw?.(t, el);
      }
    }, 'graphic');
  }

  /** Closing titles after the last sentence: [[text, size, color?], …] */
  credits(lines, o = {}) {
    const start = this.sentences.at(-1).end + (o.delay ?? 0.9), gap = o.gap ?? 1.35;
    const el = document.createElement('div');
    el.style.cssText = 'position:absolute;inset:0;background:var(--bg);opacity:0;z-index:9';
    this.add(el, { at: start, rise: 0 }, 'cover');
    const items = lines.map(([text, size, color], i) =>
      this.text(text, { parent: el, x: SAFE.x, w: SAFE.w, size, color, align: 'center', at: start + 0.4 + i * 0.25 }));
    const heights = items.map((item, i) => item.el.offsetHeight + lines[i][1] * (gap - 1.1));   // long lines may wrap
    let y = SAFE.y + (SAFE.h - heights.reduce((a, b) => a + b, 0)) / 2;
    items.forEach((item, i) => { item.el.style.top = y + 'px'; y += heights[i]; });
  }

  /** Own drawing code, called with (t) for every frame in which the scene is visible. */
  onDraw(hook) { this.hooks.push(hook); }

  async draw(t) {
    const shown = t < this.in || (!this.last && t > this.out + FADE) ? 0 : this.in ? smooth(ramp(t, this.in, FADE)) : 1;
    this.el.style.opacity = shown;
    this.el.style.visibility = shown ? 'visible' : 'hidden';
    if (!shown) return;
    for (const i of this.items) {
      const a = arrive(ramp(t, i.at, 0.8)), gone = i.until === undefined ? 0 : smooth(ramp(t, i.until, 0.4));
      i.el.style.opacity = i.at <= this.in && !i.rise ? 1 - gone : a * (1 - gone);
      i.el.style.transform = `translateY(${(1 - a) * i.rise - gone * 22}px)`;
      await i.draw?.(t, i.el);
    }
    for (const hook of this.hooks) await hook(t);
  }
}

async function init(timings) {
  film = timings; W = film.width; H = film.height; SAFE = film.safe; PORTRAIT = H > W;
  document.body.classList.toggle('portrait', PORTRAIT);
  document.body.style.width = W + 'px';
  document.body.style.height = H + 'px';
  await Promise.all([...document.fonts].map(f => f.load()));
  film.scenes.forEach((timing, i) => {
    const d = definitions[timing.id];
    if (!d) throw Error('scenes.js has no scene ' + timing.id);
    const s = new Scene(timing, i, d.options);
    d.build(s);
    live.push(s);
  });
  await Promise.all(live.flatMap(s => s.loading));
}

async function draw(t) { for (const s of live) await s.draw(t); }

/** Layout problems visible at time t: cut-off text, text under platform buttons, overlapping text, text on a picture edge, empty scene. */
function inspect(t) {
  const s = live.findLast(x => t >= x.in + FADE), found = [];
  if (!s || t > s.out) return found;
  const opacity = e => { let o = 1; for (; e && e !== document.body; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
  const covered = s.items.some(i => i.el.dataset.kind === 'cover' && opacity(i.el) > 0.5);
  const seen = s.items.filter(i => i.el.dataset.kind !== 'cover' && opacity(i.el) > 0.5 && (!covered || i.el.closest('[data-kind=cover]')));
  const box = e => {
    if (e.dataset.kind !== 'text' || e.className === 'card') return e.getBoundingClientRect();
    const range = document.createRange();
    range.selectNodeContents(e);
    const r = range.getBoundingClientRect(), trim = parseFloat(getComputedStyle(e).fontSize) * 0.14;
    return new DOMRect(r.x, r.y + trim, r.width, r.height - 2 * trim);
  };
  const name = e => `"${e.textContent.trim().slice(0, 32) || e.dataset.kind}"`;
  const texts = seen.filter(i => i.el.dataset.kind === 'text').map(i => [i.el, box(i.el)]);
  const media = seen.filter(i => i.el.dataset.kind === 'media').map(i => [i.el, box(i.el)]);
  const shared = (a, b) => Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left)) * Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
  texts.forEach(([e, r], i) => {
    if (r.left < 0 || r.top < 0 || r.right > W || r.bottom > H) found.push(`${name(e)} leaves the picture`);
    else if (PORTRAIT && !e.dataset.outside && (r.left < SAFE.x - 2 || r.top < SAFE.y - 2 || r.right > SAFE.x + SAFE.w + 2 || r.bottom > SAFE.y + SAFE.h + 2)) found.push(`${name(e)} is outside the safe area, buttons or captions may cover it`);
    if (e.scrollWidth > e.clientWidth + 2 && e.style.width) found.push(`${name(e)} is wider than its box`);
    if (e.dataset.overlap) return;
    for (const [f, q] of texts.slice(i + 1)) if (!f.dataset.overlap && shared(r, q) > 0.01 * Math.min(r.width * r.height, q.width * q.height)) found.push(`${name(e)} overlaps ${name(f)}`);
    for (const [f, q] of media) { const part = shared(r, q) / (r.width * r.height); if (!f.dataset.overlap && part > 0.01 && part < 0.99) found.push(`${name(e)} runs over the edge of a picture`); }
  });
  if (!seen.length && t > s.start + 0.3 && t < s.end) found.push('nothing is visible');
  return found.map(f => `${s.id}: ${f}`);
}
