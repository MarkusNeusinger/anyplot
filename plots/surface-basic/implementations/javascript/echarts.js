// anyplot.ai
// surface-basic: Basic 3D Surface Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const TEMP = "Temperature (°C)"; // role: x
const PRESSURE = "Pressure (bar)"; // role: y
const YIELD = "Yield (%)"; // role: z

// Data: chemical process yield as a function of temperature and pressure.
// A response-surface scenario: yield peaks near 200 °C / 3 bar and falls off
// away from that optimum, with a small interaction term so the surface isn't
// a perfectly symmetric bowl. Replace this block with your own records.
const data = Array.from({ length: 34 * 34 }, (_, k) => {
  const temp = 150 + (Math.floor(k / 34) * 100) / 33;
  const pressure = 1 + ((k % 34) * 4) / 33;
  const dt = temp - 200;
  const dp = pressure - 3;
  return {
    [TEMP]: temp,
    [PRESSURE]: pressure,
    [YIELD]: 92 - 0.018 * dt * dt - 3.2 * dp * dp + 0.004 * dt * dp,
  };
});

// Plot: reads only data and the constants above
const sortedUnique = (key) => [...new Set(data.map((d) => d[key]).filter((v) => v != null))].sort((a, b) => a - b);
const temps = sortedUnique(TEMP);
const pressures = sortedUnique(PRESSURE);
const T_MIN = temps[0];
const T_MAX = temps[temps.length - 1];
const P_MIN = pressures[0];
const P_MAX = pressures[pressures.length - 1];
const tempIndex = new Map(temps.map((v, i) => [v, i]));
const pressureIndex = new Map(pressures.map((v, j) => [v, j]));

// zGrid[i][j] is the yield at temps[i], pressures[j]; null where a row is missing.
const zGrid = temps.map(() => pressures.map(() => null));
for (const d of data) {
  const i = tempIndex.get(d[TEMP]);
  const j = pressureIndex.get(d[PRESSURE]);
  if (i !== undefined && j !== undefined && Number.isFinite(d[YIELD])) zGrid[i][j] = d[YIELD];
}
const zFlat = zGrid.flat().filter((v) => v !== null);
const zMin = Math.min(...zFlat);
const zMax = Math.max(...zFlat);

// Isometric projection: normalize each axis to a shared unit scale, then apply
// the classic 30-degree axonometric transform (ground-A to the lower right,
// height straight up, ground-B to the lower left).
const GROUND_SPAN = 10;
const HEIGHT_SPAN = 5.5;
const normTemp = (v) => ((v - T_MIN) / (T_MAX - T_MIN)) * GROUND_SPAN;
const normPressure = (v) => ((v - P_MIN) / (P_MAX - P_MIN)) * GROUND_SPAN;
const normHeight = (v) => ((v - zMin) / (zMax - zMin)) * HEIGHT_SPAN;

const COS30 = Math.cos(Math.PI / 6);
const SIN30 = Math.sin(Math.PI / 6);
const project = (groundA, height, groundB) => [(groundA - groundB) * COS30, (groundA + groundB) * SIN30 + height];

// Iso-projected position of every grid vertex, indexed [i][j]; null where z is missing.
const isoGrid = temps.map((temp, i) =>
  pressures.map((pressure, j) =>
    zGrid[i][j] === null ? null : project(normTemp(temp), normHeight(zGrid[i][j]), normPressure(pressure))
  )
);

// One facet per grid cell: [avgYield, x0,y0, x1,y1, x2,y2, x3,y3]. Depth (sum
// of ground indices) drives back-to-front painter's-algorithm order.
const facets = [];
for (let i = 0; i < temps.length - 1; i++) {
  for (let j = 0; j < pressures.length - 1; j++) {
    const c00 = isoGrid[i][j];
    const c10 = isoGrid[i + 1][j];
    const c11 = isoGrid[i + 1][j + 1];
    const c01 = isoGrid[i][j + 1];
    if (!c00 || !c10 || !c11 || !c01) continue;
    const avgYield = (zGrid[i][j] + zGrid[i + 1][j] + zGrid[i + 1][j + 1] + zGrid[i][j + 1]) / 4;
    facets.push({
      depth: i + j,
      value: [avgYield, c00[0], c00[1], c10[0], c10[1], c11[0], c11[1], c01[0], c01[1]],
    });
  }
}
facets.sort((a, b) => b.depth - a.depth); // farthest cells first, nearest painted last (on top)
const facetData = facets.map((f) => f.value);

// Axis guides run past the data extent so they read as open axes, not a box.
const originP = project(0, 0, 0);
const tempTipP = project(GROUND_SPAN * 1.15, 0, 0);
const pressureTipP = project(0, 0, GROUND_SPAN * 1.15);
// The yield axis stands at the near-right corner, where the surface edge leaves it visible.
const yieldBaseP = project(GROUND_SPAN, 0, 0);
const yieldTipP = project(GROUND_SPAN, HEIGHT_SPAN * 1.15, 0);

// Frame geometry: lock x/y to one pixels-per-unit scale so the isometric
// angles survive echarts' cartesian grid (which has no built-in aspect lock).
const allPoints = isoGrid.flat().filter(Boolean).concat([originP, tempTipP, pressureTipP, yieldTipP]);
const allX = allPoints.map((p) => p[0]);
const allY = allPoints.map((p) => p[1]);
const padX = (Math.max(...allX) - Math.min(...allX)) * 0.1;
const padY = (Math.max(...allY) - Math.min(...allY)) * 0.08;
const xAxisMin = Math.min(...allX) - padX;
const xAxisMax = Math.max(...allX) + padX;
const yAxisMin = Math.min(...allY) - padY;
const yAxisMax = Math.max(...allY) + padY;

