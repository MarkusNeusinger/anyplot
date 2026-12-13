// anyplot.ai
// contour-basic: Basic Contour Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "Easting (km)"; // role: x
const Y = "Northing (km)"; // role: y
const Z = "Elevation (m)"; // role: z

// Data: terrain with two hills (heights in metres) on a 91 x 91 grid, -3 to 3 km
const data = Array.from({ length: 91 * 91 }, (_, k) => {
  const x = Number((-3 + (k % 91) * (6 / 90)).toFixed(4));
  const y = Number((-3 + Math.floor(k / 91) * (6 / 90)).toFixed(4));
  const g1 = 120 * Math.exp(-((x - 1.3) ** 2 + (y - 1.0) ** 2) / (2 * 0.36));
  const g2 = 102 * Math.exp(-((x + 1.0) ** 2 + (y + 1.0) ** 2) / (2 * 0.64));
  return { [X]: x, [Y]: y, [Z]: g1 + g2 };
});

// Plot: reads only data and the constants above
// Continuous Imprint ramp (fields stops), sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

// Marching squares: isoline segments of one level, in grid-index coordinates
const contourSegments = (grid, nx, ny, level) => {
  const segs = [];
  for (let yi = 0; yi < ny - 1; yi++) {
    for (let xi = 0; xi < nx - 1; xi++) {
      const vbl = grid[yi][xi], vbr = grid[yi][xi + 1];
      const vtr = grid[yi + 1][xi + 1], vtl = grid[yi + 1][xi];
      if (![vbl, vbr, vtr, vtl].every(Number.isFinite)) continue;
      const abl = vbl >= level, abr = vbr >= level, atr = vtr >= level, atl = vtl >= level;
      if (abl === abr && abr === atr && atr === atl) continue;
      const lerp = (a, b, va, vb) => a + ((b - a) * (level - va)) / (vb - va);
      const pts = [];
      if (abl !== abr) pts.push([lerp(xi, xi + 1, vbl, vbr), yi]);
      if (abr !== atr) pts.push([xi + 1, lerp(yi, yi + 1, vbr, vtr)]);
      if (atr !== atl) pts.push([lerp(xi, xi + 1, vtl, vtr), yi + 1]);
      if (atl !== abl) pts.push([xi, lerp(yi, yi + 1, vbl, vtl)]);
      if (pts.length === 2) {
        segs.push([pts[0], pts[1]]);
      } else {
        // Saddle cell: the cell-center value decides how the four crossings pair up
        const swapped = (vbl + vbr + vtr + vtl) / 4 >= level !== abl;
        if (swapped) segs.push([pts[0], pts[3]], [pts[1], pts[2]]);
        else segs.push([pts[0], pts[1]], [pts[2], pts[3]]);
      }
    }
  }
  return segs;
};

const round = (v) => Number(v.toFixed(4));
const cells = data.filter((d) => d[X] != null && d[Y] != null);
const xs = [...new Set(cells.map((d) => round(d[X])))].sort((a, b) => a - b);
const ys = [...new Set(cells.map((d) => round(d[Y])))].sort((a, b) => a - b);
const grid = ys.map(() => xs.map(() => NaN));
cells.forEach((d) => {
  if (d[Z] != null) grid[ys.indexOf(round(d[Y]))][xs.indexOf(round(d[X]))] = d[Z];
});
const finite = grid.flat().filter(Number.isFinite);
const minVal = Math.min(...finite);
const maxVal = Math.max(...finite);
const tickEvery = Math.max(0, Math.round((xs.length - 1) / 6) - 1);

const heat = [];
grid.forEach((row, yi) => row.forEach((z, xi) => { if (Number.isFinite(z)) heat.push([xi, yi, z]); }));

