// anyplot.ai
// hexbin-basic: Basic Hexbin Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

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

// Fixed plot-area margins, so the mount-pixel geometry is known before the chart exists
const MARGIN = { top: 74, right: 130, bottom: 84, left: 92 };
const plotW = window.ANYPLOT_SIZE.width - MARGIN.left - MARGIN.right;
const plotH = window.ANYPLOT_SIZE.height - MARGIN.top - MARGIN.bottom;
const xLo = xMin - padX;
const yHi = yMax + padY;
const xSpan = xMax + padX - xLo;
const ySpan = yHi - (yMin - padY);

// Axial binning in mount pixels: cells tile evenly on screen whatever the data scale
const bins = new Map();
data.forEach((d) => {
  const px = ((d[LON] - xLo) / xSpan) * plotW;
  const py = ((yHi - d[LAT]) / ySpan) * plotH;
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
const counts = Array.from(bins.values());
const cMin = counts.reduce((a, b) => Math.min(a, b), Infinity);
const cMax = counts.reduce((a, b) => Math.max(a, b), -Infinity);
const logMin = Math.log1p(cMin);
const logSpan = Math.log1p(cMax) - logMin || 1;
const logPos = (count) => (Math.log1p(count) - logMin) / logSpan;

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
const points = Array.from(bins, ([key, count]) => {
  const [q, r] = key.split(",").map(Number);
  const px = HEX_SIZE * (SQRT3 * q + (SQRT3 / 2) * r);
  const py = HEX_SIZE * 1.5 * r;
  return {
    x: xLo + (px / plotW) * xSpan,
    y: yHi - (py / plotH) * ySpan,
    color: colorAt(logPos(count)),
    custom: { count },
  };
});

// Color-bar ticks at round counts (1, 3, 10, 30, ...) plus the maximum, placed on the log scale
const barTicks = [1, 3, 10, 30, 100, 300, 1000, 3000, 10000].filter((v) => v >= cMin && v < cMax * 0.8);
barTicks.push(cMax);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: MARGIN.top,
    marginRight: MARGIN.right,
    marginBottom: MARGIN.bottom,
    marginLeft: MARGIN.left,
    events: {
      // Color bar: colorAxis lives in a module that is not loaded
      load: function () {
        const chart = this;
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
          chart.renderer.text(text, x, y).css({ color: t.inkSoft, fontSize: "14px" }).add();
        label(COUNT_LABEL, barX - 6, chart.plotTop - 26);
        label("(log scale)", barX - 6, chart.plotTop - 8);
        barTicks.forEach((v) => {
          const y = barTop + barHeight * (1 - logPos(v));
          chart.renderer
            .path(["M", barX + barWidth, y, "L", barX + barWidth + 5, y])
            .attr({ stroke: t.inkSoft, "stroke-width": 1 })
            .add();
          label(String(v), barX + barWidth + 9, y + 5);
        });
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
  series: [{ name: COUNT_LABEL, data: points }],
});
