// anyplot.ai
// alluvial-basic: Basic Alluvial Diagram
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VISIT = "Visit"; // role: time_point
const PAIN = "Pain level"; // role: category
const NEXT_PAIN = "Pain level at next visit"; // role: flow
const PATIENTS = "Patients"; // role: value

// Data: one row per flow of a 400-patient knee-surgery cohort from a visit to the
// next; the last visit has one row per pain level and no next level.
const data = [
  { [VISIT]: "Week 1", [PAIN]: "No pain", [NEXT_PAIN]: "No pain", [PATIENTS]: 20 },
  { [VISIT]: "Week 1", [PAIN]: "Mild", [NEXT_PAIN]: "No pain", [PATIENTS]: 25 },
  { [VISIT]: "Week 1", [PAIN]: "Mild", [NEXT_PAIN]: "Mild", [PATIENTS]: 35 },
  { [VISIT]: "Week 1", [PAIN]: "Moderate", [NEXT_PAIN]: "No pain", [PATIENTS]: 35 },
  { [VISIT]: "Week 1", [PAIN]: "Moderate", [NEXT_PAIN]: "Mild", [PATIENTS]: 50 },
  { [VISIT]: "Week 1", [PAIN]: "Moderate", [NEXT_PAIN]: "Moderate", [PATIENTS]: 70 },
  { [VISIT]: "Week 1", [PAIN]: "Moderate", [NEXT_PAIN]: "Severe", [PATIENTS]: 15 },
  { [VISIT]: "Week 1", [PAIN]: "Severe", [NEXT_PAIN]: "No pain", [PATIENTS]: 10 },
  { [VISIT]: "Week 1", [PAIN]: "Severe", [NEXT_PAIN]: "Mild", [PATIENTS]: 35 },
  { [VISIT]: "Week 1", [PAIN]: "Severe", [NEXT_PAIN]: "Moderate", [PATIENTS]: 40 },
  { [VISIT]: "Week 1", [PAIN]: "Severe", [NEXT_PAIN]: "Severe", [PATIENTS]: 65 },
  { [VISIT]: "Week 6", [PAIN]: "No pain", [NEXT_PAIN]: "No pain", [PATIENTS]: 85 },
  { [VISIT]: "Week 6", [PAIN]: "No pain", [NEXT_PAIN]: "Mild", [PATIENTS]: 5 },
  { [VISIT]: "Week 6", [PAIN]: "Mild", [NEXT_PAIN]: "No pain", [PATIENTS]: 40 },
  { [VISIT]: "Week 6", [PAIN]: "Mild", [NEXT_PAIN]: "Mild", [PATIENTS]: 70 },
  { [VISIT]: "Week 6", [PAIN]: "Mild", [NEXT_PAIN]: "Moderate", [PATIENTS]: 10 },
  { [VISIT]: "Week 6", [PAIN]: "Moderate", [NEXT_PAIN]: "No pain", [PATIENTS]: 15 },
  { [VISIT]: "Week 6", [PAIN]: "Moderate", [NEXT_PAIN]: "Mild", [PATIENTS]: 30 },
  { [VISIT]: "Week 6", [PAIN]: "Moderate", [NEXT_PAIN]: "Moderate", [PATIENTS]: 60 },
  { [VISIT]: "Week 6", [PAIN]: "Moderate", [NEXT_PAIN]: "Severe", [PATIENTS]: 5 },
  { [VISIT]: "Week 6", [PAIN]: "Severe", [NEXT_PAIN]: "Mild", [PATIENTS]: 5 },
  { [VISIT]: "Week 6", [PAIN]: "Severe", [NEXT_PAIN]: "Moderate", [PATIENTS]: 20 },
  { [VISIT]: "Week 6", [PAIN]: "Severe", [NEXT_PAIN]: "Severe", [PATIENTS]: 55 },
  { [VISIT]: "Month 3", [PAIN]: "No pain", [NEXT_PAIN]: "No pain", [PATIENTS]: 130 },
  { [VISIT]: "Month 3", [PAIN]: "No pain", [NEXT_PAIN]: "Mild", [PATIENTS]: 10 },
  { [VISIT]: "Month 3", [PAIN]: "Mild", [NEXT_PAIN]: "No pain", [PATIENTS]: 40 },
  { [VISIT]: "Month 3", [PAIN]: "Mild", [NEXT_PAIN]: "Mild", [PATIENTS]: 60 },
  { [VISIT]: "Month 3", [PAIN]: "Mild", [NEXT_PAIN]: "Moderate", [PATIENTS]: 10 },
  { [VISIT]: "Month 3", [PAIN]: "Moderate", [NEXT_PAIN]: "No pain", [PATIENTS]: 25 },
  { [VISIT]: "Month 3", [PAIN]: "Moderate", [NEXT_PAIN]: "Mild", [PATIENTS]: 25 },
  { [VISIT]: "Month 3", [PAIN]: "Moderate", [NEXT_PAIN]: "Moderate", [PATIENTS]: 35 },
  { [VISIT]: "Month 3", [PAIN]: "Moderate", [NEXT_PAIN]: "Severe", [PATIENTS]: 5 },
  { [VISIT]: "Month 3", [PAIN]: "Severe", [NEXT_PAIN]: "No pain", [PATIENTS]: 5 },
  { [VISIT]: "Month 3", [PAIN]: "Severe", [NEXT_PAIN]: "Mild", [PATIENTS]: 5 },
  { [VISIT]: "Month 3", [PAIN]: "Severe", [NEXT_PAIN]: "Moderate", [PATIENTS]: 15 },
  { [VISIT]: "Month 3", [PAIN]: "Severe", [NEXT_PAIN]: "Severe", [PATIENTS]: 35 },
  { [VISIT]: "Month 12", [PAIN]: "No pain", [NEXT_PAIN]: null, [PATIENTS]: 200 },
  { [VISIT]: "Month 12", [PAIN]: "Mild", [NEXT_PAIN]: null, [PATIENTS]: 100 },
  { [VISIT]: "Month 12", [PAIN]: "Moderate", [NEXT_PAIN]: null, [PATIENTS]: 60 },
  { [VISIT]: "Month 12", [PAIN]: "Severe", [NEXT_PAIN]: null, [PATIENTS]: 40 },
];

