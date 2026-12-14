// anyplot.ai
// scatter-constellation-diagram: Digital Modulation Constellation Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const I = "In-Phase (I)"; // role: i
const Q = "Quadrature (Q)"; // role: q
const IDEAL_I = "Ideal in-phase"; // role: ideal_i
const IDEAL_Q = "Ideal quadrature"; // role: ideal_q
const SYMBOL_INDEX = "Symbol index"; // role: symbol_index

// Data: replace this block with your own records, one object per received symbol
// (16-QAM, 32 symbols per ideal point, AWGN with sigma 0.12)
const data = (() => {
  const rows = [];
  // Seeded LCG and Box-Muller: reproducible Gaussian noise without Math.random()
  let s = 42;
  const rng = () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
  const gaussian = (sigma) =>
    sigma * Math.sqrt(-2 * Math.log(rng() + 1e-10)) * Math.cos(2 * Math.PI * rng());
  const levels = [-3, -1, 1, 3];
  let index = 0;
  for (const q0 of levels) {
    for (const i0 of levels) {
      for (let k = 0; k < 32; k++) {
        const ni = gaussian(0.12);
        const nq = gaussian(0.12);
        rows.push({
          [I]: i0 + ni,
          [Q]: q0 + nq,
          [IDEAL_I]: i0,
          [IDEAL_Q]: q0,
          [SYMBOL_INDEX]: index,
        });
      }
      index++;
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const received = data.filter((d) => d[I] != null && d[Q] != null);

// Ideal constellation: the distinct (ideal I, ideal Q) pairs in order of appearance
const idealPoints = [
  ...new Map(data.map((d) => [`${d[IDEAL_I]},${d[IDEAL_Q]}`, [d[IDEAL_I], d[IDEAL_Q]]])).values(),
];

// EVM = sqrt(mean error power / mean ideal symbol power) x 100%
const meanSymbolPower = idealPoints.reduce((sum, [i0, q0]) => sum + i0 * i0 + q0 * q0, 0) / idealPoints.length;
const meanErrorPower =
  received.reduce((sum, d) => sum + (d[I] - d[IDEAL_I]) ** 2 + (d[Q] - d[IDEAL_Q]) ** 2, 0) / received.length;
const evm = (Math.sqrt(meanErrorPower / meanSymbolPower) * 100).toFixed(1);

// Decision boundaries: midpoints between adjacent ideal levels on each axis
const midpoints = (values) => {
  const sorted = [...new Set(values)].sort((a, b) => a - b);
  return sorted.slice(1).map((v, k) => (v + sorted[k]) / 2);
};
const boundaryLines = [
  ...midpoints(idealPoints.map((p) => p[0])).map((v) => ({ xAxis: v })),
  ...midpoints(idealPoints.map((p) => p[1])).map((v) => ({ yAxis: v })),
];

// Symmetric limits around the origin, 1.5x the outermost ideal level rounded up to a whole
// number, so the unit ticks land on the ideal levels, the boundaries and the origin
const limit = Math.ceil(Math.max(...idealPoints.flat().map(Math.abs)) * 1.5);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "scatter-constellation-diagram · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },

  legend: {
    data: ["Received Symbols", "Ideal Points"],
    top: 58,
    left: "center",
    orient: "horizontal",
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemGap: 32,
  },

  // Square grid: left+right = top+bottom = 200 → 1000×1000 CSS plot area
  // Equal I/Q range [-limit, limit] on a 1000×1000 area ensures equal aspect ratio
  grid: { left: 120, right: 80, top: 100, bottom: 100 },

  xAxis: {
    type: "value",
    name: I,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: -limit,
    max: limit,
    interval: 1,
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },

  yAxis: {
    type: "value",
    name: Q,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: -limit,
    max: limit,
    interval: 1,
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },

  series: [
    {
      name: "Received Symbols",
      type: "scatter",
      data: received.map((d) => [d[I], d[Q]]),
      symbolSize: 7,
      itemStyle: {
        color: t.palette[0],  // #009E73 brand green — always first series (Imprint palette)
        opacity: 0.55,
      },
      // Decision boundary grid overlaid on the received-symbols series
      markLine: {
        silent: true,
        symbol: "none",
        label: { show: false },
        lineStyle: { type: "dashed", color: t.grid, width: 1.5 },
        data: boundaryLines,
      },
    },
    {
      name: "Ideal Points",
      type: "scatter",
      data: idealPoints,
      symbol: "rect",
      symbolSize: [18, 18],
      // Hollow squares: the outline marks the ideal point, the received dots show through
      itemStyle: {
        color: "transparent",
        borderColor: t.palette[4],  // #AE3030 matte red — engineering convention for ideal I/Q reference points
        borderWidth: 3.5,
      },
    },
  ],

  // EVM annotation placed in the upper-right quadrant of the constellation
  graphic: [
    {
      type: "text",
      left: "72%",
      top: "11%",
      style: {
        text: `EVM = ${evm}%`,
        fill: t.ink,
        font: "bold 16px sans-serif",
      },
    },
  ],
});
