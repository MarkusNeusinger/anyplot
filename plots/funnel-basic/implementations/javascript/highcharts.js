// anyplot.ai
// funnel-basic: Basic Funnel Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: square

// Only the core Highcharts bundle is loaded (no `funnel` module), so the
// trapezoid stack is computed by hand and drawn with `chart.renderer.path()`
// — the same hand-drawn technique treemap-basic / sunburst-basic / sankey-basic
// use for series types the core bundle doesn't ship. Each segment gets a
// native SVG `<title>` for hover (same trick as treemap-basic).

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STAGE = "Stage"; // role: stage
const VISITORS = "Unique sessions"; // role: value

// Data: replace this block with your own records, one object per row (largest stage first)
const data = [
  { [STAGE]: "Site Visitors", [VISITORS]: 48000 },
  { [STAGE]: "Product Views", [VISITORS]: 26400 },
  { [STAGE]: "Added to Cart", [VISITORS]: 11200 },
  { [STAGE]: "Started Checkout", [VISITORS]: 6100 },
  { [STAGE]: "Completed Purchase", [VISITORS]: 3850 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[VISITORS] != null);
const n = rows.length;
const first = rows[0][VISITORS];
const last = rows[n - 1][VISITORS];
const pct = (v) => `${((v / first) * 100).toFixed(1)}%`;
const fmt = (v) => v.toLocaleString("en-US");

// Imprint palette in order, skipping position 5 (matte red, the bad/error
// anchor): the narrowest stage is a successful purchase, so palette order
// never implies the funnel's happy ending is "bad". See default-style-guide.md
// "Semantic exception".
const colors = t.palette.filter((_, k) => k !== 4);

// Title (fontsize scaled off the 67-char baseline)
const TITLE_TEXT = "Checkout Conversion · funnel-basic · javascript · highcharts · anyplot.ai";
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// Chart shell (no series/axes — the funnel is drawn by hand)
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 130,
    marginBottom: 60,
    marginLeft: 40,
    marginRight: 40,
  },
  credits: { enabled: false },
  title: {
    text: TITLE_TEXT,
    style: { color: t.ink, fontSize: TITLE_FS + "px", fontWeight: "600" },
  },
  subtitle: {
    text: `Simulated site sessions, ${fmt(first)} visitors → ${fmt(last)} purchases (${pct(last)} overall)`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});

const PLOT_W = chart.plotWidth;
const PLOT_H = chart.plotHeight;
const GAP = 10;

// First-pass layout: a rough block split just wide enough to hold the
// funnel + label gutter. The whole composition (funnel + leader lines +
// labels) is drawn into group `g` below, then re-centered on `g`'s actual
// rendered bounding box so left/right whitespace balances symmetrically.
const BLOCK_W = PLOT_W * 0.86;
const blockLeft = chart.plotLeft + (PLOT_W - BLOCK_W) / 2;
const funnelZoneW = BLOCK_W * 0.5;

const centerX = blockLeft + funnelZoneW / 2;
const maxHalfWidth = (funnelZoneW / 2) * 0.9;
const labelX = blockLeft + funnelZoneW + 24;

const scale = maxHalfWidth / first;
const halfWidths = rows.map((d) => d[VISITORS] * scale);
const bandHeight = (PLOT_H - (n - 1) * GAP) / n;

function addTooltip(el, text) {
  const titleEl = document.createElementNS("http://www.w3.org/2000/svg", "title");
  titleEl.textContent = text;
  el.element.appendChild(titleEl);
}

function labelColorFor(bgHex) {
  const c = parseInt(bgHex.slice(1), 16);
  const luma = (0.299 * ((c >> 16) & 255) + 0.587 * ((c >> 8) & 255) + 0.114 * (c & 255)) / 255;
  return luma > 0.55 ? "#1A1A17" : "#FFFDF6";
}

const g = chart.renderer.g("funnel").add();

rows.forEach((d, i) => {
  const y0 = chart.plotTop + i * (bandHeight + GAP);
  const y1 = y0 + bandHeight;
  const topHalf = halfWidths[i];
  // Last stage has no next value to taper into — render it as a flat-bottomed
  // band (its own width top and bottom) rather than inventing a taper amount.
  const bottomHalf = i < n - 1 ? halfWidths[i + 1] : halfWidths[i];

  const path = [
    ["M", centerX - topHalf, y0],
    ["L", centerX + topHalf, y0],
    ["L", centerX + bottomHalf, y1],
    ["L", centerX - bottomHalf, y1],
    ["Z"],
  ];

  const color = colors[i % colors.length];
  const segment = chart.renderer
    .path(path)
    .attr({ fill: color, stroke: t.pageBg, "stroke-width": 2, zIndex: 2 })
    .add(g);
  addTooltip(segment, `${d[STAGE]}\n${fmt(d[VISITORS])} (${pct(d[VISITORS])} of visitors)`);

  // In-segment value label when the band is wide enough to hold it legibly.
  const midY = (y0 + y1) / 2;
  const avgHalf = (topHalf + bottomHalf) / 2;
  if (avgHalf > 55) {
    chart.renderer
      .text(fmt(d[VISITORS]), centerX, midY + 6)
      .attr({ align: "center", zIndex: 3 })
      .css({ color: labelColorFor(color), fontSize: "16px", fontWeight: "600", pointerEvents: "none" })
      .add(g);
  }

  // Leader line + stage label in the right-hand gutter.
  const leaderStartX = centerX + avgHalf + 6;
  chart.renderer
    .path([
      ["M", leaderStartX, midY],
      ["L", labelX - 8, midY],
    ])
    .attr({ stroke: t.inkSoft, "stroke-width": 1, zIndex: 1 })
    .add(g);

  chart.renderer
    .text(d[STAGE], labelX, midY - 4)
    .attr({ align: "left", zIndex: 3 })
    .css({ color: t.ink, fontSize: "16px", fontWeight: "600" })
    .add(g);
  chart.renderer
    .text(`${fmt(d[VISITORS])} · ${pct(d[VISITORS])}`, labelX, midY + 16)
    .attr({ align: "left", zIndex: 3 })
    .css({ color: t.inkSoft, fontSize: "14px" })
    .add(g);
});

// Re-center the whole composition on its actual rendered bounding box.
const bbox = g.getBBox(true);
g.attr({ translateX: chart.plotLeft + PLOT_W / 2 - (bbox.x + bbox.width / 2) });
