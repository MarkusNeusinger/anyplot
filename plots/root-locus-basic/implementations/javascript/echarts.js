// anyplot.ai
// root-locus-basic: Root Locus Plot for Control Systems
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REAL = "Real part"; // role: real
const IMAG = "Imaginary part"; // role: imaginary
const GAIN = "Gain K"; // role: gain
const BRANCH = "Branch"; // role: branch

// Constants: damping-ratio ray and natural-frequency circle of the reference grid
const ZETA = 0.5;
const WN = 2;

// Open-loop G(s) = K / [s(s+1)(s+3)], poles {0, -1, -3}, no zeros.
// Closed-loop poles solve s^3 + 4s^2 + 3s + K = 0; the breakaway sits at s = -0.4514.
const BREAKAWAY = -0.4514;
const SIG_C0 = -3.0972; // real root of the third branch where the complex pair appears
// K = |s| |s+1| |s+3| is the gain that puts a closed-loop pole at s = re + j*im
const row = (branch, re, im) => ({
  [REAL]: re,
  [IMAG]: im,
  [GAIN]: Math.hypot(re, im) * Math.hypot(re + 1, im) * Math.hypot(re + 3, im),
  [BRANCH]: branch,
});

// Data: replace this block with your own records, one object per row
const data = [
  // real-axis approach to the breakaway point
  ...Array.from({ length: 61 }, (_, i) => [
    row("A", BREAKAWAY * (i / 60), 0),
    row("B", -1 + (BREAKAWAY + 1) * (i / 60), 0),
    row("C", -3 + (SIG_C0 + 3) * (i / 60), 0),
  ]).flat(),
  // complex pair from Vieta: sigma = (-4 - sigC) / 2, omega^2 = 3 - sigma^2 - 2 * sigC * sigma
  ...Array.from({ length: 200 }, (_, j) => {
    const sigC = SIG_C0 + (-6 - SIG_C0) * ((j + 1) / 200);
    const sigma = (-4 - sigC) / 2;
    const omega = Math.sqrt(Math.max(0, 3 - sigma * sigma - 2 * sigC * sigma));
    return [row("A", sigma, omega), row("B", sigma, -omega), row("C", sigC, 0)];
  }).flat(),
];

// Plot: reads only data and the constants above
const branches = [...new Set(data.map((d) => d[BRANCH]))];
const paths = branches.map((b) => data.filter((d) => d[BRANCH] === b).map((d) => [d[REAL], d[IMAG]]));
const rows = branches.map((b) => data.filter((d) => d[BRANCH] === b));

// Equal axis scaling: the grid is square, so both axes span the same number of units
const yMax = Math.ceil(Math.max(...data.map((d) => Math.abs(d[IMAG]))));
const xMin = Math.floor(Math.min(...data.map((d) => d[REAL])));
const xMax = xMin + 2 * yMax;

// Open-loop poles are the rows with zero gain
const poles = data.filter((d) => d[GAIN] === 0).map((d) => [d[REAL], d[IMAG]]);

// Imaginary-axis crossings: where a branch changes sign in its real part
const crossings = [];
let crossGain = 0;
rows.forEach((r) => {
  for (let i = 1; i < r.length; i++) {
    if (r[i - 1][REAL] < 0 && r[i][REAL] >= 0) {
      const f = -r[i - 1][REAL] / (r[i][REAL] - r[i - 1][REAL]);
      crossings.push([0, r[i - 1][IMAG] + f * (r[i][IMAG] - r[i - 1][IMAG])]);
      crossGain = r[i - 1][GAIN] + f * (r[i][GAIN] - r[i - 1][GAIN]);
    }
  }
});
const crossName = `jω Crossings (K=${Math.round(crossGain)})`;

// Gain-direction arrows: symbolRotate is counter-clockwise from up, so atan2(-dx, dy)
const arrowSpots = [[0, 0.16], [1, 0.16], [0, 0.57], [1, 0.57], [2, 0.65]];
const gainArrows = arrowSpots.filter(([b]) => paths[b]).map(([b, frac]) => {
  const p = paths[b];
  const i = Math.max(1, Math.min(p.length - 2, Math.floor(p.length * frac)));
  const dx = p[i + 1][0] - p[i - 1][0];
  const dy = p[i + 1][1] - p[i - 1][1];
  return { value: p[i], symbolRotate: (Math.atan2(-dx, dy) * 180) / Math.PI };
});

// Constant damping-ratio rays leave the origin at angle acos(ZETA) from the negative real axis
const rayLen = yMax / Math.sqrt(1 - ZETA * ZETA);
const zetaRays = [1, -1].map((s) => [[0, 0], [-rayLen * ZETA, s * yMax]]);
const wnCircle = Array.from({ length: 361 }, (_, i) => [
  WN * Math.cos((i * Math.PI) / 180),
  WN * Math.sin((i * Math.PI) / 180),
]);

const refLine = (points, label) => ({
  type: "line",
  data: points,
  showSymbol: false,
  endLabel: { show: true, formatter: label, color: t.inkSoft, fontSize: 14, distance: 6 },
  lineStyle: { color: t.grid, width: 1.4, type: "dashed" },
  silent: true,
  legendHoverLink: false,
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "root-locus-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },

  legend: {
    bottom: 14,
    itemGap: 36,
    itemWidth: 34,
    itemHeight: 16,
    textStyle: { color: t.ink, fontSize: 16 },
    data: [
      { name: "Root Locus", icon: "path://M0,6 L34,6 L34,9 L0,9 Z", itemStyle: { color: t.palette[0] } },
      { name: "Open-Loop Poles" },
      { name: crossName },
    ],
  },

  // 1000 x 1000 px plot area inside the 1200 px mount, so both axes share one scale
  grid: { left: 120, right: 80, top: 80, bottom: 120 },

  xAxis: {
    type: "value",
    name: "Real Axis σ (s⁻¹)",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: xMin,
    max: xMax,
    interval: 1,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    axisTick: { show: true, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid, width: 1 } },
  },

  yAxis: {
    type: "value",
    name: "Imaginary Axis jω (rad/s)",
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: -yMax,
    max: yMax,
    interval: 1,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    axisTick: { show: true, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid, width: 1 } },
  },

  series: [
    ...zetaRays.map((r) => refLine(r, `ζ = ${ZETA}`)),
    refLine(wnCircle, `ωn = ${WN}`),
    ...paths.map((p) => ({
      name: "Root Locus",
      type: "line",
      data: p,
      showSymbol: false,
      lineStyle: { color: t.palette[0], width: 3 },
    })),
    {
      type: "scatter",
      data: gainArrows,
      symbol: "arrow",
      symbolSize: 16,
      itemStyle: { color: t.palette[0] },
      silent: true,
      legendHoverLink: false,
    },
    {
      name: "Open-Loop Poles",
      type: "scatter",
      data: poles,
      symbol: "path://M-4,-3 L-3,-4 L0,-1 L3,-4 L4,-3 L1,0 L4,3 L3,4 L0,1 L-3,4 L-4,3 L-1,0 Z",
      symbolSize: 22,
      itemStyle: { color: t.palette[4] },
    },
    {
      name: crossName,
      type: "scatter",
      data: crossings,
      symbol: "diamond",
      symbolSize: 24,
      itemStyle: { color: t.palette[1], borderColor: t.ink, borderWidth: 1.5 },
    },
  ],
});
