// anyplot.ai
// map-route-path: Route Path Map
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-29

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "map-route-path · javascript · muix · anyplot.ai";
const BASEMAP_CAPTION =
  "Coordinates: WGS 84 (EPSG:4326) · Basemap: simplified IJ waterfront, canal ring, main streets, Amstel and Vondelpark";
const TITLE_HEIGHT = 54;
const CAPTION_HEIGHT = 32;
const X_AXIS_HEIGHT = 58;
const Y_AXIS_WIDTH = 98;
const MARGIN = { top: 20, right: 300, bottom: 14, left: 16 };
const LABEL_OFFSET = 18;
const PAD_SHARE = 0.14;
const ARROW_STRIDE = 8;

// Columns: set these to your data's column names
const SEQUENCE = "Waypoint sequence"; // role: sequence
const LAT = "Latitude (°N)"; // role: lat
const LON = "Longitude (°E)"; // role: lon
const PROGRESS = "Elapsed time share"; // role: timestamp
const LANDMARK = "Landmark"; // role: label

// Data: replace this block with your own records
const KEYFRAMES: Array<[number, number, string]> = [
  [52.3731, 4.8926, "Start · Dam Square"],
  [52.3702, 4.8895, ""],
  [52.3668, 4.8838, ""],
  [52.364, 4.8815, ""],
  [52.358, 4.8686, "Vondelpark West"],
  [52.3565, 4.8755, ""],
  [52.3585, 4.8815, ""],
  [52.36, 4.8852, "Rijksmuseum"],
  [52.3635, 4.892, ""],
  [52.3662, 4.8995, ""],
  [52.3678, 4.904, "Waterlooplein"],
  [52.372, 4.9005, ""],
  [52.3755, 4.896, ""],
  [52.3765, 4.884, "Jordaan"],
  [52.3795, 4.8895, ""],
  [52.3791, 4.9003, "End · Amsterdam Centraal"],
];

const STEPS_PER_LEG = 4;
const TOTAL_WAYPOINTS = (KEYFRAMES.length - 1) * STEPS_PER_LEG + 1;
const data: Array<Record<string, string | number>> = [];

let seed = 42;
for (let leg = 0; leg < KEYFRAMES.length - 1; leg++) {
  const [lat1, lon1, name1] = KEYFRAMES[leg];
  const [lat2, lon2] = KEYFRAMES[leg + 1];
  for (let s = 0; s < STEPS_PER_LEG; s++) {
    const idx = leg * STEPS_PER_LEG + s;
    const u = s / STEPS_PER_LEG;
    seed = (seed * 1664525 + 1013904223) >>> 0;
    const r1 = seed / 0x100000000;
    seed = (seed * 1664525 + 1013904223) >>> 0;
    const r2 = seed / 0x100000000;
    const wobble = Math.sin(u * Math.PI);
    const jLat = (r1 - 0.5) * 0.0005 * wobble;
    const jLon = (r2 - 0.5) * 0.0007 * wobble;
    data.push({
      [SEQUENCE]: idx,
      [LAT]: Number((lat1 + (lat2 - lat1) * u + jLat).toFixed(6)),
      [LON]: Number((lon1 + (lon2 - lon1) * u + jLon).toFixed(6)),
      [PROGRESS]: Number((idx / (TOTAL_WAYPOINTS - 1)).toFixed(4)),
      [LANDMARK]: s === 0 ? name1 : "",
    });
  }
}
const lastKeyframe = KEYFRAMES[KEYFRAMES.length - 1];
data.push({
  [SEQUENCE]: TOTAL_WAYPOINTS - 1,
  [LAT]: lastKeyframe[0],
  [LON]: lastKeyframe[1],
  [PROGRESS]: 1,
  [LANDMARK]: lastKeyframe[2],
});

