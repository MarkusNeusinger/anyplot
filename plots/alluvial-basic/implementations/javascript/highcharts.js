// anyplot.ai
// alluvial-basic: Basic Alluvial Diagram
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

// The Sankey/alluvial series type lives in a Highcharts add-on module
// (modules/sankey) that isn't vendored here — only the core bundle is loaded
// (see prompts/library/highcharts.md, "Forbidden patterns"). The core
// SVGRenderer is not a module, though, so this snippet draws the alluvial
// bands and category nodes natively with chart.renderer primitives inside a
// series-less chart, the same technique Highcharts itself used for flow
// diagrams before the sankey module existed.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUARTER = "Quarter"; // role: time_point
const STAGE = "Stage"; // role: category
const NEXT_STAGE = "Next stage"; // role: flow
const LEADS = "Leads"; // role: value

// Data: one row per flow of a 1,000-lead SaaS trial cohort between two
// consecutive quarters; the leads of a quarter all sit in exactly one stage.
const data = [
  { [QUARTER]: "Q1", [STAGE]: "Lead", [NEXT_STAGE]: "Lead", [LEADS]: 200 },
  { [QUARTER]: "Q1", [STAGE]: "Lead", [NEXT_STAGE]: "Trial", [LEADS]: 500 },
  { [QUARTER]: "Q1", [STAGE]: "Lead", [NEXT_STAGE]: "Churned", [LEADS]: 300 },
  { [QUARTER]: "Q2", [STAGE]: "Lead", [NEXT_STAGE]: "Lead", [LEADS]: 40 },
  { [QUARTER]: "Q2", [STAGE]: "Lead", [NEXT_STAGE]: "Trial", [LEADS]: 120 },
  { [QUARTER]: "Q2", [STAGE]: "Lead", [NEXT_STAGE]: "Churned", [LEADS]: 40 },
  { [QUARTER]: "Q2", [STAGE]: "Trial", [NEXT_STAGE]: "Trial", [LEADS]: 180 },
  { [QUARTER]: "Q2", [STAGE]: "Trial", [NEXT_STAGE]: "Customer", [LEADS]: 270 },
  { [QUARTER]: "Q2", [STAGE]: "Trial", [NEXT_STAGE]: "Churned", [LEADS]: 50 },
  { [QUARTER]: "Q2", [STAGE]: "Churned", [NEXT_STAGE]: "Churned", [LEADS]: 300 },
  { [QUARTER]: "Q3", [STAGE]: "Lead", [NEXT_STAGE]: "Lead", [LEADS]: 10 },
  { [QUARTER]: "Q3", [STAGE]: "Lead", [NEXT_STAGE]: "Trial", [LEADS]: 20 },
  { [QUARTER]: "Q3", [STAGE]: "Lead", [NEXT_STAGE]: "Churned", [LEADS]: 10 },
  { [QUARTER]: "Q3", [STAGE]: "Trial", [NEXT_STAGE]: "Trial", [LEADS]: 80 },
  { [QUARTER]: "Q3", [STAGE]: "Trial", [NEXT_STAGE]: "Customer", [LEADS]: 190 },
  { [QUARTER]: "Q3", [STAGE]: "Trial", [NEXT_STAGE]: "Churned", [LEADS]: 30 },
  { [QUARTER]: "Q3", [STAGE]: "Customer", [NEXT_STAGE]: "Customer", [LEADS]: 240 },
  { [QUARTER]: "Q3", [STAGE]: "Customer", [NEXT_STAGE]: "Churned", [LEADS]: 30 },
  { [QUARTER]: "Q3", [STAGE]: "Churned", [NEXT_STAGE]: "Churned", [LEADS]: 390 },
];

// Plot: reads only data and the constants above
// Flow columns are the quarters a flow leaves; the diagram has one more column
// than that, for the quarter after the last flow.
const sources = [...new Set(data.map((d) => d[QUARTER]))];
const TIME_LABELS = [...sources, `Q${Number(sources[sources.length - 1].slice(1)) + 1}`];
const CATEGORIES = [...new Set(data.flatMap((d) => [d[STAGE], d[NEXT_STAGE]]))];
const TRANSITIONS = sources.map((q) => data.filter((d) => d[QUARTER] === q));

// Stack order, top to bottom: the later a category first sends leads on, the
// higher it sits; a category that only keeps its own leads (churned) is last.
const firstSource = (cat) => TRANSITIONS.findIndex((flows) => flows.some((d) => d[STAGE] === cat));
const absorbing = (cat) => data.every((d) => d[STAGE] !== cat || d[NEXT_STAGE] === cat);
const depth = (cat) => (firstSource(cat) < 0 || absorbing(cat) ? -1 : firstSource(cat));
const STACK_ORDER = [...CATEGORIES].sort((a, b) => depth(b) - depth(a));

// Palette slots by stack position: green for the desired outcome (first),
// semantic red (slot 5) for the loss (last).
const SLOTS = [0, 2, 1, 4];
const CATEGORY_COLOR = Object.fromEntries(
  STACK_ORDER.map((cat, i) => [cat, t.palette[(SLOTS[i] ?? i) % t.palette.length]]),
);

