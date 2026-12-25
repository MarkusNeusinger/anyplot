// anyplot.ai
// line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const BETA = 0.6; // speed of the moving observer, v / c; it moves in +x and passes the origin event
const EVENT = "event"; // the spec's kind for a single point
const WORLDLINE = "worldline"; // the spec's kind for one point of a moving object's path

// Columns: set these to your data's column names
const OBJECT = "Object"; // role: object
const KIND = "Kind"; // role: kind
const STEP = "Step"; // role: step
const X = "Position x (light-seconds)"; // role: x
const CT = "Time ct (light-seconds)"; // role: ct

// Data: replace this block with your own records, one object per row
const MOON_X = 1.28; // the Moon's distance from the home radio station in light-seconds
const clockTicks = [-1.2, 0, 1.2, 2.4, 3.6];
const data = [
  ...clockTicks.map((ct, i) => ({ [OBJECT]: "Probe at v = 0.6c", [KIND]: WORLDLINE, [STEP]: i + 1, [X]: BETA * ct, [CT]: ct })),
  ...clockTicks.map((ct, i) => ({ [OBJECT]: "Home radio station", [KIND]: WORLDLINE, [STEP]: i + 1, [X]: 0, [CT]: ct })),
  ...clockTicks.map((ct, i) => ({ [OBJECT]: "Moon", [KIND]: WORLDLINE, [STEP]: i + 1, [X]: MOON_X, [CT]: ct })),
  { [OBJECT]: "Ping sent from home", [KIND]: EVENT, [STEP]: 1, [X]: 0, [CT]: 2.0 },
  { [OBJECT]: "Impact flash on the Moon", [KIND]: EVENT, [STEP]: 1, [X]: MOON_X, [CT]: 2.0 + BETA * MOON_X },
  { [OBJECT]: "Relay satellite flare", [KIND]: EVENT, [STEP]: 1, [X]: 2.8, [CT]: 1.2 },
];

// Plot: reads only data and the constants above
const gamma = 1 / Math.sqrt(1 - BETA ** 2);
const toPrimed = (x, ct) => [gamma * (x - BETA * ct), gamma * (ct - BETA * x)];
const fromPrimed = (xp, ctp) => [gamma * (xp + BETA * ctp), gamma * (ctp + BETA * xp)];
const fmt = (v) => v.toFixed(2).replace("-", "−");

const rows = data.filter((d) => Number.isFinite(d[X]) && Number.isFinite(d[CT]));
const xs = rows.map((d) => d[X]);
const cts = rows.map((d) => d[CT]);

// Equal scales: both axes get the same span around the data, with the origin inside
const [xMin, xMax] = [Math.min(0, ...xs), Math.max(0, ...xs)];
const [ctMin, ctMax] = [Math.min(0, ...cts), Math.max(0, ...cts)];
const span = Math.max(xMax - xMin, ctMax - ctMin) * 1.22 || 1;
const [xLo, xHi] = [(xMin + xMax - span) / 2, (xMin + xMax + span) / 2];
const [ctLo, ctHi] = [(ctMin + ctMax - span) / 2, (ctMin + ctMax + span) / 2];

// One round 1-2-5 tick step for the upright and the tilted axes, about six ticks across the plot
const magnitude = 10 ** Math.floor(Math.log10(span / 6));
const tickStep = magnitude * [1, 2, 5, 10].find((m) => m * magnitude >= span / 6);
const reach = Math.ceil((span * gamma) / tickStep);

// where the ray from the origin along (dx, dy) leaves the plot
const edge = (dx, dy) => {
  const s = Math.min(
    dx > 0 ? xHi / dx : dx < 0 ? xLo / dx : Infinity,
    dy > 0 ? ctHi / dy : dy < 0 ? ctLo / dy : Infinity,
  );
  return [s * dx, s * dy];
};
const inBox = ([x, ct]) => x > xLo && x < xHi && ct > ctLo && ct < ctHi;

const lightColor = t.palette[3];
const otherColors = t.palette.filter((c, i) => i !== 0 && i !== 3);
const onCtPrime = (pts) => pts.every((d) => Math.abs(d[X] - BETA * d[CT]) < 1e-9 * span);