// Basemap: simplified [lat, lon] outlines of the city around the route
const RING_CENTER: [number, number] = [52.3772, 4.8948];
const CANAL_RING_RADII = [0.0045, 0.0068, 0.0089, 0.011, 0.0152]; // Singel … Singelgracht (° lat)
const WATER_AREAS: Array<Array<[number, number]>> = [
  // IJ waterfront north of Centraal
  [
    [52.3812, 4.84], [52.3808, 4.875], [52.3815, 4.893], [52.3812, 4.905],
    [52.3802, 4.915], [52.3805, 4.93], [52.39, 4.93], [52.39, 4.84],
  ],
  // Oosterdok
  [[52.3778, 4.9035], [52.3785, 4.912], [52.3768, 4.9135], [52.3762, 4.905]],
];
const RIVERS: Array<Array<[number, number]>> = [
  // Amstel
  [[52.35, 4.907], [52.356, 4.9055], [52.3615, 4.9035], [52.3655, 4.9005], [52.3675, 4.8975], [52.3695, 4.8955]],
];
// Main streets: Damrak/Rokin axis, Nieuwezijds Voorburgwal, Raadhuisstraat, Leidsestraat, Weesperstraat, Overtoom
const STREETS: Array<Array<[number, number]>> = [
  [[52.3791, 4.9003], [52.3755, 4.8975], [52.3731, 4.8926], [52.3702, 4.8918], [52.3665, 4.8925], [52.3659, 4.8968]],
  [[52.3771, 4.8905], [52.3731, 4.8905], [52.3702, 4.8895], [52.3668, 4.8838]],
  [[52.3731, 4.8905], [52.3735, 4.8855], [52.3738, 4.8795]],
  [[52.3705, 4.8905], [52.3668, 4.8855], [52.3641, 4.8843], [52.3622, 4.8838]],
  [[52.3665, 4.8968], [52.3678, 4.9015], [52.3618, 4.9068], [52.3568, 4.9075]],
  [[52.3622, 4.8838], [52.3605, 4.8775], [52.3612, 4.8705], [52.3625, 4.8625]],
];
const PARKS: Array<Array<[number, number]>> = [
  // Vondelpark
  [
    [52.3612, 4.8795], [52.3601, 4.8805], [52.3578, 4.8725], [52.3561, 4.8625],
    [52.3555, 4.858], [52.3567, 4.8575], [52.3585, 4.866], [52.3603, 4.8745],
  ],
];

// Plot: reads only data and the constants above
const sortedRows = [...data].sort(
  (a, b) => Number(a[SEQUENCE]) - Number(b[SEQUENCE]),
);
const nWaypoints = sortedRows.length;
const lats = sortedRows.map((d) => Number(d[LAT]));
const lons = sortedRows.map((d) => Number(d[LON]));
const progressVals = sortedRows.map((d) => Number(d[PROGRESS]));
const minProgress = Math.min(...progressVals);
const maxProgress = Math.max(...progressVals);

const minLat = Math.min(...lats);
const maxLat = Math.max(...lats);
const minLon = Math.min(...lons);
const maxLon = Math.max(...lons);
const meanLatRad = (((minLat + maxLat) / 2) * Math.PI) / 180;
const cosMeanLat = Math.cos(meanLatRad);

const { width: canvasW, height: canvasH } = window.ANYPLOT_SIZE;
const chartH = canvasH - TITLE_HEIGHT - CAPTION_HEIGHT;
const drawW = canvasW - MARGIN.left - MARGIN.right - Y_AXIS_WIDTH;
const drawH = chartH - MARGIN.top - MARGIN.bottom - X_AXIS_HEIGHT;
const targetAspect = drawW / drawH;

const rawLonSpan = (maxLon - minLon) * (1 + 2 * PAD_SHARE);
const rawLatSpan = (maxLat - minLat) * (1 + 2 * PAD_SHARE);
const rawGroundAspect = (rawLonSpan * cosMeanLat) / rawLatSpan;

const finalLonSpan =
  rawGroundAspect >= targetAspect
    ? rawLonSpan
    : (rawLatSpan * targetAspect) / cosMeanLat;
const finalLatSpan =
  rawGroundAspect >= targetAspect
    ? (rawLonSpan * cosMeanLat) / targetAspect
    : rawLatSpan;

