// anyplot.ai
// line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";
const BRAND = t.palette[0]; // Imprint position 1: reserved for the moving observer's tilted frame
const LIGHT_COLOR = t.palette[3]; // ochre: the light lines only
const OBJECT_COLORS = [t.palette[2], t.palette[1], t.palette[4], t.palette[5], t.palette[6], t.palette[7]];

// Constants
const BETA = 0.5; // speed of the moving observer, v / c
const GAMMA = 1 / Math.sqrt(1 - BETA * BETA);
const TOL = 1e-6;
const KIND_EVENT = "event"; // the spec's two kinds of row
const KIND_WORLDLINE = "worldline";
const toPrimed = (x, ct) => [GAMMA * (x - BETA * ct), GAMMA * (ct - BETA * x)];
const fromPrimed = (xp, ctp) => [GAMMA * (xp + BETA * ctp), GAMMA * (ctp + BETA * xp)];
const fmt = (v) => (Math.abs(v - Math.round(v)) < 0.005 ? String(Math.round(v)) : v.toFixed(2)).replace("-", "−");
// segment of the line through (px, pc) with direction (dx, dc) that lies inside the box, low end first
const clipLine = (px, pc, dx, dc, box) => {
  const lims = [];
  if (Math.abs(dx) > TOL) lims.push([(box.x0 - px) / dx, (box.x1 - px) / dx].sort((a, b) => a - b));
  if (Math.abs(dc) > TOL) lims.push([(box.c0 - pc) / dc, (box.c1 - pc) / dc].sort((a, b) => a - b));
  const lo = Math.max(...lims.map((l) => l[0]));
  const hi = Math.min(...lims.map((l) => l[1]));
  return [[px + lo * dx, pc + lo * dc], [px + hi * dx, pc + hi * dc]];
};

// Columns: set these to your data's column names
const OBJECT = "Object"; // role: object
const KIND = "Kind"; // role: kind
const STEP = "Step"; // role: step
const POSITION = "Position x (light-years)"; // role: x
const TIME = "Time ct (light-years)"; // role: ct

// Data: replace this block with your own records, one object per row
// A museum on Earth launches an archive probe at 0.5 c to a vault star 4 light-years away;
// two beacon flashes are simultaneous for the probe but not for the museum.
const data = [
  { [OBJECT]: "Museum on Earth", [KIND]: "worldline", [STEP]: 1, [POSITION]: 0, [TIME]: -3 },
  { [OBJECT]: "Museum on Earth", [KIND]: "worldline", [STEP]: 2, [POSITION]: 0, [TIME]: 9 },
  { [OBJECT]: "Vault star", [KIND]: "worldline", [STEP]: 1, [POSITION]: 4, [TIME]: -3 },
  { [OBJECT]: "Vault star", [KIND]: "worldline", [STEP]: 2, [POSITION]: 4, [TIME]: 9 },
  { [OBJECT]: "Archive probe", [KIND]: "worldline", [STEP]: 1, [POSITION]: 0, [TIME]: 0 },
  { [OBJECT]: "Archive probe", [KIND]: "worldline", [STEP]: 2, [POSITION]: 2, [TIME]: 4 },
  { [OBJECT]: "Archive probe", [KIND]: "worldline", [STEP]: 3, [POSITION]: 4, [TIME]: 8 },
  { [OBJECT]: "Beacon flash A", [KIND]: "event", [STEP]: 1, [POSITION]: -1, [TIME]: 2 },
  { [OBJECT]: "Beacon flash B", [KIND]: "event", [STEP]: 1, [POSITION]: 6, [TIME]: 5.5 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[POSITION] != null && d[TIME] != null);
const xs = rows.map((d) => d[POSITION]).concat(0);
const cs = rows.map((d) => d[TIME]).concat(0);
const span = Math.ceil(Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...cs) - Math.min(...cs)) * 1.16 + 1);
const xMid = (Math.max(...xs) + Math.min(...xs)) / 2;
const cMid = (Math.max(...cs) + Math.min(...cs)) / 2;
const box = { x0: Math.floor(xMid - span / 2), c0: Math.floor(cMid - span / 2) };
box.x1 = box.x0 + span;
box.c1 = box.c0 + span;

const point = (xy) => xy.map((v) => +v.toFixed(4));
const segSeries = (name, ends, color, width, type, z, extra = {}) => ({
  type: "line", name, data: ends.map(point), symbol: "none", z, silent: true,
  lineStyle: { color, width, type }, ...extra,
});
const endName = (text, color, extra = {}) => ({
  endLabel: { show: true, formatter: text, color, fontSize: 20, fontWeight: "bold", ...extra },
});

// Worldlines in step order; the one running along x = β·ct is the moving observer
const objects = [...new Set(rows.map((d) => d[OBJECT]))];
const worldlines = objects
  .map((name) => ({ name, pts: rows.filter((d) => d[OBJECT] === name && d[KIND] === KIND_WORLDLINE).sort((a, b) => a[STEP] - b[STEP]) }))
  .filter((w) => w.pts.length > 1);
