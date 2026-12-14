// anyplot.ai
// area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// The spec asks for a dark solid silhouette against a sky gradient (dusk feel), so rock
// and sky use thematic tones instead of Imprint categorical colors. The dark sky glows
// toward the horizon so the near-black rock stands out from it.
const ROCK_FILL = THEME === "dark" ? "#0E0D0B" : "#29261F";
const ROCK_LINE = THEME === "dark" ? "#6B6A63" : "#3F3C35";
const SKY_TOP = THEME === "dark" ? "#16222D" : "#BBD5E8";
const SKY_BOTTOM = THEME === "dark" ? "#55646C" : "#FAF8F1";

// Constants
const FOCAL = "Matterhorn"; // anchor summit of the panorama, drawn larger

// Columns: set these to your data's column names
const ANGLE = "Viewing angle (panorama units)"; // role: angle_deg
const ELEVATION = "Elevation (m)"; // role: elevation_m
const PEAK = "Peak"; // role: peak

// Data: replace this block with your own records, one object per skyline sample
// Wallis (Valais) Alps panorama seen from the Gornergrat area, SSE (x=0) to NNW (x=1040).
// Control points [x, elevation, optional summit name]; unnamed ones are saddles.
const ctrlPts = [
  [0, 2600], [30, 3100],
  [60, 4634, "Monte Rosa"], [95, 3750],
  [130, 4527, "Liskamm"], [158, 3580],
  [185, 4223, "Castor"], [210, 3960],
  [225, 4092, "Pollux"], [248, 3720],
  [272, 4164, "Breithorn"], [305, 3350],
  [330, 2900], [360, 3200], [380, 3700],
  [400, 4478, "Matterhorn"], [420, 3600], [445, 2950], [490, 3100],
  [540, 4358, "Dent Blanche"], [568, 3500],
  [590, 4063, "Ober Gabelhorn"], [610, 3750],
  [640, 4221, "Zinalrothorn"], [668, 3580],
  [720, 4506, "Weisshorn"], [755, 3650],
  [820, 4545, "Dom"], [842, 4200],
  [858, 4491, "Täschhorn"], [870, 3850],
  [884, 4206, "Alphubel"], [897, 3650],
  [912, 4027, "Allalinhorn"], [926, 3700],
  [942, 4199, "Rimpfischhorn"], [960, 4020],
  [978, 4190, "Strahlhorn"], [1000, 3300], [1040, 2600],
];
// Piecewise-linear ridge with deterministic LCG noise (rocky texture); summits stay exact
let lcgState = 42;
const data = Array.from({ length: 1041 }, (_, x) => {
  const lo = ctrlPts.findLastIndex((p) => p[0] <= x);
  const a = ctrlPts[lo];
  const b = ctrlPts[Math.min(lo + 1, ctrlPts.length - 1)];
  const frac = b[0] > a[0] ? (x - a[0]) / (b[0] - a[0]) : 0;
  lcgState = (lcgState * 1664525 + 1013904223) >>> 0;
  const summit = a[0] === x && a[2] ? a[2] : null;
  const noise = summit ? 0 : (lcgState / 4294967296 - 0.5) * 55;
  return {
    [ANGLE]: x,
    [ELEVATION]: Math.round(a[1] + frac * (b[1] - a[1]) + noise),
    [PEAK]: summit,
  };
});

// Plot: reads only data and the constants above
const xs = data.map((d) => d[ANGLE]);
const elevs = data.map((d) => d[ELEVATION]);
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
// Compass bearings along the sweep
const compass = [["S", 0.143], ["SW", 0.4], ["W", 0.657], ["NW", 0.914]].map(([name, f]) => ({
  name,
  value: xMin + f * (xMax - xMin),
}));
const TITLE = "Wallis Alps Panorama · area-mountain-panorama · javascript · highcharts · anyplot.ai";

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    plotBackgroundColor: {
      linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 },
      stops: [[0, SKY_TOP], [1, SKY_BOTTOM]],
    },
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [80, 40, 60, 90],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    y: 28,
  },
  xAxis: {
    min: xMin,
    max: xMax,
    tickPositions: compass.map((c) => c.value),
    labels: {
      formatter: function () {
        return compass.find((c) => Math.abs(c.value - this.value) < 1e-6)?.name ?? "";
      },
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    title: { text: null },
  },
  yAxis: {
    min: Math.floor((Math.min(...elevs) - 50) / 500) * 500,
    max: Math.ceil(Math.max(...elevs) / 500) * 500,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 500,
    title: { text: ELEVATION, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false },
    area: {
      lineWidth: 1.5,
      lineColor: ROCK_LINE,
      fillColor: ROCK_FILL,
      marker: { enabled: false },
    },
  },
  series: [{ name: "Ridgeline", data: data.map((d) => [d[ANGLE], d[ELEVATION]]) }],
});