const centerLon = (minLon + maxLon) / 2;
const centerLat = (minLat + maxLat) / 2;
const xAxisMin = centerLon - finalLonSpan / 2;
const xAxisMax = centerLon + finalLonSpan / 2;
const yAxisMin = centerLat - finalLatSpan / 2;
const yAxisMax = centerLat + finalLatSpan / 2;

const startColor = t.palette[0];
const endColor = t.palette[4];

const waterColor = t.palette[2];
const parkColor = t.palette[0];

// Marks ramp of the Imprint palette (theme stops), evaluated at a 0..1 share
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const progressShare = (v: number) => (v - minProgress) / (maxProgress - minProgress);
const routeColor = (v: number) => rampAt(t.seqMarks, progressShare(v));

// Series handed to MUI X: a halo line, one colored line per leg, waypoint dots, start and end
const HALO = "halo";
const legSeries = sortedRows.slice(0, -1).map((row, i) => ({
  type: "line" as const,
  id: `leg-${i}`,
  data: sortedRows.map((_, j) => (j === i || j === i + 1 ? lats[j] : null)),
  color: routeColor(Number(row[PROGRESS])),
  showMark: false,
  curve: "linear" as const,
}));
const routeSeries = [
  {
    type: "line" as const,
    id: HALO,
    data: lats,
    color: t.pageBg,
    showMark: false,
    curve: "linear" as const,
  },
  ...legSeries,
];
const dotSeries = [
  {
    type: "scatter" as const,
    id: "waypoints",
    markerSize: 4,
    zAxisId: "seqAxis",
    data: sortedRows.slice(1, -1).map((row, i) => ({
      id: i,
      x: Number(row[LON]),
      y: Number(row[LAT]),
      z: Number(row[PROGRESS]),
    })),
  },
  {
    type: "scatter" as const,
    id: "start",
    markerSize: 10,
    color: t.palette[0],
    data: [{ id: 0, x: lons[0], y: lats[0] }],
  },
  {
    type: "scatter" as const,
    id: "end",
    markerSize: 10,
    color: endColor,
    data: [{ id: 0, x: lons[nWaypoints - 1], y: lats[nWaypoints - 1] }],
  },
];

// Scatter marker slot: the end of the route is a square, every other mark a circle
function RouteMarker({ seriesId, x, y, color, size }: { seriesId: string; x: number; y: number; color: string; size: number }) {
  return seriesId === "end" ? (
    <rect x={x - size} y={y - size} width={2 * size} height={2 * size} rx={2.5} fill={color} stroke={t.pageBg} strokeWidth={2.5} />
  ) : (
    <circle cx={x} cy={y} r={size} fill={color} stroke={t.pageBg} strokeWidth={seriesId === "start" ? 2.5 : 1} />
  );
}
const seriesCss: Record<string, unknown> = {
  [`& .MuiLineChart-line[data-series="${HALO}"]`]: { strokeWidth: 8 },
  '& .MuiLineChart-line[data-series^="leg-"]': { strokeWidth: 4, strokeLinecap: "round" },
};

