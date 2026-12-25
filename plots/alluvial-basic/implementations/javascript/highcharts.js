// anyplot.ai
// alluvial-basic: Basic Alluvial Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

// The Sankey/alluvial series type lives in a Highcharts add-on module
// (modules/sankey) that isn't vendored here — only the core bundle is loaded
// (see prompts/library/highcharts.md, "Forbidden patterns"). The core
// SVGRenderer is not a module, though, so this snippet draws the alluvial
// bands and category blocks natively with chart.renderer primitives inside a
// series-less chart.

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

// Ordered levels run along one green-to-red ramp: green for no pain, the lime
// and amber anchors between, matte red for severe pain.
const RAMP = [
  [0, t.palette[0]],
  [1 / 3, t.palette[7]],
  [2 / 3, t.amber],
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

// --- Chart (series-less; the alluvial is hand-drawn via chart.renderer) ----
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    spacingTop: 70,
    spacingBottom: 50,
    spacingLeft: 60,
    spacingRight: 60,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "alluvial-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    // Extra margin below the subtitle so the column headers (drawn at
    // chart.plotTop - 24) clear the subtitle baseline instead of sitting on it.
    margin: 50,
  },
  subtitle: {
    text: `Pain level of ${TOTAL} patients at four visits after knee surgery`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});

const r = chart.renderer;
const nodeWidth = 150;
const gap = 6;
const usableHeight = chart.plotHeight - gap * (CATEGORIES.length - 1);
const scale = usableHeight / TOTAL;
const usableWidth = chart.plotWidth - nodeWidth;
const colX = (i) => chart.plotLeft + nodeWidth / 2 + (usableWidth * i) / (TIME_LABELS.length - 1 || 1);

// Block top/bottom per column and category, stacked in category order.
const segments = nodeValues.map((values) => {
  let y = chart.plotTop;
  return Object.fromEntries(
    CATEGORIES.map((cat) => {
      const h = values[cat] * scale;
      const seg = { top: y, bottom: y + h, height: h };
      y += h + gap;
      return [cat, seg];
    }),
  );
});

// Flow bands — drawn first so the blocks sit cleanly on top of their flat
// edges. A block's outgoing bands are ordered by the position of their target
// and its incoming bands by the position of their source, so bands of one
// block never cross each other.
TRANSITIONS.forEach((flows, i) => {
  const x0 = colX(i) + nodeWidth / 2;
  const x1 = colX(i + 1) - nodeWidth / 2;
  const cx = (x0 + x1) / 2;
  const srcCursor = Object.fromEntries(CATEGORIES.map((cat) => [cat, segments[i][cat].top]));
  const tgtCursor = Object.fromEntries(CATEGORIES.map((cat) => [cat, segments[i + 1][cat].top]));
  const srcTop = new Map();
  const tgtTop = new Map();
  [...flows]
    .sort((a, b) => rank(a[PAIN]) - rank(b[PAIN]) || rank(a[NEXT_PAIN]) - rank(b[NEXT_PAIN]))
    .forEach((flow) => {
      srcTop.set(flow, srcCursor[flow[PAIN]]);
      srcCursor[flow[PAIN]] += flow[PATIENTS] * scale;
    });
  [...flows]
    .sort((a, b) => rank(a[NEXT_PAIN]) - rank(b[NEXT_PAIN]) || rank(a[PAIN]) - rank(b[PAIN]))
    .forEach((flow) => {
      tgtTop.set(flow, tgtCursor[flow[NEXT_PAIN]]);
      tgtCursor[flow[NEXT_PAIN]] += flow[PATIENTS] * scale;
    });

  flows.forEach((flow) => {
    const h = flow[PATIENTS] * scale;
    const y0Top = srcTop.get(flow);
    const y1Top = tgtTop.get(flow);
    r.path([
      "M", x0, y0Top,
      "C", cx, y0Top, cx, y1Top, x1, y1Top,
      "L", x1, y1Top + h,
      "C", cx, y1Top + h, cx, y0Top + h, x0, y0Top + h,
      "Z",
    ])
      .attr({
        fill: CATEGORY_COLOR[flow[PAIN]],
        "fill-opacity": 0.45,
        title: `${flow[PAIN]} at ${flow[VISIT]} → ${flow[NEXT_PAIN]} at ${TIME_LABELS[i + 1]}: ${flow[PATIENTS]} patients`,
      })
      .add();
  });
});

// Blocks, each holding its name and count.
segments.forEach((seg, i) => {
  CATEGORIES.forEach((cat) => {
    const s = seg[cat];
    if (s.height < 1) return;
    const n = nodeValues[i][cat];
    r.rect(colX(i) - nodeWidth / 2, s.top, nodeWidth, s.height, 3)
      .attr({
        fill: CATEGORY_COLOR[cat],
        stroke: t.pageBg,
        "stroke-width": 1.5,
        title: `${cat} at ${TIME_LABELS[i]}: ${n} patients`,
      })
      .add();
    r.text(`${cat} · ${n}`, colX(i), (s.top + s.bottom) / 2 + 5)
      .attr({ align: "center" })
      .css({ color: inkOn(CATEGORY_COLOR[cat]), fontSize: "14px", fontWeight: "600", pointerEvents: "none" })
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
