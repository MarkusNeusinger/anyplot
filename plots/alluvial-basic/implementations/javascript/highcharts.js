// anyplot.ai
// alluvial-basic: Basic Alluvial Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-25

// The Sankey/alluvial series type lives in a Highcharts add-on module
// (modules/sankey) that isn't vendored here — only the core bundle is loaded
// (see prompts/library/highcharts.md, "Forbidden patterns"). The core
// SVGRenderer is not a module, though, so this snippet draws the alluvial
// bands and category blocks natively with chart.renderer primitives inside a
// series-less chart, the same technique Highcharts itself used for flow
// diagrams before the sankey module existed.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME_POINT = ["Visit", "Next visit"]; // role: time_point
const CATEGORY = ["Pain level", "Next pain level"]; // role: category
const PATIENTS = "Patients"; // role: value
const [VISIT, NEXT_VISIT] = TIME_POINT;
const [LEVEL, NEXT_LEVEL] = CATEGORY;

// Data: one row per flow of 400 patients after knee surgery between two
// consecutive visits; at each visit every patient sits in exactly one level.
const data = [
  { [VISIT]: "Week 1", [LEVEL]: "No pain", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "No pain", [PATIENTS]: 24 },
  { [VISIT]: "Week 1", [LEVEL]: "No pain", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "Mild", [PATIENTS]: 6 },
  { [VISIT]: "Week 1", [LEVEL]: "Mild", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "No pain", [PATIENTS]: 16 },
  { [VISIT]: "Week 1", [LEVEL]: "Mild", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "Mild", [PATIENTS]: 36 },
  { [VISIT]: "Week 1", [LEVEL]: "Mild", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "Moderate", [PATIENTS]: 8 },
  { [VISIT]: "Week 1", [LEVEL]: "Moderate", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "No pain", [PATIENTS]: 30 },
  { [VISIT]: "Week 1", [LEVEL]: "Moderate", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "Mild", [PATIENTS]: 60 },
  { [VISIT]: "Week 1", [LEVEL]: "Moderate", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "Moderate", [PATIENTS]: 70 },
  { [VISIT]: "Week 1", [LEVEL]: "Moderate", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "Severe", [PATIENTS]: 10 },
  { [VISIT]: "Week 1", [LEVEL]: "Severe", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "No pain", [PATIENTS]: 10 },
  { [VISIT]: "Week 1", [LEVEL]: "Severe", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "Mild", [PATIENTS]: 8 },
  { [VISIT]: "Week 1", [LEVEL]: "Severe", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "Moderate", [PATIENTS]: 52 },
  { [VISIT]: "Week 1", [LEVEL]: "Severe", [NEXT_VISIT]: "Week 6", [NEXT_LEVEL]: "Severe", [PATIENTS]: 70 },
  { [VISIT]: "Week 6", [LEVEL]: "No pain", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "No pain", [PATIENTS]: 70 },
  { [VISIT]: "Week 6", [LEVEL]: "No pain", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "Mild", [PATIENTS]: 10 },
  { [VISIT]: "Week 6", [LEVEL]: "Mild", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "No pain", [PATIENTS]: 40 },
  { [VISIT]: "Week 6", [LEVEL]: "Mild", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "Mild", [PATIENTS]: 60 },
  { [VISIT]: "Week 6", [LEVEL]: "Mild", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "Moderate", [PATIENTS]: 10 },
  { [VISIT]: "Week 6", [LEVEL]: "Moderate", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "No pain", [PATIENTS]: 26 },
  { [VISIT]: "Week 6", [LEVEL]: "Moderate", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "Mild", [PATIENTS]: 40 },
  { [VISIT]: "Week 6", [LEVEL]: "Moderate", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "Moderate", [PATIENTS]: 54 },
  { [VISIT]: "Week 6", [LEVEL]: "Moderate", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "Severe", [PATIENTS]: 10 },
  { [VISIT]: "Week 6", [LEVEL]: "Severe", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "No pain", [PATIENTS]: 4 },
  { [VISIT]: "Week 6", [LEVEL]: "Severe", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "Mild", [PATIENTS]: 10 },
  { [VISIT]: "Week 6", [LEVEL]: "Severe", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "Moderate", [PATIENTS]: 36 },
  { [VISIT]: "Week 6", [LEVEL]: "Severe", [NEXT_VISIT]: "Month 3", [NEXT_LEVEL]: "Severe", [PATIENTS]: 30 },
  { [VISIT]: "Month 3", [LEVEL]: "No pain", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "No pain", [PATIENTS]: 120 },
  { [VISIT]: "Month 3", [LEVEL]: "No pain", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "Mild", [PATIENTS]: 20 },
  { [VISIT]: "Month 3", [LEVEL]: "Mild", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "No pain", [PATIENTS]: 50 },
  { [VISIT]: "Month 3", [LEVEL]: "Mild", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "Mild", [PATIENTS]: 55 },
  { [VISIT]: "Month 3", [LEVEL]: "Mild", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "Moderate", [PATIENTS]: 15 },
  { [VISIT]: "Month 3", [LEVEL]: "Moderate", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "No pain", [PATIENTS]: 24 },
  { [VISIT]: "Month 3", [LEVEL]: "Moderate", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "Mild", [PATIENTS]: 30 },
  { [VISIT]: "Month 3", [LEVEL]: "Moderate", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "Moderate", [PATIENTS]: 40 },
  { [VISIT]: "Month 3", [LEVEL]: "Moderate", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "Severe", [PATIENTS]: 6 },
  { [VISIT]: "Month 3", [LEVEL]: "Severe", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "No pain", [PATIENTS]: 6 },
  { [VISIT]: "Month 3", [LEVEL]: "Severe", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "Mild", [PATIENTS]: 5 },
  { [VISIT]: "Month 3", [LEVEL]: "Severe", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "Moderate", [PATIENTS]: 15 },
  { [VISIT]: "Month 3", [LEVEL]: "Severe", [NEXT_VISIT]: "Month 12", [NEXT_LEVEL]: "Severe", [PATIENTS]: 14 },
];