// 8 evenly stepped levels; each gets one label, placed at a different side of the field
const levels = Array.from({ length: 8 }, (_, i) => minVal + ((i + 1) * (maxVal - minVal)) / 9);
const segData = [];
levels.forEach((level, li) => {
  const segs = contourSegments(grid, xs.length, ys.length, level);
  const angle = li * 2.4;
  let best = -1, bestScore = -Infinity;
  segs.forEach((s, si) => {
    const mx = (s[0][0] + s[1][0]) / 2, my = (s[0][1] + s[1][1]) / 2;
    if (mx < 6 || mx > xs.length - 7 || my < 6 || my > ys.length - 7) return;
    const score = (mx - xs.length / 2) * Math.cos(angle) + (my - ys.length / 2) * Math.sin(angle);
    if (score > bestScore) { bestScore = score; best = si; }
  });
  segs.forEach((s, si) => segData.push([s[0][0], s[0][1], s[1][0], s[1][1], si === best ? level.toFixed(0) : ""]));
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "contour-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 24, fontWeight: "bold" },
  },
  grid: { left: 105, right: 175, top: 90, bottom: 100 },
  xAxis: {
    type: "category",
    data: xs,
    name: X,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 15, interval: tickEvery, formatter: (v) => Number(v).toFixed(1) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "category",
    data: ys,
    name: Y,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 15, interval: tickEvery, formatter: (v) => Number(v).toFixed(1) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  visualMap: {
    min: minVal,
    max: maxVal,
    seriesIndex: [0],
    calculable: false,
    orient: "vertical",
    right: 30,
    top: "center",
    itemWidth: 24,
    itemHeight: 420,
    inRange: { color: ramp },
    textStyle: { color: t.inkSoft, fontSize: 15 },
    // Numeric ends of the bar, with the quantity's name above it
    text: [`${Z}\n${maxVal.toFixed(0)}`, minVal.toFixed(0)],
  },
  series: [
    { type: "heatmap", data: heat, progressive: 0, emphasis: { disabled: true } },
    // Isolines from marching squares. A category axis snaps fractional indices to its
    // bands, so grid indices are mapped linearly between the first and last cell centers.
    ...[
      { stroke: t.pageBg, lineWidth: 5, opacity: 0.6, z: 8 },
      { stroke: t.ink, lineWidth: 2.2, opacity: 0.95, z: 9 },
    ].map(({ z, ...style }) => ({
      type: "custom",
      coordinateSystem: "cartesian2d",
      renderItem(params, api) {
        const a = api.coord([0, 0]), b = api.coord([xs.length - 1, ys.length - 1]);
        const px = (i, j) => [a[0] + ((b[0] - a[0]) * i) / (xs.length - 1), a[1] + ((b[1] - a[1]) * j) / (ys.length - 1)];
        const p1 = px(api.value(0), api.value(1)), p2 = px(api.value(2), api.value(3));
        return { type: "line", shape: { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1] }, style: { ...style, lineCap: "round" } };
      },
      data: segData,
      encode: { x: 0, y: 1 },
      z,
      silent: true,
    })),
    {
      // Level labels sit on top of the line they name
      type: "custom",
      coordinateSystem: "cartesian2d",
      renderItem(params, api) {
        const a = api.coord([0, 0]), b = api.coord([xs.length - 1, ys.length - 1]);
        const mx = a[0] + ((b[0] - a[0]) * (api.value(0) + api.value(2))) / 2 / (xs.length - 1);
        const my = a[1] + ((b[1] - a[1]) * (api.value(1) + api.value(3))) / 2 / (ys.length - 1);
        return {
          type: "group",
          children: [
            { type: "rect", shape: { x: mx - 24, y: my - 12, width: 48, height: 24, r: 4 }, style: { fill: t.pageBg, stroke: t.ink, lineWidth: 1 } },
            { type: "text", x: mx, y: my, style: { text: api.value(4), fill: t.ink, fontSize: 14, fontWeight: "bold", textAlign: "center", textVerticalAlign: "middle" } },
          ],
        };
      },
      data: segData.filter((s) => s[4]),
      encode: { x: 0, y: 1 },
      z: 10,
      silent: true,
    },
  ],
});
