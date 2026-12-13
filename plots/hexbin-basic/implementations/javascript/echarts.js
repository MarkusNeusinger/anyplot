// anyplot.ai
// hexbin-basic: Basic Hexbin Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Imprint sequential ramp (fields stops: colored cells fill the plot), sampled at 256 even steps
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const imprintSeq = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

// Constants
const HEX_COLUMNS = 24; // bin resolution: hexagons across the plot width

// Columns: set these to your data's column names
const TEMPERATURE = "Operating Temperature (°C)"; // role: x
const VIBRATION = "Vibration Amplitude (mm/s)"; // role: y

// Data: replace this block with your own records, one object per row
// Three industrial-IoT operating regimes plus background noise: temperature vs.
// vibration amplitude readings from a fleet of sensors. A tiny LCG gives the
// browser (no seeded Math.random) the same readings on every render.
const data = (() => {
  let state = 42;
  const rng = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const randomNormal = (mean, std) => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi);
  const regimes = [
    { cx: 30, cy: 14, sx: 9, sy: 4, n: 1800 }, // normal operation
    { cx: 55, cy: 27, sx: 10, sy: 6, n: 1400 }, // elevated load
    { cx: 76, cy: 41, sx: 7, sy: 5, n: 800 }, // thermal-stress zone
  ];
  const rows = [];
  regimes.forEach((r) => {
    for (let i = 0; i < r.n; i++) {
      rows.push({
        [TEMPERATURE]: clamp(randomNormal(r.cx, r.sx), 1, 99),
        [VIBRATION]: clamp(randomNormal(r.cy, r.sy), 1, 59),
      });
    }
  });
  for (let i = 0; i < 500; i++) {
    rows.push({ [TEMPERATURE]: 5 + rng() * 90, [VIBRATION]: 2 + rng() * 55 });
  }
  return rows;
})();

// Plot: reads only data and the constants above
// ECharts has no built-in hexbin series, so bins are aggregated by hand and
// drawn with a "custom" series. Binning runs in CSS-mount pixel space (matching
// the grid rect + axis domain) so the hexagons stay regular even though the
// axes cover different units and ranges.
const GRID_LEFT = 130;
const GRID_RIGHT = 250;
const GRID_TOP = 130;
const GRID_BOTTOM = 110;
const plotWidth = size.width - GRID_LEFT - GRID_RIGHT;
const plotHeight = size.height - GRID_TOP - GRID_BOTTOM;

const hexPxRadius = plotWidth / (HEX_COLUMNS * Math.sqrt(3));
const dx = hexPxRadius * Math.sqrt(3);
const dy = hexPxRadius * 1.5;

const xs = data.map((d) => d[TEMPERATURE]).filter((v) => v != null);
const ys = data.map((d) => d[VIBRATION]).filter((v) => v != null);
const dataXMin = Math.min(...xs);
const dataXMax = Math.max(...xs);
const dataYMin = Math.min(...ys);
const dataYMax = Math.max(...ys);

// Pad the axis domain by two hex radii (one hexagon's full height) on every side:
// the bin holding the extreme reading reaches at most that far past it, so every
// hexagon stays inside the frame. The pad is added to the data range before scaling.
const PAD_PX = 2 * hexPxRadius;
const xPad = (PAD_PX / (plotWidth - 2 * PAD_PX)) * (dataXMax - dataXMin);
const yPad = (PAD_PX / (plotHeight - 2 * PAD_PX)) * (dataYMax - dataYMin);
const X_MIN = dataXMin - xPad;
const X_MAX = dataXMax + xPad;
const Y_MIN = dataYMin - yPad;
const Y_MAX = dataYMax + yPad;

const xToPx = (x) => GRID_LEFT + ((x - X_MIN) / (X_MAX - X_MIN)) * plotWidth;
const yToPx = (y) => GRID_TOP + (1 - (y - Y_MIN) / (Y_MAX - Y_MIN)) * plotHeight;
const pxToX = (px) => X_MIN + ((px - GRID_LEFT) / plotWidth) * (X_MAX - X_MIN);
const pxToY = (py) => Y_MIN + (1 - (py - GRID_TOP) / plotHeight) * (Y_MAX - Y_MIN);

