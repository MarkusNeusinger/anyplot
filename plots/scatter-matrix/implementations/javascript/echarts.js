// anyplot.ai
// scatter-matrix: Scatter Plot Matrix
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const VARIABLES = ["Sepal Length (cm)", "Sepal Width (cm)", "Petal Length (cm)", "Petal Width (cm)"]; // role: variable_
const SPECIES = "Species"; // role: group

// Data: replace this block with your own records, one object per row
function makeLcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const nextRandom = makeLcg(42);
function randNormal(mean, std) {
  const u1 = Math.max(nextRandom(), 1e-9);
  const u2 = nextRandom();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
}
const profiles = [
  { name: "Setosa", means: [5.0, 3.4, 1.5, 0.25], stds: [0.35, 0.38, 0.17, 0.1] },
  { name: "Versicolor", means: [5.9, 2.77, 4.26, 1.33], stds: [0.51, 0.31, 0.47, 0.2] },
  { name: "Virginica", means: [6.59, 2.97, 5.55, 2.03], stds: [0.64, 0.32, 0.55, 0.27] },
];
const data = profiles.flatMap((sp) =>
  Array.from({ length: 40 }, () => ({
    [SPECIES]: sp.name,
    ...Object.fromEntries(VARIABLES.map((name, v) => [name, Math.max(0.05, randNormal(sp.means[v], sp.stds[v]))])),
  })),
);

// Plot: reads only data and the constants above
const isNum = (v) => typeof v === "number" && Number.isFinite(v);
const groups = [...new Set(data.map((d) => d[SPECIES]))];
const variables = VARIABLES;
const axisNames = VARIABLES;

// Shared axis ranges per variable, padded, so columns/rows align across cells.
const varMin = variables.map((name) => Math.min(...data.map((d) => d[name]).filter(isNum)));
const varMax = variables.map((name) => Math.max(...data.map((d) => d[name]).filter(isNum)));
// Round outward to a 1-2-5 tick step so edge labels read as round values; a
// variable that is non-negative everywhere never gets a range below zero.
function niceStep(span) {
  const raw = span / 4;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const m = raw / mag;
  return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : 10) * mag;
}
const varStep = variables.map((_, v) => niceStep(varMax[v] - varMin[v]));
const varRange = variables.map((_, v) => {
  const lo = Math.floor(varMin[v] / varStep[v]) * varStep[v];
  const hi = Math.ceil(varMax[v] / varStep[v]) * varStep[v];
  return [varMin[v] >= 0 ? Math.max(0, lo) : lo, hi];
});
const tickDigits = varStep.map((s) => Math.max(0, -Math.floor(Math.log10(s) + 1e-9)));

// --- Layout: N x N grid of value-axis cartesians -----------------------------
const N = variables.length;
const outerLeft = 8.5;
const outerRight = 2.5;
const outerTop = 13;
const outerBottom = 9;
const gap = 2.8;
const cellW = (100 - outerLeft - outerRight - gap * (N - 1)) / N;
const cellH = (100 - outerTop - outerBottom - gap * (N - 1)) / N;

const grids = [];
const xAxes = [];
const yAxes = [];
const series = [];

const histBins = 10;