// Plot: reads only data and the constants above
// Flow columns are the visits a flow leaves; the diagram has one more column
// than that, for the visit the last flows arrive at.
const sources = [...new Set(data.map((d) => d[VISIT]))];
const TIME_LABELS = [...sources, data[data.length - 1][NEXT_VISIT]];
const STACK_ORDER = [...new Set(data.flatMap((d) => [d[LEVEL], d[NEXT_LEVEL]]))];
const stackIndex = (cat) => STACK_ORDER.indexOf(cat);

// Within one block, bands leave ordered by the block they enter and arrive
// ordered by the block they leave, so bands of one block never cross.
const TRANSITIONS = sources.map((v) =>
  data
    .filter((d) => d[VISIT] === v)
    .sort((a, b) => stackIndex(a[LEVEL]) - stackIndex(b[LEVEL]) || stackIndex(a[NEXT_LEVEL]) - stackIndex(b[NEXT_LEVEL])),
);

// Ordered scale, green (no pain) on top to red (severe) at the bottom: Imprint
// green, olive, ochre and red.
const SLOTS = [0, 7, 3, 4];
const CATEGORY_COLOR = Object.fromEntries(STACK_ORDER.map((cat, i) => [cat, t.palette[(SLOTS[i] ?? i) % t.palette.length]]));

// Text on a block: whichever of the two page inks has more contrast with its fill.
const luminance = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const lin = (c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
};
const textOn = (hex) => (luminance(hex) > 0.18 ? "#1A1A17" : "#FAF8F1");

// Column totals per category, derived from the flows so the diagram can never
// drift out of balance with the data it draws.
const nodeValues = [
  Object.fromEntries(STACK_ORDER.map((cat) => [cat, TRANSITIONS[0].filter((d) => d[LEVEL] === cat).reduce((s, d) => s + (d[PATIENTS] ?? 0), 0)])),
  ...TRANSITIONS.map((flows) =>
    Object.fromEntries(STACK_ORDER.map((cat) => [cat, flows.filter((d) => d[NEXT_LEVEL] === cat).reduce((s, d) => s + (d[PATIENTS] ?? 0), 0)])),
  ),
];
const TOTAL = STACK_ORDER.reduce((sum, cat) => sum + nodeValues[0][cat], 0);
const NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight"];

