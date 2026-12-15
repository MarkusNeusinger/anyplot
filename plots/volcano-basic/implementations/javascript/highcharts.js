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
const LABEL_COUNT = 6; // top significant features named on the chart

// Columns: set these to your data's column names
const LOG2FC = "log2 fold change"; // role: log2_fold_change
const NEGLOGP = "-log10(p-value)"; // role: neg_log10_pvalue
const GENE = "Gene"; // role: label
const SIGNIFICANT = "Significant"; // role: significant

// Data: replace this block with your own records, one object per row
// Simulated differential gene expression results (RNA-seq treatment vs. control).
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
}
const rand = lcg(42);
const randn = () => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
// Gene-family symbols; family prefix plus a small member number gives symbols like CDK7 or KRT5.
const genePrefixes = [
  "BRCA", "TP53", "MYC", "EGFR", "KRAS", "PTEN", "AKT", "PIK3", "VEGF", "CDK",
  "KRT", "IL", "TNF", "FOX", "SOX", "HOX", "MAPK", "JAK", "STAT", "SMAD",
  "WNT", "FGF", "TGFB", "BCL", "CASP", "MMP", "CCN", "CXCL", "CCL", "ITG",
  "COL", "LAMB", "SLC", "ABC", "CYP", "GST", "HSP", "RAB", "RHO", "RAS",
  "NOTCH", "HIF", "NFK", "IRF", "TLR", "NLR", "CD", "HLA", "IGF", "MTOR",
  "ATF", "FOS", "JUN", "E2F", "RB", "ATM", "CHEK", "MDM", "BAX", "SIRT",
];
const geneCount = 600;
const data = Array.from({ length: geneCount }, (_, i) => {
  const logFc = randn() * 1.4;
  const noise = Math.abs(randn()) * 0.9;
  // Genes with larger |fold change| tend to carry more significance (realistic funnel shape).
  const negLog10P = Math.max(0.02, Math.abs(logFc) * 1.6 + noise);
  return {
    [LOG2FC]: Number(logFc.toFixed(3)),
    [NEGLOGP]: Number(negLog10P.toFixed(3)),
    [GENE]: `${genePrefixes[i % genePrefixes.length]}${Math.floor(i / genePrefixes.length) + 1}`,
    [SIGNIFICANT]: negLog10P >= P_THRESHOLD && Math.abs(logFc) >= FC_THRESHOLD,
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[LOG2FC] != null && d[NEGLOGP] != null);
const toPoint = (d) => ({ x: d[LOG2FC], y: d[NEGLOGP], name: d[GENE] });
const upregulated = rows.filter((d) => d[SIGNIFICANT] && d[LOG2FC] > 0).map(toPoint);
const downregulated = rows.filter((d) => d[SIGNIFICANT] && d[LOG2FC] < 0).map(toPoint);
const nonsignificant = rows.filter((d) => !d[SIGNIFICANT] || d[LOG2FC] === 0).map(toPoint);

// Top significant features by combined score, labeled directly on the chart.
const topLabelSet = new Set(
  [...upregulated, ...downregulated]
    .sort((a, b) => Math.abs(b.x) * b.y - Math.abs(a.x) * a.y)
    .slice(0, LABEL_COUNT)
    .map((p) => p.name),
);

const addDataLabel = (p) => ({
  ...p,
  dataLabels: topLabelSet.has(p.name)
    ? { enabled: true, format: "{point.name}", style: { color: t.ink, fontSize: "12px", fontWeight: "500", textOutline: "none" } }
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
    text: "volcano-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "RNA-seq differential expression: treatment vs. control",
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
    series: { animation: false, marker: { radius: 4, symbol: "circle", lineWidth: 0 } },
    scatter: { opacity: 0.65 },
  },
  tooltip: { enabled: false },
  series: [
    { name: "Not significant", data: nonsignificant.map(addDataLabel) },
    { name: "Down-regulated", data: downregulated.map(addDataLabel) },
    { name: "Up-regulated", data: upregulated.map(addDataLabel) },
  ],
});
