// anyplot.ai
// scatter-matrix: Scatter Plot Matrix
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-30
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const VARIABLES = ["Bean Length (mm)", "Bean Width (mm)", "Bean Weight (mg)", "Moisture (%)"]; // role: variable_
const SPECIES = "Processing"; // role: group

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
// Length, width and weight share one size factor per bean, so they grow together.
const profiles = [
  { name: "Washed", means: [9.4, 6.5, 150, 10.9], stds: [0.6, 0.35, 26, 0.4] },
  { name: "Honey", means: [10.3, 6.9, 175, 11.5], stds: [0.6, 0.35, 26, 0.4] },
  { name: "Natural", means: [11.0, 7.2, 195, 11.9], stds: [0.6, 0.35, 26, 0.4] },
];
const limits = [[8, 12.6], [5.7, 8], [90, 250], [10, 12.6]];
const data = profiles.flatMap((sp) =>
  Array.from({ length: 50 }, () => {
    let size, values;
    do {
      size = randNormal(0, 1);
      values = sp.means.map((mean, v) => {
      const shared = v < 3 ? 0.85 * size + 0.53 * randNormal(0, 1) : randNormal(0, 1);
        return mean + sp.stds[v] * shared;
      });
    } while (values.some((x, v) => x < limits[v][0] || x > limits[v][1]));
    return { [SPECIES]: sp.name, ...Object.fromEntries(VARIABLES.map((name, v) => [name, values[v]])) };
  }),
);

// Plot: reads only data and the constants above
const isNum = (v) => typeof v === "number" && Number.isFinite(v);
const groups = [...new Set(data.map((d) => d[SPECIES]))];
const variables = VARIABLES;
const axisNames = VARIABLES;

// Shared axis ranges per variable on round tick values, so columns/rows align across cells.
const varMin = variables.map((name) => Math.min(...data.map((d) => d[name]).filter(isNum)));
const varMax = variables.map((name) => Math.max(...data.map((d) => d[name]).filter(isNum)));
const niceStep = (raw) => {
  const mag = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= raw);
};
const varStep = variables.map((_, v) => niceStep((varMax[v] - varMin[v]) / 3));
const varRange = variables.map((_, v) => {
  const step = varStep[v];
  let lo = Math.floor(varMin[v] / step) * step;
  const half = step / 2;
  return [lo, Math.ceil(varMax[v] / half) * half];
});
const hasMaxTick = variables.map((_, v) => Math.abs(varRange[v][1] / varStep[v] - Math.round(varRange[v][1] / varStep[v])) < 1e-9);
const fmtTick = (val) => String(Math.round(val * 100) / 100);

// --- Layout: N x N grid of value-axis cartesians -----------------------------
const N = variables.length;
const outerLeft = 8.5;
const outerRight = 2.5;
const outerTop = 13;
const outerBottom = 9;
const gap = 2.8;
const cellW = (100 - outerLeft - outerRight - gap * (N - 1)) / N;
const cellH = (100 - outerTop - outerBottom - gap * (N - 1)) / N;
const cellWpx = (size.width * cellW) / 100;

const grids = [];
const xAxes = [];
const yAxes = [];
const series = [];
let scaleAxis = null;

const histBins = 9;
const barWidth = Math.max(2, (cellWpx / histBins) * 0.78);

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
      interval: varStep[col],
      name: isBottomRow ? axisNames[col] : "",
      nameLocation: "middle",
      nameGap: 30,
      nameTextStyle: { color: t.ink, fontSize: 14 },
      axisLabel: {
        show: isBottomRow,
        color: t.inkSoft,
        fontSize: 13,
        formatter: fmtTick,
        showMaxLabel: hasMaxTick[col],
      },
      axisTick: { show: false },
      axisLine: { show: isBottomRow, onZero: false, lineStyle: { color: t.inkSoft } },
      splitLine: { show: true, lineStyle: { color: t.grid } },
    });

    if (row === col) {
      // Diagonal: histogram of this variable across all species.
      const [lo, hi] = varRange[col];
      const binWidth = (hi - lo) / histBins;
      const counts = new Array(histBins).fill(0);
      data.filter((d) => isNum(d[variables[col]])).forEach((d) => {
        const bin = Math.min(histBins - 1, Math.floor((d[variables[col]] - lo) / binWidth));
        counts[bin] += 1;
      });
      const maxCount = Math.max(...counts);
      const barData = counts.map((c, b) => [lo + (b + 0.5) * binWidth, c]);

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

      if (row === 0) {
        // The top row's left edge carries the variable's own scale, not the counts.
        scaleAxis = {
          gridIndex: idx,
          type: "value",
          position: "left",
          min: varRange[0][0],
          max: varRange[0][1],
          interval: varStep[0],
          name: axisNames[0],
          nameLocation: "middle",
          nameGap: 52,
          nameTextStyle: { color: t.ink, fontSize: 14 },
          axisLabel: { show: true, color: t.inkSoft, fontSize: 13, formatter: fmtTick, showMaxLabel: hasMaxTick[0] },
          axisTick: { show: false },
          axisLine: { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
          splitLine: { show: false },
        };
      }

      series.push({
        type: "bar",
        xAxisIndex: idx,
        yAxisIndex: idx,
        data: barData,
        barWidth,
        itemStyle: { color: t.inkSoft, opacity: 0.5 },
        silent: true,
      });
    } else {
      yAxes.push({
        gridIndex: idx,
        type: "value",
        min: varRange[row][0],
        max: varRange[row][1],
        interval: varStep[row],
        name: isLeftCol ? axisNames[row] : "",
        nameLocation: "middle",
        nameGap: 52,
        nameTextStyle: { color: t.ink, fontSize: 14 },
        axisLabel: {
          show: isLeftCol,
          color: t.inkSoft,
          fontSize: 13,
          formatter: fmtTick,
          showMaxLabel: hasMaxTick[row],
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

yAxes.push(scaleAxis); // appended last so the cell axes keep index = cell index

// --- Init + Option ------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Coffee Beans · scatter-matrix · javascript · echarts · anyplot.ai",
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