// --- Chart (series-less; the alluvial is hand-drawn via chart.renderer) ----
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    spacingTop: 70,
    spacingBottom: 40,
    spacingLeft: 40,
    spacingRight: 40,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "alluvial-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    // Extra margin below the subtitle so the visit headers (drawn at
    // chart.plotTop - 24) clear the subtitle baseline instead of sitting on it.
    margin: 50,
  },
  subtitle: {
    text: `Pain level of ${TOTAL} patients at ${NUMBER_WORDS[TIME_LABELS.length] ?? TIME_LABELS.length} visits after knee surgery`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});

const r = chart.renderer;
const nodeWidth = 140;
const gap = 6;
const usableHeight = chart.plotHeight - gap * (STACK_ORDER.length - 1);
const scale = usableHeight / TOTAL;
const usableWidth = chart.plotWidth - nodeWidth;
const colX = (i) => chart.plotLeft + nodeWidth / 2 + (usableWidth * i) / (TIME_LABELS.length - 1);
const count = (n) => (n ?? 0).toLocaleString("en-US");

// Segment top/bottom per column & category, stacked in STACK_ORDER.
const segments = nodeValues.map((values) => {
  const seg = {};
  let y = chart.plotTop;
  STACK_ORDER.forEach((cat) => {
    const h = values[cat] * scale;
    seg[cat] = { top: y, bottom: y + h, height: h };
    y += h + gap;
  });
  return seg;
});

// Flow bands — drawn first so the blocks sit cleanly on top of their flat
// edges. The hover text names the band and its patients.
TRANSITIONS.forEach((flows, i) => {
  const srcCursor = {};
  const tgtCursor = {};
  STACK_ORDER.forEach((cat) => {
    srcCursor[cat] = segments[i][cat].top;
    tgtCursor[cat] = segments[i + 1][cat].top;
  });
  const x0 = colX(i) + nodeWidth / 2;
  const x1 = colX(i + 1) - nodeWidth / 2;
  const cx = (x0 + x1) / 2;

  flows.forEach((flow) => {
    const h = (flow[PATIENTS] ?? 0) * scale;
    const y0Top = srcCursor[flow[LEVEL]];
    const y1Top = tgtCursor[flow[NEXT_LEVEL]];
    srcCursor[flow[LEVEL]] += h;
    tgtCursor[flow[NEXT_LEVEL]] += h;

    r.path([
      "M", x0, y0Top,
      "C", cx, y0Top, cx, y1Top, x1, y1Top,
      "L", x1, y1Top + h,
      "C", cx, y1Top + h, cx, y0Top + h, x0, y0Top + h,
      "Z",
    ])
      .attr({
        fill: CATEGORY_COLOR[flow[LEVEL]],
        "fill-opacity": 0.45,
        title: `${flow[LEVEL]} at ${flow[VISIT]} → ${flow[NEXT_LEVEL]} at ${flow[NEXT_VISIT]}: ${count(flow[PATIENTS])} patients`,
      })
      .add();
  });
});

// Blocks — each holds its name and count; the hover text repeats them.
segments.forEach((seg, i) => {
  STACK_ORDER.forEach((cat) => {
    const s = seg[cat];
    if (s.height < 1) return;
    r.rect(colX(i) - nodeWidth / 2, s.top, nodeWidth, s.height, 3)
      .attr({
        fill: CATEGORY_COLOR[cat],
        stroke: t.pageBg,
        "stroke-width": 1.5,
        title: `${cat} at ${TIME_LABELS[i]}: ${count(nodeValues[i][cat])} patients`,
      })
      .add();
    r.text(`${cat} · ${count(nodeValues[i][cat])}`, colX(i), (s.top + s.bottom) / 2 + 5)
      .attr({ align: "center", "pointer-events": "none" })
      .css({ color: textOn(CATEGORY_COLOR[cat]), fontSize: "14px", fontWeight: "600", pointerEvents: "none" })
      .add();
  });
});

// Column headers (visits).
TIME_LABELS.forEach((label, i) => {
  r.text(label, colX(i), chart.plotTop - 24)
    .attr({ align: "center" })
    .css({ color: t.ink, fontSize: "16px", fontWeight: "600" })
    .add();
});
