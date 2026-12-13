// anyplot.ai
// histogram-stacked: Stacked Histogram
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const WAIT_TIME = "Wait Time (minutes)"; // role: values
const LOCATION = "Location"; // role: group

// Data: replace this block with your own records, one object per row
const data = (() => {
  const rows = [];
  // seeded LCG: the browser has no seeded Math.random
  let state = 42;
  const rng = () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const randomNormal = () => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const scenarios = [
    ["Downtown", 4.0, 1.4],
    ["Uptown", 6.5, 1.8],
    ["Suburban", 9.0, 2.2],
  ];
  for (const [name, mean, stdDev] of scenarios) {
    for (let i = 0; i < 500; i++) {
      rows.push({ [WAIT_TIME]: Math.max(0.2, mean + stdDev * randomNormal()), [LOCATION]: name });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[LOCATION]))];
const waitTimes = data.map((d) => d[WAIT_TIME]).filter((v) => v != null);
const rangeMin = waitTimes.reduce((a, b) => Math.min(a, b), Infinity);
const rangeMax = waitTimes.reduce((a, b) => Math.max(a, b), -Infinity);
const binCount = 14;
const binWidth = (rangeMax - rangeMin) / binCount;
const binLabels = Array.from({ length: binCount }, (_, i) => {
  const lo = rangeMin + i * binWidth;
  const hi = rangeMin + (i + 1) * binWidth;
  return `${lo.toFixed(1)}–${hi.toFixed(1)}`;
});

const frequencies = groups.map((group) => {
  const counts = new Array(binCount).fill(0);
  for (const d of data) {
    if (d[LOCATION] !== group || d[WAIT_TIME] == null) continue;
    const idx = Math.min(binCount - 1, Math.max(0, Math.floor((d[WAIT_TIME] - rangeMin) / binWidth)));
    counts[idx]++;
  }
  return counts;
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "histogram-stacked · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: groups,
    top: 76,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "shadow" },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (params) => {
      const total = params.reduce((sum, p) => sum + p.value, 0);
      const lines = params.map((p) => `${p.marker} ${p.seriesName}: ${p.value}`);
      return `${params[0].axisValue}<br/>${lines.join("<br/>")}<br/><strong>Total: ${total}</strong>`;
    },
  },
  grid: { left: 100, right: 60, top: 150, bottom: 100 },
  xAxis: {
    type: "category",
    data: binLabels,
    name: WAIT_TIME,
    nameLocation: "middle",
    nameGap: 54,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Frequency",
    nameLocation: "middle",
    nameGap: 64,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: groups.map((group, i) => ({
    name: group,
    type: "bar",
    stack: "total",
    data: frequencies[i],
    barCategoryGap: "0%",
    itemStyle: {
      color: t.palette[i],
      borderColor: t.pageBg,
      borderWidth: 1,
      ...(i === groups.length - 1 ? { borderRadius: [6, 6, 0, 0] } : {}),
    },
    emphasis: { focus: "series" },
  })),
});
