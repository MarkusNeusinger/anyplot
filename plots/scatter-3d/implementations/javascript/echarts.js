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
const FE2O3 = "Fe₂O₃ (wt%)"; // role: y
const MGO = "MgO (wt%)"; // role: z
const DENSITY = "Density (g/cm³)"; // role: color

// Data: replace this block with your own records, one object per row.
// Rock samples in a 3D composition space (three igneous rock groups), density as the 4th variable.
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
  const clusters = [
    { n: 40, siO2: 50, fe2O3: 13, mgO: 5, density: 2.95, spread: [3, 0.9, 0.9, 0.05] },
    { n: 40, siO2: 72, fe2O3: 3, mgO: 1, density: 2.68, spread: [2.5, 0.6, 0.4, 0.03] },
    { n: 40, siO2: 46, fe2O3: 6, mgO: 13, density: 3.02, spread: [2.5, 0.8, 0.9, 0.04] },
  ];
  const rows = [];
  clusters.forEach((c) => {
    for (let i = 0; i < c.n; i++) {
      rows.push({
        [SIO2]: gaussian(c.siO2, c.spread[0]),
        [FE2O3]: Math.max(0.2, gaussian(c.fe2O3, c.spread[1])),
        [MGO]: Math.max(0.1, gaussian(c.mgO, c.spread[2])),
        [DENSITY]: gaussian(c.density, c.spread[3]),
      });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => [SIO2, FE2O3, MGO, DENSITY].every((k) => Number.isFinite(d[k])));
const column = (key) => rows.map((d) => d[key]);

// Axis domain rounded outward to a tidy tick step
function niceDomain(values) {
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const raw = (hi - lo || Math.abs(hi) || 1) / 4;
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
const domY = niceDomain(column(FE2O3));
const domZ = niceDomain(column(MGO));
const BOX = 10; // each axis is normalised onto 0..BOX
const unit = (v, dom) => ((v - dom.lo) / (dom.hi - dom.lo)) * BOX;

// Oblique projection from above: x runs to the lower right, z to the lower left, y is up
function project(nx, ny, nz) {
  return [(nx - nz) * 0.92, ny * 0.8 - (nx + nz) * 0.3];
}

// Far points first so nearer markers are drawn over them
const points = rows
  .map((d) => {
    const [nx, ny, nz] = [unit(d[SIO2], domX), unit(d[FE2O3], domY), unit(d[MGO], domZ)];
    return { depth: nx + ny + nz, value: [...project(nx, ny, nz), d[DENSITY], d[SIO2], d[FE2O3], d[MGO]] };
  })
  .sort((a, b) => a.depth - b.depth)
  .map((p) => p.value);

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
  titleLabel(MGO, [BOX, 0, BOX / 2], "bottom", [70, 26]),
  titleLabel(FE2O3, [0, BOX, BOX], "top", [0, -24]),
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
const titleText = "Rock Sample Composition · scatter-3d · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / titleText.length)));

const densities = column(DENSITY);
const densityMin = Math.min(...densities);
const densityMax = Math.max(...densities);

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
      // colour-bar title: the variable name above the numeric end labels
      text: DENSITY,
      right: 70,
      top: size.height / 2 - 150,
      textStyle: { color: t.ink, fontSize: TITLE_FONT, fontWeight: "medium" },
    },
  ],
  tooltip: {
    trigger: "item",
    formatter: (params) => {
      if (!Array.isArray(params.data) || params.data.length < 6) return "";
      const [, , density, siO2, fe2O3, mgO] = params.data;
      return (
        `${SIO2}: ${siO2.toFixed(1)}<br/>` +
        `${FE2O3}: ${fe2O3.toFixed(1)}<br/>` +
        `${MGO}: ${mgO.toFixed(1)}<br/>` +
        `${DENSITY}: ${density.toFixed(2)}`
      );
    },
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    textStyle: { color: t.ink },
  },
  visualMap: {
    dimension: 2,
    min: densityMin,
    max: densityMax > densityMin ? densityMax : densityMin + 1,
    inRange: { color: densityRamp },
    orient: "vertical",
    right: 110,
    top: "middle",
    text: [densityMax.toFixed(2), densityMin.toFixed(2)],
    formatter: (v) => Number(v).toFixed(2),
    textStyle: { color: t.ink, fontSize: 15 },
    itemWidth: 18,
    itemHeight: 180,
  },
  grid: { left: gridLeft, top: gridTop, width: gridWidth, height: gridHeight },
  xAxis: { type: "value", min: xMin, max: xMax, show: false },
  yAxis: { type: "value", min: yMin, max: yMax, show: false },
  series: [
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
      // Rock samples at their projected x, y, z positions, coloured by density
      type: "scatter",
      data: points,
      symbolSize: 15,
      itemStyle: { opacity: 0.8, borderColor: t.pageBg, borderWidth: 1 },
      z: 4,
    },
  ],
});