const events = rows.filter((d) => d[KIND] === KIND_EVENT);
let colorIndex = 0;
const worldlineSeries = worldlines.map((w) => {
  const isObserver = w.pts.every((d) => Math.abs(d[POSITION] - BETA * d[TIME]) < TOL);
  const color = isObserver ? BRAND : OBJECT_COLORS[colorIndex++];
  const last = w.pts[w.pts.length - 1];
  return {
    type: "line", name: w.name, data: w.pts.map((d) => [d[POSITION], d[TIME]]), z: 6,
    symbol: "none",
    lineStyle: { color, width: 7 },
    // symbols are off, so the name sits at the line's end; the observer's ct′ tick numbers are left of its worldline, so its name goes right
    ...endName(w.name, color, { fontSize: 17, offset: isObserver || last[POSITION] <= xMid ? [6, 0] : [-18, 0],
      ...(isObserver || last[POSITION] <= xMid ? {} : { align: "right" }) }),
  };
});

// Light cone: future and past filled in one neutral tint
const cone = [
  [[0, 0], ...clipLine(0, 0, 1, 1, box).slice(1), [box.x1, box.c1], [box.x0, box.c1], clipLine(0, 0, -1, 1, box)[1]],
  [[0, 0], clipLine(0, 0, -1, -1, box)[1], clipLine(0, 0, 1, -1, box)[1]],
];
const coneSeries = {
  type: "custom", name: "Light cone", silent: true, z: 1, data: [0, 1],
  renderItem: (params, api) => ({
    type: "polygon",
    shape: { points: cone[params.dataIndex].map((p) => api.coord(p)) },
    style: { fill: MUTED, opacity: 0.12 },
  }),
};

// Region labels inside future, past and both elsewhere regions
const regionLabels = [
  { name: "FUTURE", value: [-0.45 * (box.c1 - span * 0.08), box.c1 - span * 0.08] },
  { name: "PAST", value: [0.4 * Math.abs(box.c0 + span * 0.05), box.c0 + span * 0.05] },
  { name: "ELSEWHERE", value: [box.x1 - span * 0.13, span * 0.03] },
  { name: "ELSEWHERE", value: [box.x0 + span * 0.09, -span * 0.05] },
];
const regionSeries = {
  type: "scatter", name: "Regions", data: regionLabels, symbolSize: 0, silent: true, z: 2,
  label: { show: true, formatter: "{b}", color: MUTED, fontSize: 19, fontWeight: "bold", letterSpacing: 3 },
};

// Upright axes through the origin (neutral ink) and light lines x = ±ct
const xAxisEnds = clipLine(0, 0, 1, 0, box);
const ctAxisEnds = clipLine(0, 0, 0, 1, box);
const uprightSeries = [
  segSeries("x axis", xAxisEnds, t.ink, 2, "solid", 3, endName("x", t.ink, { offset: [-6, -18] })),
  segSeries("ct axis", ctAxisEnds, t.ink, 2, "solid", 3, endName("ct", t.ink, { offset: [-28, 12] })),
  segSeries("Light line x = ct", clipLine(0, 0, 1, 1, box), LIGHT_COLOR, 3.5, [10, 6], 4,
    endName("light  x = ct", LIGHT_COLOR, { fontSize: 17, offset: [-140, 18] })),
  segSeries("Light line x = −ct", clipLine(0, 0, -1, 1, box), LIGHT_COLOR, 3.5, [10, 6], 4),
];

// Tilted axes of the moving observer: ct′ is x = β·ct, x′ is ct = β·x
const ctPrimeEnds = clipLine(0, 0, BETA, 1, box);
const xPrimeEnds = clipLine(0, 0, 1, BETA, box);
const tiltedSeries = [
  segSeries("ct′ axis", ctPrimeEnds, BRAND, 2.5, "solid", 5, endName("ct′", BRAND, { offset: [-44, 14] })),
  segSeries("x′ axis", xPrimeEnds, BRAND, 2.5, "solid", 5, endName("x′", BRAND, { offset: [-34, -18] })),
];

// Tick marks on the tilted axes: one primed unit is √((1+β²)/(1−β²)) upright units long on the page
const ticks = [];
for (let k = Math.ceil(-span * 2); k <= span * 2; k++) {
  if (k === 0) continue;
  const onX = fromPrimed(k, 0);
  const onCt = fromPrimed(0, k);
  // a tick within 0.4 units of a worldline end would sit on that line's end and crowd its name
  const nearEnd = ([x, c]) => worldlines.some((w) => { const e = w.pts[w.pts.length - 1]; return Math.hypot(e[POSITION] - x, e[TIME] - c) < 0.4; });
  const inside = (p) => p[0] > box.x0 + 0.2 && p[0] < box.x1 - 0.6 && p[1] > box.c0 + 0.2 && p[1] < box.c1 - 0.6 && !nearEnd(p);
  if (inside(onX)) ticks.push({ value: point(onX), name: String(k).replace("-", "−"), axis: "x" });
  if (inside(onCt)) ticks.push({ value: point(onCt), name: String(k).replace("-", "−"), axis: "ct" });
}
const tickSeries = {
  type: "scatter", name: "Tilted ticks", silent: true, z: 7, symbolSize: 9,
  data: ticks.map((tk) => ({ ...tk, label: { position: tk.axis === "x" ? "bottom" : "left" } })),
  itemStyle: { color: BRAND, opacity: 1 },
  label: { show: true, formatter: "{b}", color: BRAND, fontSize: 14, distance: 8 },
};

