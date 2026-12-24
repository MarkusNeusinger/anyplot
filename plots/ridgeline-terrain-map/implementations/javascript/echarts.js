// anyplot.ai
// ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const RISE_IN_SPACINGS = 14; // the highest point lifts its profile by this many profile spacings
const LANDSCAPE_NOTE = "Isle of Brannoch is an invented island, computed from Gaussian peaks and smooth noise";

// Columns: set these to your data's column names
const X_KM = "Distance east (km)"; // role: x_km
const Y_KM = "Distance north (km)"; // role: y_km
const ELEVATION_M = "Elevation (m)"; // role: elevation_m

// Data: replace this block with your own records, one object per row
const makeLcg = (seed) => {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
};
const rand = makeLcg(20261224);
const waves = Array.from({ length: 9 }, (_, k) => ({
  fx: (0.08 + rand() * 0.25) * (1 + k * 0.35),
  fy: (0.08 + rand() * 0.25) * (1 + k * 0.35),
  phase: rand() * Math.PI * 2,
  amp: 1 / (1 + k * 0.8),
}));
const noise = (x, y) => waves.reduce((sum, w) => sum + w.amp * Math.sin(w.fx * x + w.fy * y + w.phase), 0);
const gauss = (x, y, cx, cy, sx, sy) => Math.exp(-(((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2) / 2);
const peaks = [
  [24, 21, 1380, 4.5, 3.4],
  [35, 16, 1020, 4.0, 3.0],
  [44, 23, 820, 4.5, 3.6],
  [13, 15, 560, 4.0, 3.0],
  [30, 27, 640, 5.5, 2.4],
];
const lake = { x: 30, y: 19, radius: 3.4, level: 520 };
const heightAt = (x, y) => {
  const land = 1 - Math.hypot((x - 30) / 28, (y - 18) / 16.5) - 0.07 * noise(x * 0.6, y * 0.6);
  if (land <= 0) return null; // sea
  const hills = peaks.reduce((sum, [cx, cy, h, sx, sy]) => sum + h * gauss(x, y, cx, cy, sx, sy), 0);
  const basin = 700 * gauss(x, y, lake.x, lake.y, 2.6, 2.2);
  const e = Math.min(1, land * 3) * (hills + 260 * land + 70 * noise(x, y) - basin);
  if (Math.hypot(x - lake.x, y - lake.y) < lake.radius && e < lake.level) return lake.level;
  return e > 0 ? Math.round(e) : null;
};
const data = Array.from({ length: 70 }, (_, row) => 1 + row * 0.5).flatMap((y) =>
  Array.from({ length: 240 }, (_, col) => col * 0.25).map((x) => ({
    [X_KM]: x,
    [Y_KM]: y,
    [ELEVATION_M]: heightAt(x, y),
  })),
);

// Plot: reads only data and the constants above
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;
const grid = { left: 70, right: 70, top: 110, bottom: 90 };
const xs = data.map((d) => d[X_KM]).filter((v) => v != null);
const ys = [...new Set(data.map((d) => d[Y_KM]).filter((v) => v != null))].sort((a, b) => b - a);
const elevations = data.map((d) => d[ELEVATION_M]).filter((v) => v != null);
const gaps = ys.slice(1).map((y, i) => ys[i] - y);
const spacing = gaps.length
  ? gaps.sort((a, b) => a - b)[Math.floor(gaps.length / 2)]
  : (Math.max(...xs) - Math.min(...xs)) / 20 || 1;
const topElevation = Math.max(1, ...elevations);
// One height scale for all profiles, in page y-units (km north) per metre of height
const liftPerMetre = (RISE_IN_SPACINGS * spacing) / topElevation;

// One polygon per unbroken land stretch of a profile, north first so nearer ridges cover farther ones
const segments = [];
ys.forEach((y) => {
  const profile = data.filter((d) => d[Y_KM] === y && d[X_KM] != null).sort((a, b) => a[X_KM] - b[X_KM]);
  let run = [];
  profile.forEach((d, i) => {
    if (d[ELEVATION_M] != null) run.push([d[X_KM], y + d[ELEVATION_M] * liftPerMetre]);
    if ((d[ELEVATION_M] == null || i === profile.length - 1) && run.length) {
      segments.push({ base: y, points: run });
      run = [];
    }
  });
});

// Frame the land, then state the vertical exaggeration: page length of 1 km of height over page length of 1 km west-east
const landX = segments.flatMap((s) => s.points.map((p) => p[0]));
const landTop = segments.flatMap((s) => s.points.map((p) => p[1]));
const xMin = landX.length ? Math.min(...landX) : Math.min(...xs);
const xMax = landX.length ? Math.max(...landX) : Math.max(...xs);
const yMin = segments.length ? Math.min(...segments.map((s) => s.base)) : Math.min(...ys);
const yTop = landTop.length ? Math.max(...landTop) + spacing : Math.max(...ys) + spacing;
const pxPerKmEast = (W - grid.left - grid.right) / (xMax - xMin || 1);
const pxPerYUnit = (H - grid.top - grid.bottom) / (yTop - yMin || 1);
const exaggeration = ((1000 * liftPerMetre * pxPerYUnit) / pxPerKmEast).toFixed(1);

const chart = echarts.init(document.getElementById("container"));
const title = "Isle of Brannoch · ridgeline-terrain-map · javascript · echarts · anyplot.ai";
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: [
    {
      text: title,
      left: "center",
      top: 28,
      textStyle: { color: t.ink, fontSize: Math.round(22 * Math.min(1, 67 / title.length)), fontWeight: 600 },
    },
    {
      text: `${LANDSCAPE_NOTE}  ·  Vertical exaggeration ${exaggeration}× (1 km of height is drawn ${exaggeration} times as long as 1 km west–east)`,
      left: "center",
      bottom: 34,
      textStyle: { color: t.inkSoft, fontSize: 15, fontWeight: 400 },
    },
  ],
  grid: { ...grid },
  xAxis: { type: "value", min: xMin, max: xMax, show: false },
  yAxis: { type: "value", min: yMin, max: yTop, show: false },
  series: [
    {
      type: "custom",
      name: ELEVATION_M,
      clip: false,
      data: segments.map((s) => [s.points[0][0], s.base]),
      renderItem: (params, api) => {
        const s = segments[params.dataIndex];
        const line = s.points.map((p) => api.coord(p));
        const footRight = api.coord([s.points[s.points.length - 1][0], s.base]);
        const footLeft = api.coord([s.points[0][0], s.base]);
        return {
          type: "group",
          children: [
            { type: "polygon", shape: { points: [...line, footRight, footLeft] }, style: { fill: t.pageBg } },
            {
              type: "polyline",
              shape: { points: line },
              style: { fill: null, stroke: t.palette[0], lineWidth: 1.3, lineJoin: "round" },
            },
          ],
        };
      },
    },
  ],
});
