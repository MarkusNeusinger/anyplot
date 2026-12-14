// anyplot.ai
// hexbin-basic: Basic Hexbin Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LON = "Longitude offset from city center (km)"; // role: x
const LAT = "Latitude offset from city center (km)"; // role: y

// Constants
const HEX_SIZE = 16; // hexagon center-to-vertex radius, CSS px in the mount
const COUNT_LABEL = "Pings / bin";
const SQRT3 = Math.sqrt(3);

// Seeded generator: the browser has no seeded RNG
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Data: simulated GPS pings around three city hotspots
const rand = makeLcg(42);
const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
const hotspots = [
  { cx: 30, cy: 62, sx: 9, sy: 7, n: 8000 }, // downtown core
  { cx: 74, cy: 50, sx: 11, sy: 9, n: 6200 }, // stadium district
  { cx: 48, cy: 18, sx: 7, sy: 6, n: 5000 }, // airport corridor
];
const data = hotspots.flatMap(({ cx, cy, sx, sy, n }) =>
  Array.from({ length: n }, () => ({ [LON]: cx + gaussian() * sx, [LAT]: cy + gaussian() * sy })),
);

// Plot: reads only data and the constants above
const xs = data.map((d) => d[LON]).filter((v) => v != null);
const ys = data.map((d) => d[LAT]).filter((v) => v != null);
const xMin = xs.reduce((a, b) => Math.min(a, b), Infinity);
const xMax = xs.reduce((a, b) => Math.max(a, b), -Infinity);
const yMin = ys.reduce((a, b) => Math.min(a, b), Infinity);
const yMax = ys.reduce((a, b) => Math.max(a, b), -Infinity);
const padX = (xMax - xMin) * 0.06;
const padY = (yMax - yMin) * 0.06;

// Pointy-top hexagon marker: the symbol is centered in its w x h box
Highcharts.SVGRenderer.prototype.symbols.hexagon = function (x, y, w) {
  const cx = x + w / 2;
  const cy = y + w / 2;
  const r = w / 2;
  const path = ["M"];
  for (let i = 0; i < 6; i++) {
    const a = (Math.PI / 180) * (60 * i - 30);
    path.push(cx + r * Math.cos(a), cy + r * Math.sin(a), i < 5 ? "L" : "Z");
  }
  return path;
};

// Pixel-space axial binning: cells tile evenly on screen whatever the data scale
function binToHexes(chart) {
  const xAxis = chart.xAxis[0];
  const yAxis = chart.yAxis[0];
  const bins = new Map();
  data.forEach((d) => {
    const px = xAxis.toPixels(d[LON], false) - chart.plotLeft;
    const py = yAxis.toPixels(d[LAT], false) - chart.plotTop;
    const qf = ((SQRT3 / 3) * px - py / 3) / HEX_SIZE;
    const rf = ((2 / 3) * py) / HEX_SIZE;
    // cube rounding
    const sf = -qf - rf;
    let q = Math.round(qf);
    let r = Math.round(rf);
    const s = Math.round(sf);
    const dq = Math.abs(q - qf);
    const dr = Math.abs(r - rf);
    const ds = Math.abs(s - sf);
    if (dq > dr && dq > ds) q = -r - s;
    else if (dr > ds) r = -q - s;
    const key = `${q},${r}`;
    bins.set(key, (bins.get(key) || 0) + 1);
  });
  return bins;
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginRight: 130,
    events: {
      load: function () {
        const chart = this;
        const bins = binToHexes(chart);
        const counts = Array.from(bins.values());
        const cMin = counts.reduce((a, b) => Math.min(a, b), Infinity);
        const cMax = counts.reduce((a, b) => Math.max(a, b), -Infinity);
        const logMin = Math.log1p(cMin);
        const logSpan = Math.log1p(cMax) - logMin || 1;

        // Log-scaled count -> position on the sequential fields ramp
        const stops = t.seqFields.map(([pos, hex]) => [pos, Highcharts.color(hex)]);
        const colorAt = (norm) => {
          let i = 1;
          while (i < stops.length - 1 && norm > stops[i][0]) i++;
          const [p0, c0] = stops[i - 1];
          const [p1, c1] = stops[i];
          return c0.tweenTo(c1, Math.min(1, Math.max(0, (norm - p0) / (p1 - p0))));
        };

        // Hex centers back to data coordinates, one scatter point per filled bin
        const points = [];
        bins.forEach((count, key) => {
          const [q, r] = key.split(",").map(Number);
          const px = HEX_SIZE * (SQRT3 * q + (SQRT3 / 2) * r) + chart.plotLeft;
          const py = HEX_SIZE * 1.5 * r + chart.plotTop;
          points.push({
            x: chart.xAxis[0].toValue(px, false),
            y: chart.yAxis[0].toValue(py, false),
            color: colorAt((Math.log1p(count) - logMin) / logSpan),
            custom: { count },
          });
        });
        chart.series[0].setData(points, true, false);

        // Color bar: colorAxis lives in a module that is not loaded
        const barWidth = 18;
        const barX = chart.chartWidth - barWidth - 78;
        const barTop = chart.plotTop + 6;
        const barHeight = chart.plotHeight - 12;
        chart.renderer
          .rect(barX, barTop, barWidth, barHeight)
          .attr({
            fill: {
              linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 },
              stops: t.seqFields,
            },
            stroke: t.inkSoft,
            "stroke-width": 1,
          })
          .add();
        const label = (text, x, y) =>
          chart.renderer.text(text, x, y).css({ color: t.inkSoft, fontSize: "13px" }).add();
        label(COUNT_LABEL, barX - 6, chart.plotTop - 10);
        label(String(cMax), barX + barWidth + 8, barTop + 12);
        label(String(cMin), barX + barWidth + 8, barTop + barHeight);
      },
    },
  },
  credits: { enabled: false },
  title: {
    text: "hexbin-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, clip: false, cropThreshold: Infinity, enableMouseTracking: false },
    scatter: {
      marker: {
        symbol: "hexagon",
        radius: HEX_SIZE * 0.96,
        lineWidth: 1,
        lineColor: t.pageBg,
        states: { hover: { enabled: false } },
      },
    },
  },
  xAxis: {
    min: xMin - padX,
    max: xMax + padX,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: LON, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: yMin - padY,
    max: yMax + padY,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: LAT, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  // Filled in by the load handler once the axes are laid out
  series: [{ name: COUNT_LABEL, data: [] }],
});
