// anyplot.ai
// map-street-network: City Street Network Map by Road Class
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { LinePlot } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";

const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Constants: road classes from lowest to highest, each with its line width in CSS px
const ROAD_CLASSES = ["residential", "tertiary", "secondary", "primary"];
const ROAD_WIDTHS = [1.1, 2.0, 3.2, 5.2];
// Semantic area colours (water → blue, park → green), other area classes fall back to the Imprint palette
const AREA_COLORS = { water: t.palette[2], park: t.palette[0] };
const AREA_OPACITY = 0.32;

// Columns: set these to your data's column names
const FEATURE = "feature_id"; // role: feature_id
const ORDER = "vertex_order"; // role: vertex_order
const EAST = "East (m)"; // role: x_m
const NORTH = "North (m)"; // role: y_m
const CLASS = "Feature class"; // role: feature_class

// Data: replace this block with your own records, one object per row (one row per vertex)
const rand = (() => {
  let s = 20261224;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
})();
const EXTENT = 3000;
const riverY = (x) => 760 + 140 * Math.sin(x / 520 + 0.6) + 50 * Math.sin(x / 230);
const riverHalf = (x) => 55 + 15 * Math.sin(x / 400);
const center = [1850, 1900];
const ringR = 480;
const park1 = [300, 2280, 640, 2600];
const park2 = { cx: 2650, cy: 1180, rx: 230, ry: 120 };
// footprints of the grid quarters already laid out, so a later quarter never overlaps an earlier one
const quarterFootprints = [];
const quarterRanges = [];
const blocked = ([x, y]) =>
  quarterFootprints.some((inside) => inside([x, y])) ||
  x < 0 ||
  x > EXTENT ||
  y < 0 ||
  y > EXTENT ||
  Math.abs(y - riverY(x)) < riverHalf(x) + 18 ||
  (x > park1[0] - 8 && x < park1[2] + 8 && y > park1[1] - 8 && y < park1[3] + 8) ||
  ((x - park2.cx) / (park2.rx + 10)) ** 2 + ((y - park2.cy) / (park2.ry + 10)) ** 2 < 1 ||
  Math.hypot(x - center[0], y - center[1]) < ringR + 45;
const features = [];
const addFeature = (cls, pts) => features.push({ cls, pts });
// split a lattice line into street pieces of up to three blocks, dropping blocked vertices
const addLatticeLine = (cls, pts) => {
  let run = [];
  const flush = () => {
    for (let i = 0; i < run.length - 1; i += 3) addFeature(cls, run.slice(i, i + 4));
    run = [];
  };
  pts.forEach((p, i) => {
    const mid = i > 0 ? [(p[0] + pts[i - 1][0]) / 2, (p[1] + pts[i - 1][1]) / 2] : p;
    if (blocked(p)) return flush();
    if (run.length && blocked(mid)) flush();
    run.push(p);
  });
  flush();
};
// rectangular grid quarters: origin, rotation, block size, counts, every 4th line a tertiary street
[
  { o: [80, 1110], a: 0, du: 95, dv: 78, nu: 13, nv: 24 },
  { o: [120, 120], a: -0.2, du: 110, dv: 85, nu: 27, nv: 9 },
  { o: [2330, 1420], a: 0.42, du: 90, dv: 90, nu: 10, nv: 18 },
  { o: [1250, 960], a: 0.08, du: 85, dv: 75, nu: 12, nv: 7 },
  { o: [1250, 2420], a: -0.12, du: 80, dv: 80, nu: 7, nv: 8 },
].forEach(({ o, a, du, dv, nu, nv }) => {
  const firstFeature = features.length;
  const at = (i, j) => [o[0] + i * du * Math.cos(a) - j * dv * Math.sin(a), o[1] + i * du * Math.sin(a) + j * dv * Math.cos(a)];
  for (let j = 0; j < nv; j++) addLatticeLine(j % 4 === 0 ? "tertiary" : "residential", Array.from({ length: nu }, (_, i) => at(i, j)));
  for (let i = 0; i < nu; i++) addLatticeLine(i % 4 === 0 ? "tertiary" : "residential", Array.from({ length: nv }, (_, j) => at(i, j)));
  // claim the quarter's lattice area plus half a block on every side
  quarterFootprints.push(([x, y]) => {
    const u = ((x - o[0]) * Math.cos(a) + (y - o[1]) * Math.sin(a)) / du;
    const v = (-(x - o[0]) * Math.sin(a) + (y - o[1]) * Math.cos(a)) / dv;
    return u > -0.5 && u < nu - 0.5 && v > -0.5 && v < nv - 0.5;
  });
  quarterRanges.push([firstFeature, features.length]);
});
// ring road around the old center, in four arcs that share their end vertices
const ring = Array.from({ length: 48 }, (_, k) => {
  const ang = (k / 48) * 2 * Math.PI;
  const r = ringR + 22 * Math.sin(3 * ang);
  return [center[0] + r * Math.cos(ang), center[1] + r * Math.sin(ang)];
});
for (let q = 0; q < 4; q++) addFeature("primary", Array.from({ length: 13 }, (_, k) => ring[(q * 12 + k) % 48]));
// irregular old center: a jittered lattice with short, bent streets, joined to the ring
const nodes = new Map();
for (let i = -7; i <= 7; i++)
  for (let j = -7; j <= 7; j++) {
    const p = [center[0] + i * 68 + (rand() - 0.5) * 40, center[1] + j * 68 + (rand() - 0.5) * 40];
    if (Math.hypot(p[0] - center[0], p[1] - center[1]) < ringR - 50) nodes.set(`${i},${j}`, p);
  }
