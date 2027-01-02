// anyplot.ai
// scatter-pitch-events: Soccer Pitch Event Map
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// Pitch surface and line colors (Imprint palette stays on the data marks)
const PITCH_GREEN = THEME === 'dark' ? '#2C5A27' : '#3D7A35';
const PITCH_LINE = 'rgba(255,255,255,0.88)';

// Constants
const PW = 105, PH = 68; // FIFA pitch, metres
const PA_Y1 = (PH - 40.32) / 2; // penalty area bottom
const PA_Y2 = PH - PA_Y1; // penalty area top
const GA_Y1 = (PH - 18.32) / 2; // goal area bottom
const GA_Y2 = PH - GA_Y1; // goal area top
const PARC = Math.acos(5.5 / 9.15); // penalty arc half-angle
const OUTCOME_OK = 'successful';
const ALPHA_OK = 0.9; // successful events
const ALPHA_FAIL = 0.38; // unsuccessful events stay visible on the pitch
const SYMBOLS = ['circle', 'diamond', 'triangle', 'rect']; // one marker shape per event type
const SIZES = [10, 16, 14, 12];
const ARROW_PASS = 'rgba(255,255,255,0.9)'; // light arrows read against the grass

function circlePts(cx, cy, r, n = 64) {
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const a = (i / n) * 2 * Math.PI;
    pts.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
  }
  return pts;
}

function arcPts(cx, cy, r, a0, a1, n = 32) {
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const a = a0 + (i / n) * (a1 - a0);
    pts.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
  }
  return pts;
}

function mkLine(pts, color = PITCH_LINE) {
  return {
    type: 'line',
    data: pts,
    symbol: 'none',
    lineStyle: { color, width: 2.5 },
    z: 2,
    silent: true,
    legendHoverLink: false,
    emphasis: { disabled: true },
  };
}

// Columns: set these to your data's column names
const EVENT = 'Event type'; // role: event_type
const X = 'x (m)'; // role: x
const Y = 'y (m)'; // role: y
const OUTCOME = 'Outcome'; // role: outcome
const END_X = 'End x (m)'; // role: end_x
const END_Y = 'End y (m)'; // role: end_y

// Data: replace this block with your own records, one object per event
let seed = 42;
const rng = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
};
const rows = [];
for (let i = 0; i < 80; i++) {
  const x1 = rng() * PW, y1 = rng() * PH;
  const x2 = Math.max(1, Math.min(PW - 1, x1 + (rng() - 0.25) * 20));
  const y2 = Math.max(1, Math.min(PH - 1, y1 + (rng() - 0.5) * 14));
  rows.push({ [EVENT]: 'Pass', [X]: x1, [Y]: y1, [OUTCOME]: rng() > 0.28 ? 'successful' : 'unsuccessful', [END_X]: x2, [END_Y]: y2 });
}
const shots = [];
for (let i = 0; i < 22; i++) {
  const x = 62 + rng() * 40, y = 14 + rng() * 40;
  shots.push({ [EVENT]: 'Shot', [X]: x, [Y]: y, [OUTCOME]: rng() > 0.68 ? 'successful' : 'unsuccessful', [END_X]: null, [END_Y]: null });
}
// Shot end positions on the goal line, each its own: successful shots spread between the posts,
// unsuccessful ones spread wider; those that land in the goal mouth were blocked 2 m in front of it
const POST_LO = PH / 2 - 3.66, POST_HI = PH / 2 + 3.66;
const spread = (k, n, lo, hi) => (n > 1 ? lo + ((hi - lo) * k) / (n - 1) : (lo + hi) / 2);
const shotsOk = shots.filter((d) => d[OUTCOME] === OUTCOME_OK);
const shotsFail = shots.filter((d) => d[OUTCOME] !== OUTCOME_OK);
shotsOk.forEach((d, k) => {
  d[END_X] = PW;
  d[END_Y] = spread(k, shotsOk.length, POST_LO, POST_HI);
});
shotsFail.forEach((d, k) => {
  const y = spread(k, shotsFail.length, POST_LO - 8.5, POST_HI + 8.5);
  const inMouth = y >= POST_LO && y <= POST_HI;
  d[END_X] = inMouth ? PW - 2 : PW;
  d[END_Y] = y;
});
rows.push(...shots);
for (let i = 0; i < 35; i++) {
  const x = rng() * PW, y = rng() * PH;
  rows.push({ [EVENT]: 'Tackle', [X]: x, [Y]: y, [OUTCOME]: rng() > 0.38 ? 'successful' : 'unsuccessful', [END_X]: null, [END_Y]: null });
}
for (let i = 0; i < 25; i++) {
  const x = rng() * PW * 0.65, y = rng() * PH;
  rows.push({ [EVENT]: 'Interception', [X]: x, [Y]: y, [OUTCOME]: 'successful', [END_X]: null, [END_Y]: null });
}
const data = rows;