// Column totals per category, derived from the flows so the diagram can never
// drift out of balance with the data it draws.
const first = {};
CATEGORIES.forEach((cat) => {
  first[cat] = TRANSITIONS[0].filter((d) => d[STAGE] === cat).reduce((sum, d) => sum + d[LEADS], 0);
});
const nodeValues = [first];
TRANSITIONS.forEach((flows) => {
  const next = {};
  CATEGORIES.forEach((cat) => {
    next[cat] = flows.filter((d) => d[NEXT_STAGE] === cat).reduce((sum, d) => sum + d[LEADS], 0);
  });
  nodeValues.push(next);
});
const TOTAL = CATEGORIES.reduce((sum, cat) => sum + nodeValues[0][cat], 0);

// --- Chart (series-less; the alluvial is hand-drawn via chart.renderer) ----
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    spacingTop: 70,
    spacingBottom: 64,
    spacingLeft: 190,
    spacingRight: 190,
    style: { fontFamily: "inherit" },
    events: {
      load() {
        drawAlluvial(this);
      },
    },
  },
  credits: { enabled: false },
  title: {
    text: "alluvial-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    // Extra margin below the subtitle so the Q1-Q4 column headers (drawn at
    // chart.plotTop - 24) clear the subtitle baseline instead of sitting on it.
    margin: 50,
  },
  subtitle: {
    text: "SaaS trial funnel · 1,000-lead cohort tracked across four quarters",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});

function drawAlluvial(chart) {
  const r = chart.renderer;
  const nodeWidth = 30;
  const gap = 6;
  const usableHeight = chart.plotHeight - gap * (STACK_ORDER.length - 1);
  const scale = usableHeight / TOTAL;
  const usableWidth = chart.plotWidth - nodeWidth;

  const colX = (i) => chart.plotLeft + nodeWidth / 2 + (usableWidth * i) / (TIME_LABELS.length - 1);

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

  // Flow bands — drawn first so the node rectangles sit cleanly on top of
  // their flat edges.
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
      const h = flow[LEADS] * scale;
      const y0Top = srcCursor[flow[STAGE]];
      const y0Bottom = y0Top + h;
      const y1Top = tgtCursor[flow[NEXT_STAGE]];
      const y1Bottom = y1Top + h;
      srcCursor[flow[STAGE]] = y0Bottom;
      tgtCursor[flow[NEXT_STAGE]] = y1Bottom;

      r.path([
        "M", x0, y0Top,
        "C", cx, y0Top, cx, y1Top, x1, y1Top,
        "L", x1, y1Bottom,
        "C", cx, y1Bottom, cx, y0Bottom, x0, y0Bottom,
        "Z",
      ])
        .attr({ fill: CATEGORY_COLOR[flow[STAGE]], "fill-opacity": 0.45 })
        .add();
    });
  });

  // Category nodes.
  segments.forEach((seg, i) => {
    STACK_ORDER.forEach((cat) => {
      const s = seg[cat];
      if (s.height < 1) return;
      r.rect(colX(i) - nodeWidth / 2, s.top, nodeWidth, s.height, 3)
        .attr({ fill: CATEGORY_COLOR[cat], stroke: t.pageBg, "stroke-width": 1.5 })
        .add();
    });
  });

  // Column headers (time points).
  TIME_LABELS.forEach((label, i) => {
    r.text(label, colX(i), chart.plotTop - 24)
      .attr({ align: "center" })
      .css({ color: t.ink, fontSize: "16px", fontWeight: "600" })
      .add();
  });

  // Endpoint labels — category name + count, only at the first and last
  // columns (color + column headers carry identity for the middle columns).
  CATEGORIES.forEach((cat) => {
    const first = segments[0][cat];
    if (first.height >= 1) {
      r.text(`${cat} · ${nodeValues[0][cat].toLocaleString()}`, colX(0) - nodeWidth / 2 - 14, (first.top + first.bottom) / 2 + 5)
        .attr({ align: "right" })
        .css({ color: t.ink, fontSize: "14px" })
        .add();
    }
    const lastIdx = segments.length - 1;
    const last = segments[lastIdx][cat];
    if (last.height >= 1) {
      r.text(`${cat} · ${nodeValues[lastIdx][cat].toLocaleString()}`, colX(lastIdx) + nodeWidth / 2 + 14, (last.top + last.bottom) / 2 + 5)
        .attr({ align: "left" })
        .css({ color: t.ink, fontSize: "14px" })
        .add();
    }
  });

  // Legend — identifies category color for the two middle columns, where
  // endpoint labels aren't drawn. Ordered to match the visual top-to-bottom
  // stacking (STACK_ORDER), not category-definition order, so a swatch maps
  // directly onto its band without hunting.
  const itemWidth = 210;
  const legendWidth = itemWidth * STACK_ORDER.length;
  const legendY = chart.plotTop + chart.plotHeight + 34;
  const legendStartX = chart.plotLeft + (chart.plotWidth - legendWidth) / 2;
  STACK_ORDER.forEach((cat, i) => {
    const itemX = legendStartX + i * itemWidth;
    r.rect(itemX, legendY - 11, 14, 14, 2).attr({ fill: CATEGORY_COLOR[cat] }).add();
    r.text(cat, itemX + 22, legendY)
      .attr({ align: "left" })
      .css({ color: t.inkSoft, fontSize: "14px" })
      .add();
  });
}