const bentStreet = (p, q, cls) => {
  const bend = (rand() - 0.5) * 26;
  const len = Math.hypot(q[0] - p[0], q[1] - p[1]);
  const mid = [(p[0] + q[0]) / 2 - ((q[1] - p[1]) / len) * bend, (p[1] + q[1]) / 2 + ((q[0] - p[0]) / len) * bend];
  addFeature(cls, [p, mid, q]);
};
nodes.forEach((p, key) => {
  const [i, j] = key.split(",").map(Number);
  [[i + 1, j], [i, j + 1]].forEach(([a, b]) => {
    const q = nodes.get(`${a},${b}`);
    const main = (j === 0 && b === 0) || (i === 0 && a === 0);
    if (q && (main || rand() < 0.8)) bentStreet(p, q, main ? "tertiary" : "residential");
  });
});
ring.forEach((r, k) => {
  if (k % 2) return;
  let best = null;
  nodes.forEach((p) => {
    if (!best || Math.hypot(p[0] - r[0], p[1] - r[1]) < Math.hypot(best[0] - r[0], best[1] - r[1])) best = p;
  });
  if (Math.hypot(best[0] - r[0], best[1] - r[1]) < 130) bentStreet(best, r, "residential");
});
// embankment road along the north bank, one vertex every 100 m
const bankRoadY = (x) => riverY(x) + riverHalf(x) + 40;
// radial main roads leave the ring; the one heading south crosses the river as a bridge,
// the south-east one ends on a vertex of the embankment road
[2, 10, 18, 26, 34, 42].forEach((k, n) => {
  const base = (k / 48) * 2 * Math.PI;
  const pts = [ring[k]];
  for (let step = 1; step < 40; step++) {
    const ang = base + 0.12 * Math.sin(step / 3 + n);
    const last = pts[pts.length - 1];
    const p = [last[0] + 120 * Math.cos(ang), last[1] + 120 * Math.sin(ang)];
    if (p[0] < 0 || p[0] > EXTENT || p[1] < 0 || p[1] > EXTENT) break;
    if (k === 42 && p[1] <= bankRoadY(p[0])) {
      const x = Math.min(Math.round(p[0] / 100) * 100, 3000);
      pts.push([x, bankRoadY(x)]);
      break;
    }
    pts.push(p);
  }
  addFeature(n % 3 === 1 ? "secondary" : "primary", pts);
});
addFeature("secondary", Array.from({ length: 31 }, (_, i) => [i * 100, bankRoadY(i * 100)]));
// short streets tie the small north quarter to its neighbours and the ring road at shared vertices
{
  const [from, to] = quarterRanges[4];
  const own = features.slice(from, to);
  const others = features.filter((f, id) => id < from || id >= to);
  const links = [];
  own.forEach((f) =>
    f.pts.forEach((p) =>
      others.forEach((g) =>
        g.pts.forEach((q) => {
          const d = Math.hypot(p[0] - q[0], p[1] - q[1]);
          if (d > 8 && d < 150) links.push({ d, p, q });
        }),
      ),
    ),
  );
  const chosen = [];
  links
    .sort((a, b) => a.d - b.d)
    .forEach((l) => {
      if (chosen.length < 6 && chosen.every((c) => Math.hypot(c.p[0] - l.p[0], c.p[1] - l.p[1]) > 140)) chosen.push(l);
    });
  chosen.forEach((l) => addFeature("residential", [l.p, l.q]));
}
addFeature("secondary", Array.from({ length: 15 }, (_, i) => [555, 1110 - i * 78]));
// water and parks as closed outlines
const bankX = Array.from({ length: 41 }, (_, i) => i * 75);
addFeature("water", [...bankX.map((x) => [x, riverY(x) + riverHalf(x)]), ...bankX.reverse().map((x) => [x, riverY(x) - riverHalf(x)])]);
addFeature("park", [[park1[0], park1[1]], [park1[2], park1[1]], [park1[2], park1[3]], [park1[0], park1[3]]]);
addFeature("park", Array.from({ length: 24 }, (_, k) => [park2.cx + park2.rx * Math.cos((k / 24) * 2 * Math.PI), park2.cy + park2.ry * Math.sin((k / 24) * 2 * Math.PI)]));
const data = features.flatMap(({ cls, pts }, id) =>
  pts.map(([x, y], i) => ({ [FEATURE]: 1000 + id, [ORDER]: i + 1, [EAST]: Math.round(x * 10) / 10, [NORTH]: Math.round(y * 10) / 10, [CLASS]: cls })),
);

