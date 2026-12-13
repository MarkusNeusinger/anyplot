// anyplot.ai
// nyquist-basic: Nyquist Plot for Control Systems
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (rad/s)"; // role: frequency
const REAL = "Real"; // role: real
const IMAGINARY = "Imaginary"; // role: imaginary

// Constants
const CRITICAL_POINT = -1; // real-axis position of the critical point (-1, 0)
const MARK_FREQUENCIES = [0.3, 0.5, 1.0, 2.0, 5.0]; // rad/s to label
const LABEL_POSITIONS = ["right", "right", "right", "top", "bottom"]; // one per marked frequency
const ARROW_SHARES = [0.4, 0.4625, 0.545]; // where along the sweep the arrows sit

// Data: open-loop response G(jw) = 1 / (jw (jw + 1) (jw + 2)), 500 log-spaced points
// Re = -3w^2 / |D|^2, Im = -(2w - w^3) / |D|^2 with |D|^2 = (3w^2)^2 + (2w - w^3)^2
const data = Array.from({ length: 500 }, (_, i) => {
  const w = Math.pow(10, -2 + (4 * i) / 499);
  const denom = Math.pow(3 * w * w, 2) + Math.pow(2 * w - w * w * w, 2);
  return { [FREQUENCY]: w, [REAL]: (-3 * w * w) / denom, [IMAGINARY]: -(2 * w - w * w * w) / denom };
});

// Plot: reads only data and the constants above
const curveData = data.map((d) => [d[REAL], d[IMAGINARY]]);
const radius = Math.abs(CRITICAL_POINT);
const unitCircle = Array.from({ length: 101 }, (_, i) => [
  radius * Math.cos((i / 100) * 2 * Math.PI),
  radius * Math.sin((i / 100) * 2 * Math.PI),
]);

const nearestIndex = (w) => data.reduce((best, d, i) => (Math.abs(d[FREQUENCY] - w) < Math.abs(data[best][FREQUENCY] - w) ? i : best), 0);
const markIdx = MARK_FREQUENCIES.map(nearestIndex);
const arrowIdx = ARROW_SHARES.map((s) => Math.round(s * (data.length - 1)));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "nyquist-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },

  legend: {
    data: ["Nyquist Curve", { name: "Unit Circle", icon: "rect" }],
    top: 60,
    left: "center",
    textStyle: { color: t.ink, fontSize: 14 },
    itemWidth: 22,
    itemHeight: 3,
  },

  grid: { left: 130, right: 80, top: 110, bottom: 110 },

  xAxis: {
    type: "value",
    name: REAL,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16, fontWeight: "bold" },
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
    min: CRITICAL_POINT * 2,
    max: -CRITICAL_POINT * 1.5,
  },

  yAxis: {
    type: "value",
    name: IMAGINARY,
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 16, fontWeight: "bold" },
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
    min: CRITICAL_POINT * 1.75,
    max: -CRITICAL_POINT * 1.75,
  },

  tooltip: {
    trigger: "item",
    formatter: (params) => {
      if (params.seriesName === "Nyquist Curve") {
        return `Re: ${params.data[0].toFixed(4)}<br/>Im: ${params.data[1].toFixed(4)}`;
      }
      return "";
    },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 13 },
  },

  series: [
    // Main Nyquist curve
    {
      name: "Nyquist Curve",
      type: "line",
      data: curveData,
      smooth: false,
      symbol: "none",
      lineStyle: { color: t.palette[0], width: 2.5 },
      emphasis: { disabled: true },
    },

    // Unit circle reference
    {
      name: "Unit Circle",
      type: "line",
      data: unitCircle,
      smooth: false,
      symbol: "none",
      itemStyle: { color: t.inkSoft },
      lineStyle: { color: t.inkSoft, width: 1.5, type: "dashed", opacity: 0.55 },
      emphasis: { disabled: true },
    },

    // Critical point (-1, 0) — red diamond marker with label
    {
      name: "Critical Point",
      type: "scatter",
      data: [[CRITICAL_POINT, 0]],
      symbol: "diamond",
      symbolSize: 18,
      itemStyle: { color: t.palette[4], borderColor: t.palette[4], borderWidth: 2 },
      label: {
        show: true,
        formatter: `(${CRITICAL_POINT}, 0)`,
        position: "right",
        color: t.ink,
        fontSize: 14,
        fontWeight: "bold",
        offset: [8, 0],
      },
      emphasis: { disabled: true },
    },

    // Frequency annotation markers with labels
    {
      name: "Frequency Markers",
      type: "scatter",
      data: markIdx.map((idx, i) => ({
        value: curveData[idx],
        label: { position: LABEL_POSITIONS[i], offset: LABEL_POSITIONS[i] === "right" ? [6, 0] : [0, LABEL_POSITIONS[i] === "top" ? -4 : 4] },
      })),
      symbol: "circle",
      symbolSize: 13,
      itemStyle: { color: t.palette[2], borderColor: t.ink, borderWidth: 2 },
      label: {
        show: true,
        formatter: (params) => `${MARK_FREQUENCIES[params.dataIndex]} rad/s`,
        color: t.inkSoft,
        fontSize: 12,
      },
      emphasis: { disabled: true },
    },

    // Direction arrows showing increasing frequency
    {
      name: "Direction",
      type: "scatter",
      data: arrowIdx.map((idx) => curveData[idx]),
      symbol: "arrow",
      symbolSize: 13,
      symbolRotate: (value, params) => {
        const idx = arrowIdx[params.dataIndex];
        const a = curveData[Math.max(idx - 2, 0)];
        const b = curveData[Math.min(idx + 2, data.length - 1)];
        return (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180) / Math.PI - 90; // the arrow symbol points up
      },
      itemStyle: { color: t.palette[0], opacity: 0.9 },
      emphasis: { disabled: true },
    },
  ],
});
