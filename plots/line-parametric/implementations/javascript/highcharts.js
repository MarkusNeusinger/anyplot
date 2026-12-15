// anyplot.ai
// line-parametric: Parametric Curve Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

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
// Both curves take the theme's Imprint marks ramp from their first point to their last (increasing t)
const STOPS = tok.seqMarks;
const SEG = 10; // points per colored segment
const LIMIT = Math.max(...data.map((d) => Math.max(Math.abs(d[X]), Math.abs(d[Y])))) * 1.25;

const channels = (hex) => [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
// Color of the ramp at position f in [0, 1], interpolated between its [position, hex] stops
const rampAt = (f) => {
  const k = Math.max(1, STOPS.findIndex(([pos]) => pos >= f));
  const [[p0, h0], [p1, h1]] = [STOPS[k - 1], STOPS[k]];
  const w = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  const [a, b] = [channels(h0), channels(h1)];
  return "rgb(" + a.map((v, i) => Math.round(v + (b[i] - v) * w)).join(",") + ")";
};

// One line series per segment: Highcharts colors a series, so the gradient is a run of
// short, linked series; the first of each curve carries the legend entry.
const series = [];
curves.forEach((rows, c) => {
  for (let s = 0; s < rows.length - 1; s += SEG) {
    const part = rows.slice(s, s + SEG + 1);
    series.push({
      type: "line",
      name: NAMES[c] ?? "Curve " + (c + 1),
      data: part.map((d) => [d[X], d[Y]]),
      color: rampAt((s + part.length / 2) / rows.length),
      linkedTo: s === 0 ? undefined : ":previous",
      lineWidth: 4,
      marker: { enabled: false },
    });
  }
});

// Start of the first curve and end of the last, taken from the data
const first = data[0];
const last = data[data.length - 1];
const endpoint = (row, label, symbol, color, align, x, y) => ({
  type: "scatter",
  name: label,
  data: [[row[X], row[Y]]],
  color,
  showInLegend: false,
  marker: { radius: 8, symbol, lineWidth: 2, lineColor: tok.ink },
  dataLabels: {
    enabled: true,
    format: label,
    align,
    x,
    y,
    crop: false,
    overflow: "allow",
    allowOverlap: true,
    style: { color: tok.ink, fontSize: "16px", fontWeight: "500", textOutline: "none" },
    backgroundColor: tok.elevatedBg,
    borderRadius: 3,
    padding: 4,
  },
});
const tLabel = (row) => "t = " + +(row[T] / Math.PI).toFixed(2) + "π";
// Start label sits above the small spiral loop, end label right of x = 1: both clear of the curves
series.push(endpoint(first, "start t = 0", "circle", tok.inkSoft, "center", 0, -100));
series.push(endpoint(last, "end " + tLabel(last), "diamond", STOPS[STOPS.length - 1][1], "left", 16, 0));

// Curve names beside each curve, since both share the t ramp: the Lissajous at its top lobe,
// the spiral at the three-quarter point of its t range
const topOf = curves[0].reduce((best, d) => (d[Y] > best[Y] ? d : best));
const spiralRows = curves[curves.length - 1];
const tag = (row, label, align, x, y) => ({ ...endpoint(row, label, "circle", "transparent", align, x, y), marker: { enabled: false } });
series.push(tag(topOf, "Lissajous", "center", 0, 0));
series.push(tag(spiralRows[Math.round(spiralRows.length * 0.75)], "Spiral", "left", 12, 0));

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
