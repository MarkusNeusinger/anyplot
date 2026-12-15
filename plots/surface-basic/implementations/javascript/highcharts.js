// anyplot.ai
// surface-basic: Basic 3D Surface Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-10
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "x"; // role: x
const Y = "y"; // role: y
const Z = "z"; // role: z

// Data: replace this block with your own records, one object per row
// Response surface z = sin(x) * cos(y), sampled on a 34x34 grid.
const N_GRID = 34;
const HALF_RANGE = 4.5;
const grid = Array.from({ length: N_GRID }, (_, i) => -HALF_RANGE + (2 * HALF_RANGE * i) / (N_GRID - 1));
const data = grid.flatMap((y) => grid.map((x) => ({ [X]: x, [Y]: y, [Z]: Math.sin(x) * Math.cos(y) })));

// Plot: reads only data and the constants above
// The harness loads only the core Highcharts bundle: no highcharts-3d (which has
// no surface series anyway), colorAxis or heatmap module. The height field is
// therefore a tiled grid of square markers, colored by interpolating the Imprint
// diverging fields ramp (signed data, meaningful zero) and grouped into narrow
// bands so the legend doubles as a color bar.
const xs = [...new Set(data.map((d) => d[X]))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[Y]))].sort((a, b) => a - b);
const zAbsMax = Math.max(...data.map((d) => Math.abs(d[Z])));

const toRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const toHex = (rgb) => "#" + rgb.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
const rampColor = (frac) => {
  const hi = Math.max(1, t.divFields.findIndex(([pos]) => pos >= frac));
  const [p0, c0] = t.divFields[hi - 1];
  const [p1, c1] = t.divFields[hi];
  const f = (frac - p0) / (p1 - p0);
  const a = toRgb(c0);
  const b = toRgb(c1);
  return toHex(a.map((v, i) => v + (b[i] - v) * f));
};

const NUM_BANDS = 13;
const bandOf = (z) => Math.min(NUM_BANDS - 1, Math.floor(((z + zAbsMax) / (2 * zAbsMax)) * NUM_BANDS));
const series = Array.from({ length: NUM_BANDS }, (_, k) => {
  const color = rampColor((k + 0.5) / NUM_BANDS);
  const centre = -zAbsMax + (2 * zAbsMax * (k + 0.5)) / NUM_BANDS;
  return {
    name: centre.toFixed(2),
    color,
    data: data.filter((d) => bandOf(d[Z]) === k).map((d) => ({ x: d[X], y: d[Y], z: d[Z] })),
    // A thin ink-toned stroke keeps the near-zero bands visible, whose fill
    // sits close to the page color.
    marker: { symbol: "square", radius: 6, fillColor: color, lineWidth: 1, lineColor: t.inkSoft },
  };
}).filter((s) => s.data.length > 0);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    marginTop: 110,
    style: { fontFamily: "inherit" },
    events: {
      // Markers must tile the grid without gaps. The plot area's pixel size
      // only exists after layout, so the radius comes from the axis scale, and
      // the left margin is mirrored onto the right for symmetric margins.
      load: function () {
        const chart = this;
        const side = Math.max(chart.plotLeft, (chart.chartWidth - chart.plotHeight) / 2);
        chart.update({ chart: { marginLeft: side, marginRight: side } }, true);
        const xPx = Math.abs(chart.xAxis[0].toPixels(xs[1]) - chart.xAxis[0].toPixels(xs[0]));
        const yPx = Math.abs(chart.yAxis[0].toPixels(ys[1]) - chart.yAxis[0].toPixels(ys[0]));
        const radius = Math.max(2, (Math.min(xPx, yPx) / 2) * 0.96);
        chart.series.forEach((s) => s.update({ marker: { radius } }, false));
        chart.redraw();
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "surface-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Response surface z = sin(x)·cos(y), sampled on a ${xs.length}×${ys.length} grid — color encodes height`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  // Axis lines off: a drawn axis line would slice through the boundary markers.
  xAxis: {
    title: { text: X, style: { color: t.inkSoft, fontSize: "16px" } },
    min: xs[0],
    max: xs[xs.length - 1],
    startOnTick: false,
    endOnTick: false,
    minPadding: 0.03,
    maxPadding: 0.03,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: Y, style: { color: t.inkSoft, fontSize: "16px" } },
    min: ys[0],
    max: ys[ys.length - 1],
    startOnTick: false,
    endOnTick: false,
    minPadding: 0.03,
    maxPadding: 0.03,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    title: { text: "Height z (band centre)", style: { color: t.inkSoft, fontSize: "14px" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    verticalAlign: "bottom",
    align: "center",
    layout: "horizontal",
    symbolHeight: 14,
    symbolWidth: 14,
  },
  tooltip: {
    formatter: function () {
      return `x: ${this.point.x.toFixed(2)}<br>y: ${this.point.y.toFixed(2)}<br>z: ${this.point.z.toFixed(3)}`;
    },
  },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false } } },
  },
  series,
});
