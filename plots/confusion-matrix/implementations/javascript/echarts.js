// anyplot.ai
// confusion-matrix: Confusion Matrix Heatmap
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-04

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TRUE_LABEL = "True Label"; // role: true_labels
const PRED_LABEL = "Predicted Label"; // role: predicted_labels

// Data: a pet-photo classifier on a 500-image held-out test set, one record per image
const classes = ["Cat", "Dog", "Bird", "Rabbit", "Fish"];
const cellCounts = [
  [104, 8, 4, 3, 1], // Cat
  [10, 112, 3, 4, 1], // Dog
  [5, 4, 76, 3, 2], // Bird
  [4, 5, 2, 57, 2], // Rabbit
  [2, 1, 3, 2, 82], // Fish
];
const data = classes.flatMap((trueClass, i) =>
  classes.flatMap((predClass, j) =>
    Array.from({ length: cellCounts[i][j] }, () => ({ [TRUE_LABEL]: trueClass, [PRED_LABEL]: predClass })),
  ),
);

// Plot: reads only data and the constants above
const trueClasses = [...new Set(data.map((d) => d[TRUE_LABEL]))];
const predClasses = [...new Set(data.map((d) => d[PRED_LABEL]))];
const cells = trueClasses.flatMap((tc) =>
  predClasses.map((pc) => ({
    tc,
    pc,
    n: data.filter((d) => d[TRUE_LABEL] === tc && d[PRED_LABEL] === pc).length,
  })),
);
const maxCount = Math.max(...cells.map((c) => c.n));

// Imprint sequential ramp (fields stops), sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

const heatmapData = cells.map((c) => {
  const rowTotal = cells.filter((r) => r.tc === c.tc).reduce((sum, r) => sum + r.n, 0);
  const pct = rowTotal ? (c.n / rowTotal) * 100 : 0;
  return {
    value: [predClasses.indexOf(c.pc), trueClasses.indexOf(c.tc), c.n],
    label: { formatter: `${c.n}\n${pct.toFixed(0)}%` },
    itemStyle: c.tc === c.pc ? { borderColor: t.ink, borderWidth: 3 } : { borderColor: t.pageBg, borderWidth: 2 },
  };
});

// --- Title (length-scaled fontsize) -----------------------------------------
const title = "Pet Photo Classifier · confusion-matrix · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
    subtext: "Cells show count and % of the true class (row-normalized)",
    subtextStyle: { color: t.inkSoft, fontSize: 18 },
    itemGap: 10,
  },
  grid: { left: 140, right: 60, top: 170, bottom: 200 },
  xAxis: {
    type: "category",
    data: predClasses,
    name: PRED_LABEL,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    position: "top",
    axisLabel: { color: t.inkSoft, fontSize: 16 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitArea: { show: false },
  },
  yAxis: {
    type: "category",
    data: trueClasses,
    inverse: true,
    name: TRUE_LABEL,
    nameLocation: "middle",
    nameGap: 90,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 16 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitArea: { show: false },
  },
  visualMap: {
    min: 0,
    max: maxCount,
    calculable: true,
    orient: "horizontal",
    left: "center",
    bottom: 70,
    itemHeight: 600,
    itemWidth: 24,
    inRange: { color: ramp },
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  series: [
    {
      type: "heatmap",
      data: heatmapData,
      label: {
        show: true,
        color: "#FFFDF6",
        textBorderColor: "#1A1A17",
        textBorderWidth: 3,
        fontSize: 15,
        fontWeight: 600,
        lineHeight: 20,
      },
      emphasis: {
        itemStyle: { shadowBlur: 0 },
      },
    },
  ],
});