for (let row = 0; row < N; row++) {
  for (let col = 0; col < N; col++) {
    const idx = row * N + col;
    const left = outerLeft + col * (cellW + gap);
    const top = outerTop + row * (cellH + gap);
    grids.push({ left: `${left}%`, top: `${top}%`, width: `${cellW}%`, height: `${cellH}%` });

    const isBottomRow = row === N - 1;
    const isLeftCol = col === 0;

    xAxes.push({
      gridIndex: idx,
      type: "value",
      min: varRange[col][0],
      max: varRange[col][1],
      name: isBottomRow ? axisNames[col] : "",
      nameLocation: "middle",
      nameGap: 30,
      nameTextStyle: { color: t.ink, fontSize: 14 },
      interval: varStep[col],
      axisLabel: {
        show: isBottomRow,
        color: t.inkSoft,
        fontSize: 13,
        formatter: (val) => val.toFixed(tickDigits[col]),
        showMinLabel: true,
        showMaxLabel: true,
      },
      axisTick: { show: false },
      axisLine: { show: isBottomRow, onZero: false, lineStyle: { color: t.inkSoft } },
      splitLine: { show: true, lineStyle: { color: t.grid } },
    });

    if (row === col) {
      // Diagonal: histogram of this variable across all species.
      const [lo, hi] = varRange[col];
      const binWidth = (hi - lo) / histBins;
      // Per-species counts stacked in the legend colors, shared bins.
      const counts = groups.map(() => new Array(histBins).fill(0));
      data.filter((d) => isNum(d[variables[col]])).forEach((d) => {
        const bin = Math.min(histBins - 1, Math.floor((d[variables[col]] - lo) / binWidth));
        counts[groups.indexOf(d[SPECIES])][bin] += 1;
      });
      const maxCount = Math.max(...counts[0].map((_, b) => counts.reduce((sum, c) => sum + c[b], 0)));

      yAxes.push({
        gridIndex: idx,
        type: "value",
        min: 0,
        max: maxCount * 1.1,
        name: "",
        axisLabel: { show: false },
        axisTick: { show: false },
        axisLine: { show: false },
        splitLine: { show: false },
      });

      groups.forEach((group, groupIndex) => {
        series.push({
          name: group,
          // custom rects: a bar series would pad the value axis and shift the cell off its column
          type: "custom",
          xAxisIndex: idx,
          yAxisIndex: idx,
          data: counts[groupIndex].map((c, b) => [
            lo + b * binWidth,
            lo + (b + 1) * binWidth,
            counts.slice(0, groupIndex).reduce((sum, cs) => sum + cs[b], 0),
            counts.slice(0, groupIndex + 1).reduce((sum, cs) => sum + cs[b], 0),
          ]),
          renderItem: (params, api) => {
            const [x0, y0] = api.coord([api.value(0), api.value(2)]);
            const [x1, y1] = api.coord([api.value(1), api.value(3)]);
            const gapPx = 3;
            return {
              type: "rect",
              shape: { x: x0 + gapPx / 2, y: y1, width: Math.max(1, x1 - x0 - gapPx), height: y0 - y1 },
              style: api.style(),
            };
          },
          itemStyle: { color: t.palette[groupIndex], opacity: 0.85 },
          silent: true,
        });
      });
    } else {
      yAxes.push({
        gridIndex: idx,
        type: "value",
        min: varRange[row][0],
        max: varRange[row][1],
        name: isLeftCol ? axisNames[row] : "",
        nameLocation: "middle",
        nameGap: 50,
        nameTextStyle: { color: t.ink, fontSize: 14 },
        interval: varStep[row],
        axisLabel: {
          show: isLeftCol,
          color: t.inkSoft,
          fontSize: 13,
          formatter: (val) => val.toFixed(tickDigits[row]),
          showMinLabel: true,
          showMaxLabel: true,
        },
        axisTick: { show: false },
        axisLine: { show: isLeftCol, onZero: false, lineStyle: { color: t.inkSoft } },
        splitLine: { show: true, lineStyle: { color: t.grid } },
      });

      groups.forEach((group, groupIndex) => {
        const cellPoints = data
          .filter((d) => d[SPECIES] === group && isNum(d[variables[col]]) && isNum(d[variables[row]]))
          .map((d) => [d[variables[col]], d[variables[row]]]);
        series.push({
          name: group,
          type: "scatter",
          xAxisIndex: idx,
          yAxisIndex: idx,
          data: cellPoints,
          symbolSize: 6,
          itemStyle: { color: t.palette[groupIndex], opacity: 0.6 },
        });
      });
    }
  }
}

// --- Init + Option ------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "scatter-matrix · javascript · echarts · anyplot.ai",
    left: "center",
    top: "1.5%",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: groups,
    top: "7.5%",
    left: "center",
    itemWidth: 14,
    itemHeight: 14,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  grid: grids,
  xAxis: xAxes,
  yAxis: yAxes,
  series,
});
