// anyplot.ai
// chord-basic: Basic Chord Diagram
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01
//# anyplot-orientation: square

// Highcharts' core bundle has no chord / dependency-wheel series (that lives in
// an add-on module that is not loaded), so the layout is computed here and the
// shapes are handed to core line series on a square, equal-scale axis: each
// plan's arc is a thick butt-capped line along the ring, each flow is a thick
// line along a quadratic curve through the centre whose stroke width matches
// the slot it occupies on both arcs.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Origin"; // role: source
const TARGET = "Destination"; // role: target
const VALUE = "Customers (thousands/year)"; // role: value

// Data: annual plan changes between 6 phone plans, one record per directed
// flow. Replace this block with your own records.
const data = [
  { [SOURCE]: "Basic", [TARGET]: "Family", [VALUE]: 120 },
  { [SOURCE]: "Basic", [TARGET]: "Student", [VALUE]: 380 },
  { [SOURCE]: "Basic", [TARGET]: "Travel", [VALUE]: 90 },
  { [SOURCE]: "Basic", [TARGET]: "Business", [VALUE]: 20 },
  { [SOURCE]: "Basic", [TARGET]: "Unlimited", [VALUE]: 15 },
  { [SOURCE]: "Family", [TARGET]: "Basic", [VALUE]: 60 },
  { [SOURCE]: "Family", [TARGET]: "Student", [VALUE]: 450 },
  { [SOURCE]: "Family", [TARGET]: "Travel", [VALUE]: 520 },
  { [SOURCE]: "Family", [TARGET]: "Business", [VALUE]: 40 },
  { [SOURCE]: "Family", [TARGET]: "Unlimited", [VALUE]: 180 },
  { [SOURCE]: "Student", [TARGET]: "Basic", [VALUE]: 110 },
  { [SOURCE]: "Student", [TARGET]: "Family", [VALUE]: 90 },
  { [SOURCE]: "Student", [TARGET]: "Travel", [VALUE]: 320 },
  { [SOURCE]: "Student", [TARGET]: "Business", [VALUE]: 70 },
  { [SOURCE]: "Student", [TARGET]: "Unlimited", [VALUE]: 95 },
  { [SOURCE]: "Travel", [TARGET]: "Basic", [VALUE]: 40 },
  { [SOURCE]: "Travel", [TARGET]: "Family", [VALUE]: 70 },
  { [SOURCE]: "Travel", [TARGET]: "Student", [VALUE]: 150 },
  { [SOURCE]: "Travel", [TARGET]: "Business", [VALUE]: 110 },
  { [SOURCE]: "Travel", [TARGET]: "Unlimited", [VALUE]: 30 },
  { [SOURCE]: "Business", [TARGET]: "Basic", [VALUE]: 15 },
  { [SOURCE]: "Business", [TARGET]: "Family", [VALUE]: 25 },
  { [SOURCE]: "Business", [TARGET]: "Student", [VALUE]: 90 },
  { [SOURCE]: "Business", [TARGET]: "Travel", [VALUE]: 280 },
  { [SOURCE]: "Business", [TARGET]: "Unlimited", [VALUE]: 10 },
  { [SOURCE]: "Unlimited", [TARGET]: "Basic", [VALUE]: 10 },
  { [SOURCE]: "Unlimited", [TARGET]: "Family", [VALUE]: 60 },
  { [SOURCE]: "Unlimited", [TARGET]: "Student", [VALUE]: 70 },
  { [SOURCE]: "Unlimited", [TARGET]: "Travel", [VALUE]: 50 },
  { [SOURCE]: "Unlimited", [TARGET]: "Business", [VALUE]: 15 },
];

// Plot: reads only data and the constants above
const labels = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const n = labels.length;
// matrix[i][j] = flow FROM labels[i] TO labels[j]; absent pairs are 0.
const matrix = labels.map((a) =>
  labels.map((b) =>
    data
      .filter((d) => d[SOURCE] === a && d[TARGET] === b && d[VALUE] != null)
      .reduce((sum, d) => sum + d[VALUE], 0),
  ),
);
const outSum = matrix.map((row) => row.reduce((a, b) => a + b, 0));
const inSum = labels.map((_, j) => matrix.reduce((s, row) => s + row[j], 0));

// Square plot area in CSS px; the axes run -1..1 so one unit is PX px.
const size = window.ANYPLOT_SIZE;
const MARGIN_TOP = 96;
const MARGIN_BOTTOM = 60;
const PLOT = size.height - MARGIN_TOP - MARGIN_BOTTOM;
const MARGIN_SIDE = (size.width - PLOT) / 2;
const PX = PLOT / 2;

const RING_OUT = 0.8; // outer radius of the arcs, in axis units
const BAND = 30 / PX; // arc thickness
const RING_IN = RING_OUT - BAND; // chord anchor radius
const GAP = 0.045; // radians between arcs

