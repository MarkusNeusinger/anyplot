// anyplot.ai
// parallel-categories-basic: Basic Parallel Categories Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

// Parallel categories needs width-proportional ribbons connecting categorical
// axes — visually the same shape as a Sankey diagram. The sankey/dependency-
// wheel series types live in an add-on module that isn't vendored here (see
// prompts/library/highcharts.md, "Forbidden patterns" — only the core bundle
// is loaded). The core SVGRenderer is not a module, though, so this snippet
// hand-draws the category axes and the ribbons connecting them with
// chart.renderer primitives inside a series-less chart.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIMENSIONS = ["Acquisition Channel", "Product Category", "Purchase Outcome"]; // role: dimension_
const SESSIONS = "Sessions"; // role: count

const [CHANNEL, PRODUCT, OUTCOME] = DIMENSIONS;

// Data: replace this block with your own records, one object per row
// 1,900 e-commerce sessions classified across three categorical dimensions:
// how the visitor arrived, which product category they browsed, and whether
// they purchased. Order of appearance sets the order of every axis.
const data = [
  { [CHANNEL]: "Paid Search", [PRODUCT]: "Electronics", [OUTCOME]: "Purchased", [SESSIONS]: 170 },
  { [CHANNEL]: "Paid Search", [PRODUCT]: "Electronics", [OUTCOME]: "Abandoned", [SESSIONS]: 130 },
  { [CHANNEL]: "Paid Search", [PRODUCT]: "Apparel", [OUTCOME]: "Purchased", [SESSIONS]: 100 },
  { [CHANNEL]: "Paid Search", [PRODUCT]: "Apparel", [OUTCOME]: "Abandoned", [SESSIONS]: 100 },
  { [CHANNEL]: "Paid Search", [PRODUCT]: "Home & Garden", [OUTCOME]: "Purchased", [SESSIONS]: 70 },
  { [CHANNEL]: "Paid Search", [PRODUCT]: "Home & Garden", [OUTCOME]: "Abandoned", [SESSIONS]: 80 },
  { [CHANNEL]: "Organic Search", [PRODUCT]: "Electronics", [OUTCOME]: "Purchased", [SESSIONS]: 130 },
  { [CHANNEL]: "Organic Search", [PRODUCT]: "Electronics", [OUTCOME]: "Abandoned", [SESSIONS]: 70 },
  { [CHANNEL]: "Organic Search", [PRODUCT]: "Apparel", [OUTCOME]: "Purchased", [SESSIONS]: 90 },
  { [CHANNEL]: "Organic Search", [PRODUCT]: "Apparel", [OUTCOME]: "Abandoned", [SESSIONS]: 60 },
  { [CHANNEL]: "Organic Search", [PRODUCT]: "Home & Garden", [OUTCOME]: "Purchased", [SESSIONS]: 80 },
  { [CHANNEL]: "Organic Search", [PRODUCT]: "Home & Garden", [OUTCOME]: "Abandoned", [SESSIONS]: 70 },
  { [CHANNEL]: "Social Media", [PRODUCT]: "Electronics", [OUTCOME]: "Purchased", [SESSIONS]: 70 },
  { [CHANNEL]: "Social Media", [PRODUCT]: "Electronics", [OUTCOME]: "Abandoned", [SESSIONS]: 80 },
  { [CHANNEL]: "Social Media", [PRODUCT]: "Apparel", [OUTCOME]: "Purchased", [SESSIONS]: 110 },
  { [CHANNEL]: "Social Media", [PRODUCT]: "Apparel", [OUTCOME]: "Abandoned", [SESSIONS]: 90 },
  { [CHANNEL]: "Social Media", [PRODUCT]: "Home & Garden", [OUTCOME]: "Purchased", [SESSIONS]: 40 },
  { [CHANNEL]: "Social Media", [PRODUCT]: "Home & Garden", [OUTCOME]: "Abandoned", [SESSIONS]: 60 },
  { [CHANNEL]: "Referral", [PRODUCT]: "Electronics", [OUTCOME]: "Purchased", [SESSIONS]: 65 },
  { [CHANNEL]: "Referral", [PRODUCT]: "Electronics", [OUTCOME]: "Abandoned", [SESSIONS]: 35 },
  { [CHANNEL]: "Referral", [PRODUCT]: "Apparel", [OUTCOME]: "Purchased", [SESSIONS]: 55 },
  { [CHANNEL]: "Referral", [PRODUCT]: "Apparel", [OUTCOME]: "Abandoned", [SESSIONS]: 45 },
  { [CHANNEL]: "Referral", [PRODUCT]: "Home & Garden", [OUTCOME]: "Purchased", [SESSIONS]: 50 },
  { [CHANNEL]: "Referral", [PRODUCT]: "Home & Garden", [OUTCOME]: "Abandoned", [SESSIONS]: 50 },
];

