// anyplot.ai
// ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
import { LineChart } from "@mui/x-charts/LineChart";

const t = window.ANYPLOT_TOKENS;
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;

// Constants
const RISE_ROWS = 16; // the highest peak rises this many profile spacings above its baseline
const TITLE_BAND = 64;
const NOTE_BAND = 48;
const SIDE = 56;
const LINE_WIDTH = 1.6;

// Columns: set these to your data's column names
const X_KM = "Distance east (km)"; // role: x_km
const Y_KM = "Distance north (km)"; // role: y_km
const ELEVATION_M = "Elevation (m)"; // role: elevation_m

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Heightmap of an invented island, as a procedural terrain generator builds one
  let seed = 7;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const peaks = [
    { cx: 17, cy: 17, sx: 4.5, sy: 3.5, h: 1650 },
    { cx: 25, cy: 19.5, sx: 3.2, sy: 2.6, h: 1250 },
    { cx: 11, cy: 12, sx: 3.0, sy: 3.8, h: 900 },
    { cx: 33, cy: 13, sx: 4.0, sy: 3.0, h: 1050 },
    { cx: 39, cy: 18, sx: 2.6, sy: 2.4, h: 700 },
    { cx: 22, cy: 9, sx: 5.0, sy: 2.2, h: 520 },
  ];
  const waves = Array.from({ length: 8 }, () => ({
    kx: 0.25 + rand() * 0.6,
    ky: 0.25 + rand() * 0.6,
    phase: rand() * 2 * Math.PI,
    amp: 40 + rand() * 70,
  }));
  const lake = { cx: 29, cy: 15.5, rx: 2.6, ry: 1.4, level: 410 };
  const nx = 260;
  const ny = 55;
  const width = 48;
  const rows = [];
  for (let j = 0; j < ny; j += 1) {
    const y = 1.5 + j * 0.5;
    for (let i = 0; i < nx; i += 1) {
      const x = (i * width) / (nx - 1);
      const relief = peaks.reduce(
        (s, p) => s + p.h * Math.exp(-(((x - p.cx) / p.sx) ** 2 + ((y - p.cy) / p.sy) ** 2) / 2),
        0,
      );
      const noise = waves.reduce((s, w) => s + w.amp * Math.sin(w.kx * x + w.ky * y + w.phase), 0);
      const angle = Math.atan2(y - 15.5, x - 24);
      const wobble = 1 + 0.12 * Math.sin(3 * angle + 0.8) + 0.07 * Math.sin(7 * angle + 2.1);
      const coast = Math.hypot((x - 24) / 19, (y - 15.5) / 11.5) / wobble;
      const lakeR = ((x - lake.cx) / lake.rx) ** 2 + ((y - lake.cy) / lake.ry) ** 2;
      let z = relief + noise * Math.min(1, relief / 300) + 260 * (1 - coast ** 2);
      const shore = Math.min(1, Math.max(0, (Math.sqrt(lakeR) - 1) / 1.2)); // 0 on the lake, 1 away from it
      if (z > 0) z = lake.level + (z - lake.level) * shore * shore * (3 - 2 * shore);
      rows.push({
        [X_KM]: Math.round(x * 100) / 100,
        [Y_KM]: y,
        [ELEVATION_M]: z > 0 ? Math.round(z) : null,
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[X_KM] != null && d[Y_KM] != null);
const profileYs = [...new Set(valid.map((d) => d[Y_KM]))].sort((a, b) => b - a); // north first, drawn behind
const xs = valid.map((d) => d[X_KM]);
const xMin = xs.reduce((a, v) => Math.min(a, v), Infinity);
const xMax = xs.reduce((a, v) => Math.max(a, v), -Infinity);
const maxElev = valid.reduce((a, d) => (d[ELEVATION_M] == null ? a : Math.max(a, d[ELEVATION_M])), 1);
const ascending = [...profileYs].reverse();
const spacing =
  ascending.length > 1 ? (ascending[ascending.length - 1] - ascending[0]) / (ascending.length - 1) : 1;
const kmPerMetre = (RISE_ROWS * spacing) / maxElev; // one height scale for every profile
const top = valid.reduce((a, d) => Math.max(a, d[Y_KM] + (d[ELEVATION_M] ?? 0) * kmPerMetre), -Infinity);
const yMin = ascending[0] - spacing * 0.5;
const yMax = top + spacing * 0.5;

const plotH = H - TITLE_BAND - NOTE_BAND;
const pxPerKmEast = (W - 2 * SIDE) / (xMax - xMin);
const pxPerKmNorth = plotH / (yMax - yMin);
const exaggeration = (1000 * kmPerMetre * pxPerKmNorth) / pxPerKmEast;

const profiles = profileYs.map((y) => {
  const pts = valid.filter((d) => d[Y_KM] === y).sort((a, b) => a[X_KM] - b[X_KM]);
  return {
    y,
    x: pts.map((d) => d[X_KM]),
    lifted: pts.map((d) => (d[ELEVATION_M] == null ? null : y + d[ELEVATION_M] * kmPerMetre)),
  };
});

const title = "Procedural Island Heightmap · ridgeline-terrain-map · javascript · muix · anyplot.ai";
const titleSize = Math.round(22 * Math.min(1, 67 / title.length));

export default function Chart() {
  return (
    <div style={{ position: "relative", width: W, height: H, fontFamily: "inherit" }}>
      <div
        style={{
          position: "absolute",
          top: 18,
          width: W,
          textAlign: "center",
          fontSize: titleSize,
          fontWeight: 600,
          color: t.ink,
        }}
      >
        {title}
      </div>
      {profiles.map((p) => (
        <div key={p.y} style={{ position: "absolute", top: TITLE_BAND, left: 0 }}>
          <LineChart
            width={W}
            height={plotH}
            margin={{ left: SIDE, right: SIDE, top: 0, bottom: 0 }}
            skipAnimation
            hideLegend
            disableAxisListener
            xAxis={[{ data: p.x, min: xMin, max: xMax, domainLimit: "strict", position: "none" }]}
            yAxis={[{ min: yMin, max: yMax, domainLimit: "strict", position: "none" }]}
            series={[
              {
                id: `p${p.y}`,
                data: p.lifted,
                area: true,
                baseline: p.y,
                color: t.palette[0],
                showMark: false,
              },
            ]}
            sx={{
              "& .MuiLineChart-area": { fill: t.pageBg, fillOpacity: 1, filter: "none" },
              "& .MuiLineChart-line": { strokeWidth: LINE_WIDTH },
            }}
          />
        </div>
      ))}
      <div
        style={{
          position: "absolute",
          bottom: 14,
          left: SIDE,
          right: SIDE,
          display: "flex",
          justifyContent: "space-between",
          fontSize: 16,
          color: t.inkSoft,
        }}
      >
        <span>Invented landscape: a generated island with one lake, not a real place</span>
        <span>
          {profiles.length} west-to-east profiles · vertical exaggeration {exaggeration.toFixed(1)}× (1 km of height
          vs 1 km west to east)
        </span>
      </div>
    </div>
  );
}
