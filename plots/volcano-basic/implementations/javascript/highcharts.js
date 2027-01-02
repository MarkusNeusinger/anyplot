// anyplot.ai
// volcano-basic: Volcano Plot for Statistical Significance
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;
// ANYPLOT_TOKENS has no "muted" anchor — derive it per default-style-guide.md
// theme-adaptive chrome table (INK_MUTED: #6B6A63 light / #A8A79F dark).
const MUTED = t.theme === "dark" ? "#A8A79F" : "#6B6A63";
const GRAY_ALPHA = 0.35; // gray products: translucent, so overlaps read as density
const COLOR_ALPHA = 0.9; // colored products: nearly opaque, stronger than any gray one
const rgba = (hex, a) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return `rgba(${r}, ${g}, ${b}, ${a})`;
};

// Constants
const FC_THRESHOLD = 1; // log2 fold change cutoff (2-fold)
const P_THRESHOLD = 1.3; // -log10(0.05)
const LABEL_COUNT = 5; // top significant products named on the chart

// Columns: set these to your data's column names
const LOG2FC = "log2 fold change in weekly sales"; // role: log2_fold_change
const NEGLOGP = "-log10(p-value)"; // role: neg_log10_pvalue
const CODE = "Product code"; // role: label
const SIGNIFICANT = "Significant"; // role: significant

// Data: replace this block with your own records, one object per row
// Invented weekly sales of 2,000 shop products, after vs. before a price change.
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
};
const randn = () => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const productCount = 2000;
const data = Array.from({ length: productCount }, (_, i) => {
  const kind = rand();
  let logFc;
  let negLog10P;
  if (kind < 0.03 || kind > 0.9775) {
    // A real effect: a loose arm that climbs with the size of the change.
    const sign = kind < 0.03 ? 1 : -1;
    logFc = sign * (1 + Math.abs(randn()) * 0.8);
    negLog10P = 1.5 + (Math.abs(logFc) - 1) * 3.1 + rand() * 3.6;
  } else {
    // Unchanged: raw p-values spread evenly from 0 to 1.
    logFc = randn() * 0.35;
    negLog10P = -Math.log10(Math.max(rand(), 1e-4));
  }
  return {
    [LOG2FC]: Number(logFc.toFixed(3)),
    [NEGLOGP]: Number(negLog10P.toFixed(3)),
    [CODE]: `SKU-${String(i + 1).padStart(4, "0")}`,
    [SIGNIFICANT]: negLog10P >= P_THRESHOLD && Math.abs(logFc) >= FC_THRESHOLD,
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[LOG2FC] != null && d[NEGLOGP] != null);
const toPoint = (d) => ({ x: d[LOG2FC], y: d[NEGLOGP], name: d[CODE] });
const sellsMore = rows.filter((d) => d[SIGNIFICANT] && d[LOG2FC] > 0).map(toPoint);
const sellsLess = rows.filter((d) => d[SIGNIFICANT] && d[LOG2FC] < 0).map(toPoint);
const unchanged = rows.filter((d) => !d[SIGNIFICANT] || d[LOG2FC] === 0).map(toPoint);

// Top significant products by combined score, named directly on the chart,
// on the outer side of their point so the name sits clear of the cloud.
const topLabelSet = new Set(
  [...sellsMore, ...sellsLess]
    .sort((a, b) => Math.abs(b.x) * b.y - Math.abs(a.x) * a.y)
    .slice(0, LABEL_COUNT)
    .map((p) => p.name),
);

const addDataLabel = (p) => ({
  ...p,
  dataLabels: topLabelSet.has(p.name)
    ? {
        enabled: true,
        format: "{point.name}",
        align: p.x > 0 ? "right" : "left",
        verticalAlign: "middle",
        x: p.x > 0 ? -10 : 10,
        y: 0,
        allowOverlap: true,
        style: { color: t.ink, fontSize: "13px", fontWeight: "500", textOutline: "none" },
      }
    : undefined,
});

const seriesOf = (name, color, alpha, points) => ({
  name,
  data: points.map(addDataLabel),
  color: rgba(color, alpha),
  marker: { fillColor: rgba(color, alpha) },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "Shop Sales After a Price Change · volcano-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "2,000 products, after vs. before the price change",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: LOG2FC, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      { value: -FC_THRESHOLD, color: t.inkSoft, dashStyle: "Dash", width: 1.5, zIndex: 3 },
      { value: FC_THRESHOLD, color: t.inkSoft, dashStyle: "Dash", width: 1.5, zIndex: 3 },
    ],
  },
  yAxis: {
    min: 0,
    title: { text: NEGLOGP, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    plotLines: [{ value: P_THRESHOLD, color: t.inkSoft, dashStyle: "Dash", width: 1.5, zIndex: 3 }],
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: {
      animation: false,
      marker: { radius: 4, symbol: "circle", lineWidth: 0 },
      states: { inactive: { enabled: false } },
    },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    headerFormat: "",
    pointFormat:
      "<b>{point.name}</b><br/>log2 fold change: {point.x:.2f}<br/>-log10 p: {point.y:.2f}",
  },
  series: [
    seriesOf("Not significant", MUTED, GRAY_ALPHA, unchanged),
    seriesOf("Sells less", t.palette[2], COLOR_ALPHA, sellsLess),
    seriesOf("Sells more", t.palette[4], COLOR_ALPHA, sellsMore),
  ],
});
