// anyplot.ai
// volcano-basic: Volcano Plot for Statistical Significance
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;
// ANYPLOT_TOKENS has no "muted" anchor — derive it per default-style-guide.md
// theme-adaptive chrome table (INK_MUTED: #6B6A63 light / #A8A79F dark).
const MUTED = t.theme === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
const FC_THRESHOLD = 1; // log2 fold change cutoff (2-fold)
const P_THRESHOLD = 1.3; // -log10(0.05)
const LABEL_COUNT = 5; // top significant products named on the chart
const PRODUCT_COUNT = 2000;
const UP_COUNT = 60; // products that sell clearly more
const DOWN_COUNT = 45; // products that sell clearly less

// Columns: set these to your data's column names
const LOG2FC = "log2 fold change in weekly sales"; // role: log2_fold_change
const NEGLOGP = "-log10(p-value)"; // role: neg_log10_pvalue
const CODE = "Product code"; // role: label
const SIGNIFICANT = "Significant"; // role: significant

// Data: replace this block with your own records, one object per row
// Invented weekly sales of shop products, after vs. before a price change.
function lcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = lcg(42);
const randn = () => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
// Which products moved: shuffled so the codes do not sort by status.
const kinds = [
  ...Array(UP_COUNT).fill("up"),
  ...Array(DOWN_COUNT).fill("down"),
  ...Array(PRODUCT_COUNT - UP_COUNT - DOWN_COUNT).fill("flat"),
];
for (let i = kinds.length - 1; i > 0; i--) {
  const j = Math.floor(rand() * (i + 1));
  [kinds[i], kinds[j]] = [kinds[j], kinds[i]];
}
const data = kinds.map((kind, i) => {
  let logFc;
  let negLog10P;
  if (kind === "flat") {
    // No real effect: raw p-values spread evenly from 0 to 1 around zero change.
    logFc = randn() * 0.35;
    negLog10P = -Math.log10(Math.max(rand(), 1e-6));
  } else {
    // A real effect: significance grows with the size of the change, loosely.
    const s = rand();
    logFc = (kind === "up" ? 1 : -1) * (FC_THRESHOLD + 0.05 + 2.4 * s + 0.7 * rand());
    negLog10P = 1.5 + 9.5 * s * (0.35 + 0.65 * rand()) + 0.4 * Math.abs(randn());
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
const nonsignificant = rows.filter((d) => !d[SIGNIFICANT] || d[LOG2FC] === 0).map(toPoint);

// Top significant products by combined score, labeled directly on the chart.
// Labels alternate above/below their point (ordered by x) so neighbours stay apart.
const topLabels = [...sellsMore, ...sellsLess]
  .sort((a, b) => Math.abs(b.x) * b.y - Math.abs(a.x) * a.y)
  .slice(0, LABEL_COUNT)
  .sort((a, b) => a.x - b.x)
  .map((p) => p.name);

const addDataLabel = (p) => ({
  ...p,
  dataLabels: topLabels.includes(p.name)
    ? {
        enabled: true,
        format: "{point.name}",
        allowOverlap: true,
        y: topLabels.indexOf(p.name) % 2 === 0 ? -10 : 20,
        style: { color: t.ink, fontSize: "12px", fontWeight: "500", textOutline: "none" },
      }
    : undefined,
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
  colors: [MUTED, t.palette[2], t.palette[4]],
  title: {
    text: "Shop Sales After a Price Change · volcano-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${rows.length.toLocaleString("en-US")} products, after vs. before the price change`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: LOG2FC, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0.06,
    maxPadding: 0.06,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      { value: -FC_THRESHOLD, color: t.inkSoft, dashStyle: "Dash", width: 1.5, zIndex: 3 },
      { value: FC_THRESHOLD, color: t.inkSoft, dashStyle: "Dash", width: 1.5, zIndex: 3 },
    ],
  },
  yAxis: {
    title: { text: NEGLOGP, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    maxPadding: 0.08,
    plotLines: [{ value: P_THRESHOLD, color: t.inkSoft, dashStyle: "Dash", width: 1.5, zIndex: 3 }],
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false, marker: { radius: 3.5, symbol: "circle", lineWidth: 0 } },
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
    { name: "Not significant", opacity: 0.35, data: nonsignificant.map(addDataLabel) },
    { name: "Sells less", opacity: 0.9, data: sellsLess.map(addDataLabel) },
    { name: "Sells more", opacity: 0.9, data: sellsMore.map(addDataLabel) },
  ],
});
