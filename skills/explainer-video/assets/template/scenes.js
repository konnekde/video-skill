'use strict';
// Example film. Replace the scenes; keep one scene() per heading in script.md.
// Sentences are counted from 0. Times come from the voice: s.at(sentence, 'word').

const hexagon = (cx, cy, r) => Array.from({ length: 6 }, (_, i) =>
  [cx + r * Math.sin(i * Math.PI / 3), cy - r * Math.cos(i * Math.PI / 3)].map(n => n.toFixed(1)).join(',')).join(' ');

scene('s01', { stage: true }, s => {
  const x = W * 0.07, r = Math.min(W, H) * 0.33;
  s.words(0, { x, y: H * 0.26, size: 72 });
  s.words(1, { x, y: H * 0.38, size: 72 });
  s.words(2, { x, y: H * 0.55, size: 88, color: 'var(--accent)' });
  s.words(3, { x, y: H * 0.66, size: 88, color: 'var(--accent)' });
  s.svg(`<polygon class="line" pathLength="1" points="${hexagon(0, 0, r)}" fill="none" stroke="var(--accent)" stroke-width="10" stroke-linejoin="round"/>`,
    { x: W * 0.72 - r, y: H / 2 - r, w: 2 * r, h: 2 * r, view: `${-r} ${-r} ${2 * r} ${2 * r}`, at: s.at(1, 'six') - 0.4, time: 2.4 });
});

scene('s02', {}, s => {
  const second = s.at(1), circles = [];
  for (let row = 0; row < 3; row++) for (let col = 0; col < 5; col++) circles.push(`<circle cx="${W * 0.5 + (col - 2) * 230}" cy="${H * 0.52 + (row - 1) * 230}" r="113" fill="var(--spot)"/>`);
  s.svg(circles.join(''), { at: s.in, until: second });
  s.text('Circles leave <span class="accent">gaps</span>', { x: 0, w: W, y: H * 0.06, size: 84, align: 'center', at: s.at(0), until: second });

  s.text('No gaps', { x: 0, w: W, y: H * 0.1, size: 96, align: 'center', at: s.at(1, 'fill'), until: s.at(2) });
  s.text('Same area, <span class="accent">least wall</span>', { x: 0, w: W, y: H * 0.1, size: 96, align: 'center', at: s.at(2, 'same') });
  const shapes = [['Squares', '-135,-135 135,-135 135,135 -135,135'], ['triangles', '0,-237 205,118 -205,118'], ['hexagons', hexagon(0, 0, 168)]];
  shapes.forEach(([word, points], i) => {
    const cx = W * (0.22 + i * 0.28), at = s.at(1, word) - 0.2;
    const shape = s.svg(`<polygon points="${points}" fill="var(--spot)" stroke="var(--fg)" stroke-width="6" stroke-linejoin="round"/>`,
      { x: cx - 250, y: H * 0.5 - 250, w: 500, h: 500, view: '-250 -250 500 500', at, rise: 60 });
    const label = s.text(word[0].toUpperCase() + word.slice(1), { x: cx - 250, w: 500, y: H * 0.76, size: 56, align: 'center', at });
    s.onDraw(t => {
      const g = smooth(ramp(t, s.at(2, 'hexagon') - 0.2, 0.8)), polygon = shape.el.firstChild;
      if (i < 2) { shape.el.style.opacity *= 1 - 0.65 * g; label.el.style.opacity *= 1 - 0.4 * g; return; }
      polygon.style.fill = `color-mix(in srgb, var(--accent) ${g * 100}%, var(--spot))`;
    });
  });
});

scene('s03', { stage: true }, s => {
  const r = 120, cells = [];
  for (let row = -5; row <= 5; row++) for (let col = -9; col <= 9; col++) {
    const x = (col + (row & 1) / 2) * r * Math.sqrt(3), y = row * r * 1.5;
    cells.push({ x, y, far: Math.hypot(x, y) });
  }
  s.svg(cells.map(c => `<polygon points="${hexagon(W / 2 + c.x, H / 2 + c.y, r - 5)}" fill="var(--accent)"/>`).join(''), {
    draw: (t, el) => cells.forEach((c, i) => {
      const a = smooth(ramp(t, s.in + 0.2 + c.far / 420, 0.9));
      el.children[i].style.opacity = a * (0.16 + 0.08 * Math.sin(t * 1.3 + c.x * 0.01 + c.y * 0.02));
    })
  });
  s.text('Less wall', { x: 0, w: W, y: H * 0.36, size: 130, align: 'center', at: s.at(0), until: s.at(1) - 0.4 });
  s.text('<span class="accent">less wax</span>', { x: 0, w: W, y: H * 0.5, size: 130, align: 'center', at: s.at(0, 'less', 1), until: s.at(1) - 0.4 });
  s.words(1, { x: W * 0.1, w: W * 0.8, y: H * 0.4, size: 96, align: 'center' });
  s.credits([['Why honeycombs are hexagonal', 84, 'var(--accent)'], ['Voice: AI-generated', 34, 'var(--muted)']]);
});