// Plot: group the vertices into features, in vertex order
const byFeature = new Map();
data
  .filter((d) => d[FEATURE] != null && d[EAST] != null && d[NORTH] != null)
  .forEach((d) => {
    if (!byFeature.has(d[FEATURE])) byFeature.set(d[FEATURE], { id: d[FEATURE], cls: d[CLASS], rows: [] });
    byFeature.get(d[FEATURE]).rows.push(d);
  });
const shapes = [...byFeature.values()].map((f) => ({ ...f, rows: f.rows.sort((a, b) => a[ORDER] - b[ORDER]) }));
const streets = shapes
  .filter((f) => ROAD_CLASSES.includes(f.cls) && f.rows.length > 1)
  .sort((a, b) => ROAD_CLASSES.indexOf(a.cls) - ROAD_CLASSES.indexOf(b.cls));
const areas = shapes.filter((f) => !ROAD_CLASSES.includes(f.cls) && f.rows.length > 2);
const areaClasses = [...new Set(areas.map((f) => f.cls))];
const areaColor = (cls) => AREA_COLORS[cls] ?? t.palette[areaClasses.indexOf(cls) % t.palette.length];
const roadClasses = ROAD_CLASSES.filter((c) => streets.some((f) => f.cls === c));

// Layout: title band on top, key band below, the map fills the rest at equal scale in both directions
const HEADER = 92;
const KEY = 64;
const chartW = SIZE.width;
const chartH = SIZE.height - HEADER - KEY;
const margin = { top: 8, bottom: 8, left: 24, right: 24 };
const drawW = chartW - margin.left - margin.right;
const drawH = chartH - margin.top - margin.bottom;
const xs = data.map((d) => d[EAST]).filter((v) => v != null);
const ys = data.map((d) => d[NORTH]).filter((v) => v != null);
const [xMin, xMax, yMin, yMax] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
const pxPerM = Math.min(drawW / (xMax - xMin || 1), drawH / (yMax - yMin || 1));
const xMid = (xMin + xMax) / 2;
const yMid = (yMin + yMax) / 2;
const domainX = [xMid - drawW / pxPerM / 2, xMid + drawW / pxPerM / 2];
const domainY = [yMid - drawH / pxPerM / 2, yMid + drawH / pxPerM / 2];

