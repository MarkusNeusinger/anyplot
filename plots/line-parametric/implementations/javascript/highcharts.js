// anyplot.ai
// line-parametric: Parametric Curve Plot
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20

//# anyplot-orientation: square

const tok = window.ANYPLOT_TOKENS;

// Columns
const T = "t"; // role: t
const X = "x(t)"; // role: x
const Y = "y(t)"; // role: y

// Data: two parametric curves, one after the other, sampled densely so cusps stay smooth
const N = 1200;
const data = [
  ...Array.from({ length: N + 1 }, (_, i) => {
    const t = (i / N) * 2 * Math.PI;
    return { [T]: t, [X]: Math.sin(3 * t), [Y]: Math.sin(2 * t) };
  }),
  ...Array.from({ length: N + 1 }, (_, i) => {
    const t = (i / N) * 4 * Math.PI;
    return { [T]: t, [X]: (t / (4 * Math.PI)) * Math.cos(t), [Y]: (t / (4 * Math.PI)) * Math.sin(t) };
  }),
];

// Plot
// A new curve starts where t drops back down
const curves = [];
data.forEach((d, i) => {
  if (i === 0 || d[T] < data[i - 1][T]) curves.push([]);
  curves[curves.length - 1].push(d);
});
const NAMES = ["Lissajous 3:2 · x = sin 3t, y = sin 2t", "Spiral · x = (t/4π)·cos t, y = (t/4π)·sin t"];
// Imprint gradient per curve, running from the first point to the last (increasing t)
const RAMPS = [["#009E73", "#4467A3"], ["#C475FD", "#BD8233"]];
const SEG = 10; // points per colored segment
const LIMIT = Math.max(...data.map((d) => Math.max(Math.abs(d[X]), Math.abs(d[Y])))) * 1.25;

const channels = (hex) => [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
const mix = (a, b, f) => {
  const [p, q] = [channels(a), channels(b)];
  return "rgb(" + p.map((v, k) => Math.round(v + (q[k] - v) * f)).join(",") + ")";
};

// One line series per segment: Highcharts colors a series, so the gradient is a run of
// short, linked series; the first of each curve carries the legend entry.
const series = [];
curves.forEach((rows, c) => {
  const [from, to] = RAMPS[c % RAMPS.length];
  for (let s = 0; s < rows.length - 1; s += SEG) {
    const part = rows.slice(s, s + SEG + 1);
    series.push({
      type: "line",
      name: NAMES[c] ?? "Curve " + (c + 1),
      data: part.map((d) => [d[X], d[Y]]),
      color: mix(from, to, (s + part.length / 2) / rows.length),
      linkedTo: s === 0 ? undefined : ":previous",
      lineWidth: 4,
      marker: { enabled: false },
    });
  }
});

// Start of the first curve and end of the last, taken from the data
const first = data[0];
const last = data[data.length - 1];
const endpoint = (row, label, symbol, color, x, y) => ({
  type: "scatter",
  name: label,
  data: [[row[X], row[Y]]],
  color,
  showInLegend: false,
  marker: { radius: 8, symbol, lineWidth: 2, lineColor: tok.ink },
  dataLabels: {
    enabled: true,
    format: label,
    x,
    y,
    style: { color: tok.ink, fontSize: "16px", fontWeight: "500", textOutline: "none" },
    backgroundColor: tok.elevatedBg,
    borderRadius: 3,
    padding: 4,
  },
});
const tLabel = (row) => "t = " + +(row[T] / Math.PI).toFixed(2) + "π";
series.push(endpoint(first, "start t = 0", "circle", tok.inkSoft, 56, -26));
series.push(endpoint(last, "end " + tLabel(last), "diamond", RAMPS[(curves.length - 1) % RAMPS.length][1], -4, -30));

const axis = (name) => ({
  title: { text: name, style: { color: tok.inkSoft, fontSize: "18px" } },
  min: -LIMIT,
  max: LIMIT,
  tickInterval: 0.5,
  startOnTick: false,
  endOnTick: false,
  lineColor: tok.inkSoft,
  tickColor: tok.inkSoft,
  gridLineColor: tok.grid,
  gridLineWidth: 1,
  labels: { style: { color: tok.inkSoft, fontSize: "15px" } },
  plotLines: [{ value: 0, color: tok.inkSoft, width: 1, zIndex: 1, dashStyle: "Dot" }],
});

// 1200 × 1200 mount: left + right margins equal top + bottom, so the plot box is square
// and both axes (same range) keep an equal aspect ratio.
Highcharts.chart("container", {
  palette: { colorScheme: tok.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [110, 120, 130, 120],
    plotBorderWidth: 0,
  },
  credits: { enabled: false },
  colors: tok.palette,
  title: {
    text: "line-parametric · javascript · highcharts · anyplot.ai",
    style: { color: tok.ink, fontSize: "24px", fontWeight: "600" },
  },
  subtitle: {
    text: "Color runs along each curve in the direction of increasing t",
    style: { color: tok.inkSoft, fontSize: "16px" },
  },
  xAxis: axis(X),
  yAxis: axis(Y),
  legend: {
    enabled: true,
    verticalAlign: "bottom",
    y: 4,
    itemStyle: { color: tok.inkSoft, fontSize: "16px", fontWeight: "400" },
    itemHoverStyle: { color: tok.ink },
    symbolWidth: 36,
  },
  plotOptions: {
    series: { animation: false, turboThreshold: 0, enableMouseTracking: false, states: { hover: { enabled: false } } },
    line: { lineCap: "round" },
  },
  series,
});