// Plot: reads only data and the constants above
// Columns in order of appearance; each transition is the flows leaving one visit.
const TIME_LABELS = [...new Set(data.map((d) => d[VISIT]))];
// Pain levels in order of appearance, which is the stack order, top to bottom.
const CATEGORIES = [...new Set(data.flatMap((d) => [d[PAIN], d[NEXT_PAIN]]).filter((c) => c != null))];
const rank = (cat) => CATEGORIES.indexOf(cat);
const TRANSITIONS = TIME_LABELS.slice(0, -1).map((visit) => data.filter((d) => d[VISIT] === visit && d[NEXT_PAIN] != null));

// Ordered levels take steps of the marks diverging ramp, with the semantic
// poles: brand green for no pain, matte red for severe, the ramp's grey midpoint
// between them.
const RAMP = [
  [0, t.palette[0]],
  [0.5, t.divMarks[1][1]],
  [1, t.palette[4]],
];
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const CATEGORY_COLOR = Object.fromEntries(CATEGORIES.map((cat, i) => [cat, rampAt(RAMP, i / (CATEGORIES.length - 1 || 1))]));

// Text on a block takes whichever ink contrasts more with the block's fill.
const luminance = (hex) => {
  const lin = (k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
};
const inkOn = (hex) => (luminance(hex) > 0.2 ? "#1A1A17" : "#F0EFE8");

// Column totals per category, derived from the flows so the diagram can never
// drift out of balance with the data it draws.
const sumBy = (rows, key, cat) => rows.filter((d) => d[key] === cat).reduce((sum, d) => sum + d[PATIENTS], 0);
const nodeValues = [
  Object.fromEntries(CATEGORIES.map((cat) => [cat, sumBy(data.filter((d) => d[VISIT] === TIME_LABELS[0]), PAIN, cat)])),
  ...TRANSITIONS.map((flows) => Object.fromEntries(CATEGORIES.map((cat) => [cat, sumBy(flows, NEXT_PAIN, cat)]))),
];
const TOTAL = CATEGORIES.reduce((sum, cat) => sum + nodeValues[0][cat], 0);

// Geometry in data units: x is the visit index, y counts patients from the top.
const BLOCK_PX = 150;
const X_PAD = 0.25;
const unitPx = (window.ANYPLOT_SIZE.width - 120) / (TIME_LABELS.length - 1 + 2 * X_PAD);
const HALF = BLOCK_PX / 2 / unitPx;

// Block top per column and category: the stack of the columns below.
const blockTop = nodeValues.map((values) => {
  let y = 0;
  return Object.fromEntries(CATEGORIES.map((cat) => [cat, (y += values[cat]) - values[cat]]));
});

// A band is a stacked pair of area series: a transparent base up to its top
// edge and the band of constant height on it. A block's outgoing bands are
// ordered by the position of their target and its incoming bands by the
// position of their source, so bands of one block never cross each other.
const smooth = (s) => s * s * (3 - 2 * s);
const STEPS = 48;
const bandSeries = TRANSITIONS.flatMap((flows, i) => {
  const srcCursor = Object.fromEntries(CATEGORIES.map((cat) => [cat, blockTop[i][cat]]));
  const tgtCursor = Object.fromEntries(CATEGORIES.map((cat) => [cat, blockTop[i + 1][cat]]));
  const srcTop = new Map();
  const tgtTop = new Map();
  [...flows]
    .sort((a, b) => rank(a[PAIN]) - rank(b[PAIN]) || rank(a[NEXT_PAIN]) - rank(b[NEXT_PAIN]))
    .forEach((flow) => {
      srcTop.set(flow, srcCursor[flow[PAIN]]);
      srcCursor[flow[PAIN]] += flow[PATIENTS];
    });
  [...flows]
    .sort((a, b) => rank(a[NEXT_PAIN]) - rank(b[NEXT_PAIN]) || rank(a[PAIN]) - rank(b[PAIN]))
    .forEach((flow) => {
      tgtTop.set(flow, tgtCursor[flow[NEXT_PAIN]]);
      tgtCursor[flow[NEXT_PAIN]] += flow[PATIENTS];
    });

  return flows.flatMap((flow, k) => {
    const [y0, y1] = [srcTop.get(flow), tgtTop.get(flow)];
    // The curve runs between the facing block edges; the ends sit under the blocks.
    const xs = Array.from({ length: STEPS + 1 }, (_, n) => i + n / STEPS);
    const top = xs.map((x) => [x, y0 + (y1 - y0) * smooth((x - (i + HALF)) / (1 - 2 * HALF) < 0 ? 0 : Math.min(1, (x - (i + HALF)) / (1 - 2 * HALF)))]);
    const stack = `band-${i}-${k}`;
    return [
      { type: "area", stack, name: stack, data: top, color: "transparent", fillOpacity: 0, lineWidth: 0, enableMouseTracking: false, zIndex: 0 },
      {
        type: "area",
        stack,
        name: `${flow[PAIN]} at ${flow[VISIT]} → ${flow[NEXT_PAIN]} at ${TIME_LABELS[i + 1]}`,
        data: xs.map((x) => [x, flow[PATIENTS]]),
        color: CATEGORY_COLOR[flow[PAIN]],
        fillOpacity: 0.55,
        lineWidth: 0,
        zIndex: 1,
        custom: { patients: flow[PATIENTS] },
      },
    ];
  });
});

// Blocks: one stacked column series per pain level, heights are patients.
const blockSeries = CATEGORIES.map((cat) => ({
  type: "column",
  name: cat,
  color: CATEGORY_COLOR[cat],
  zIndex: 2,
  data: nodeValues.map((values, i) => [i, values[cat]]),
  dataLabels: { style: { color: inkOn(CATEGORY_COLOR[cat]) } },
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    spacingTop: 30,
    spacingBottom: 40,
    spacingLeft: 60,
    spacingRight: 60,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "alluvial-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Pain level of ${TOTAL} patients at four visits after knee surgery`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: -X_PAD,
    max: TIME_LABELS.length - 1 + X_PAD,
    tickPositions: TIME_LABELS.map((_, i) => i),
    opposite: true,
    lineWidth: 0,
    tickLength: 0,
    labels: {
      y: -12,
      formatter() {
        return TIME_LABELS[this.value];
      },
      style: { color: t.ink, fontSize: "16px", fontWeight: "600" },
    },
  },
  yAxis: { visible: false, reversed: true, reversedStacks: false, min: 0, max: TOTAL, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink },
    formatter() {
      const patients = this.series.options.custom?.patients ?? this.point.y;
      return `${this.series.name}: <b>${patients} patients</b>`;
    },
  },
  plotOptions: {
    series: { animation: false, stickyTracking: false, marker: { enabled: false }, states: { inactive: { enabled: false } } },
    // trackByArea: the whole band answers the pointer, not only its data points;
    // the hovered band keeps its look (no marker, halo or line).
    area: { stacking: "normal", trackByArea: true, states: { hover: { enabled: false } } },
    column: {
      stacking: "normal",
      pointWidth: BLOCK_PX,
      groupPadding: 0,
      pointPadding: 0,
      borderRadius: 3,
      borderWidth: 3,
      borderColor: t.pageBg,
      dataLabels: {
        enabled: true,
        inside: true,
        formatter() {
          return `${this.series.name} · ${this.y}`;
        },
        style: { fontSize: "14px", fontWeight: "600", textOutline: "none" },
      },
    },
  },
  series: [...bandSeries, ...blockSeries],
});
