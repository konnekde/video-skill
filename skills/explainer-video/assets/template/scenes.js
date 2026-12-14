'use strict';
// Example film. Replace the scenes; keep one scene() per heading in script.md.
// Sentences are counted from 0. Times come from the voice: s.at(sentence, 'word').
// Every scene is drawn twice: landscape 1920x1080 and portrait 1080x1920. pick(a, b) chooses a or b.
// Text belongs inside SAFE, pictures may go beyond it.

const hexagon = (cx, cy, r) => Array.from({ length: 6 }, (_, i) =>
  [cx + r * Math.sin(i * Math.PI / 3), cy - r * Math.cos(i * Math.PI / 3)].map(n => n.toFixed(1)).join(',')).join(' ');

scene('s01', { stage: true }, s => {
  const x = SAFE.x, y = pick(H * 0.26, SAFE.y), r = pick(360, 300), cx = pick(W * 0.72, W / 2), cy = pick(H / 2, 1080);
  s.words(0, { x, y, size: 72 });
  s.words(1, { x, y: y + pick(130, 100), size: 72 });
  s.words(2, { x, y: y + pick(310, 230), size: 88, color: 'var(--accent)' });
  s.words(3, { x, y: y + pick(430, 335), size: 88, color: 'var(--accent)' });
  s.svg(`<polygon class="line" pathLength="1" points="${hexagon(0, 0, r)}" fill="none" stroke="var(--accent)" stroke-width="10" stroke-linejoin="round"/>`,
    { x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, view: `${-r} ${-r} ${2 * r} ${2 * r}`, at: s.at(1, 'six') - 0.4, time: 2.4 });
});

scene('s02', {}, s => {
  const second = s.at(1), circles = [], columns = pick(5, 4), rows = pick(3, 4), title = { x: SAFE.x, w: SAFE.w, align: 'center', size: pick(96, 84) };
  for (let row = 0; row < rows; row++) for (let col = 0; col < columns; col++) circles.push(`<circle cx="${W / 2 + (col - (columns - 1) / 2) * 230}" cy="${pick(H * 0.52, 940) + (row - (rows - 1) / 2) * 230}" r="113" fill="var(--spot)"/>`);
  s.svg(circles.join(''), { at: s.in, until: second });
  s.text('Circles leave <span class="accent">gaps</span>', { ...title, y: pick(H * 0.05, SAFE.y), at: s.at(0), until: second - 0.4 });

  const y = pick(H * 0.1, SAFE.y);
  s.text('No gaps', { ...title, y, at: s.at(1, 'fill'), until: s.at(2) - 0.4 });
  s.text('Same area, <span class="accent">least wall</span>', { ...title, y, at: s.at(2, 'same') });
  const shapes = [['Squares', '-135,-135 135,-135 135,135 -135,135'], ['triangles', '0,-237 205,118 -205,118'], ['hexagons', hexagon(0, 0, 168)]];
  shapes.forEach(([word, points], i) => {
    const size = pick(500, 320), at = s.at(1, word) - 0.2;
    const cx = pick(W * (0.22 + i * 0.28), SAFE.x + 190), cy = pick(H * 0.5, 600 + i * 265);   // portrait: one below the other
    const shape = s.svg(`<polygon points="${points}" fill="var(--spot)" stroke="var(--fg)" stroke-width="6" stroke-linejoin="round"/>`,
      { x: cx - size / 2, y: cy - size / 2, w: size, h: size, view: '-250 -250 500 500', at, rise: 60 });
    const label = s.text(word[0].toUpperCase() + word.slice(1), {
      ...pick({ x: cx - 250, w: 500, y: H * 0.76, align: 'center' }, { x: cx + 200, y: cy - 35 }), size: pick(56, 66), at });
    s.onDraw(t => {
      const g = smooth(ramp(t, s.at(2, 'hexagon') - 0.2, 0.8));
      if (i < 2) { shape.el.style.opacity *= 1 - 0.65 * g; label.el.style.opacity *= 1 - 0.4 * g; return; }
      shape.el.firstChild.style.fill = `color-mix(in srgb, var(--accent) ${g * 100}%, var(--spot))`;
    });
  });
});

scene('s03', { stage: true }, s => {
  const r = 120, cells = [], middle = SAFE.y + SAFE.h / 2;
  for (let row = -9; row <= 9; row++) for (let col = -9; col <= 9; col++) {
    const x = (col + (row & 1) / 2) * r * Math.sqrt(3), y = row * r * 1.5;
    if (Math.abs(x) < W / 2 + r && Math.abs(y) < H / 2 + r) cells.push({ x, y, far: Math.hypot(x, y) });
  }
  s.svg(cells.map(c => `<polygon points="${hexagon(W / 2 + c.x, H / 2 + c.y, r - 5)}" fill="var(--accent)"/>`).join(''), {
    draw: (t, el) => cells.forEach((c, i) => {
      const a = smooth(ramp(t, s.in + 0.2 + c.far / 420, 0.9));
      el.children[i].style.opacity = a * (0.16 + 0.08 * Math.sin(t * 1.3 + c.x * 0.01 + c.y * 0.02));
    })
  });
  const line = { x: SAFE.x, w: SAFE.w, size: 130, align: 'center', until: s.at(1) - 0.4 };
  s.text('Less wall', { ...line, y: middle - 150, at: s.at(0) });
  s.text('<span class="accent">less wax</span>', { ...line, y: middle, at: s.at(0, 'less', 1) - 0.3 });
  s.words(1, { x: SAFE.x, w: SAFE.w, y: middle - pick(105, 160), size: 96, align: 'center' });
  s.credits([['Why honeycombs are hexagonal', 84, 'var(--accent)'], ['Voice: AI-generated', 34, 'var(--muted)']]);
});
