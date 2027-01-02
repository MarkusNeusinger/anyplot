// anyplot.ai
// quiver-basic: Basic Quiver Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const W1 = "Weight w1"; // role: x
const W2 = "Weight w2"; // role: y
const DW1 = "Step in w1"; // role: u
const DW2 = "Step in w2"; // role: v

// Data: negative-gradient field over an elliptic loss bowl.
// Steepest-descent direction at each grid point of a toy 2-parameter loss
// surface L(w1, w2) = A/2 * (w1 - MIN_W1)^2 + B/2 * (w2 - MIN_W2)^2.
const A = 0.25;
const B = 0.5;
const MIN_W1 = 3;
const MIN_W2 = 1;

const data = Array.from({ length: 13 * 11 }, (_, k) => {
  const w1 = -3 + Math.floor(k / 11);
  const w2 = -5 + (k % 11);
  return {
    [W1]: w1,
    [W2]: w2,
    [DW1]: -A * (w1 - MIN_W1),
    [DW2]: -B * (w2 - MIN_W2),
  };
});

// Plot: reads only data and the constants above
const MAGNITUDE = "Gradient magnitude";
const magnitudes = data.map((d) => Math.hypot(d[DW1], d[DW2]));
const maxMagnitude = Math.max(...magnitudes);
// One scale for the whole field: the longest arrow spans about 0.94 data units
const arrowScale = 0.94 / maxMagnitude;
const xs = data.map((d) => d[W1]);
const ys = data.map((d) => d[W2]);
const xMin = Math.floor(Math.min(...xs)) - 1;
const xMax = Math.ceil(Math.max(...xs)) + 1;
const yMin = Math.floor(Math.min(...ys)) - 1;
const yMax = Math.ceil(Math.max(...ys)) + 1;

// Equal scale on both axes: one data unit is 75 CSS px (150 px in the 2x PNG) in x and y,
// so the plot area is sized from the axis ranges and centered on the square canvas
const UNIT = 75;
const { width: canvasW } = window.ANYPLOT_SIZE;
const gridW = (xMax - xMin) * UNIT;
const gridH = (yMax - yMin) * UNIT;
const gridLeft = Math.round((canvasW - gridW) / 2) + 15;
const gridTop = 90;

// Imprint ramp stops -> 256 evenly spaced colors (visualMap takes even steps only)
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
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
  const end = api.coord([w1 + u * arrowScale, w2 + v * arrowScale]);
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
  // Head of at least 7 CSS px (14 px in the PNG) where the arrow allows it, never longer than the arrow
  const headLength = Math.min(11, length);
  const headAngle = Math.PI / 6;
  const ux = dx / length;
  const uy = dy / length;
  const baseInset = headLength * 0.8;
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
        shape: { x1: start[0], y1: start[1], x2: end[0] - ux * baseInset, y2: end[1] - uy * baseInset },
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
  grid: { left: gridLeft, width: gridW, top: gridTop, height: gridH },
  xAxis: {
    type: "value",
    name: W1,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: xMin,
    max: xMax,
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
    min: yMin,
    max: yMax,
    interval: 2,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      `${W1}: ${p.value[0]}<br>${W2}: ${p.value[1]}<br>${DW1}: ${p.value[2].toFixed(2)}<br>${DW2}: ${p.value[3].toFixed(2)}<br>${MAGNITUDE}: ${p.value[4].toFixed(2)}`,
  },
  visualMap: {
    type: "continuous",
    dimension: 4,
    seriesIndex: 0,
    min: 0,
    max: maxMagnitude,
    orient: "horizontal",
    left: "center",
    bottom: 60,
    itemWidth: 18,
    itemHeight: 400,
    text: [maxMagnitude.toFixed(1), "0.0"],
    textStyle: { color: t.inkSoft, fontSize: 14 },
    inRange: { color: ramp },
  },
  series: [
    {
      type: "custom",
      renderItem: renderArrow,
      data: data.map((d, i) => [d[W1], d[W2], d[DW1], d[DW2], magnitudes[i]]),
      encode: { x: 0, y: 1 },
    },
  ],
  graphic: [
    {
      type: "text",
      left: "center",
      bottom: 60 + 18 + 30,
      style: { text: MAGNITUDE, fill: t.ink, font: "16px sans-serif", textAlign: "center" },
    },
  ],
});
