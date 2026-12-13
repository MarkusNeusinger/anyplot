// anyplot.ai
// ma-differential-expression: MA Plot for Differential Expression
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Constants
const FC_THRESHOLD = 1; // 2-fold change on the log2 scale: reference lines at +1 and -1
const LOESS_SPAN = 0.25; // share of the genes in each local fit
const LOESS_POINTS = 60; // query points along the curve
// Imprint "muted" semantic anchor: non-significant genes recede behind the data
const MUTED = window.ANYPLOT_THEME === "light" ? "#6B6A63" : "#A8A79F";

// Columns: set these to your data's column names
const MEAN_EXPR = "Mean Average Expression (log₂ A)"; // role: mean_expression
const LOG_FC = "Log₂ Fold Change (M)"; // role: log_fold_change
const SIGNIFICANT = "Significant"; // role: significant
const GENE = "Gene"; // role: gene_name

// Data: replace this block with your own records, one object per gene
// (for example DESeq2 baseMean as log2, log2FoldChange, padj < 0.05; gene is null when unnamed)
const data = (() => {
  // LCG (seed 42): deterministic, the browser has no seeded Math.random
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const randn = () => Math.sqrt(-2 * Math.log(rand() || 1e-15)) * Math.cos(2 * Math.PI * rand());

  // RNA-seq drug treatment vs. control in a cancer cell line, 12,000 genes
  const rows = Array.from({ length: 12000 }, () => {
    // A: bimodal expression, a quarter of the genes lowly expressed
    const a = rand() < 0.25 ? 1 + rand() * 4 : 4 + rand() * 12;
    // M: spread falls with expression, plus a subtle low-expression bias
    const sigma = 2.0 / (1 + a * 0.08);
    const bias = 0.35 * Math.exp(-a * 0.25);
    const isDE = rand() < 0.1;
    const dir = rand() < 0.5 ? 1 : -1;
    const m = isDE ? dir * (1.8 + rand() * 2.5) + randn() * 0.25 + bias : randn() * sigma + bias;
    const sig = isDE && a > 4 && Math.abs(m) > 1.0 && rand() < 0.8;
    return { [MEAN_EXPR]: +a.toFixed(3), [LOG_FC]: +m.toFixed(4), [SIGNIFICANT]: sig, [GENE]: null };
  });

  // Name the most extreme significant gene in each of four regions (up/down, low/high expression)
  const sigRows = rows.filter((r) => r[SIGNIFICANT]);
  const midA = sigRows.map((r) => r[MEAN_EXPR]).sort((x, y) => x - y)[Math.floor(sigRows.length / 2)];
  const regions = [
    [(r) => r[LOG_FC] > 0 && r[MEAN_EXPR] < midA, "TP53"],
    [(r) => r[LOG_FC] > 0 && r[MEAN_EXPR] >= midA, "EGFR"],
    [(r) => r[LOG_FC] < 0 && r[MEAN_EXPR] < midA, "KRAS"],
    [(r) => r[LOG_FC] < 0 && r[MEAN_EXPR] >= midA, "MYC"],
  ];
  regions.forEach(([inRegion, name]) => {
    const top = sigRows.filter(inRegion).sort((x, y) => Math.abs(y[LOG_FC]) - Math.abs(x[LOG_FC]))[0];
    if (top) top[GENE] = name;
  });
  return rows;
})();

// Plot: reads only data and the constants above
const genes = data.filter((d) => Number.isFinite(d[MEAN_EXPR]) && Number.isFinite(d[LOG_FC]));
const point = (d) => ({ value: [d[MEAN_EXPR], d[LOG_FC]], name: d[GENE] ?? "" });
const nsData = genes.filter((d) => !d[SIGNIFICANT]).map(point);
const upData = genes.filter((d) => d[SIGNIFICANT] && d[LOG_FC] >= 0).map(point);
const dnData = genes.filter((d) => d[SIGNIFICANT] && d[LOG_FC] < 0).map(point);

// Named genes: label sits away from the cloud, leftward for the far right
const sigMeans = genes.filter((d) => d[SIGNIFICANT]).map((d) => d[MEAN_EXPR]).sort((a, b) => a - b);
const medianSig = sigMeans[Math.floor(sigMeans.length / 2)];
const labelPoints = (list) =>
  list.map((p) => {
    if (!p.name) return p;
    const [x, y] = p.value;
    return { ...p, label: { show: true, position: x >= medianSig * 1.5 ? "left" : y > 0 ? "top" : "bottom" } };
  });

// LOESS: local linear regression with a tricube kernel
const sorted = genes.map((d) => [d[MEAN_EXPR], d[LOG_FC]]).sort((a, b) => a[0] - b[0]);
const span = Math.max(3, Math.floor(sorted.length * LOESS_SPAN));