// Plot: reads only data and the constants above
const pitchSeries = [
  mkLine([[0, 0], [PW, 0], [PW, PH], [0, PH], [0, 0]]), // outer boundary
  mkLine([[PW / 2, 0], [PW / 2, PH]]), // halfway line
  mkLine(circlePts(PW / 2, PH / 2, 9.15)), // center circle
  mkLine(circlePts(PW / 2, PH / 2, 0.5, 20)), // center spot
  mkLine([[0, PA_Y1], [16.5, PA_Y1], [16.5, PA_Y2], [0, PA_Y2]]), // left penalty area
  mkLine([[0, GA_Y1], [5.5, GA_Y1], [5.5, GA_Y2], [0, GA_Y2]]), // left goal area
  mkLine(circlePts(11, PH / 2, 0.5, 20)), // left penalty spot
  mkLine(arcPts(11, PH / 2, 9.15, -PARC, PARC)), // left penalty arc
  mkLine([[PW, PA_Y1], [PW - 16.5, PA_Y1], [PW - 16.5, PA_Y2], [PW, PA_Y2]]), // right penalty area
  mkLine([[PW, GA_Y1], [PW - 5.5, GA_Y1], [PW - 5.5, GA_Y2], [PW, GA_Y2]]), // right goal area
  mkLine(circlePts(PW - 11, PH / 2, 0.5, 20)), // right penalty spot
  mkLine(arcPts(PW - 11, PH / 2, 9.15, Math.PI - PARC, Math.PI + PARC)), // right penalty arc
  mkLine(arcPts(0, 0, 1, 0, Math.PI / 2)), // corner arcs
  mkLine(arcPts(PW, 0, 1, Math.PI / 2, Math.PI)),
  mkLine(arcPts(PW, PH, 1, Math.PI, 3 * Math.PI / 2)),
  mkLine(arcPts(0, PH, 1, 3 * Math.PI / 2, 2 * Math.PI)),
  // goals sit off the pitch, on the page: drawn in ink so they show in both themes
  mkLine([[-2.44, PH / 2 - 3.66], [0, PH / 2 - 3.66]], t.ink), // left goal
  mkLine([[-2.44, PH / 2 + 3.66], [0, PH / 2 + 3.66]], t.ink),
  mkLine([[-2.44, PH / 2 - 3.66], [-2.44, PH / 2 + 3.66]], t.ink),
  mkLine([[PW, PH / 2 - 3.66], [PW + 2.44, PH / 2 - 3.66]], t.ink), // right goal
  mkLine([[PW, PH / 2 + 3.66], [PW + 2.44, PH / 2 + 3.66]], t.ink),
  mkLine([[PW + 2.44, PH / 2 - 3.66], [PW + 2.44, PH / 2 + 3.66]], t.ink),
];

const drawn = data.filter((d) => d[EVENT] != null && d[X] != null && d[Y] != null);
const eventTypes = [...new Set(drawn.map((d) => d[EVENT]))];
const rowsOf = (type) => drawn.filter((d) => d[EVENT] === type);
const alphaOf = (d) => (d[OUTCOME] === OUTCOME_OK ? ALPHA_OK : ALPHA_FAIL);