// Projection lines from events to the tilted axes (brand green, dashed) and to the upright axes (neutral, dashed)
const offAxes = (d) => {
  const [xp, ctp] = toPrimed(d[POSITION], d[TIME]);
  return [d[POSITION], d[TIME], xp, ctp].every((v) => Math.abs(v) > TOL);
};
const projectionSeries = events.filter(offAxes).flatMap((d) => {
  const [xp, ctp] = toPrimed(d[POSITION], d[TIME]);
  const ev = [d[POSITION], d[TIME]];
  return [
    segSeries(`${d[OBJECT]} to ct′`, [ev, fromPrimed(0, ctp)], BRAND, 2.5, [8, 6], 5),
    segSeries(`${d[OBJECT]} to x′`, [ev, fromPrimed(xp, 0)], BRAND, 2.5, [8, 6], 5),
    segSeries(`${d[OBJECT]} to x`, [ev, [d[POSITION], 0]], MUTED, 1.5, [3, 5], 4),
    segSeries(`${d[OBJECT]} to ct`, [ev, [0, d[TIME]]], MUTED, 1.5, [3, 5], 4),
  ];
});

// Lines of simultaneity for the moving observer: events sharing one ct′
const ctPrimes = events.map((d) => +toPrimed(d[POSITION], d[TIME])[1].toFixed(6));
const sharedCtPrimes = [...new Set(ctPrimes.filter((v, i) => ctPrimes.indexOf(v) !== i))];
const simultaneitySeries = sharedCtPrimes.map((ctp) => {
  const ends = clipLine(...fromPrimed(0, ctp), 1, BETA, box);
  return segSeries(`Simultaneous ct′ = ${fmt(ctp)}`, ends, BRAND, 2, [2, 5], 5,
    endName(`simultaneous, ct′ = ${fmt(ctp)}`, BRAND, { fontSize: 15, fontWeight: "normal", align: "right", offset: [30, 80] }));
});

// Events with their coordinates for both observers
const eventSeries = {
  type: "scatter", name: "Events", z: 8, symbol: "diamond", symbolSize: 24,
  itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2, opacity: 1 },
  data: events.map((d) => {
    const [xp, ctp] = toPrimed(d[POSITION], d[TIME]);
    return {
      name: d[OBJECT], value: [d[POSITION], d[TIME]],
      label: {
        // flash A (left of the ct′ axis) sits above its diamond, flash B lower right of it
        position: d[POSITION] < BETA * d[TIME] ? "top" : "right",
        distance: d[POSITION] < BETA * d[TIME] ? 44 : 14,
        offset: d[POSITION] < BETA * d[TIME] ? [-15, 0] : [0, 48],
        formatter: `{n|${d[OBJECT]}}\n{u|(x, ct) = (${fmt(d[POSITION])}, ${fmt(d[TIME])})}\n{p|(x′, ct′) = (${fmt(xp)}, ${fmt(ctp)})}`,
      },
    };
  }),
  label: {
    show: true, distance: 16, lineHeight: 24,
    rich: {
      n: { color: t.ink, fontSize: 17, fontWeight: "bold", lineHeight: 24 },
      u: { color: t.ink, fontSize: 15, lineHeight: 22 },
      p: { color: BRAND, fontSize: 15, fontWeight: "bold", lineHeight: 22 },
    },
  },
};

const axisStyle = (name, gap) => ({
  type: "value", name, min: name === POSITION ? box.x0 : box.c0, max: name === POSITION ? box.x1 : box.c1,
  interval: 1, nameLocation: "middle", nameGap: gap, nameTextStyle: { color: t.ink, fontSize: 17 },
  axisLabel: { color: t.inkSoft, fontSize: 14 }, axisTick: { show: false },
  axisLine: { onZero: false, lineStyle: { color: t.grid } },
  splitLine: { lineStyle: { color: t.grid, opacity: 0.6 } },
});

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: "line-spacetime-minkowski · javascript · echarts · anyplot.ai",
    left: "center", top: 18, textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
    subtext: `Moving observer: archive probe at v = ${BETA}c   ·   γ = ${GAMMA.toFixed(3)}   ·   tilt ${(Math.atan(BETA) * 180 / Math.PI).toFixed(1)}°`,
    subtextStyle: { color: BRAND, fontSize: 17, fontWeight: "bold" }, itemGap: 10,
  },
  grid: { left: 110, top: 105, width: 1020, height: 1020 },
  xAxis: axisStyle(POSITION, 38),
  yAxis: axisStyle(TIME, 50),
  series: [coneSeries, regionSeries, ...uprightSeries, ...tiltedSeries, tickSeries, ...simultaneitySeries,
    ...projectionSeries, ...worldlineSeries, eventSeries],
});