// Scale bar: a 1-2-5 length near a fifth of the map's width
const rawBar = (xMax - xMin) / 5;
const mag = 10 ** Math.floor(Math.log10(rawBar));
const barM = [1, 2, 5, 10].map((f) => f * mag).filter((v) => v <= rawBar).pop();
const barLabel = barM >= 1000 ? `${barM / 1000} km` : `${barM} m`;

const xAxis = [
  { id: "map", scaleType: "linear", min: domainX[0], max: domainX[1], position: "none", height: 0 },
  ...streets.map((f) => ({
    id: `x-${f.id}`,
    scaleType: "linear",
    data: f.rows.map((d) => d[EAST]),
    min: domainX[0],
    max: domainX[1],
    position: "none",
    height: 0,
  })),
];
const yAxis = [{ id: "map-y", min: domainY[0], max: domainY[1], position: "none", width: 0 }];
const series = streets.map((f) => ({
  type: "line",
  id: `${f.cls}-${f.id}`,
  xAxisId: `x-${f.id}`,
  yAxisId: "map-y",
  data: f.rows.map((d) => d[NORTH]),
  label: f.cls,
  color: t.ink,
  curve: "linear",
  showMark: false,
}));
const lineSx = Object.fromEntries(
  roadClasses.map((c) => [`& .MuiLineChart-line[data-series^="${c}-"]`, { strokeWidth: ROAD_WIDTHS[ROAD_CLASSES.indexOf(c)] }]),
);

// Water and parks: filled outlines under the streets, in the chart's own scales
function AreaLayer() {
  const xScale = useXScale("map");
  const yScale = useYScale("map-y");
  return (
    <g>
      {areas.map((f) => (
        <path
          key={f.id}
          d={"M" + f.rows.map((d) => `${xScale(d[EAST])},${yScale(d[NORTH])}`).join("L") + "Z"}
          fill={areaColor(f.cls)}
          fillOpacity={AREA_OPACITY}
          stroke="none"
        />
      ))}
    </g>
  );
}

export default function Chart() {
  return (
    <Box sx={{ width: SIZE.width, height: SIZE.height, color: t.ink, fontFamily: "inherit" }}>
      <Box sx={{ height: HEADER, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center" }}>
        <Box sx={{ fontSize: 22, fontWeight: 600, color: t.ink }}>map-street-network · javascript · muix · anyplot.ai</Box>
        <Box sx={{ fontSize: 15, color: t.inkSoft, mt: 0.5 }}>
          An invented city, generated with a fixed random seed · street width shows road class
        </Box>
      </Box>
      <ChartsContainer
        width={chartW}
        height={chartH}
        margin={margin}
        series={series}
        xAxis={xAxis}
        yAxis={yAxis}
        skipAnimation
        disableAxisListener
        sx={{
          "& .MuiLineChart-line": { strokeLinecap: "round", strokeLinejoin: "round" },
          ...lineSx,
        }}
      >
        <AreaLayer />
        <LinePlot />
      </ChartsContainer>
      <Box sx={{ height: KEY, display: "flex", justifyContent: "center", alignItems: "center", gap: 4, fontSize: 15, color: t.inkSoft }}>
        {roadClasses.map((c) => (
          <Box key={c} sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            <svg width={44} height={14}>
              <line x1={4} x2={40} y1={7} y2={7} stroke={t.ink} strokeWidth={ROAD_WIDTHS[ROAD_CLASSES.indexOf(c)]} strokeLinecap="round" />
            </svg>
            {c}
          </Box>
        ))}
        {areaClasses.map((c) => (
          <Box key={c} sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            <Box sx={{ width: 26, height: 16, borderRadius: "3px", bgcolor: areaColor(c), opacity: AREA_OPACITY }} />
            {c}
          </Box>
        ))}
        <Box sx={{ display: "flex", alignItems: "center", gap: 1, color: t.ink }}>
          <svg width={barM * pxPerM + 4} height={14}>
            <path d={`M2,4V11H${barM * pxPerM + 2}V4`} fill="none" stroke={t.ink} strokeWidth={2} />
          </svg>
          {barLabel}
        </Box>
      </Box>
    </Box>
  );
}
