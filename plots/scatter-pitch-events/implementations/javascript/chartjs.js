// anyplot.ai
// scatter-pitch-events: Soccer Pitch Event Map
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Pitch surface (green turf) and markings
const GRASS = window.ANYPLOT_THEME === 'light' ? '#2e7d3a' : '#1b4a22';
const STRIPE = window.ANYPLOT_THEME === 'light' ? '#347540' : '#214d28';
const LINE_C = 'rgba(255,255,255,0.88)';
// Fill of the second outcome: near-white, so the outline in the event color carries the marker
const HOLLOW_FILL = '#F7F5EE';

// Constants: FIFA pitch in metres, and the visible window around it
const PITCH_L = 105;
const PITCH_W = 68;
const GOAL_W = 7.32;
const PAD_M = 1;
const MARKERS = ['circle', 'star', 'triangle', 'rectRot'];
const MARKER_R = [6, 10, 8, 8];

// Columns: set these to your data's column names
const X = 'x (m)'; // role: x
const Y = 'y (m)'; // role: y
const EVENT = 'event_type'; // role: event_type
const OUTCOME = 'outcome'; // role: outcome
const END_X = 'end_x (m)'; // role: end_x
const END_Y = 'end_y (m)'; // role: end_y

// Data: replace this block with your own events, one object per row
const data = (() => {
  const rows = [];
  // Deterministic LCG (seed 42) — the browser has no seeded RNG
  let s = 42;
  const rand = () => {
    s = (Math.imul(1664525, s) + 1013904223) >>> 0;
    return s / 4294967296;
  };
  // Pass ends are kept inside the pitch; a shot's end is exact (goal line or wide of it)
  const add = (type, outcome, x, y, ex = null, ey = null) =>
    rows.push({
      [X]: x, [Y]: y, [EVENT]: type, [OUTCOME]: outcome,
      [END_X]: ex === null || type === 'shot' ? ex : Math.min(104.5, Math.max(0.5, ex)),
      [END_Y]: ey === null || type === 'shot' ? ey : Math.min(67.5, Math.max(0.5, ey)),
    });

  // Passes: midfield and attacking third, with a forward end position
  for (let i = 0; i < 52; i++) {
    const x = 18 + rand() * 80, y = 3 + rand() * 62;
    const dx = 6 + rand() * 18, dy = (rand() - 0.5) * 14;
    add('pass', 'successful', x, y, x + dx, y + dy);
  }
  for (let i = 0; i < 16; i++) {
    const x = 22 + rand() * 68, y = 3 + rand() * 62;
    const dx = 4 + rand() * 14, dy = (rand() - 0.5) * 12;
    add('pass', 'unsuccessful', x, y, x + dx, y + dy);
  }
  // Shots: attacking zone; a scored shot ends on the goal line between the posts
  for (let i = 0; i < 7; i++) {
    const x = 76 + rand() * 24, y = 22 + rand() * 24;
    add('shot', 'successful', x, y, PITCH_L, PITCH_W / 2 - GOAL_W / 2 + rand() * GOAL_W);
  }
  for (let i = 0; i < 13; i++) {
    const x = 68 + rand() * 32, y = 14 + rand() * 40;
    add('shot', 'unsuccessful', x, y, Math.min(104, 96 + rand() * 8), 18 + rand() * 32);
  }
  // Tackles: mostly the defensive half; interceptions: spread across the pitch
  for (let i = 0; i < 20; i++) add('tackle', 'successful', 5 + rand() * 62, 4 + rand() * 60);
  for (let i = 0; i < 10; i++) add('tackle', 'unsuccessful', 5 + rand() * 66, 4 + rand() * 60);
  for (let i = 0; i < 15; i++) add('interception', 'successful', 10 + rand() * 80, 4 + rand() * 60);
  for (let i = 0; i < 8; i++) add('interception', 'unsuccessful', 10 + rand() * 75, 4 + rand() * 60);
  return rows;
})();