// Peak labels: each label takes the lowest tier where its box clears every other label
// and every other leader line (greedy, left to right); leader lines run straight up
// from the summit.
const LABEL_H = 30;
const TIER_STEP = 17;
const ridgePx = data.map((d) => [chart.xAxis[0].toPixels(d[ANGLE], false), chart.yAxis[0].toPixels(d[ELEVATION], false)]);
// Ridge height in pixels at pixel column x (leaders must stay in the sky)
const ridgeY = (x) => ridgePx[Math.min(ridgePx.length - 1, Math.max(0, Math.round(((x - ridgePx[0][0]) / (ridgePx[ridgePx.length - 1][0] - ridgePx[0][0])) * (ridgePx.length - 1))))][1];
const leaderPoints = (px, py, lx, bottom) =>
  Array.from({ length: 41 }, (_, i) => ({ x: px + ((lx - px) * i) / 40, y: py - 4 + ((bottom - py + 2) * i) / 40 }));
const inBox = (p, b) => p.x > b.l - 2 && p.x < b.r + 2 && p.y > b.top && p.y < b.bottom;
// True when segment p1-p2 crosses segment p3-p4 (leader lines must not cross)
const ccw = (a, b, c) => (c.y - a.y) * (b.x - a.x) > (b.y - a.y) * (c.x - a.x);
const crosses = (p1, p2, p3, p4) => ccw(p1, p3, p4) !== ccw(p2, p3, p4) && ccw(p1, p2, p3) !== ccw(p1, p2, p4);
// Horizontal label offsets tried per tier, nearest to the summit first
const DX_STEPS = Array.from({ length: 29 }, (_, i) => (i % 2 ? 1 : -1) * Math.ceil(i / 2) * 15).sort((a, b) => Math.abs(a) - Math.abs(b));
// Places the summits in the given order; a crowded cluster can leave a label without a
// slot, so the caller retries other orders.
const layoutLabels = (order) => {
  const placed = [];
  order.forEach((d) => {
    const px = chart.xAxis[0].toPixels(d[ANGLE], false);
    const py = chart.yAxis[0].toPixels(d[ELEVATION], false);
    const w = d[PEAK].length * (d[PEAK] === FOCAL ? 8.2 : 7.3) + 8;
    let best = null;
    for (let tier = 0; tier < 40 && !best; tier++) {
      for (const dx of DX_STEPS) {
        const top = py - 30 - tier * TIER_STEP - LABEL_H + 6;
        const lx = px + dx;
        if (top < chart.plotTop + 4 || lx - w / 2 < chart.plotLeft || lx + w / 2 > chart.plotLeft + chart.plotWidth) continue;
        const box = { l: lx - w / 2, r: lx + w / 2, top, bottom: top + LABEL_H };
        const mine = leaderPoints(px, py, lx, box.bottom);
        const clash =
          ridgePx.some(([rx, ry]) => rx > box.l && rx < box.r && ry < box.bottom + 4) ||
          mine.slice(4).some((p) => p.y > ridgeY(p.x) + 10) ||
          placed.some(
          (o) =>
            (box.l < o.r && box.r > o.l && box.top < o.bottom && box.bottom > o.top) ||
            crosses(mine[0], mine[40], o.leader[0], o.leader[40]) ||
            o.leader.some((p) => inBox(p, box)) ||
            mine.some((p) => inBox(p, o)),
        );
        if (!clash) {
          best = { ...box, px, py, lx, leader: mine, name: d[PEAK], sub: `${d[ELEVATION]} m` };
          break;
        }
      }
    }
    if (best) placed.push(best);
  });
  return placed;
};
// Right to left first, then seeded shuffles until every summit has a label
const summits = data.filter((d) => d[PEAK] != null);
let order = [...summits].reverse();
// Cost of a layout: unplaced labels dominate, then total leader length (short, steep leaders win)
const cost = (pl) =>
  (summits.length - pl.length) * 1e6 + pl.reduce((s, p) => s + Math.hypot(p.lx - p.px, p.bottom - p.py) + (p.lx - p.px) ** 2 / 20, 0);
let placed = layoutLabels(order);
for (let attempt = 0; attempt < 250 && placed.length < summits.length; attempt++) {
  const seed = Math.imul(attempt + 1, 1664525) + 1013904223 >>> 0;
  order = summits
    .map((d, i) => [d, Math.sin(seed + i * 12.9898) * 43758.5453 % 1])
    .sort((a, b) => a[1] - b[1])
    .map(([d]) => d);
  const trial = layoutLabels(order);
  if (cost(trial) < cost(placed)) placed = trial;
}
placed.forEach((p) => {
  const focal = p.name === FOCAL;
  chart.renderer
    .path(["M", p.px, p.py - 4, "L", p.lx, p.bottom - 2])
    .attr({ stroke: t.ink, "stroke-width": focal ? 1.4 : 0.9, zIndex: 4 })
    .add();
  chart.renderer
    .text(p.name, p.lx, p.top + 12)
    .attr({ align: "center", zIndex: 5 })
    .css({ color: t.ink, fontSize: focal ? "15px" : "13px", fontWeight: focal ? "800" : "700" })
    .add();
  chart.renderer
    .text(p.sub, p.lx, p.top + 26)
    .attr({ align: "center", zIndex: 5 })
    .css({ color: t.inkSoft, fontSize: "12px" })
    .add();
});