function binReadings(rows) {
  const bins = new Map();
  rows.forEach((d) => {
    if (d[TEMPERATURE] == null || d[VIBRATION] == null) return;
    const px = xToPx(d[TEMPERATURE]);
    const py = yToPx(d[VIBRATION]);
    const rowF = py / dy;
    let pj = Math.round(rowF);
    let colF = px / dx - (pj & 1 ? 0.5 : 0);
    let pi = Math.round(colF);
    const dRow = rowF - pj;

    if (Math.abs(dRow) * 3 > 1) {
      const dCol = colF - pi;
      const pi2 = pi + (colF < pi ? -1 : 1) * 0.5;
      const pj2 = pj + (rowF < pj ? -1 : 1);
      const dCol2 = colF - pi2;
      const dRow2 = rowF - pj2;
      if (dCol * dCol + dRow * dRow > dCol2 * dCol2 + dRow2 * dRow2) {
        pi = pi2 + (pj & 1 ? 1 : -1) * 0.5;
        pj = pj2;
      }
    }

    const key = `${pi}|${pj}`;
    let bin = bins.get(key);
    if (!bin) {
      bin = { cxPx: (pi + (pj & 1 ? 0.5 : 0)) * dx, cyPx: pj * dy, count: 0 };
      bins.set(key, bin);
    }
    bin.count += 1;
  });
  return [...bins.values()];
}

const hexBins = binReadings(data);
const maxCount = Math.max(...hexBins.map((b) => b.count));
const hexSeriesData = hexBins.map((b) => [pxToX(b.cxPx), pxToY(b.cyPx), b.count]);

// --- Custom renderer: regular hexagon per bin --------------------------------
// A fixed pixel radius (matching the pixel-space binning above) keeps every
// hexagon a true regular hexagon and tiling gap-free, independent of the
// axes' data-to-pixel scale.
function renderHex(params, api) {
  const center = api.coord([api.value(0), api.value(1)]);
  const r = hexPxRadius * 0.94;
  const points = [];
  for (let k = 0; k < 6; k++) {
    const angle = (Math.PI / 180) * (60 * k - 30);
    points.push([center[0] + r * Math.cos(angle), center[1] + r * Math.sin(angle)]);
  }
  return {
    type: "polygon",
    shape: { points },
    style: api.style({ fill: api.visual("color"), stroke: t.pageBg, lineWidth: 1 }),
  };
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "hexbin-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      `Temperature: ${p.value[0].toFixed(1)} °C<br/>Vibration: ${p.value[1].toFixed(1)} mm/s<br/>Readings: ${p.value[2]}`,
  },
  grid: { left: GRID_LEFT, right: GRID_RIGHT, top: GRID_TOP, bottom: GRID_BOTTOM },
  xAxis: {
    type: "value",
    min: X_MIN,
    max: X_MAX,
    name: TEMPERATURE,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, showMinLabel: false, showMaxLabel: false },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: Y_MIN,
    max: Y_MAX,
    name: VIBRATION,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, showMinLabel: false, showMaxLabel: false },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  visualMap: {
    type: "continuous",
    dimension: 2,
    seriesIndex: 0,
    min: 0,
    max: maxCount,
    orient: "vertical",
    right: 40,
    top: "middle",
    itemHeight: 420,
    text: ["High density", "Low density"],
    textStyle: { color: t.inkSoft, fontSize: 14 },
    inRange: { color: imprintSeq },
    calculable: true,
  },
  series: [
    {
      type: "custom",
      name: "Sensor Reading Density",
      coordinateSystem: "cartesian2d",
      renderItem: renderHex,
      data: hexSeriesData,
      encode: { x: 0, y: 1, tooltip: [0, 1, 2] },
    },
  ],
});
