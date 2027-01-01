// anyplot.ai
// histogram-cumulative: Cumulative Histogram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PROCESSING_TIME = "Processing Time (minutes)"; // role: numeric

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Warehouse order processing times, deterministic LCG
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const randNormal = (mean, std) => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
  };
  // Two processing streams: automated picking (fast) and manual picking (slower)
  const times = [];
  for (let i = 0; i < 420; i++) times.push(randNormal(18, 5));
  for (let i = 0; i < 180; i++) times.push(randNormal(38, 9));
  return times.map((v) => ({ [PROCESSING_TIME]: v }));
})();

// Plot: reads only data and the constants above
const processingTimes = data.map((d) => d[PROCESSING_TIME]).filter((v) => v != null);

// --- Histogram + cumulative percentage --------------------------------------
const binCount = 20;
const minVal = Math.max(0, Math.min(...processingTimes));
const maxVal = Math.max(...processingTimes);
const binWidth = (maxVal - minVal) / binCount;

const counts = new Array(binCount).fill(0);
processingTimes.forEach((v) => {
  let idx = Math.floor((v - minVal) / binWidth);
  if (idx >= binCount) idx = binCount - 1;
  if (idx < 0) idx = 0;
  counts[idx] += 1;
});

const binEdges = [];
for (let i = 0; i <= binCount; i++) binEdges.push(minVal + i * binWidth);

let running = 0;
const cumulativePct = counts.map((c) => {
  running += c;
  return Number(((running / processingTimes.length) * 100).toFixed(1));
});

// Round axis limits around the bins so ticks fall at true minute values.
const axisMin = Math.floor(minVal / 10) * 10;
const axisMax = Math.ceil(maxVal / 10) * 10;

// Interpolate the median processing time (the 50th-percentile crossing) so
// it can be called out directly on the curve.
const half = processingTimes.length / 2;
let cumBefore = 0;
let medianBinIndex = binCount - 1;
let medianTime = maxVal;
for (let i = 0; i < binCount; i++) {
  const cumAfter = cumBefore + counts[i];
  if (cumAfter >= half) {
    medianBinIndex = i;
    const fraction = counts[i] === 0 ? 0 : (half - cumBefore) / counts[i];
    medianTime = minVal + (i + fraction) * binWidth;
    break;
  }
  cumBefore = cumAfter;
}

// --- Init ---------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "histogram-cumulative · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 110, right: 60, top: 100, bottom: 110 },
  tooltip: {
    trigger: "item",
    formatter: (p) => {
      if (p.componentType === "markLine") return `50th percentile<br/>Cumulative: ${p.value}%`;
      if (p.componentType === "markPoint") {
        return `Median<br/>${medianTime.toFixed(1)} min<br/>Cumulative: ${cumulativePct[medianBinIndex]}%`;
      }
      const v = p.value;
      if (!Array.isArray(v)) return "";
      return `${v[0].toFixed(1)}–${v[1].toFixed(1)} min<br/>Cumulative: ${v[2]}%`;
    },
  },
  xAxis: {
    type: "value",
    min: axisMin,
    max: axisMax,
    name: PROCESSING_TIME,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: 100,
    name: "Cumulative Orders (%)",
    nameLocation: "middle",
    nameGap: 70,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 13, formatter: "{value}%" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "custom",
      name: "Cumulative Orders",
      // one bar per bin, spanning its true edges [lower, upper] on the x axis
      data: cumulativePct.map((pct, i) => [binEdges[i], binEdges[i + 1], pct]),
      encode: { x: [0, 1], y: 2 },
      renderItem: (params, api) => {
        const lo = api.coord([api.value(0), 0]);
        const hi = api.coord([api.value(1), api.value(2)]);
        const gap = 3;
        return {
          type: "rect",
          shape: { x: lo[0] + gap / 2, y: hi[1], width: hi[0] - lo[0] - gap, height: lo[1] - hi[1] },
          style: { fill: t.palette[0] },
        };
      },
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        label: {
          color: t.inkSoft,
          fontSize: 12,
          formatter: "50th percentile",
          position: "insideStartTop",
        },
        data: [{ yAxis: 50 }],
      },
      markPoint: {
        symbol: "circle",
        symbolSize: 14,
        itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2 },
        label: {
          show: true,
          color: t.ink,
          fontSize: 13,
          fontWeight: 600,
          position: "top",
          distance: 12,
          offset: [-68, 0],
          formatter: `Median ≈ ${medianTime.toFixed(0)} min`,
        },
        data: [{ coord: [medianTime, cumulativePct[medianBinIndex]] }],
      },
    },
  ],
});
