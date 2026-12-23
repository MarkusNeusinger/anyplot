// anyplot.ai
// scatter-density: Scatter Plot Colored by Point Density
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-23
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const BANDWIDTH_ADJUST = 0.5; // share of Scott's bandwidth, so the separate service levels stay apart

// Columns: set these to your data's column names
const QUOTED = "Quoted transit time (h)"; // role: x
const ACTUAL = "Actual transit time (h)"; // role: y

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const normal = () => Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand());
  // service levels: [quoted hours, spread of the quote, share of shipments]
  const services = [
    [24, 2.5, 0.42],
    [48, 4, 0.33],
    [72, 6, 0.17],
    [120, 10, 0.08],
  ];
  const rows = [];
  for (let i = 0; i < 3500; i++) {
    let u = rand();
    let k = 0;
    while (k < services.length - 1 && u > services[k][2]) u -= services[k++][2];
    const quoted = services[k][0] + services[k][1] * normal();
    const r = rand();
    let actual;
    if (r < 0.84) actual = quoted * (1 + 0.06 * normal());
    else if (r < 0.97) actual = quoted + 4 - Math.log(1 - rand()) * 22; // missed connections, depot backlog
    else actual = quoted * (0.55 + 0.25 * rand()); // early hand-over on lighter routes
    rows.push({ [QUOTED]: +quoted.toFixed(1), [ACTUAL]: +Math.max(2, actual).toFixed(1) });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[QUOTED]) && Number.isFinite(d[ACTUAL]));
const n = rows.length;
const xs = rows.map((d) => d[QUOTED]);
const ys = rows.map((d) => d[ACTUAL]);
const sd = (v) => {
  const m = v.reduce((a, b) => a + b, 0) / v.length;
  return Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / Math.max(1, v.length - 1)) || 1;
};

// 2-D Gaussian KDE at every point; each axis gets its own bandwidth, so distances are measured on scaled axes
const scott = BANDWIDTH_ADJUST * n ** (-1 / 6);
const hx = sd(xs) * scott;
const hy = sd(ys) * scott;
const density = xs.map((xi, i) => {
  let s = 0;
  for (let j = 0; j < n; j++) {
    const dx = (xi - xs[j]) / hx;
    const dy = (ys[i] - ys[j]) / hy;
    s += Math.exp(-0.5 * (dx * dx + dy * dy));
  }
  return s / (2 * Math.PI * hx * hy); // expected shipments per h² around the point
});
const dLo = Math.min(...density);
const dHi = Math.max(...density);

const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// sparse points first, so the dense core is drawn on top
const points = rows
  .map((d, i) => ({ x: d[QUOTED], y: d[ACTUAL], density: density[i] }))
  .sort((a, b) => a.density - b.density)
  .map((p) => ({ ...p, color: rampAt(t.seqMarks, (p.density - dLo) / (dHi - dLo || 1)) }));

// one shared scale for both axes, since both hold transit time in hours
const lo = Math.min(...xs, ...ys);
const hi = Math.max(...xs, ...ys);
const pad = (hi - lo) * 0.03;
const axisMin = Math.max(0, lo - pad);
const axisMax = hi + pad;
const rawStep = (axisMax - axisMin) / 12;
const mag = 10 ** Math.floor(Math.log10(rawStep));
const tickStep = mag * ([1, 2, 5, 10].find((s) => s * mag >= rawStep) ?? 10);

// a square plot area keeps the 1:1 line at 45°; the colour bar sits below it,
// and the side margins stay equal so the plot is centred on the canvas
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;
const margin = { top: 96, side: 130, bottom: 168 };
const side = Math.min(W - 2 * margin.side, H - margin.top - margin.bottom);
margin.left = (W - side) / 2;
const barWidth = side * 0.6;
const barLeft = margin.left + (side - barWidth) / 2;
const barTop = margin.top + side + 78;

const axisStyle = {
  lineColor: t.inkSoft,
  tickColor: t.inkSoft,
  gridLineColor: t.grid,
  labels: { style: { color: t.inkSoft, fontSize: "15px" } },
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: margin.top,
    marginLeft: margin.left,
    marginBottom: margin.bottom,
    marginRight: W - margin.left - side,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "scatter-density · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${n.toLocaleString("en-US")} parcel shipments, quoted against actual transit time`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  legend: { enabled: false },
  tooltip: {
    headerFormat: "",
    pointFormatter() {
      return `${QUOTED}: <b>${this.x}</b><br/>${ACTUAL}: <b>${this.y}</b><br/>Density: <b>${this.density.toFixed(2)}</b> per h²`;
    },
  },
  xAxis: [
    {
      ...axisStyle,
      min: axisMin,
      max: axisMax,
      startOnTick: false,
      endOnTick: false,
      tickInterval: tickStep,
      gridLineWidth: 1,
      title: { text: QUOTED, style: { color: t.inkSoft, fontSize: "17px" } },
    },
    {
      left: barLeft,
      width: barWidth,
      top: barTop,
      height: 22,
      offset: 0,
      min: dLo,
      max: dHi,
      startOnTick: false,
      endOnTick: false,
      lineWidth: 0,
      tickColor: t.inkSoft,
      tickLength: 6,
      tickWidth: 1,
      tickPosition: "outside",
      gridLineWidth: 0,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
      title: {
        text: "Point density (2-D KDE, shipments per h²)",
        margin: 10,
        style: { color: t.inkSoft, fontSize: "15px" },
      },
    },
  ],
  yAxis: [
    {
      ...axisStyle,
      min: axisMin,
      max: axisMax,
      startOnTick: false,
      endOnTick: false,
      tickInterval: tickStep,
      lineWidth: 1,
      title: { text: ACTUAL, style: { color: t.inkSoft, fontSize: "17px" } },
    },
    { top: barTop, height: 22, min: 0, max: 1, visible: false },
  ],
  plotOptions: {
    series: { animation: false, states: { inactive: { opacity: 1 } } },
  },
  series: [
    {
      type: "line",
      name: "1:1 line",
      data: [
        [axisMin, axisMin],
        [axisMax, axisMax],
      ],
      color: t.inkSoft,
      dashStyle: "Dash",
      lineWidth: 1.5,
      marker: { enabled: false },
      enableMouseTracking: false,
      zIndex: 3,
      dataLabels: {
        enabled: true,
        formatter() {
          return this.point.index === 1 ? "1:1 line (on time)" : null;
        },
        align: "right",
        verticalAlign: "top",
        x: -64,
        y: 16,
        style: { color: t.inkSoft, fontSize: "15px", fontWeight: "500", textOutline: "none" },
      },
    },
    {
      type: "scatter",
      name: "Shipments",
      data: points,
      turboThreshold: 0,
      marker: { symbol: "circle", radius: 2.6, lineWidth: 0 },
      states: { hover: { enabled: false } },
      zIndex: 2,
    },
    {
      type: "area",
      name: "Colour bar",
      xAxis: 1,
      yAxis: 1,
      data: [
        [dLo, 1],
        [dHi, 1],
      ],
      threshold: 0,
      lineWidth: 0,
      marker: { enabled: false },
      enableMouseTracking: false,
      fillColor: { linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 }, stops: t.seqMarks },
    },
  ],
});
