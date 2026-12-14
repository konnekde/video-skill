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

// ---- Measuring, used by measure_layout.py ----

const opacityOf = e => { let o = 1; for (; e && e !== document.body; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
const labelOf = e => e.textContent.replace(/\s+/g, ' ').trim().slice(0, 40);
const corners = r => [r.left, r.top, r.right, r.bottom];

/** Box of the letters: without the empty space above and below the line and beside short lines. */
function inkBox(e) {
  const range = document.createRange();
  range.selectNodeContents(e);
  const r = range.getBoundingClientRect(), trim = parseFloat(getComputedStyle(e).fontSize) * 0.14;
  return new DOMRect(r.x, r.y + trim, r.width, Math.max(0, r.height - 2 * trim));
}

function visibleItems(t) {
  const s = live.findLast(x => t >= x.in + FADE);
  if (!s || t > s.out) return null;
  const covered = s.items.some(i => i.el.dataset.kind === 'cover' && opacityOf(i.el) > 0.5);
  const seen = s.items.filter(i => i.el.dataset.kind !== 'cover' && opacityOf(i.el) > 0.5 && (!covered || i.el.closest('[data-kind=cover]')));
  return { s, seen };
}

/** Layout problems at time t as [{scene, kind, text, other, box, value}]. */
function inspect(t) {
  const now = visibleItems(t), found = [];
  if (!now) return found;
  const { s, seen } = now;
  const note = (kind, e, box, more) => found.push({ scene: s.id, kind, text: e ? labelOf(e) : undefined, box: box && corners(box), ...more });
  const texts = seen.filter(i => i.el.dataset.kind === 'text').map(i => [i.el, i.el.className === 'card' ? i.el.getBoundingClientRect() : inkBox(i.el)]);
  const media = seen.filter(i => i.el.dataset.kind === 'media').map(i => [i.el, i.el.getBoundingClientRect()]);
  const shared = (a, b) => Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left)) * Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
  texts.forEach(([e, r], i) => {
    const area = PORTRAIT && !e.dataset.outside ? [SAFE.x, SAFE.y, SAFE.x + SAFE.w, SAFE.y + SAFE.h] : [0, 0, W, H];
    const over = [area[0] - r.left, area[1] - r.top, r.right - area[2], r.bottom - area[3]].map(v => Math.max(0, v));
    if (Math.max(...over) > 2) note('outside', e, r, { over });
    const size = parseFloat(getComputedStyle(e).fontSize);
    if (size < 34) note('small', e, r, { value: Math.round(size) });
    if (e.dataset.overlap) return;
    for (const [f, q] of texts.slice(i + 1)) if (!f.dataset.overlap && shared(r, q) > 0.01 * Math.min(r.width * r.height, q.width * q.height)) note('overlap', e, r, { other: labelOf(f) });
    for (const [f, q] of media) { const part = shared(r, q) / (r.width * r.height); if (!f.dataset.overlap && part > 0.01 && part < 0.99) note('edge', e, r); }
    if (hiddenShare(e, r) > 0.1) note('covered', e, r);
  });
  if (!seen.length && t > s.start + 0.3 && t < s.end) note('empty');
  return found;
}

/** Share of a text that lies behind something painted, e.g. a flying tile. */
function hiddenShare(e, r) {
  let hits = 0, all = 0;
  for (let i = 0; i < 12; i++) for (let j = 0; j < 3; j++) {
    const x = r.left + r.width * (i + 0.5) / 12, y = r.top + r.height * (j + 0.5) / 3;
    if (x < 0 || y < 0 || x >= W || y >= H) continue;
    all++;
    for (const front of document.elementsFromPoint(x, y)) {
      if (front === e || e.contains(front)) break;
      if (front.contains(e) || front.closest('[data-kind=text]')) continue;        // text on text is reported as overlap
      const c = getComputedStyle(front), shape = front instanceof SVGGeometryElement;
      const painted = front instanceof HTMLImageElement || c.backgroundImage !== 'none' || !/, 0\)$|transparent/.test(c.backgroundColor) || (shape && (c.fill !== 'none' || c.stroke !== 'none'));
      if (painted && opacityOf(front) > 0.3) { hits++; break; }
    }
  }
  return all ? hits / all : 0;
}

/** Fully visible pieces of text with their colour, for measuring the contrast. Dimmed text is dimmed on purpose. */
function textPieces(t) {
  const pieces = [], now = visibleItems(t);                                // null while one scene covers another
  for (const s of now ? [now.s] : []) {
    for (const { el } of s.items) {
      if (el.dataset.kind !== 'text' || opacityOf(el) < 0.9) continue;
      const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      for (let node; node = walker.nextNode();) {
        if (!node.data.trim() || opacityOf(node.parentElement) < 0.9) continue;
        const canvas = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), range = document.createRange();
        canvas.fillStyle = getComputedStyle(node.parentElement).color;             // any CSS colour -> rgb
        canvas.fillRect(0, 0, 1, 1);
        range.selectNodeContents(node);
        const color = [...canvas.getImageData(0, 0, 1, 1).data].slice(0, 3);
        for (const r of range.getClientRects()) if (r.width > 4) pieces.push({ text: labelOf(el), color, box: [r.left, r.top + r.height * 0.2, r.right, r.bottom - r.height * 0.2] });
      }
    }
  }
  return pieces;
}

/** Texts that leave before they can be read. Sentences that follow the voice are exempt. */
function shortTexts(wordsPerSecond) {
  const found = [];
  for (const s of live) for (const i of s.items) {
    if (i.el.dataset.kind !== 'text' || i.el.querySelector('.w')) continue;
    const time = (i.until ?? (s.last ? film.duration : s.out + FADE / 2)) - i.at, need = Math.max(1, labelWords(i.el) / wordsPerSecond);
    if (time < need) found.push({ scene: s.id, kind: 'short', text: labelOf(i.el), t: i.at + time / 2, value: Math.round(time * 10) / 10, other: Math.round(need * 10) / 10 });
  }
  return found;
}
const labelWords = e => e.textContent.trim().split(/\s+/).length;
