// anyplot.ai
// line-parametric: Parametric Curve Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CURVE = "Curve";  // curve name
const FORMULA = "Formula";  // curve formula
const T = "t";  // role: t
const X = "x(t)";  // role: x
const Y = "y(t)";  // role: y

// Data: replace this block with your own records, one object per row
// Lissajous figure x = sin(3t), y = sin(2t) on [0, 2π]; Archimedean spiral x = t·cos(t), y = t·sin(t) on [0, 4π]
const N_POINTS = 1200;
const curves = [
  { name: "Lissajous Figure", formula: "x = sin(3t)  y = sin(2t)", turns: 2, fx: (u) => Math.sin(3 * u), fy: (u) => Math.sin(2 * u) },
  { name: "Archimedean Spiral", formula: "x = t·cos(t)  y = t·sin(t)", turns: 4, fx: (u) => u * Math.cos(u), fy: (u) => u * Math.sin(u) },
];
const data = curves.flatMap((c) =>
  Array.from({ length: N_POINTS }, (_, i) => {
    const u = (i / (N_POINTS - 1)) * c.turns * Math.PI;
    return { [CURVE]: c.name, [FORMULA]: c.formula, [T]: u, [X]: c.fx(u), [Y]: c.fy(u) };
  })
);

// Plot: reads only data and the constants above
// Imprint sequential marks ramp, sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));
const fmtT = (v) => (Math.abs(v) < 1e-9 ? "0" : `${+(v / Math.PI).toFixed(2)}π`);

const groups = [...new Set(data.map((d) => d[CURVE]))].map((name) => {
  const rows = data.filter((d) => d[CURVE] === name && [d[T], d[X], d[Y]].every((v) => v != null && Number.isFinite(v)));
  const t0 = Math.min(...rows.map((d) => d[T]));
  const t1 = Math.max(...rows.map((d) => d[T]));
  return { name, rows, t0, t1, formula: rows[0]?.[FORMULA] ?? "" };
});

// Equal aspect: one square panel per curve, the same limit on both axes of a panel
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;
const GAP = 110, TOP = 135, BOTTOM = 75;
const side = Math.min((W - 150 - GAP * (groups.length - 1)) / groups.length, H - TOP - BOTTOM);
const left0 = Math.max(90, (W - (groups.length * side + GAP * (groups.length - 1))) / 2 + 20);
const limitOf = (rows) => {
  const m = Math.max(...rows.map((d) => Math.max(Math.abs(d[X]), Math.abs(d[Y]))));
  const step = 10 ** Math.floor(Math.log10(m) + 1e-6) / 5;
  let n = Math.ceil((m * 1.1) / step - 1e-9);
  while (![3, 4, 5].some((j) => n % j === 0)) n += 1;
  const k = [4, 5, 3].find((j) => n % j === 0);
  return { lim: +(n * step).toFixed(6), interval: +((n * step) / k).toFixed(6) };
};

const axisStyle = (name, gap, gridIndex, { lim, interval }) => ({
  gridIndex,
  type: "value",
  name,
  nameLocation: "center",
  nameGap: gap,
  nameTextStyle: { color: t.inkSoft, fontSize: 16 },
  min: -lim,
  interval,
  max: lim,
  axisLabel: { color: t.inkSoft, fontSize: 14 },
  axisLine: { show: true, lineStyle: { color: t.inkSoft } },
  axisTick: { show: false },
  splitLine: { lineStyle: { color: t.grid } },
});

const markerLabel = (text, position = "top") => ({
  show: true,
  formatter: text,
  position,
  distance: 10,
  color: t.ink,
  fontSize: 14,
  backgroundColor: t.elevatedBg,
  borderColor: t.grid,
  borderWidth: 1,
  borderRadius: 4,
  padding: [3, 7],
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: [
    {
      text: "line-parametric · javascript · echarts · anyplot.ai",
      left: "center",
      top: 14,
      textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
    },
    ...groups.map((g, k) => ({
      text: `${g.name}\n${g.formula}`,
      left: left0 + k * (side + GAP),
      top: 52,
      textStyle: { color: t.inkSoft, fontSize: 16, lineHeight: 24 },
    })),
    {
      text: `Color encodes direction of increasing ${T}`,
      left: "center",
      top: 104,
      textStyle: { color: t.inkSoft, fontSize: 14, fontWeight: "normal" },
    },
  ],

  grid: groups.map((g, k) => ({ left: left0 + k * (side + GAP), top: TOP, width: side, height: side })),
  xAxis: groups.map((g, k) => axisStyle(X, 36, k, limitOf(g.rows))),
  yAxis: groups.map((g, k) => axisStyle(Y, 46, k, limitOf(g.rows))),

  // Per-point color from the normalized parameter (third value of each point)
  visualMap: groups.map((g, k) => ({
    type: "continuous",
    seriesIndex: 2 * k,
    dimension: 2,
    min: 0,
    max: 1,
    inRange: { color: ramp },
    show: false,
  })),

  series: groups.flatMap((g, k) => {
    const first = g.rows.reduce((a, d) => (d[T] < a[T] ? d : a));
    const last = g.rows.reduce((a, d) => (d[T] > a[T] ? d : a));
    const closed = Math.hypot(first[X] - last[X], first[Y] - last[Y]) < 1e-6;
    const markers = closed
      ? [{ value: [first[X], first[Y]], symbol: "circle", symbolSize: 20, itemStyle: { color: ramp[0], borderColor: t.ink, borderWidth: 2 }, label: markerLabel(`t = ${fmtT(g.t0)}, ${fmtT(g.t1)}`) }]
      : [
          { value: [first[X], first[Y]], symbol: "circle", symbolSize: 20, itemStyle: { color: ramp[0], borderColor: t.ink, borderWidth: 2 }, label: markerLabel(`t = ${fmtT(g.t0)}`, "bottom") },
          { value: [last[X], last[Y]], symbol: "diamond", symbolSize: 18, itemStyle: { color: ramp[255], borderColor: t.ink, borderWidth: 2 }, label: markerLabel(`t = ${fmtT(g.t1)}`) },
        ];
    return [
      {
        type: "scatter",
        xAxisIndex: k,
        yAxisIndex: k,
        data: g.rows.map((d) => [d[X], d[Y], (d[T] - g.t0) / (g.t1 - g.t0)]),
        symbolSize: 8,
        encode: { x: 0, y: 1 },
        z: 2,
      },
      { type: "scatter", xAxisIndex: k, yAxisIndex: k, data: markers, z: 4 },
    ];
  }),
});
