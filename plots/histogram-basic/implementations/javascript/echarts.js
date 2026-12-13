// anyplot.ai
// histogram-basic: Basic Histogram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Seeded generator: the browser has no seedable Math.random
function makeLcg(seed) {
  let state = seed;
  return function random() {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

// Columns: set these to your data's column names
const DELIVERY = "Delivery Time (minutes)"; // role: values

// Data: replace this block with your own records, one object per row
// Parcel delivery times — right-skewed: most deliveries are quick, a long tail
// of delayed ones (Erlang-distributed via a fixed-seed LCG).
const random = makeLcg(42);
const data = Array.from({ length: 400 }, () => {
  let erlangSum = 0;
  for (let j = 0; j < 3; j++) {
    erlangSum += -Math.log(random());
  }
  return { [DELIVERY]: 8 + erlangSum * 6 };
});

// Plot: reads only data and the constants above
const values = data.map((d) => d[DELIVERY]).filter((v) => v != null);
const minValue = Math.min(...values);
const maxValue = Math.max(...values);
// Round bin width (1, 2, 2.5, 5 or 10 times a power of ten) closest to 22 bins
const rawStep = (maxValue - minValue) / 22;
const magnitude = 10 ** Math.floor(Math.log10(rawStep));
const binWidth = [1, 2, 2.5, 5, 10]
  .map((m) => m * magnitude)
  .reduce((best, s) => (Math.abs(s - rawStep) < Math.abs(best - rawStep) ? s : best));
const firstEdge = Math.floor(minValue / binWidth) * binWidth;
const binCount = Math.ceil((maxValue - firstEdge) / binWidth + 1e-9);
const binCounts = new Array(binCount).fill(0);
values.forEach((value) => {
  const index = Math.min(Math.floor((value - firstEdge) / binWidth), binCount - 1);
  binCounts[index]++;
});
// Each bin spans [start, end) on a value axis, so ticks sit on bin boundaries
const bins = binCounts.map((count, i) => [firstEdge + i * binWidth, firstEdge + (i + 1) * binWidth, count]);
const tickStep = binWidth * 4;
const axisMin = Math.floor(firstEdge / tickStep) * tickStep;
const axisMax = Math.ceil((firstEdge + binCount * binWidth) / tickStep) * tickStep;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "histogram-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: 100, right: 60, top: 100, bottom: 110 },
  xAxis: {
    type: "value",
    min: axisMin,
    max: axisMax,
    interval: tickStep,
    name: DELIVERY,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    name: "Frequency",
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "custom",
      name: "Frequency",
      encode: { x: [0, 1], y: 2 },
      data: bins,
      renderItem: (params, api) => {
        const topLeft = api.coord([api.value(0), api.value(2)]);
        const bottomRight = api.coord([api.value(1), 0]);
        return {
          type: "rect",
          shape: { x: topLeft[0], y: topLeft[1], width: bottomRight[0] - topLeft[0], height: bottomRight[1] - topLeft[1] },
          style: { fill: t.palette[0], stroke: t.pageBg, lineWidth: 1 },
        };
      },
    },
  ],
});
