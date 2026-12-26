// anyplot.ai
// scatter-3d: 3D Scatter Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Imprint continuous ramp (marks stops), sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const densityRamp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

// Columns: set these to your data's column names
const SIO2 = "SiO₂ (wt%)"; // role: x
const MGO = "MgO (wt%)"; // role: y
const K2O = "K₂O (wt%)"; // role: z
const DENSITY = "Density (g/cm³)"; // role: color

// Data: replace this block with your own records, one object per row.
// 180 invented lava samples of one volcano: as silica rises, MgO falls fast then flattens,
// K2O rises slowly then fast, and the rock gets lighter.
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const gaussian = (mean, std) => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const rows = [];
  for (let i = 0; i < 180; i++) {
    const s = (i + rand()) / 180; // position along the trend, 0 = primitive, 1 = evolved
    rows.push({
      [SIO2]: clamp(45 + 30 * s + gaussian(0, 0.7), 45, 75),
      [MGO]: clamp(11 * Math.exp(-4.4 * s) + gaussian(0, 0.3), 0.05, 11),
      [K2O]: clamp(5 * s ** 2.2 + gaussian(0, 0.13), 0.05, 5),
      [DENSITY]: clamp(3.0 - 0.6 * s + gaussian(0, 0.025), 2.4, 3.0),
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => [SIO2, MGO, K2O, DENSITY].every((k) => Number.isFinite(d[k])));
const column = (key) => rows.map((d) => d[key]);

// Axis domain rounded outward to a tidy tick step
function niceDomain(values) {
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const raw = (hi - lo || Math.abs(hi) || 1) / 6;
  const pow = 10 ** Math.floor(Math.log10(raw));
  const f = raw / pow;
  const step = (f < 1.5 ? 1 : f < 3.5 ? 2 : f < 7.5 ? 5 : 10) * pow;
  const start = Math.floor(lo / step + 1e-9) * step;
  const end = Math.max(Math.ceil(hi / step - 1e-9) * step, start + step);
  const ticks = [];
  for (let v = start; v <= end + step * 1e-6; v += step) ticks.push(v);
  const decimals = Math.max(0, -Math.floor(Math.log10(step)));
  return { lo: start, hi: end, ticks, decimals };
}
const domX = niceDomain(column(SIO2));
const domY = niceDomain(column(MGO));
const domZ = niceDomain(column(K2O));
const BOX = 10; // each axis is normalised onto 0..BOX
const unit = (v, dom) => ((v - dom.lo) / (dom.hi - dom.lo)) * BOX;

// Oblique projection from above: x runs to the lower right, z to the lower left, y is up
function project(nx, ny, nz) {
  return [(nx - nz) * 0.92, ny * 0.8 - (nx + nz) * 0.3];
}

// Far points first so nearer markers are drawn over them
const ordered = rows
  .map((d) => {
    const [nx, ny, nz] = [unit(d[SIO2], domX), unit(d[MGO], domY), unit(d[K2O], domZ)];
    return {
      depth: nx + ny + nz,
      value: [...project(nx, ny, nz), d[DENSITY], d[SIO2], d[MGO], d[K2O]],
      shadow: project(nx, 0, nz),
    };
  })
  .sort((a, b) => a.depth - b.depth);
const points = ordered.map((p) => p.value);
const shadows = ordered.map((p) => p.shadow);

// Pane grid on the three back faces (floor, x=0 wall, z=0 wall) at the tick values
const tx = domX.ticks.map((v) => unit(v, domX));
const ty = domY.ticks.map((v) => unit(v, domY));
const tz = domZ.ticks.map((v) => unit(v, domZ));
const segment = (a, b) => ({ coords: [project(...a), project(...b)] });
const gridLines = [
  ...tx.map((x) => segment([x, 0, 0], [x, 0, BOX])),
  ...tz.map((z) => segment([0, 0, z], [BOX, 0, z])),
  ...ty.map((y) => segment([0, y, 0], [0, y, BOX])),
  ...tz.map((z) => segment([0, 0, z], [0, BOX, z])),
  ...tx.map((x) => segment([x, 0, 0], [x, BOX, 0])),
  ...ty.map((y) => segment([0, y, 0], [BOX, y, 0])),
];
const frameLines = [
  // floor outline
  segment([0, 0, 0], [BOX, 0, 0]),
  segment([BOX, 0, 0], [BOX, 0, BOX]),
  segment([BOX, 0, BOX], [0, 0, BOX]),
  segment([0, 0, BOX], [0, 0, 0]),
  // back vertical edges and the top edges of the two back walls
  segment([0, 0, 0], [0, BOX, 0]),
  segment([BOX, 0, 0], [BOX, BOX, 0]),
  segment([0, 0, BOX], [0, BOX, BOX]),
  segment([0, BOX, 0], [BOX, BOX, 0]),
  segment([0, BOX, 0], [0, BOX, BOX]),
];

// Axis tick values and titles, placed along the front edges of the box
const TICK_FONT = 15;
const TITLE_FONT = 18;
const tickLabel = (dom, v, point, position, offset) => ({
  value: project(...point),
  label: { show: true, position, offset, color: t.inkSoft, fontSize: TICK_FONT, formatter: v.toFixed(dom.decimals) },
});
const titleLabel = (text, point, position, offset) => ({
  value: project(...point),
  label: { show: true, position, offset, color: t.ink, fontSize: TITLE_FONT, fontWeight: "medium", formatter: text },
});
const labels = [
  ...domX.ticks.map((v, i) => tickLabel(domX, v, [tx[i], 0, BOX], "bottom", [-24, 0])),
  ...domZ.ticks.map((v, i) => tickLabel(domZ, v, [BOX, 0, tz[i]], "bottom", [24, 0])),
  ...domY.ticks.map((v, i) => tickLabel(domY, v, [0, ty[i], BOX], "left", [-4, 0])),
  titleLabel(SIO2, [BOX / 2, 0, BOX], "bottom", [-70, 26]),
  titleLabel(K2O, [BOX, 0, BOX / 2], "bottom", [70, 26]),
  titleLabel(MGO, [0, BOX, BOX], "top", [0, -24]),
];

// Frame geometry: lock x and y to one pixels-per-unit scale so the projection angles survive
const corners = [0, BOX].flatMap((x) => [0, BOX].flatMap((y) => [0, BOX].map((z) => project(x, y, z))));
const xMin = Math.min(...corners.map((c) => c[0]));
const xMax = Math.max(...corners.map((c) => c[0]));
const yMin = Math.min(...corners.map((c) => c[1]));
const yMax = Math.max(...corners.map((c) => c[1]));
const marginTop = 110;
const marginBottom = 120;
const marginLeft = 130;
const marginRight = 260;
const availW = size.width - marginLeft - marginRight;
const availH = size.height - marginTop - marginBottom;
const gridScale = Math.min(availW / (xMax - xMin), availH / (yMax - yMin));
const gridWidth = (xMax - xMin) * gridScale;
const gridHeight = (yMax - yMin) * gridScale;
const gridLeft = marginLeft + (availW - gridWidth) / 2;
const gridTop = marginTop + (availH - gridHeight) / 2;

// Title (fontsize scaled to the 67-char baseline)
const titleText = "Lava of One Volcano · scatter-3d · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / titleText.length)));

// Colour bar bounds on a 0.1 step, so every 0.1 carries a label
const densities = column(DENSITY);
const densityMin = Math.floor(Math.min(...densities) * 10 + 1e-9) / 10;
const densityMax = Math.max(Math.ceil(Math.max(...densities) * 10 - 1e-9) / 10, densityMin + 0.1);
const barWidth = 22;
const barHeight = 380;
const barLeft = size.width - 170;
const barTop = (size.height - barHeight) / 2 + 20;
const barStrips = Array.from({ length: 150 }, (_, k) => {
  const lo = densityMin + ((densityMax - densityMin) * k) / 150;
  const hi = densityMin + ((densityMax - densityMin) * (k + 1)) / 150;
  return { value: [lo, hi], itemStyle: { color: rampAt(t.seqMarks, ((lo + hi) / 2 - densityMin) / (densityMax - densityMin)) } };
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: [
    {
      text: titleText,
      left: "center",
      top: 30,
      textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: "medium" },
    },
    {
      // colour-bar title: the variable name right above the bar
      text: DENSITY,
      left: barLeft + barWidth / 2,
      top: barTop - 40,
      textAlign: "center",
      textStyle: { color: t.ink, fontSize: TITLE_FONT, fontWeight: "medium" },
    },
  ],
  tooltip: {
    trigger: "item",
    formatter: (params) => {
      if (!Array.isArray(params.data) || params.data.length < 6) return "";
      const [, , density, siO2, mgO, k2O] = params.data;
      return (
        `${SIO2}: ${siO2.toFixed(1)}<br/>` +
        `${MGO}: ${mgO.toFixed(1)}<br/>` +
        `${K2O}: ${k2O.toFixed(2)}<br/>` +
        `${DENSITY}: ${density.toFixed(2)}`
      );
    },
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    textStyle: { color: t.ink },
  },
  visualMap: {
    dimension: 2,
    seriesId: "samples",
    min: densityMin,
    max: densityMax,
    inRange: { color: densityRamp },
    show: false, // the colour bar is drawn below, so it can carry a label every 0.1
  },
  grid: [
    { left: gridLeft, top: gridTop, width: gridWidth, height: gridHeight },
    { left: barLeft, top: barTop, width: barWidth, height: barHeight },
  ],
  xAxis: [
    { type: "value", min: xMin, max: xMax, show: false },
    { type: "value", gridIndex: 1, min: 0, max: 1, show: false },
  ],
  yAxis: [
    { type: "value", min: yMin, max: yMax, show: false },
    {
      type: "value",
      gridIndex: 1,
      min: densityMin,
      max: densityMax,
      interval: 0.1,
      position: "right",
      splitLine: { show: false },
      axisLine: { show: false },
      axisTick: { show: true, length: 5, lineStyle: { color: t.inkSoft } },
      axisLabel: { color: t.ink, fontSize: TICK_FONT, margin: 10, formatter: (v) => Number(v).toFixed(1) },
    },
  ],
  series: [
    {
      type: "custom",
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: barStrips,
      silent: true,
      renderItem: (params, api) => {
        const [x0, y0] = api.coord([0, api.value(0)]);
        const [x1, y1] = api.coord([1, api.value(1)]);
        return { type: "rect", shape: { x: x0, y: y1, width: x1 - x0, height: y0 - y1 + 0.6 }, style: api.style() };
      },
    },
    ...gridLines.map((seg) => ({
      type: "line",
      data: seg.coords,
      showSymbol: false,
      silent: true,
      lineStyle: { color: t.grid, width: 1.2 },
      z: 1,
    })),
    ...frameLines.map((seg) => ({
      type: "line",
      data: seg.coords,
      showSymbol: false,
      silent: true,
      lineStyle: { color: t.inkSoft, width: 1.6 },
      z: 2,
    })),
    {
      type: "scatter",
      data: labels,
      symbolSize: 0,
      silent: true,
      z: 3,
    },
    {
      // Faint shadow of every sample on the floor: depth reads from its distance to the marker
      type: "scatter",
      data: shadows,
      symbolSize: 8,
      silent: true,
      itemStyle: { color: t.ink, opacity: 0.2 },
      z: 3.5,
    },
    {
      // Lava samples at their projected x, y, z positions, coloured by density
      type: "scatter",
      id: "samples",
      data: points,
      symbolSize: 9,
      itemStyle: { opacity: 1, borderColor: t.pageBg, borderWidth: 0.8 },
      z: 4,
    },
  ],
});