const marginTop = 110;
const marginBottom = 50;
const marginLeft = 130;
const marginRight = 210;
const availW = size.width - marginLeft - marginRight;
const availH = size.height - marginTop - marginBottom;
const dataW = xAxisMax - xAxisMin;
const dataH = yAxisMax - yAxisMin;
const gridScale = Math.min(availW / dataW, availH / dataH);
const gridWidth = dataW * gridScale;
const gridHeight = dataH * gridScale;
const gridLeft = marginLeft + (availW - gridWidth) / 2;
const gridTop = marginTop + (availH - gridHeight) / 2;

// Colormap: the Imprint sequential "fields" ramp (colored cells fill the plot),
// sampled at 256 even steps because visualMap takes evenly spaced colors only.
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const seqColors = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

// Title (fontsize scaled to the 67-char baseline)
const titleText = "Yield Response Surface · surface-basic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / titleText.length)));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: titleText,
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: "medium" },
  },
  visualMap: {
    seriesIndex: 3,
    dimension: 0,
    min: zMin,
    max: zMax,
    inRange: { color: seqColors },
    orient: "vertical",
    right: 30,
    top: "middle",
    text: [zMax.toFixed(0), zMin.toFixed(0)],
    textStyle: { color: t.inkSoft, fontSize: 15 },
    itemWidth: 16,
    itemHeight: 150,
  },
  grid: { left: gridLeft, top: gridTop, width: gridWidth, height: gridHeight },
  xAxis: { type: "value", min: xAxisMin, max: xAxisMax, show: false },
  yAxis: { type: "value", min: yAxisMin, max: yAxisMax, show: false },
  series: [
    {
      // Temperature axis guide
      type: "line",
      data: [originP, tempTipP],
      showSymbol: false,
      silent: true,
      lineStyle: { color: t.inkSoft, width: 1.5 },
      z: 1,
    },
    {
      // Pressure axis guide
      type: "line",
      data: [originP, pressureTipP],
      showSymbol: false,
      silent: true,
      lineStyle: { color: t.inkSoft, width: 1.5 },
      z: 1,
    },
    {
      // Yield axis guide
      type: "line",
      data: [yieldBaseP, yieldTipP],
      showSymbol: false,
      silent: true,
      lineStyle: { color: t.inkSoft, width: 1.5 },
      z: 1,
    },
    {
      // The surface itself: one quad per grid cell, colored by yield.
      type: "custom",
      coordinateSystem: "cartesian2d",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: facetData,
      renderItem: (params, api) => {
        const points = [1, 3, 5, 7].map((k) => api.coord([api.value(k), api.value(k + 1)]));
        return {
          type: "polygon",
          shape: { points },
          style: { fill: api.visual("color"), stroke: t.pageBg, lineWidth: 0.6 },
        };
      },
      z: 2,
    },
  ],
});

// Axis titles and tick values, anchored to real data coordinates converted to
// pixels so they read directly off the static PNG.
const toPixel = (dataPoint) => chart.convertToPixel({ xAxisIndex: 0, yAxisIndex: 0 }, dataPoint);
const tickText = (v) => String(Number(v.toPrecision(3)));
const axisLabels = [
  { point: tempTipP, text: TEMP, dx: 15, dy: -10, font: "18px sans-serif", fill: t.ink },
  { point: pressureTipP, text: PRESSURE, dx: -185, dy: -10, font: "18px sans-serif", fill: t.ink },
];
const tempTicks = [0, 0.5, 1].map((f) => ({
  point: project(GROUND_SPAN * f, 0, 0),
  text: tickText(T_MIN + f * (T_MAX - T_MIN)),
  dx: 8,
  dy: 6,
  font: "14px sans-serif",
  fill: t.inkSoft,
}));
const pressureTicks = [0, 0.5, 1].map((f) => ({
  point: project(0, 0, GROUND_SPAN * f),
  text: tickText(P_MIN + f * (P_MAX - P_MIN)),
  dx: -26,
  dy: 2,
  font: "14px sans-serif",
  fill: t.inkSoft,
}));

const yieldTicks = [0, 0.5, 1].map((f) => ({
  point: project(GROUND_SPAN, HEIGHT_SPAN * f, 0),
  text: tickText(zMin + f * (zMax - zMin)),
  dx: 12,
  dy: -22,
  font: "14px sans-serif",
  fill: t.inkSoft,
}));
const yieldTitle = { point: yieldTipP, text: YIELD, dx: -30, dy: -30, font: "18px sans-serif", fill: t.ink };

chart.setOption({
  graphic: [...axisLabels, yieldTitle, ...tempTicks, ...pressureTicks, ...yieldTicks]
    .map((a) => {
      const pixel = toPixel(a.point);
      return {
        type: "text",
        left: pixel[0] + a.dx,
        top: pixel[1] + a.dy,
        silent: true,
        style: { text: a.text, fill: a.fill, font: a.font },
      };
    })
    .concat([
      {
        // Z-axis title above the colorbar: height is encoded by both the
        // surface's elevation and this scale, so the colorbar is the z-axis.
        type: "text",
        right: 15,
        top: size.height / 2 - 135,
        silent: true,
        style: { text: YIELD, fill: t.ink, font: "18px sans-serif", textAlign: "right" },
      },
    ]),
});
