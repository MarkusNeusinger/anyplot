// anyplot.ai
// alluvial-basic: Basic Alluvial Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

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
const sumLeads = (rows) => rows.reduce((sum, d) => sum + d[LEADS], 0);
const nodeValues = [
  Object.fromEntries(CATEGORIES.map((cat) => [cat, sumLeads(TRANSITIONS[0].filter((d) => d[STAGE] === cat))])),
  ...TRANSITIONS.map((flows) =>
    Object.fromEntries(CATEGORIES.map((cat) => [cat, sumLeads(flows.filter((d) => d[NEXT_STAGE] === cat))])),
  ),
];
const TOTAL = sumLeads(TRANSITIONS[0]);

// Vertical axis in leads: each column stacks its category blocks top to bottom,
// separated by a gap, so a block's top is the leads and gaps above it.
const GAP = TOTAL * 0.03;
const Y_MAX = TOTAL + GAP * (STACK_ORDER.length - 1);
const blockTop = nodeValues.map((values) => {
  let y = 0;
  return Object.fromEntries(
    STACK_ORDER.map((cat) => {
      const top = y;
      y += values[cat] + GAP;
      return [cat, top];
    }),
  );
});

// One band per flow, as two stacked area series on its own stack: a transparent
// base up to the band's top edge, then the band itself, whose thickness is the
// flow. The edge eases from the source block to the target block (smoothstep).
const STEPS = 40;
const bandSeries = TRANSITIONS.flatMap((flows, i) => {
  const srcCursor = { ...blockTop[i] };
  const tgtCursor = { ...blockTop[i + 1] };
  return flows.flatMap((flow, k) => {
    const y0 = srcCursor[flow[STAGE]];
    const y1 = tgtCursor[flow[NEXT_STAGE]];
    srcCursor[flow[STAGE]] += flow[LEADS];
    tgtCursor[flow[NEXT_STAGE]] += flow[LEADS];
    const xs = Array.from({ length: STEPS + 1 }, (_, j) => i + j / STEPS);
    const common = { type: "area", stack: `band-${i}-${k}`, zIndex: 1, showInLegend: false, enableMouseTracking: false };
    return [
      {
        ...common,
        name: `${flow[STAGE]} → ${flow[NEXT_STAGE]} base`,
        color: "transparent",
        data: xs.map((x) => [x, y0 + (y1 - y0) * (3 * (x - i) ** 2 - 2 * (x - i) ** 3)]),
      },
      {
        ...common,
        name: `${flow[STAGE]} → ${flow[NEXT_STAGE]}`,
        color: CATEGORY_COLOR[flow[STAGE]],
        data: xs.map((x) => [x, flow[LEADS]]),
      },
    ];
  });
});

// One column series per category (its block in every time-point column), with
// a transparent spacer series between categories for the gaps.
const nodeSeries = STACK_ORDER.flatMap((cat, k) => {
  const block = {
    type: "column",
    name: cat,
    color: CATEGORY_COLOR[cat],
    stack: "nodes",
    zIndex: 2,
    data: nodeValues.map((values, i) => ({ x: i, y: values[cat] || null })),
  };
  const spacer = {
    type: "column",
    name: `${cat} gap`,
    color: "transparent",
    stack: "nodes",
    showInLegend: false,
    enableMouseTracking: false,
    dataLabels: { enabled: false },
    data: nodeValues.map((_, i) => ({ x: i, y: GAP })),
  };
  return k < STACK_ORDER.length - 1 ? [block, spacer] : [block];
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    spacingTop: 20,
    spacingBottom: 30,
    spacingLeft: 60,
    spacingRight: 60,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "alluvial-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    margin: 24,
  },
  subtitle: {
    text: "SaaS trial funnel · 1,000-lead cohort tracked across four quarters",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: TIME_LABELS,
    opposite: true,
    min: -0.25,
    max: TIME_LABELS.length - 0.75,
    lineWidth: 0,
    tickLength: 0,
    labels: { style: { color: t.ink, fontSize: "16px", fontWeight: "600" }, y: -12 },
  },
  yAxis: {
    visible: false,
    reversed: true,
    min: 0,
    max: Y_MAX,
    startOnTick: false,
    endOnTick: false,
    reversedStacks: false,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "400" },
    itemHoverStyle: { color: t.ink },
    itemDistance: 40,
    symbolRadius: 2,
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
    area: { stacking: "normal", lineWidth: 0, fillOpacity: 0.45, marker: { enabled: false }, threshold: 0 },
    column: {
      stacking: "normal",
      pointWidth: 40,
      groupPadding: 0,
      pointPadding: 0,
      borderWidth: 1.5,
      borderColor: t.pageBg,
      borderRadius: 3,
      dataLabels: {
        enabled: true,
        crop: false,
        overflow: "allow",
        allowOverlap: true,
        backgroundColor: t.pageBg,
        borderRadius: 4,
        padding: 3,
        style: { color: t.ink, fontSize: "14px", fontWeight: "400", textOutline: "none" },
        formatter() {
          return `${this.series.name} · ${this.y.toLocaleString("en-US")}`;
        },
      },
    },
  },
  series: [...bandSeries, ...nodeSeries],
});