function Basemap() {
  const { left, top, width, height } = useDrawingArea();
  const xScale = useXScale("lon") as (v: number) => number;
  const yScale = useYScale("lat") as (v: number) => number;
  const toPath = (coords: Array<[number, number]>, closed: boolean) =>
    coords
      .map(([la, lo], i) => `${i === 0 ? "M" : "L"}${xScale(lo).toFixed(1)},${yScale(la).toFixed(1)}`)
      .join(" ") + (closed ? " Z" : "");

  // Canal ring: half-moon arcs opening towards the IJ, in ground-true proportions
  const canalArcs = CANAL_RING_RADII.map((r) => {
    const arc: Array<[number, number]> = [];
    for (let deg = -12; deg <= 192; deg += 4) {
      const a = (deg * Math.PI) / 180;
      arc.push([RING_CENTER[0] - r * Math.sin(a) * 0.85, RING_CENTER[1] + (r * Math.cos(a)) / cosMeanLat]);
    }
    return arc;
  });

  return (
    <g>
      <defs>
        <clipPath id="basemap-clip">
          <rect x={left} y={top} width={width} height={height} />
        </clipPath>
      </defs>
      <g clipPath="url(#basemap-clip)">
        {PARKS.map((poly, i) => (
          <path key={`park-${i}`} d={toPath(poly, true)} fill={parkColor} fillOpacity={0.12} stroke="none" />
        ))}
        {WATER_AREAS.map((poly, i) => (
          <path key={`water-${i}`} d={toPath(poly, true)} fill={waterColor} fillOpacity={0.13} stroke="none" />
        ))}
        {STREETS.map((line, i) => (
          <path
            key={`street-${i}`}
            d={toPath(line, false)}
            fill="none"
            stroke={t.inkSoft}
            strokeOpacity={0.3}
            strokeWidth={2}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        ))}
        {canalArcs.map((arc, i) => (
          <path
            key={`canal-${i}`}
            d={toPath(arc, false)}
            fill="none"
            stroke={waterColor}
            strokeOpacity={0.2}
            strokeWidth={i === CANAL_RING_RADII.length - 1 ? 7 : 4}
            strokeLinecap="round"
          />
        ))}
        {RIVERS.map((line, i) => (
          <path
            key={`river-${i}`}
            d={toPath(line, false)}
            fill="none"
            stroke={waterColor}
            strokeOpacity={0.2}
            strokeWidth={10}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        ))}
      </g>
    </g>
  );
}