// Plot: reads only data and the constants above
const count = (d) => d[SESSIONS] ?? 0;
const categoriesOf = (dim) => [...new Set(data.map((d) => d[dim]))];
const totalsOf = (dim) => {
  const totals = Object.fromEntries(categoriesOf(dim).map((c) => [c, 0]));
  data.forEach((d) => (totals[d[dim]] += count(d)));
  return totals;
};
const CHANNEL_ORDER = categoriesOf(CHANNEL);
const PRODUCT_ORDER = categoriesOf(PRODUCT);
const OUTCOME_ORDER = categoriesOf(OUTCOME);
const COLUMN_LABELS = DIMENSIONS;
const channelTotal = totalsOf(CHANNEL);
const productTotal = totalsOf(PRODUCT);
const outcomeTotal = totalsOf(OUTCOME);
const TOTAL = data.reduce((sum, d) => sum + count(d), 0);

// Color by the first dimension (channel) so a ribbon's hue traces a session's
// origin all the way through the product and outcome columns.
const CHANNEL_COLOR = Object.fromEntries(CHANNEL_ORDER.map((c, i) => [c, t.palette[i % t.palette.length]]));

// --- Chart (series-less; ribbons hand-drawn via chart.renderer) ------------
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    spacingTop: 40,
    spacingBottom: 60,
    spacingLeft: 212,
    spacingRight: 206,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "parallel-categories-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    margin: 50,
  },
  subtitle: {
    text: `${TOTAL.toLocaleString()} e-commerce sessions · ${CHANNEL} → ${PRODUCT} → ${OUTCOME}`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});

// Stacks `categories` top-to-bottom proportional to `totals`, using a single
// shared `scale` (so a value means the same number of pixels in every column)
// and centering the stack vertically in the plot area.
const buildSegments = (categories, totals, gap, scale) => {
  const stackHeight = TOTAL * scale + gap * (categories.length - 1);
  let y = chart.plotTop + (chart.plotHeight - stackHeight) / 2;
  const segments = {};
  categories.forEach((cat) => {
    const h = totals[cat] * scale;
    segments[cat] = { top: y, bottom: y + h, height: h };
    y += h + gap;
  });
  return segments;
};

const sumWhere = (match) => data.filter(match).reduce((sum, d) => sum + count(d), 0);

const r = chart.renderer;
const nodeWidth = 30; // outer columns
const midWidth = 176; // middle column: wide enough to carry its label
const gap = 36;
const colWidths = [nodeWidth, midWidth, nodeWidth];
const colX = (i) =>
  chart.plotLeft + nodeWidth / 2 + ((chart.plotWidth - nodeWidth) * i) / (COLUMN_LABELS.length - 1);

// One shared scale (calibrated to the column with the most categories/gaps)
// keeps a session worth the same pixel height in every column, so a ribbon
// never tapers or flares just because two columns have a different category
// count.
const maxCategories = Math.max(CHANNEL_ORDER.length, PRODUCT_ORDER.length, OUTCOME_ORDER.length);
const scale = (chart.plotHeight - gap * (maxCategories - 1)) / TOTAL;