const series = [];
const structural = { enableMouseTracking: false, showInLegend: false, marker: { enabled: false } };
const label = (text, color, opts = {}) => ({
  enabled: true,
  format: text,
  style: { color, fontSize: "16px", fontWeight: "600", textOutline: `3px ${t.pageBg}` },
  ...opts,
});

// Future and past: one neutral tint between the light lines
const futureEnds = [Math.max(xLo, -ctHi), Math.min(xHi, ctHi)];
const pastEnds = [Math.max(xLo, ctLo), Math.min(xHi, -ctLo)];
series.push(
  { ...structural, type: "area", color: t.inkSoft, fillOpacity: 0.1, lineWidth: 0, threshold: ctHi,
    data: [[futureEnds[0], Math.abs(futureEnds[0])], [0, 0], [futureEnds[1], futureEnds[1]]] },
  { ...structural, type: "area", color: t.inkSoft, fillOpacity: 0.1, lineWidth: 0, threshold: ctLo,
    data: [[pastEnds[0], -Math.abs(pastEnds[0])], [0, 0], [pastEnds[1], -pastEnds[1]]] },
);

// Region names
const regionStyle = { color: t.inkSoft, fontSize: "17px", fontWeight: "600", letterSpacing: "3px", textOutline: "none" };
series.push({
  ...structural,
  type: "scatter",
  data: [
    { x: -0.4 * ctHi, y: 0.84 * ctHi, name: "FUTURE" },
    { x: -0.35 * ctLo, y: 0.72 * ctLo, name: "PAST" },
    { x: 0.62 * xLo, y: -0.12 * xLo, name: "ELSEWHERE" },
    { x: 0.8 * xHi, y: -0.15 * xHi, name: "ELSEWHERE" },
  ],
  dataLabels: { enabled: true, format: "{point.name}", style: regionStyle, verticalAlign: "middle", y: 0 },
});

// Light lines x = ±ct through the origin to the plot edges
const upRight = edge(1, 1);
series.push({
  ...structural,
  type: "line",
  color: lightColor,
  lineWidth: 3,
  dashStyle: "ShortDash",
  data: [edge(-1, -1), upRight, null, edge(1, -1), edge(-1, 1)],
});
// The name sits just right of the upper end of x = ct, in the elsewhere region above the x′ axis
series.push({
  ...structural,
  type: "scatter",
  data: [{ x: 0.82 * upRight[0], y: 0.82 * upRight[1] }],
  dataLabels: label("light lines x = ±ct", lightColor, { align: "left", verticalAlign: "middle", x: 40, y: 30 }),
});

// Upright axes x and ct through the origin, in the neutral ink
series.push({
  ...structural,
  type: "line",
  color: t.ink,
  lineWidth: 2,
  data: [[xLo, 0], { x: xHi, y: 0, dataLabels: label("x", t.ink, { align: "right", x: -6, y: -8 }) }, null,
    [0, ctLo], { x: 0, y: ctHi, dataLabels: label("ct", t.ink, { align: "left", x: 8, y: 24 }) }],
});

// Tilted axes x′ and ct′ of the moving observer, in brand green
const ctpEnd = edge(BETA, 1);
const xpEnd = edge(1, BETA);
series.push({
  ...structural,
  type: "line",
  color: t.palette[0],
  lineWidth: 2,
  data: [edge(-BETA, -1), { x: ctpEnd[0], y: ctpEnd[1],
    dataLabels: label(`ct′   (v = ${BETA}c)`, t.palette[0], { align: "left", x: 10, y: 22 }) }, null,
  edge(-1, -BETA), { x: xpEnd[0], y: xpEnd[1], dataLabels: label("x′", t.palette[0], { align: "right", x: -4, y: -10 }) }],
});