const loessAt = (qx) => {
  const n = sorted.length;
  let lo = 0;
  let hi = n - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (sorted[mid][0] < qx) lo = mid + 1;
    else hi = mid;
  }
  hi = lo;
  while (hi - lo + 1 < span && (lo > 0 || hi < n - 1)) {
    const dL = lo > 0 ? Math.abs(sorted[lo - 1][0] - qx) : Infinity;
    const dR = hi < n - 1 ? Math.abs(sorted[hi + 1][0] - qx) : Infinity;
    if (dL <= dR) lo--;
    else hi++;
  }
  const maxD = Math.max(Math.abs(sorted[lo][0] - qx), Math.abs(sorted[hi][0] - qx)) + 1e-10;
  let sw = 0, swy = 0, swx = 0, swxy = 0, swx2 = 0;
  for (let j = lo; j <= hi; j++) {
    const u = Math.abs(sorted[j][0] - qx) / maxD;
    const w = (1 - u * u * u) ** 3;
    sw += w;
    swy += w * sorted[j][1];
    swx += w * sorted[j][0];
    swxy += w * sorted[j][0] * sorted[j][1];
    swx2 += w * sorted[j][0] * sorted[j][0];
  }
  const det = sw * swx2 - swx * swx;
  if (Math.abs(det) < 1e-10) return swy / sw;
  return (swx2 * swy - swx * swxy + (sw * swxy - swx * swy) * qx) / det;
};

const xMin = sorted[0][0];
const xMax = sorted[sorted.length - 1][0];
const loessData = Array.from({ length: LOESS_POINTS }, (_, q) => {
  const qx = xMin + ((xMax - xMin) * q) / (LOESS_POINTS - 1);
  return [qx, loessAt(qx)];
});

// Axis limits fitted to the data, rounded out to whole units
const fcValues = genes.map((d) => d[LOG_FC]);
const yLimits = [Math.floor(Math.min(...fcValues)), Math.ceil(Math.max(...fcValues))];

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "ma-differential-expression · javascript · echarts · anyplot.ai",
    left: "center",
    top: 14,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "500" },
  },
  tooltip: {
    trigger: "item",
    formatter: (params) => {
      if (params.seriesName === "LOESS Trend") return "";
      const [x, y] = params.data.value;
      return (
        `<strong>${params.seriesName}</strong>${params.data.name ? ": " + params.data.name : ""}<br/>` +
        `${MEAN_EXPR}: ${x.toFixed(2)}<br/>${LOG_FC}: ${y.toFixed(3)}`
      );
    },
  },
  legend: {
    bottom: 12,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    data: ["Not Significant", "Upregulated", "Downregulated", "LOESS Trend"],
  },
  grid: { left: 100, right: 60, top: 80, bottom: 100 },
  xAxis: {
    type: "value",
    min: Math.floor(xMin),
    max: Math.ceil(xMax),
    name: MEAN_EXPR,
    nameLocation: "center",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 15 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: yLimits[0],
    max: yLimits[1],
    name: LOG_FC,
    nameLocation: "center",
    nameGap: 58,
    nameTextStyle: { color: t.ink, fontSize: 15 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Not Significant",
      type: "scatter",
      data: labelPoints(nsData),
      symbolSize: 4,
      progressive: 0, // draw all points in one pass so the screenshot never catches a partial frame
      itemStyle: { color: MUTED, opacity: 0.3 },
      emphasis: { disabled: true },
      label: { show: false },
      markLine: {
        silent: true,
        symbol: ["none", "none"],
        label: { formatter: "{b}", color: t.inkSoft, fontSize: 13 },
        data: [
          { yAxis: 0, name: "M = 0", lineStyle: { color: t.inkSoft, width: 1.5, type: "solid" } },
          { yAxis: FC_THRESHOLD, name: `M = +${FC_THRESHOLD}`, lineStyle: { color: t.inkSoft, width: 1.0, type: "dashed" } },
          { yAxis: -FC_THRESHOLD, name: `M = −${FC_THRESHOLD}`, lineStyle: { color: t.inkSoft, width: 1.0, type: "dashed" } },
        ],
      },
    },
    {
      name: "Upregulated",
      type: "scatter",
      data: labelPoints(upData),
      symbolSize: 8,
      itemStyle: { color: t.palette[0], opacity: 0.75 },
      label: { show: false, formatter: (p) => p.data.name, color: t.ink, fontSize: 14, distance: 6 },
    },
    {
      name: "Downregulated",
      type: "scatter",
      data: labelPoints(dnData),
      symbolSize: 8,
      itemStyle: { color: t.palette[4], opacity: 0.75 },
      label: { show: false, formatter: (p) => p.data.name, color: t.ink, fontSize: 14, distance: 6 },
    },
    {
      name: "LOESS Trend",
      type: "line",
      data: loessData,
      smooth: false,
      symbol: "none",
      lineStyle: { color: t.palette[3], width: 2.5 },
      itemStyle: { color: t.palette[3] },
    },
  ],
});