const channelSeg = buildSegments(CHANNEL_ORDER, channelTotal, gap, scale);
const productSeg = buildSegments(PRODUCT_ORDER, productTotal, gap, scale);
const outcomeSeg = buildSegments(OUTCOME_ORDER, outcomeTotal, gap, scale);

// Ribbons are grouped by originating channel so a hover can highlight one
// channel's whole path (both hops) while dimming every other ribbon.
const ribbonsByChannel = Object.fromEntries(CHANNEL_ORDER.map((c) => [c, []]));
const REST_FILL_OPACITY = 0.45;
const REST_STROKE_OPACITY = 0.65;
const HOVER_FILL_OPACITY = 0.85;
const DIM_OPACITY = 0.08;

const highlightChannel = (channel) =>
  Object.entries(ribbonsByChannel).forEach(([ch, elements]) =>
    elements.forEach((el) =>
      el.attr({
        "fill-opacity": ch === channel ? HOVER_FILL_OPACITY : DIM_OPACITY,
        "stroke-opacity": ch === channel ? 1 : DIM_OPACITY,
      }),
    ),
  );
const resetRibbons = () =>
  Object.values(ribbonsByChannel)
    .flat()
    .forEach((el) => el.attr({ "fill-opacity": REST_FILL_OPACITY, "stroke-opacity": REST_STROKE_OPACITY }));

const ribbon = (x0, y0Top, y0Bottom, x1, y1Top, y1Bottom, channel) => {
  const cx = (x0 + x1) / 2;
  const color = CHANNEL_COLOR[channel];
  const el = r
    .path(["M", x0, y0Top, "C", cx, y0Top, cx, y1Top, x1, y1Top, "L", x1, y1Bottom, "C", cx, y1Bottom, cx, y0Bottom, x0, y0Bottom, "Z"])
    .attr({ fill: color, "fill-opacity": REST_FILL_OPACITY, stroke: color, "stroke-width": 0.75, "stroke-opacity": REST_STROKE_OPACITY })
    .css({ cursor: "pointer" })
    .add();
  ribbonsByChannel[channel].push(el);
  el.on("mouseover", () => highlightChannel(channel));
  el.on("mouseout", resetRibbons);
};

// Stage 1 — Channel -> Product. Iterating products outer / channels inner
// gives every product node a fixed top-to-bottom order of contributing
// channels, which stage 2 reads back so each channel's ribbon keeps its
// vertical band as it crosses the product node.
const srcCursor = Object.fromEntries(CHANNEL_ORDER.map((c) => [c, channelSeg[c].top]));
const tgtCursor = Object.fromEntries(PRODUCT_ORDER.map((p) => [p, productSeg[p].top]));
const subBand = {};
const x0a = colX(0) + colWidths[0] / 2;
const x1a = colX(1) - colWidths[1] / 2;

PRODUCT_ORDER.forEach((product) => {
  CHANNEL_ORDER.forEach((channel) => {
    const value = sumWhere((d) => d[CHANNEL] === channel && d[PRODUCT] === product);
    if (value <= 0) return;
    const h = value * scale;
    ribbon(x0a, srcCursor[channel], srcCursor[channel] + h, x1a, tgtCursor[product], tgtCursor[product] + h, channel);
    subBand[`${product}|${channel}`] = tgtCursor[product];
    srcCursor[channel] += h;
    tgtCursor[product] += h;
  });
});

// Stage 2 — Product -> Outcome, split by the originating channel so the
// color (and thus the traceable path) survives the second hop too.
const tgtCursor2 = Object.fromEntries(OUTCOME_ORDER.map((o) => [o, outcomeSeg[o].top]));
const x0b = colX(1) + colWidths[1] / 2;
const x1b = colX(2) - colWidths[2] / 2;