// Tick marks on the tilted axes: one unit of x′ or ct′ is longer on the page than one unit of x or ct
const units = Array.from({ length: 2 * reach + 1 }, (_, i) => (i - reach) * tickStep).filter((k) => k !== 0);
const half = span * 0.012;
const tickSegs = [];
const tickLabels = [];
units.forEach((k) => {
  const name = String(+k.toPrecision(6)).replace("-", "−");
  if (inBox(fromPrimed(k, 0))) {
    tickSegs.push(fromPrimed(k, -half), fromPrimed(k, half), null);
    const [x, ct] = fromPrimed(k, 0);
    tickLabels.push({ x, y: ct, name, dataLabels: { align: "right", verticalAlign: "bottom", x: -8, y: -6 } });
  }
  if (inBox(fromPrimed(0, k))) {
    tickSegs.push(fromPrimed(-half, k), fromPrimed(half, k), null);
    const [x, ct] = fromPrimed(0, k);
    tickLabels.push({ x, y: ct, name, dataLabels: { align: "right", verticalAlign: "bottom", x: -6, y: -2 } });
  }
});
series.push(
  { ...structural, type: "line", color: t.palette[0], lineWidth: 2.5, data: tickSegs },
  { ...structural, type: "scatter", data: tickLabels,
    dataLabels: { enabled: true, format: "{point.name}", style: { color: t.palette[0], fontSize: "14px", fontWeight: "600", textOutline: `3px ${t.pageBg}` } } },
);

// Events and their coordinates for both observers
const events = rows.filter((d) => d[KIND] === EVENT).map((d) => {
  const [xp, ctp] = toPrimed(d[X], d[CT]);
  return { name: d[OBJECT], x: d[X], ct: d[CT], xp, ctp };
});
const tol = 1e-6 * span;

// Events that are simultaneous for the moving observer (equal ct′) lie on one line parallel to the x′ axis
const simultaneous = [...new Set(events.map((e) => Math.round(e.ctp / tol)))]
  .map((key) => events.filter((e) => Math.round(e.ctp / tol) === key))
  .filter((group) => group.length > 1);
simultaneous.forEach((group) => {
  const c = group[0].ctp / gamma; // ct = β·x + ct′/γ
  const x0 = Math.max(xLo, (ctLo - c) / BETA);
  const x1 = Math.min(xHi, (ctHi - c) / BETA);
  // name the line halfway between the light line x = −ct and its leftmost event, below it
  const xLight = Math.max(x0, -c / (1 + BETA));
  const xm = (xLight + Math.min(...group.map((e) => e.x))) / 2;
  series.push({
    ...structural,
    type: "line",
    color: t.palette[0],
    lineWidth: 1.5,
    data: [[x0, BETA * x0 + c], { x: xm, y: BETA * xm + c,
      dataLabels: label(`simultaneous, ct′ = ${fmt(group[0].ctp)}`, t.palette[0],
        { align: "center", verticalAlign: "top", x: 22, y: 6, rotation: -Math.atan(BETA) * 180 / Math.PI, style: { color: t.palette[0], fontSize: "14px", fontWeight: "600", textOutline: `3px ${t.pageBg}` } }) },
    [x1, BETA * x1 + c]],
  });
});

// Dashed lines parallel to the tilted axes from one event off all four axes to its x′ and ct′
const offAxes = events.filter((e) => Math.abs(e.x) > tol && Math.abs(e.ct) > tol && Math.abs(e.xp) > tol && Math.abs(e.ctp) > tol);
const lonely = offAxes.filter((e) => !simultaneous.some((g) => g.includes(e)));
const projected = lonely[0] ?? offAxes[0];
if (projected) {
  const footCt = fromPrimed(0, projected.ctp);
  const footX = fromPrimed(projected.xp, 0);
  series.push(
    { ...structural, type: "line", color: t.palette[0], lineWidth: 2.5, dashStyle: "Dash",
      data: [footCt, [projected.x, projected.ct], footX] },
    { ...structural, type: "scatter", color: t.palette[0],
      marker: { enabled: true, symbol: "circle", radius: 6, lineWidth: 2, lineColor: t.pageBg },
      data: [footCt, footX] },
  );
}