// Arc i holds one slot per outgoing and per incoming flow, so its length
// grows with the plan's total traffic; the slot order (nearest plan on each
// side at the ends) keeps the chords from crossing needlessly.
const total = outSum.reduce((a, b) => a + b, 0) * 2;
const radPerUnit = (2 * Math.PI - n * GAP) / total;
const slotOut = labels.map(() => labels.map(() => null));
const slotIn = labels.map(() => labels.map(() => null));
const arcs = [];
let angle = -Math.PI / 2; // start at the top, sweep clockwise
for (let i = 0; i < n; i++) {
  const start = angle;
  for (let k = 1; k < n; k++) {
    const j = (i - k + n) % n;
    slotOut[i][j] = [angle, angle + matrix[i][j] * radPerUnit];
    angle += matrix[i][j] * radPerUnit;
    slotIn[j][i] = [angle, angle + matrix[j][i] * radPerUnit];
    angle += matrix[j][i] * radPerUnit;
  }
  arcs.push([start, angle]);
  angle += GAP;
}

// Screen angle (clockwise from +x, y down) and radius -> axis point (y up).
const at = (a, r) => ({ x: r * Math.cos(a), y: -r * Math.sin(a) });
const mid = ([a0, a1]) => (a0 + a1) / 2;
const color = (i) => t.palette[i % t.palette.length];
const STEPS = 48;

// One series per flow: a quadratic curve through the centre, as wide in px as
// its slot on the arcs (slot angle x anchor radius in px).
const chordSeries = [];
for (let i = 0; i < n; i++) {
  for (let j = 0; j < n; j++) {
    if (i === j || matrix[i][j] === 0) continue;
    const p0 = at(mid(slotOut[i][j]), RING_IN + 6 / PX);
    const p1 = at(mid(slotIn[i][j]), RING_IN + 6 / PX);
    const points = Array.from({ length: STEPS + 1 }, (_, s) => {
      const u = s / STEPS;
      const a = (1 - u) * (1 - u);
      const b = u * u;
      return [a * p0.x + b * p1.x, a * p0.y + b * p1.y];
    });
    chordSeries.push({
      type: "line",
      name: `${labels[i]} → ${labels[j]}: ${matrix[i][j]}k`,
      data: points,
      color: color(i),
      opacity: 0.6,
      lineWidth: matrix[i][j] * radPerUnit * RING_IN * PX,
      dashStyle: "Solid", // any dash style skips the round line caps
      zIndex: 1,
    });
  }
}

// One series per plan: a thick butt-capped line along the ring; a single
// labelled point at the arc's middle carries the plan name.
const arcSeries = arcs.map(([a0, a1], i) => {
  const count = Math.max(2, Math.ceil((a1 - a0) / 0.02));
  const points = Array.from({ length: count + 1 }, (_, s) => {
    const p = at(a0 + ((a1 - a0) * s) / count, (RING_OUT + RING_IN) / 2);
    return { x: p.x, y: p.y };
  });
  const m = mid([a0, a1]);
  const cosM = Math.cos(m);
  const reach = 30 / 2 + 14;
  points[Math.round(count / 2)].name = labels[i];
  points[Math.round(count / 2)].dataLabels = {
    enabled: true,
    x: cosM * reach,
    y: Math.sin(m) * reach,
    align: Math.abs(cosM) < 0.25 ? "center" : cosM > 0 ? "left" : "right",
    verticalAlign: "middle",
  };
  return {
    type: "line",
    name: `${labels[i]}: ${outSum[i]}k leaving · ${inSum[i]}k arriving`,
    data: points,
    color: color(i),
    lineWidth: 30,
    dashStyle: "Solid", // any dash style skips the round line caps
    zIndex: 2,
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: MARGIN_TOP,
    marginBottom: MARGIN_BOTTOM,
    marginLeft: MARGIN_SIDE,
    marginRight: MARGIN_SIDE,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "chord-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Annual changes between phone plans — chord width ∝ ${VALUE.toLowerCase()}, coloured by the plan the customers leave`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: -1, max: 1, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  yAxis: { visible: false, min: -1, max: 1, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  legend: { enabled: false },
  tooltip: {
    headerFormat: "",
    pointFormat: "{series.name}",
    followPointer: true,
    style: { fontSize: "14px" },
  },
  plotOptions: {
    series: {
      animation: false,
      marker: { enabled: false, states: { hover: { enabled: false } } },
      states: { hover: { lineWidthPlus: 0 } },
      findNearestPointBy: "xy",
      stickyTracking: false,
      cropThreshold: Infinity,
      dataLabels: {
        crop: false,
        overflow: "allow",
        allowOverlap: true,
        format: "{point.name}",
        style: { color: t.ink, fontSize: "16px", fontWeight: "600", textOutline: "none" },
      },
    },
  },
  series: [...chordSeries, ...arcSeries],
});
