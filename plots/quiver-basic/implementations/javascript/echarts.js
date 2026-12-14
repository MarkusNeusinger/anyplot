// anyplot.ai
// quiver-basic: Basic Quiver Plot
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-24
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const W1 = "Weight w1"; // role: x
const W2 = "Weight w2"; // role: y
const U = "Step in w1"; // role: u
const V = "Step in w2"; // role: v

// Data: negative-gradient field over an elliptic loss bowl; replace with your own records
// Steepest-descent direction at each grid point of the toy loss
// L(w1, w2) = 0.25/2 * (w1 - 3)^2 + 0.5/2 * (w2 - 1)^2.
const data = Array.from({ length: 13 }, (_, i) => i - 3).flatMap((w1) =>
  Array.from({ length: 11 }, (_, j) => j - 5).map((w2) => ({
    [W1]: w1,
    [W2]: w2,
    [U]: -0.25 * (w1 - 3),
    [V]: -0.5 * (w2 - 1),
  })),
);

// Plot: reads only data and the constants above
const GRADIENT = "Gradient magnitude";
const magnitudes = data.map((d) => Math.hypot(d[U], d[V]));
const maxMagnitude = Math.max(...magnitudes.filter((v) => Number.isFinite(v)));
const arrows = data.map((d, i) => [d[W1], d[W2], d[U], d[V], magnitudes[i]]);
const xs = data.map((d) => d[W1]);
const ys = data.map((d) => d[W2]);
// Arrow length: the longest arrow spans about 1.5 grid cells
const ARROW_SCALE = 1.5 / maxMagnitude;

// Imprint sequential ramp (marks stops), sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

// --- Render one arrow (shaft + arrowhead); a dot marks zero-gradient points -
function renderArrow(_params, api) {
  const w1 = api.value(0);
  const w2 = api.value(1);
  const u = api.value(2);
  const v = api.value(3);
  const color = api.visual("color");

  const start = api.coord([w1, w2]);
  const end = api.coord([w1 + u * ARROW_SCALE, w2 + v * ARROW_SCALE]);
  const dx = end[0] - start[0];
  const dy = end[1] - start[1];
  const length = Math.hypot(dx, dy);

  if (length < 3) {
    return {
      type: "circle",
      shape: { cx: start[0], cy: start[1], r: 4 },
      style: { fill: color },
    };
  }

  const angle = Math.atan2(dy, dx);
  const headLength = Math.min(11, length * 0.4);
  const headAngle = Math.PI / 7;
  const left = [
    end[0] - headLength * Math.cos(angle - headAngle),
    end[1] - headLength * Math.sin(angle - headAngle),
  ];
  const right = [
    end[0] - headLength * Math.cos(angle + headAngle),
    end[1] - headLength * Math.sin(angle + headAngle),
  ];

  return {
    type: "group",
    children: [
      {
        type: "line",
        shape: { x1: start[0], y1: start[1], x2: end[0], y2: end[1] },
        style: { stroke: color, lineWidth: 2.5 },
      },
      {
        type: "polygon",
        shape: { points: [end, left, right] },
        style: { fill: color },
      },
    ],
  };
}

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "quiver-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 90, right: 190, top: 100, bottom: 90 },
  xAxis: {
    type: "value",
    name: W1,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.min(...xs) - 1,
    max: Math.max(...xs) + 1,
    interval: 2,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: W2,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.min(...ys) - 1,
    max: Math.max(...ys) + 1,
    interval: 2,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  visualMap: {
    type: "continuous",
    dimension: 4,
    seriesIndex: 0,
    min: 0,
    max: maxMagnitude,
    right: 30,
    top: "middle",
    itemWidth: 18,
    itemHeight: 280,
    text: [GRADIENT + " (high)", "low"],
    textStyle: { color: t.inkSoft, fontSize: 14 },
    inRange: { color: ramp },
  },
  series: [
    {
      type: "custom",
      renderItem: renderArrow,
      data: arrows,
      encode: { x: 0, y: 1 },
    },
  ],
});