PRODUCT_ORDER.forEach((product) => {
  CHANNEL_ORDER.forEach((channel) => {
    let localTop = subBand[`${product}|${channel}`];
    if (localTop === undefined) return;
    OUTCOME_ORDER.forEach((outcome) => {
      const value = sumWhere((d) => d[CHANNEL] === channel && d[PRODUCT] === product && d[OUTCOME] === outcome);
      if (value <= 0) return;
      const h = value * scale;
      ribbon(x0b, localTop, localTop + h, x1b, tgtCursor2[outcome], tgtCursor2[outcome] + h, channel);
      localTop += h;
      tgtCursor2[outcome] += h;
    });
  });
});

// Nodes on top of the ribbons: channel nodes carry the color key, product
// and outcome nodes stay neutral so the ribbon color alone tells the story.
const drawNodes = (col, seg, fillOf) =>
  Object.entries(seg).forEach(([cat, s]) => {
    if (s.height < 1) return;
    r.rect(colX(col) - colWidths[col] / 2, s.top, colWidths[col], s.height, 3)
      .attr({ fill: fillOf(cat), stroke: t.pageBg, "stroke-width": 1.5 })
      .add();
  });
drawNodes(0, channelSeg, (c) => CHANNEL_COLOR[c]);
drawNodes(1, productSeg, () => t.inkSoft);
drawNodes(2, outcomeSeg, () => t.inkSoft);

// Column (dimension) headers.
COLUMN_LABELS.forEach((label, i) => {
  r.text(label, colX(i), chart.plotTop - 24)
    .attr({ align: "center" })
    .css({ color: t.ink, fontSize: "16px", fontWeight: "600" })
    .add();
});

// Endpoint labels sit beside their nodes; the product labels sit inside the
// wide middle nodes, in page-colored text, clear of every ribbon.
CHANNEL_ORDER.forEach((c) => {
  const s = channelSeg[c];
  r.text(`${c} · ${channelTotal[c].toLocaleString()}`, colX(0) - nodeWidth / 2 - 14, (s.top + s.bottom) / 2 + 5)
    .attr({ align: "right" })
    .css({ color: t.ink, fontSize: "14px" })
    .add();
});
OUTCOME_ORDER.forEach((o) => {
  const s = outcomeSeg[o];
  r.text(`${o} · ${outcomeTotal[o].toLocaleString()}`, colX(2) + nodeWidth / 2 + 14, (s.top + s.bottom) / 2 + 5)
    .attr({ align: "left" })
    .css({ color: t.ink, fontSize: "14px" })
    .add();
});
PRODUCT_ORDER.forEach((p) => {
  const s = productSeg[p];
  r.text(`${p} · ${productTotal[p].toLocaleString()}`, colX(1), (s.top + s.bottom) / 2 + 5)
    .attr({ align: "center" })
    .css({ color: t.pageBg, fontSize: "14px", fontWeight: "600" })
    .add();
});

// Legend — identifies the channel colors, which is the dimension the ribbons
// are keyed on. Hoverable, so it doubles as an entry point into the same
// path highlight as the nodes.
const itemWidth = 200;
const legendStartX = chart.plotLeft + (chart.plotWidth - itemWidth * CHANNEL_ORDER.length) / 2;
const legendY = chart.plotTop + chart.plotHeight + 36;
CHANNEL_ORDER.forEach((c, i) => {
  const itemX = legendStartX + i * itemWidth;
  const swatch = r.rect(itemX, legendY - 11, 14, 14, 2).attr({ fill: CHANNEL_COLOR[c] }).css({ cursor: "pointer" }).add();
  const label = r.text(c, itemX + 22, legendY).attr({ align: "left" }).css({ color: t.inkSoft, fontSize: "14px", cursor: "pointer" }).add();
  [swatch, label].forEach((el) => {
    el.on("mouseover", () => highlightChannel(c));
    el.on("mouseout", resetRibbons);
  });
});