const arrowSeries = [];
const markerSeries = [];
eventTypes.forEach((type, i) => {
  const rows = rowsOf(type);
  const withEnd = rows.filter((d) => d[END_X] != null && d[END_Y] != null);
  if (withEnd.length > 0) {
    arrowSeries.push({
      type: 'lines',
      name: type, // same name as the markers, so one legend click hides both
      coordinateSystem: 'cartesian2d',
      data: withEnd.map((d) => ({
        coords: [[d[X], d[Y]], [d[END_X], d[END_Y]]],
        lineStyle: { opacity: d[OUTCOME] === OUTCOME_OK ? 0.7 : 0.3 },
      })),
      symbol: ['none', 'arrow'],
      symbolSize: 7,
      effect: { show: false },
      lineStyle: { color: i === 0 ? ARROW_PASS : t.palette[i % t.palette.length], width: 1.6, type: i === 0 ? 'solid' : 'dashed' },
      z: 4,
      silent: true,
      legendHoverLink: false,
    });
  }
  markerSeries.push({
    type: 'scatter',
    name: type,
    data: rows.map((d) => ({ value: [d[X], d[Y]], itemStyle: { opacity: alphaOf(d) } })),
    symbol: SYMBOLS[i % SYMBOLS.length],
    symbolSize: SIZES[i % SIZES.length],
    itemStyle: { color: t.palette[i % t.palette.length], borderColor: 'rgba(255,255,255,0.55)', borderWidth: 1.2 },
    z: 6 + (i === 1 ? 1 : 0),
  });
});

// Pitch surface background via markArea on an empty scatter
const bgSeries = {
  type: 'scatter',
  data: [],
  z: 0,
  silent: true,
  legendHoverLink: false,
  markArea: {
    silent: true,
    z: 0,
    itemStyle: { color: PITCH_GREEN, opacity: 1, borderWidth: 0 },
    emphasis: { disabled: true },
    data: [[{ coord: [0, 0] }, { coord: [PW, PH] }]],
  },
};

// Aspect ratio 105:68: x range -4..109 (113 units) against y range -1.5..69.5 (71 units).
// Grid height = mount height - 2 * 65; grid width follows the unit ratio and is centered.
const X_MIN = -4, X_MAX = PW + 4, Y_MIN = -1.5, Y_MAX = PH + 1.5;
const MARGIN_V = 65;
const { width: mountW, height: mountH } = window.ANYPLOT_SIZE;
const gridH = mountH - 2 * MARGIN_V;
const gridW = gridH * ((X_MAX - X_MIN) / (Y_MAX - Y_MIN));
const marginH = (mountW - gridW) / 2;

const chart = echarts.init(document.getElementById('container'));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: t.pageBg,

  title: {
    text: 'scatter-pitch-events · javascript · echarts · anyplot.ai',
    subtext: 'Opacity = outcome (bright: successful · faded: unsuccessful)  ·  Arrows show event direction',
    left: 'center',
    top: 14,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 'bold' },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },

  legend: {
    data: eventTypes,
    bottom: 20,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 18,
    itemHeight: 14,
  },

  tooltip: {
    trigger: 'item',
    formatter: (p) => {
      if (!eventTypes.includes(p.seriesName)) return '';
      return `${p.seriesName}<br/>x: ${p.value[0].toFixed(1)}m, y: ${p.value[1].toFixed(1)}m`;
    },
  },

  grid: { left: marginH, right: marginH, top: MARGIN_V, bottom: MARGIN_V },

  xAxis: { type: 'value', min: X_MIN, max: X_MAX, show: false, splitLine: { show: false } },
  yAxis: { type: 'value', min: Y_MIN, max: Y_MAX, show: false, splitLine: { show: false } },

  // markers before arrows: the legend takes its symbol from the first series of a name
  series: [bgSeries, ...pitchSeries, ...markerSeries, ...arrowSeries],
});