// Worldlines in step order; one along an axis is drawn thicker than the axis
const worldlines = [...new Set(rows.filter((d) => d[KIND] === WORLDLINE).map((d) => d[OBJECT]))];
let colorIndex = 0;
worldlines.forEach((name) => {
  const pts = rows.filter((d) => d[KIND] === WORLDLINE && d[OBJECT] === name).sort((a, b) => a[STEP] - b[STEP]);
  const color = onCtPrime(pts) ? t.palette[0] : otherColors[colorIndex++];
  const last = pts[pts.length - 1];
  const onAxis = color === t.palette[0];
  if (onAxis) {
    // name the probe just right of its own line, between the last ct′ tick below the simultaneity line and that line
    const upper = simultaneous.length ? simultaneous[0][0].ctp : toPrimed(last[X], last[CT])[1];
    const lower = Math.floor(upper / tickStep - 1e-9) * tickStep;
    const [lx, lct] = fromPrimed(0, (lower + upper) / 2);
    series.push({
      ...structural,
      type: "scatter",
      data: [{ x: lx, y: lct }],
      dataLabels: label(name, color, { align: "left", verticalAlign: "middle", x: 18, y: 0 }),
    });
  }
  series.push({
    type: "line",
    name,
    color,
    lineWidth: 6,
    marker: { enabled: false },
    tooltip: { pointFormat: `${name}: x = {point.x:.2f}, ct = {point.y:.2f}` },
    data: [...pts.slice(0, -1).map((d) => [d[X], d[CT]]),
      onAxis ? [last[X], last[CT]]
        : { x: last[X], y: last[CT], dataLabels: label(name, color, { align: "right", x: -32, y: 4, verticalAlign: "top" }) }],
  });
});

// Event markers with their coordinates for both observers
series.push({
  type: "scatter",
  name: "Events",
  color: t.ink,
  marker: { symbol: "diamond", radius: 10, lineWidth: 2, lineColor: t.pageBg },
  tooltip: { pointFormat: "{point.name}" },
  data: events.map((e) => {
    // a box beside an event on a simultaneity line would cover that line, so it sits above-left of the event
    const onLine = simultaneous.some((g) => g.includes(e));
    const left = onLine || e.x < BETA * e.ct;
    return {
    x: e.x,
    y: e.ct,
    name: e.name,
    dataLabels: {
      enabled: true,
      useHTML: false,
      format: `<b>${e.name}</b><br/>(x, ct) = (${fmt(e.x)}, ${fmt(e.ct)})<br/><span style="color:${t.palette[0]}">(x′, ct′) = (${fmt(e.xp)}, ${fmt(e.ctp)})</span>`,
      align: left ? "right" : "left",
      x: left ? -12 : 16,
      y: onLine ? -12 : 0,
      verticalAlign: onLine ? "bottom" : "middle",
      backgroundColor: t.elevatedBg,
      borderColor: t.grid,
      borderWidth: 1,
      borderRadius: 4,
      padding: 7,
      style: { color: t.ink, fontSize: "14px", fontWeight: "400", textOutline: "none" },
    },
    };
  }),
});

const axisStyle = (title, lo, hi) => ({
  title: { text: title, style: { color: t.inkSoft, fontSize: "16px" } },
  min: lo,
  max: hi,
  startOnTick: false,
  endOnTick: false,
  tickInterval: tickStep,
  gridLineWidth: 1,
  gridLineColor: t.grid,
  lineWidth: 0,
  tickLength: 0,
  labels: { style: { color: t.inkSoft, fontSize: "14px" } },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, margin: [105, 90, 85, 100],
    style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "line-spacetime-minkowski · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: `A probe passes the home radio station at v = ${BETA}c; green marks the probe's own axes x′ and ct′`,
    style: { color: t.inkSoft, fontSize: "15px" } },
  legend: { enabled: false },
  tooltip: { headerFormat: "" },
  xAxis: axisStyle(X, xLo, xHi),
  yAxis: axisStyle(CT, ctLo, ctHi),
  plotOptions: { series: { animation: false, cropThreshold: Infinity, turboThreshold: 0, findNearestPointBy: "xy",
    states: { inactive: { enabled: false } } } },
  series,
});
