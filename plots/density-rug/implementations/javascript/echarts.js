// anyplot.ai
// density-rug: Density Plot with Rug Marks
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

const t = window.ANYPLOT_TOKENS;

// Constants
// Fixed-seed LCG: the browser has no seeded RNG
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (1103515245 * state + 12345) >>> 0;
    return state / 4294967296;
  };
}

// Columns: set these to your data's column names
const REACTION_TIME = "Reaction time (ms)"; // role: values

// Data: replace this block with your own records, one object per row
// Reaction times from a two-speed mixture of responders: a KDE reveals the
// bimodal shape that a plain histogram bin width could easily hide, and the
// rug preserves exactly which trials produced each reading.
const data = (() => {
  const rand = makeLcg(42);
  const gaussianSample = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  return Array.from({ length: 180 }, () => {
    const isQuickResponder = rand() < 0.55;
    const mean = isQuickResponder ? 320 : 480;
    const std = isQuickResponder ? 35 : 50;
    return { [REACTION_TIME]: mean + gaussianSample() * std };
  });
})();

// Plot: reads only data and the constants above
// Kernel density estimate (Gaussian kernel, Silverman's rule of thumb)
const values = data.map((d) => d[REACTION_TIME]).filter((v) => v != null);
const n = values.length;
const meanValue = values.reduce((sum, v) => sum + v, 0) / n;
const variance = values.reduce((sum, v) => sum + (v - meanValue) ** 2, 0) / (n - 1);
const bandwidth = 1.06 * Math.sqrt(variance) * Math.pow(n, -1 / 5);

function densityAt(x) {
  const sum = values.reduce((acc, xi) => {
    const u = (x - xi) / bandwidth;
    return acc + Math.exp(-0.5 * u * u) / Math.sqrt(2 * Math.PI);
  }, 0);
  return sum / (n * bandwidth);
}

const gridStart = Math.min(...values) - 3 * bandwidth;
const gridEnd = Math.max(...values) + 3 * bandwidth;
const gridSteps = 220;
const densityPoints = [];
for (let i = 0; i <= gridSteps; i++) {
  const x = gridStart + ((gridEnd - gridStart) * i) / gridSteps;
  densityPoints.push([x, densityAt(x)]);
}
const maxDensity = Math.max(...densityPoints.map((p) => p[1]));

// Reserve a band below zero (never rendered as a labelled tick) for the rug.
// Ticks are shorter than the band and jittered vertically within it so a
// dense cluster of nearby x-values scatters into visible texture instead of
// merging into a solid block.
const rugBandTop = 0;
const rugBandBottom = -maxDensity * 0.16;
const yAxisMin = rugBandBottom * 1.1;
const yAxisMax = maxDensity * 1.15;

const rugTickHeight = (rugBandTop - rugBandBottom) * 0.55;
const rugJitterRange = rugBandTop - rugBandBottom - rugTickHeight;
const jitterRand = makeLcg(7);
const rugTickTops = values.map(() => -jitterRand() * rugJitterRange);

// --- Init ---------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "density-rug · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 28, fontWeight: 500 },
  },
  legend: {
    top: 46,
    // Glyphs match the marks: a plain line for the KDE, a thin vertical tick for the rug
    data: [
      { name: "KDE density", icon: "path://M0,0.1 L0,0 L30,0 L30,3 L0,3 Z" },
      { name: "Individual trials (rug)", icon: "path://M0,0 L3,0 L3,30 L0,30 Z" },
    ],
    itemWidth: 30,
    itemHeight: 16,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 110, right: 60, top: 110, bottom: 90 },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (p) => {
      const isRug = p.seriesName === "Individual trials (rug)";
      const x = Array.isArray(p.value) ? p.value[0] : p.value;
      const lines = [`<b>${p.seriesName}</b>`, `${REACTION_TIME}: ${x.toFixed(2)} ms`];
      if (!isRug) lines.push(`Density: ${p.value[1].toFixed(5)}`);
      return lines.join("<br/>");
    },
  },
  xAxis: {
    type: "value",
    name: REACTION_TIME,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: gridStart,
    max: gridEnd,
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      showMinLabel: false,
      showMaxLabel: false,
      formatter: (value) => Math.round(value).toString(),
    },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Density",
    nameLocation: "middle",
    nameGap: 80,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: yAxisMin,
    max: yAxisMax,
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      showMinLabel: false,
      showMaxLabel: false,
      formatter: (value) => (value < 0 ? "" : value.toFixed(4)),
    },
    splitLine: { show: false },
  },
  series: [
    {
      name: "KDE density",
      type: "line",
      data: densityPoints,
      smooth: true,
      // Invisible symbols give the curve hover targets; they show only on hover
      symbol: "circle",
      symbolSize: 10,
      itemStyle: { color: t.palette[0], opacity: 0 },
      emphasis: { itemStyle: { color: t.palette[0], opacity: 1 } },
      lineStyle: { color: t.palette[0], width: 3.5 },
      areaStyle: { color: t.palette[0], opacity: 0.25 },
      z: 2,
      markLine: {
        silent: true,
        symbol: "none",
        animation: false,
        lineStyle: { color: t.grid, width: 1 },
        label: { show: false },
        data: [{ yAxis: 0 }],
      },
    },
    {
      name: "Individual trials (rug)",
      type: "custom",
      coordinateSystem: "cartesian2d",
      data: values,
      itemStyle: { color: t.palette[0], opacity: 1 },
      z: 3,
      renderItem: (params, api) => {
        const value = api.value(0);
        const top = rugTickTops[params.dataIndex];
        const bottom = top - rugTickHeight;
        const topPx = api.coord([value, top]);
        const bottomPx = api.coord([value, bottom]);
        return {
          type: "line",
          shape: {
            x1: topPx[0],
            y1: topPx[1],
            x2: bottomPx[0],
            y2: bottomPx[1],
          },
          style: {
            stroke: t.palette[0],
            lineWidth: 2,
            opacity: 0.3,
          },
        };
      },
    },
  ],
});