function RouteOverlay() {
  const { left, top, width } = useDrawingArea();
  const xScale = useXScale("lon") as (v: number) => number;
  const yScale = useYScale("lat") as (v: number) => number;

  const pts = sortedRows.map((row) => ({
    x: xScale(Number(row[LON])),
    y: yScale(Number(row[LAT])),
    progress: Number(row[PROGRESS]),
    landmark: String(row[LANDMARK]),
    lat: Number(row[LAT]),
    lon: Number(row[LON]),
  }));

  // Points sampled densely along the route, used to keep landmark labels off the line
  const routeSamples = pts.slice(0, -1).flatMap((p, i) =>
    [0, 0.25, 0.5, 0.75].map((f) => [p.x + (pts[i + 1].x - p.x) * f, p.y + (pts[i + 1].y - p.y) * f]),
  );
  const startPt = pts[0];
  const endPt = pts[pts.length - 1];
  const startLabel = startPt.landmark || "Start";
  const endLabel = endPt.landmark || "End";

  // Compass rose in top-right corner of drawing area
  const roseCx = left + width - 38;
  const roseCy = top + 46;
  const roseR = 16;

  // Right-side legend panel
  const legX = left + width + 24;
  const legY = top + 16;
  const barW = 190;
  const barH = 14;

  return (
    <g>
      <defs>
        <linearGradient id="route-seq-grad" x1="0%" y1="0%" x2="100%" y2="0%">
          {t.seqMarks.map(([pos, stop]: [number, string]) => (
            <stop key={pos} offset={`${pos * 100}%`} stopColor={stop} />
          ))}
        </linearGradient>
      </defs>

      {/* Direction chevrons along the trajectory */}
      {pts.slice(0, -1).map((p, i) => {
        if (i === 0 || i % ARROW_STRIDE !== 4) return null;
        const next = pts[i + 1];
        const mx = (p.x + next.x) / 2;
        const my = (p.y + next.y) / 2;
        const angleDeg = (Math.atan2(next.y - p.y, next.x - p.x) * 180) / Math.PI;
        return (
          <g key={`arrow-${i}`} transform={`translate(${mx}, ${my}) rotate(${angleDeg})`}>
            <polygon
              points="10,0 -8,-7.5 -4,0 -8,7.5"
              fill={t.ink}
              stroke={t.pageBg}
              strokeWidth={1.5}
              strokeLinejoin="round"
            />
          </g>
        );
      })}

      {/* Intermediate landmark labels derived from LANDMARK column */}
      {pts.slice(1, -1).map((p, i) => {
        if (!p.landmark) return null;
        // Try 8 positions around the waypoint; keep the one whose text box lies farthest from the route
        const labelW = p.landmark.length * 7.6;
        let best = { score: -Infinity, nx: 0, ny: 0, anchor: "middle" as "start" | "middle" | "end" };
        for (let k = 0; k < 8; k++) {
          const a = (k * Math.PI) / 4;
          const nx = Math.cos(a);
          const ny = Math.sin(a);
          const anchor = nx < -0.3 ? "end" : nx > 0.3 ? "start" : "middle";
          const bx = p.x + nx * LABEL_OFFSET;
          const x0 = anchor === "end" ? bx - labelW : anchor === "middle" ? bx - labelW / 2 : bx;
          const y1 = p.y + ny * LABEL_OFFSET + 5;
          const y0 = y1 - 14;
          const score = Math.min(
            ...routeSamples.map(([sx, sy]) =>
              Math.hypot(Math.max(x0 - sx, 0, sx - x0 - labelW), Math.max(y0 - sy, 0, sy - y1)),
            ),
          );
          if (score > best.score) best = { score, nx, ny, anchor };
        }
        return (
          <text
            key={`lm-${i}`}
            x={p.x + best.nx * LABEL_OFFSET}
            y={p.y + best.ny * LABEL_OFFSET + 5}
            textAnchor={best.anchor}
            fontSize={14}
            fontWeight={500}
            fill={t.inkSoft}
            stroke={t.pageBg}
            strokeWidth={3.5}
            paintOrder="stroke"
          >
            {p.landmark}
          </text>
        );
      })}

      {/* Start and end callouts (the markers are series) */}
      <text
        x={startPt.x - 15}
        y={startPt.y + 5}
        textAnchor="end"
        fontSize={15}
        fontWeight={700}
        fill={t.ink}
        stroke={t.pageBg}
        strokeWidth={4}
        paintOrder="stroke"
      >
        {startLabel}
      </text>

      <text
        x={endPt.x + 15}
        y={endPt.y - 10}
        textAnchor="start"
        fontSize={15}
        fontWeight={700}
        fill={t.ink}
        stroke={t.pageBg}
        strokeWidth={4}
        paintOrder="stroke"
      >
        {endLabel}
      </text>

      {/* Geographic compass rose */}
      <g>
        <circle
          cx={roseCx}
          cy={roseCy}
          r={roseR + 4}
          fill={t.elevatedBg}
          stroke={t.grid}
          strokeWidth={1}
        />
        <polygon
          points={`${roseCx},${roseCy - roseR} ${roseCx - 5},${roseCy + 4} ${roseCx},${roseCy} ${roseCx + 5},${roseCy + 4}`}
          fill={t.ink}
        />
        <text
          x={roseCx}
          y={roseCy - roseR - 8}
          textAnchor="middle"
          fontSize={14}
          fontWeight={700}
          fill={t.ink}
        >
          N
        </text>
      </g>

      {/* Right-side legend panel */}
      <g transform={`translate(${legX}, ${legY})`}>
        <text x={0} y={14} fontSize={15} fontWeight={700} fill={t.ink}>
          Route endpoints
        </text>
        <g transform="translate(0, 34)">
          <circle cx={9} cy={0} r={8} fill={startColor} stroke={t.pageBg} strokeWidth={2} />
          <text x={26} y={5} fontSize={14} fill={t.ink}>
            {startLabel}
          </text>
        </g>
        <g transform="translate(0, 64)">
          <rect
            x={1}
            y={-8}
            width={16}
            height={16}
            rx={2}
            fill={endColor}
            stroke={t.pageBg}
            strokeWidth={2}
          />
          <text x={26} y={5} fontSize={14} fill={t.ink}>
            {endLabel}
          </text>
        </g>
        <g transform="translate(0, 94)">
          <polygon points="17,0 2,-6.5 5.5,0 2,6.5" fill={t.ink} />
          <text x={26} y={5} fontSize={14} fill={t.ink}>
            Travel direction
          </text>
          <text x={26} y={24} fontSize={14} fill={t.inkSoft}>
            {`${nWaypoints} waypoints in sequence`}
          </text>
        </g>

        <text x={0} y={162} fontSize={15} fontWeight={700} fill={t.ink}>
          Basemap
        </text>
        <g transform="translate(0, 184)">
          <rect x={1} y={-8} width={16} height={16} rx={2} fill={waterColor} fillOpacity={0.25} />
          <text x={26} y={5} fontSize={14} fill={t.ink}>
            Water · canals
          </text>
        </g>
        <g transform="translate(0, 212)">
          <rect x={1} y={-8} width={16} height={16} rx={2} fill={parkColor} fillOpacity={0.22} />
          <text x={26} y={5} fontSize={14} fill={t.ink}>
            Park
          </text>
        </g>
        <g transform="translate(0, 240)">
          <line x1={1} y1={0} x2={17} y2={0} stroke={t.inkSoft} strokeOpacity={0.5} strokeWidth={2} strokeLinecap="round" />
          <text x={26} y={5} fontSize={14} fill={t.ink}>
            Main streets
          </text>
        </g>

        <g transform="translate(0, 290)">
          <text x={0} y={0} fontSize={15} fontWeight={700} fill={t.ink}>
            {PROGRESS}
          </text>
          <rect
            x={0}
            y={12}
            width={barW}
            height={barH}
            rx={3}
            fill="url(#route-seq-grad)"
            stroke={t.grid}
            strokeWidth={1}
          />
          <text x={0} y={44} fontSize={14} fill={t.inkSoft}>
            {`${minProgress.toFixed(2)} (Early)`}
          </text>
          <text x={barW} y={44} textAnchor="end" fontSize={14} fill={t.inkSoft}>
            {`${maxProgress.toFixed(2)} (Late)`}
          </text>
        </g>
      </g>
    </g>
  );
}