// Plot: reads only data and the constants above
const hexRgba = (hex, a) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)},${parseInt(hex.slice(3, 5), 16)},${parseInt(hex.slice(5, 7), 16)},${a})`;

const eventTypes = [...new Set(data.map((d) => d[EVENT]))];
const outcomes = [...new Set(data.map((d) => d[OUTCOME]))];
const titleCase = (s) => String(s).charAt(0).toUpperCase() + String(s).slice(1);
// Past the eighth event type the palette runs out: fall back to the muted ink
const colorOf = (i) => t.palette[i] ?? t.inkSoft;

// One dataset per event type and outcome: the first outcome is solid, the others near-white
// with an outline in the full event color. Each point carries its end position for the arrow.
const datasets = [];
eventTypes.forEach((type, i) => {
  outcomes.forEach((outcome, j) => {
    const solid = j === 0;
    const marker = MARKERS[i % MARKERS.length];
    const radius = MARKER_R[i % MARKERS.length];
    const rows = data.filter((d) => d[EVENT] === type && d[OUTCOME] === outcome);
    datasets.push({
      label: `${titleCase(type)} (${outcome})`,
      data: rows.map((d) => ({ x: d[X], y: d[Y], endX: d[END_X], endY: d[END_Y] })),
      pointStyle: marker,
      pointRadius: radius,
      pointHoverRadius: radius,
      backgroundColor: solid ? hexRgba(colorOf(i), 0.88) : HOLLOW_FILL,
      // a star is drawn by its outline alone, so a solid star takes the series colour
      borderColor: !solid || marker === 'star' ? colorOf(i) : 'rgba(255,255,255,0.65)',
      borderWidth: solid ? (marker === 'star' ? 2.5 : 1.5) : marker === 'star' ? 1.5 : 2,
      arrowColor: colorOf(i),
      arrowAlpha: solid ? 0.62 : 0.24,
    });
  });
});

const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

// Layout padding, widened after the layout so one metre is as long in x as in y
const BASE_H = 16;
const BASE_V = 6;
const pad = { left: BASE_H, right: BASE_H, top: BASE_V, bottom: BASE_V };
const WINDOW_RATIO = (PITCH_L + 2 * PAD_M) / (PITCH_W + 2 * PAD_M);

// Measure the room left by title and legend, then centre a window of the pitch's ratio in it
const fitPitch = (chart) => {
  const { width, height } = chart.chartArea;
  const availW = width + pad.left + pad.right - 2 * BASE_H;
  const availH = height + pad.top + pad.bottom - 2 * BASE_V;
  const extraH = Math.max(0, availW - availH * WINDOW_RATIO) / 2;
  const extraV = Math.max(0, availH - availW / WINDOW_RATIO) / 2;
  const next = { left: BASE_H + extraH, right: BASE_H + extraH, top: BASE_V + extraV, bottom: BASE_V + extraV };
  const moved = Object.keys(next).some((k) => Math.abs(next[k] - pad[k]) > 0.01);
  Object.assign(pad, next);
  if (moved) chart.update('none');
};

const pitchPlugin = {
  id: 'pitch',
  beforeDraw(chart) {
    const { ctx, scales: { x: xs, y: ys }, chartArea: ca } = chart;
    const px = (v) => xs.getPixelForValue(v);
    const py = (v) => ys.getPixelForValue(v);

    const pty = py(PITCH_W); // top of the pitch (canvas y is inverted vs. pitch y)
    const pw = px(PITCH_L) - px(0);
    const ph = py(0) - py(PITCH_W);
    const mX = Math.abs(px(1) - px(0)); // one metre in pixels
    const midY = PITCH_W / 2;

    ctx.save();

    // Grass for the whole chart area
    ctx.fillStyle = GRASS;
    ctx.fillRect(ca.left, ca.top, ca.width, ca.height);

    // Alternating 10 m stripe bands within the pitch
    ctx.fillStyle = STRIPE;
    for (let i = 0; i < 11; i += 2) {
      const bw = Math.min(px(10) - px(0), px(PITCH_L) - px(i * 10));
      if (bw > 0) ctx.fillRect(px(i * 10), pty, bw, ph);
    }

    ctx.strokeStyle = LINE_C;
    ctx.lineWidth = 2.5;
    ctx.lineJoin = 'miter';
    ctx.lineCap = 'butt';

    // Outline and halfway line
    ctx.strokeRect(px(0), pty, pw, ph);
    ctx.beginPath();
    ctx.moveTo(px(PITCH_L / 2), pty);
    ctx.lineTo(px(PITCH_L / 2), pty + ph);
    ctx.stroke();

    // Penalty areas (16.5 m x 40.32 m) and goal areas (5.5 m x 18.32 m), centred on the goal
    const pRect = (x1, y1, x2, y2) => ctx.strokeRect(px(x1), py(y2), px(x2) - px(x1), py(y1) - py(y2));
    [[0, 16.5], [PITCH_L - 16.5, PITCH_L]].forEach(([a, b]) => pRect(a, midY - 20.16, b, midY + 20.16));
    [[0, 5.5], [PITCH_L - 5.5, PITCH_L]].forEach(([a, b]) => pRect(a, midY - 9.16, b, midY + 9.16));

    // Goals: 7.32 m wide, drawn thick on the goal line
    ctx.lineWidth = 4.5;
    [0, PITCH_L].forEach((gx) => {
      ctx.beginPath();
      ctx.moveTo(px(gx), py(midY - GOAL_W / 2));
      ctx.lineTo(px(gx), py(midY + GOAL_W / 2));
      ctx.stroke();
    });
    ctx.lineWidth = 2.5;

    // Centre circle (9.15 m) and the Penalty arcs outside each penalty area (9.15 m from the spot)
    ctx.beginPath();
    ctx.arc(px(PITCH_L / 2), py(midY), 9.15 * mX, 0, 2 * Math.PI);
    ctx.stroke();
    [[11, 1], [PITCH_L - 11, -1]].forEach(([sx, dir]) => {
      const edge = 16.5 - 11;
      const a = Math.acos(edge / 9.15);
      ctx.beginPath();
      if (dir === 1) ctx.arc(px(sx), py(midY), 9.15 * mX, -a, a);
      else ctx.arc(px(sx), py(midY), 9.15 * mX, Math.PI - a, Math.PI + a);
      ctx.stroke();
    });

    // Spots: centre and both penalty spots
    ctx.fillStyle = LINE_C;
    [[PITCH_L / 2, midY], [11, midY], [PITCH_L - 11, midY]].forEach(([mx, my]) => {
      ctx.beginPath();
      ctx.arc(px(mx), py(my), 4, 0, 2 * Math.PI);
      ctx.fill();
    });

    // Corner arcs (r = 1 m) curving into the pitch
    ctx.lineWidth = 2;
    [[0, 0, 3 * Math.PI / 2, 2 * Math.PI], [PITCH_L, 0, Math.PI, 3 * Math.PI / 2],
     [0, PITCH_W, 0, Math.PI / 2], [PITCH_L, PITCH_W, Math.PI / 2, Math.PI]].forEach(([cx, cy, s, e]) => {
      ctx.beginPath();
      ctx.arc(px(cx), py(cy), mX, s, e);
      ctx.stroke();
    });

    ctx.restore();
  },
};

const arrowPlugin = {
  id: 'arrows',
  afterDatasetsDraw(chart) {
    const { ctx, scales: { x: xs, y: ys }, chartArea: ca } = chart;
    ctx.save();
    ctx.beginPath();
    ctx.rect(ca.left, ca.top, ca.width, ca.height);
    ctx.clip();
    ctx.lineCap = 'round';
    const HEAD = 9;

    // a dataset hidden through the legend takes its arrows with it
    chart.data.datasets.forEach((ds, k) => {
      if (!chart.isDatasetVisible(k)) return;
      ctx.globalAlpha = ds.arrowAlpha;
      ctx.strokeStyle = ds.arrowColor;
      ctx.lineWidth = 1.8;
      ds.data.forEach((p) => {
        if (p.endX == null || p.endY == null) return;
        const cx1 = xs.getPixelForValue(p.x), cy1 = ys.getPixelForValue(p.y);
        const cx2 = xs.getPixelForValue(p.endX), cy2 = ys.getPixelForValue(p.endY);
        const ang = Math.atan2(cy2 - cy1, cx2 - cx1);
        ctx.beginPath();
        ctx.moveTo(cx1, cy1);
        ctx.lineTo(cx2, cy2);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(cx2, cy2);
        ctx.lineTo(cx2 - HEAD * Math.cos(ang - Math.PI / 7), cy2 - HEAD * Math.sin(ang - Math.PI / 7));
        ctx.moveTo(cx2, cy2);
        ctx.lineTo(cx2 - HEAD * Math.cos(ang + Math.PI / 7), cy2 - HEAD * Math.sin(ang + Math.PI / 7));
        ctx.stroke();
      });
    });

    ctx.globalAlpha = 1;
    ctx.restore();
  },
};

const chart = new Chart(canvas, {
  type: 'scatter',
  plugins: [pitchPlugin, arrowPlugin],
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    onResize: (c) => requestAnimationFrame(() => fitPitch(c)),
    plugins: {
      title: {
        display: true,
        text: 'scatter-pitch-events · javascript · chartjs · anyplot.ai',
        color: t.ink,
        font: { size: 24, weight: '500' },
        padding: { top: 10, bottom: 14 },
      },
      tooltip: {
        callbacks: {
          title: () => '',
          label: (c) => `${c.dataset.label}: x ${c.parsed.x.toFixed(1)} m, y ${c.parsed.y.toFixed(1)} m`,
        },
      },
      legend: {
        display: true,
        position: 'bottom',
        labels: { color: t.ink, font: { size: 16 }, padding: 20, usePointStyle: true, pointStyleWidth: 16 },
      },
    },
    scales: {
      x: { type: 'linear', min: -PAD_M, max: PITCH_L + PAD_M, display: false, grid: { display: false } },
      y: { type: 'linear', min: -PAD_M, max: PITCH_W + PAD_M, display: false, grid: { display: false } },
    },
    layout: { padding: pad },
  },
});

// Equal metres in x and y: fit once the title and legend have taken their room
fitPitch(chart);
fitPitch(chart);
