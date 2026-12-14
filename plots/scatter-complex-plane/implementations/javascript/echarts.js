// anyplot.ai
// scatter-complex-plane: Complex Plane Visualization (Argand Diagram)
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REAL = "Real"; // role: real
const IMAG = "Imaginary"; // role: imaginary
const KIND = "Kind"; // role: label

const ROOTS = "Roots of unity";
const ARBITRARY = "Arbitrary points";

// Data
// 4th roots of unity (z^4 = 1, spaced 90° apart on |z| = 1) and a few arbitrary complex numbers
const data = [
  { [REAL]: 1, [IMAG]: 0, [KIND]: ROOTS },
  { [REAL]: 0, [IMAG]: 1, [KIND]: ROOTS },
  { [REAL]: -1, [IMAG]: 0, [KIND]: ROOTS },
  { [REAL]: 0, [IMAG]: -1, [KIND]: ROOTS },
  { [REAL]: 1.8, [IMAG]: 1.2, [KIND]: ARBITRARY },
  { [REAL]: -1.5, [IMAG]: 0.9, [KIND]: ARBITRARY },
  { [REAL]: 0.7, [IMAG]: -1.9, [KIND]: ARBITRARY },
  { [REAL]: -0.9, [IMAG]: -2.2, [KIND]: ARBITRARY },
  { [REAL]: 2.1, [IMAG]: -0.4, [KIND]: ARBITRARY },
];

// Plot
const kinds = [...new Set(data.map((d) => d[KIND]))];
const rowsOf = (kind) => data.filter((d) => d[KIND] === kind);
// Equal square limits (x and y share them) that hold every point, in whole steps, so the ticks include 0
const lim = Math.ceil(Math.max(...data.map((d) => Math.max(Math.abs(d[REAL]), Math.abs(d[IMAG])))) );

function fmtNum(n) {
  return Number.isInteger(n) ? String(n) : n.toFixed(1);
}

function formatComplex(re, im) {
  const sign = im < 0 ? "−" : "+";
  return `${fmtNum(re)}${sign}${fmtNum(Math.abs(im))}i`;
}

function toVectorData(points) {
  return points.map((p) => ({
    coords: [
      [0, 0],
      [p[REAL], p[IMAG]],
    ],
  }));
}

function toPointData(points) {
  return points.map((p) => {
    // Points sitting exactly on the imaginary axis (re === 0) would have their
    // label centered at x=0, so the vertical axis line cuts through the text;
    // nudge those labels sideways and left-align them clear of the line.
    const onImaginaryAxis = p[REAL] === 0;
    return {
      value: [p[REAL], p[IMAG]],
      label: {
        show: true,
        position: p[IMAG] >= 0 ? "top" : "bottom",
        align: onImaginaryAxis ? "left" : "center",
        offset: onImaginaryAxis ? [10, 0] : [0, 0],
        formatter: () => formatComplex(p[REAL], p[IMAG]),
        color: t.ink,
        fontSize: 15,
        fontWeight: 500,
      },
    };
  });
}

// Unit circle reference (dashed), 144 segments
const circlePoints = Array.from({ length: 145 }, (_, i) => {
  const theta = (i / 144) * 2 * Math.PI;
  return [Math.cos(theta), Math.sin(theta)];
});

// --- Series -------------------------------------------------------------
const unitCircle = {
  type: "line",
  data: circlePoints,
  showSymbol: false,
  smooth: true,
  lineStyle: { type: "dashed", width: 1.5, color: t.inkSoft, opacity: 0.55 },
  silent: true,
  z: 1,
};

const unitCircleLabel = {
  type: "scatter",
  data: [[Math.cos(Math.PI / 4) * 1.1, Math.sin(Math.PI / 4) * 1.1]],
  symbolSize: 0,
  silent: true,
  label: {
    show: true,
    formatter: "|z| = 1",
    color: t.inkSoft,
    fontSize: 14,
    position: "top",
  },
  z: 1,
};

const rootsVectors = {
  name: kinds[0],
  type: "lines",
  coordinateSystem: "cartesian2d",
  data: toVectorData(rowsOf(kinds[0])),
  lineStyle: { color: t.palette[0], width: 2.5, opacity: 0.85 },
  symbol: ["none", "arrow"],
  symbolSize: [0, 12],
  silent: true,
  z: 3,
};

const arbitraryVectors = {
  name: kinds[1],
  type: "lines",
  coordinateSystem: "cartesian2d",
  data: toVectorData(rowsOf(kinds[1])),
  lineStyle: { color: t.palette[1], width: 2.5, opacity: 0.85 },
  symbol: ["none", "arrow"],
  symbolSize: [0, 12],
  silent: true,
  z: 3,
};

const rootsMarkers = {
  name: kinds[0],
  type: "scatter",
  data: toPointData(rowsOf(kinds[0])),
  symbol: "circle",
  symbolSize: 20,
  itemStyle: { color: t.palette[0], borderColor: t.pageBg, borderWidth: 2 },
  z: 5,
};

const arbitraryMarkers = {
  name: kinds[1],
  type: "scatter",
  data: toPointData(rowsOf(kinds[1])),
  symbol: "diamond",
  symbolSize: 22,
  itemStyle: { color: t.palette[1], borderColor: t.pageBg, borderWidth: 2 },
  z: 5,
};

// --- Chart --------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "scatter-complex-plane · javascript · echarts · anyplot.ai",
    subtext: "4th Roots of Unity and Arbitrary Points in the Argand Plane",
    left: "center",
    top: 24,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "500" },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  legend: {
    top: 96,
    left: "center",
    orient: "horizontal",
    textStyle: { color: t.ink, fontSize: 15 },
    itemGap: 28,
    itemWidth: 26,
    itemHeight: 14,
    data: [
      { name: kinds[0], icon: "circle" },
      { name: kinds[1], icon: "diamond" },
    ],
  },
  grid: { left: 130, right: 90, top: 160, bottom: 60 },
  xAxis: {
    type: "value",
    min: -lim,
    max: lim,
    interval: 1,
    name: REAL + " (Re)",
    nameLocation: "end",
    nameGap: 16,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { onZero: true, lineStyle: { color: t.inkSoft, width: 1.5 } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    min: -lim,
    max: lim,
    interval: 1,
    name: IMAG + " (Im)",
    nameLocation: "end",
    nameGap: 16,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { onZero: true, lineStyle: { color: t.inkSoft, width: 1.5 } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (params) => {
      if (params.seriesType !== "scatter") return "";
      const [re, im] = params.value;
      const r = Math.hypot(re, im);
      const thetaDeg = (Math.atan2(im, re) * 180) / Math.PI;
      return `<b>${params.seriesName}</b><br/>${formatComplex(re, im)}<br/>r = ${r.toFixed(2)}, θ = ${thetaDeg.toFixed(1)}°`;
    },
  },
  series: [
    unitCircle,
    unitCircleLabel,
    rootsVectors,
    arbitraryVectors,
    rootsMarkers,
    arbitraryMarkers,
  ],
});