export default function Chart() {
  return (
    <div
      style={{
        width: canvasW,
        height: canvasH,
        backgroundColor: t.pageBg,
        display: "flex",
        flexDirection: "column",
        fontFamily: "Inter, system-ui, sans-serif",
      }}
    >
      <div
        style={{
          height: TITLE_HEIGHT,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: 22,
          fontWeight: 600,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <ChartsContainer
        width={canvasW}
        height={chartH}
        margin={MARGIN}
        skipAnimation
        series={[...routeSeries, ...dotSeries]}
        sx={seriesCss}
        xAxis={[
          {
            id: "lon",
            scaleType: "linear",
            data: lons,
            min: xAxisMin,
            max: xAxisMax,
            height: X_AXIS_HEIGHT,
            label: LON,
            labelStyle: { fontSize: 16, fill: t.ink, fontWeight: 500 },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            valueFormatter: (v: number) => `${v.toFixed(3)}°`,
          },
        ]}
        yAxis={[
          {
            id: "lat",
            scaleType: "linear",
            min: yAxisMin,
            max: yAxisMax,
            width: Y_AXIS_WIDTH,
            label: LAT,
            labelStyle: { fontSize: 16, fill: t.ink, fontWeight: 500 },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            valueFormatter: (v: number) => `${v.toFixed(3)}°`,
          },
        ]}
        zAxis={[
          {
            id: "seqAxis",
            min: minProgress,
            max: maxProgress,
            colorMap: {
              type: "continuous",
              color: routeColor,
            },
          },
        ]}
      >
        <Basemap />
        <ChartsGrid horizontal vertical />
        <LinePlot />
        <ScatterPlot slots={{ marker: RouteMarker }} />
        <RouteOverlay />
        <ChartsXAxis axisId="lon" />
        <ChartsYAxis axisId="lat" />
      </ChartsContainer>
      <div
        style={{
          height: CAPTION_HEIGHT,
          paddingLeft: MARGIN.left + Y_AXIS_WIDTH,
          display: "flex",
          alignItems: "center",
          fontSize: 14,
          color: t.inkSoft,
        }}
      >
        {BASEMAP_CAPTION}
      </div>
    </div>
  );
}
