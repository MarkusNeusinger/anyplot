// anyplot.ai
// heatmap-geographic: Geographic Heatmap for Spatial Density
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01
//# anyplot-orientation: square
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Constants
const KM_PER_DEG = 111.32; // km per degree of latitude, and of longitude at the equator
const PAD_SHARE = 0.04; // map padding around the points, as a share of their extent
const BANDWIDTH_SHARE = 0.03; // Gaussian kernel bandwidth as a share of the larger point extent in km
const KERNEL_CUTOFF = 3; // the kernel is truncated at this many bandwidths
const RASTER_COLS = 200; // density samples across the map width
const DENSITY_FLOOR = 0.12; // relative density below which the layer is fully transparent
const MAX_ALPHA = 0.92; // opacity of the layer at the peak density
const ALPHA_GAMMA = 0.6; // below 1 lifts the opacity of weak hot spots so they stay visible on the dark page
const CELL_OVERLAP = 0.62; // marker radius as a share of the cell width, so neighbouring cells meet
const COLORBAR_TICKS = [0, 0.25, 0.5, 0.75, 1];
const DENSITY_LABEL = "Relative density (peak = 1)";
const TITLE = "heatmap-geographic · javascript · muix · anyplot.ai";
const TITLE_H = 92;
const MARGIN = { top: 16, right: 150, bottom: 16, left: 16 };
const X_AXIS_H = 64;
const Y_AXIS_W = 96;

// Columns: set these to your data's column names
const LATITUDE = "Latitude"; // role: latitude
const LONGITUDE = "Longitude"; // role: longitude

// Data: replace this block with your own records, one object per row, and the basemap of your region
// Bird sightings logged by volunteers across the Netherlands: six wetland and dune sites plus scattered records inland.
// Basemap: simplified polygons of the North Sea with the Wadden Sea and of the IJsselmeer as [longitude, latitude] pairs, and the sites.
const WATERS = [
  [
    [3.0, 54.2], [7.7, 54.2], [7.55, 53.6], [7.2, 53.36], [6.95, 53.33], [6.83, 53.44], [6.55, 53.42], [6.2, 53.41],
    [5.88, 53.4], [5.62, 53.33], [5.42, 53.17], [5.33, 53.07], [5.03, 52.94], [4.75, 52.96], [4.7, 52.85],
    [4.62, 52.7], [4.58, 52.55], [4.55, 52.46], [4.53, 52.37], [4.42, 52.25], [4.3, 52.12], [4.12, 51.98],
    [3.98, 51.93], [3.85, 51.82], [3.7, 51.72], [3.55, 51.7], [3.44, 51.56], [3.57, 51.45], [3.37, 51.37], [3.0, 51.37],
  ],
  [
    [5.33, 53.07], [5.05, 52.94], [5.12, 52.75], [5.29, 52.71], [5.6, 52.62], [5.75, 52.72], [5.7, 52.82],
    [5.45, 52.88], [5.36, 52.88], [5.4, 53.04],
  ],
];
const PLACES = [
  { name: "Amsterdam", lon: 4.9, lat: 52.37 },
  { name: "Zuid-Kennemerland", lon: 4.66, lat: 52.42 },
  { name: "Oostvaardersplassen", lon: 5.4, lat: 52.45 },
  { name: "Veluwe", lon: 5.85, lat: 52.12 },
  { name: "Biesbosch", lon: 4.8, lat: 51.75 },
  { name: "Lauwersmeer", lon: 6.18, lat: 53.33 },
];
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const gaussian = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const hotspots = [
    { lon: 4.92, lat: 52.38, weight: 1.0, sigmaKm: 5.0 },
    { lon: 4.72, lat: 52.4, weight: 0.5, sigmaKm: 2.5 },
    { lon: 5.4, lat: 52.45, weight: 0.85, sigmaKm: 6.0 },
    { lon: 5.85, lat: 52.12, weight: 0.45, sigmaKm: 7.0 },
    { lon: 4.8, lat: 51.75, weight: 0.6, sigmaKm: 4.5 },
    { lon: 6.18, lat: 53.33, weight: 0.4, sigmaKm: 3.5 },
  ];
  const rows: { [LATITUDE]: number; [LONGITUDE]: number }[] = [];
  hotspots.forEach((h) => {
    for (let i = 0; i < Math.round(h.weight * 140); i += 1) {
      const lon = h.lon + (gaussian() * h.sigmaKm) / 68;
      const lat = h.lat + (gaussian() * h.sigmaKm) / 111;
      rows.push({ [LATITUDE]: Math.round(lat * 1e5) / 1e5, [LONGITUDE]: Math.round(lon * 1e5) / 1e5 });
    }
  });
  for (let i = 0; i < 90; i += 1) {
    const lon = 4.9 + rand() * 1.7;
    const lat = 51.8 + rand() * 0.7;
    rows.push({ [LATITUDE]: Math.round(lat * 1e5) / 1e5, [LONGITUDE]: Math.round(lon * 1e5) / 1e5 });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const points = data.filter((d) => Number.isFinite(d[LATITUDE]) && Number.isFinite(d[LONGITUDE]));
const lonLo = Math.min(...points.map((d) => d[LONGITUDE]));
const lonHi = Math.max(...points.map((d) => d[LONGITUDE]));
const latLo = Math.min(...points.map((d) => d[LATITUDE]));
const latHi = Math.max(...points.map((d) => d[LATITUDE]));
const meanLat = (latLo + latHi) / 2;
const cosLat = Math.cos((meanLat * Math.PI) / 180);

// Map extent: the padded point extent, widened on the short side so px per degree of latitude
// equals px per degree of longitude divided by cos(mean latitude)
const drawW = SIZE.width - MARGIN.left - MARGIN.right - Y_AXIS_W;
const drawH = SIZE.height - TITLE_H - MARGIN.top - MARGIN.bottom - X_AXIS_H;
const lonSpan = (lonHi - lonLo) * (1 + 2 * PAD_SHARE);
const latSpan = (latHi - latLo) * (1 + 2 * PAD_SHARE);
const lonView = Math.max(lonSpan, (latSpan * drawW) / drawH / cosLat);
const latView = Math.max(latSpan, (lonSpan * cosLat * drawH) / drawW);
const xMin = (lonLo + lonHi) / 2 - lonView / 2;
const xMax = (lonLo + lonHi) / 2 + lonView / 2;
const yMin = (latLo + latHi) / 2 - latView / 2;
const yMax = (latLo + latHi) / 2 + latView / 2;

// Gaussian kernel density in km, sampled on a raster over the map extent (row 0 at the north edge)
const kmPerDegLon = KM_PER_DEG * cosLat;
const bandwidth = BANDWIDTH_SHARE * Math.max((lonHi - lonLo) * kmPerDegLon, (latHi - latLo) * KM_PER_DEG);
const cutoffSq = (KERNEL_CUTOFF * bandwidth) ** 2;
const rasterRows = Math.round((RASTER_COLS * drawH) / drawW);
const density = new Float32Array(RASTER_COLS * rasterRows);
for (let row = 0; row < rasterRows; row += 1) {
  const lat = yMax - ((row + 0.5) / rasterRows) * (yMax - yMin);
  for (let col = 0; col < RASTER_COLS; col += 1) {
    const lon = xMin + ((col + 0.5) / RASTER_COLS) * (xMax - xMin);
    let sum = 0;
    for (const p of points) {
      const dx = (lon - p[LONGITUDE]) * kmPerDegLon;
      const dy = (lat - p[LATITUDE]) * KM_PER_DEG;
      const distSq = dx * dx + dy * dy;
      if (distSq < cutoffSq) sum += Math.exp(-distSq / (2 * bandwidth * bandwidth));
    }
    density[row * RASTER_COLS + col] = sum;
  }
}
const peak = density.reduce((m, v) => Math.max(m, v), 0);

// Imprint sequential field ramp (theme stops) with a matching opacity ramp
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const relativeDensityAt = (lon: number, lat: number) => {
  const col = Math.min(RASTER_COLS - 1, Math.max(0, Math.floor(((lon - xMin) / (xMax - xMin)) * RASTER_COLS)));
  const row = Math.min(rasterRows - 1, Math.max(0, Math.floor(((yMax - lat) / (yMax - yMin)) * rasterRows)));
  return density[row * RASTER_COLS + col] / peak;
};
const alphaAt = (z: number) => (z <= DENSITY_FLOOR ? 0 : MAX_ALPHA * ((z - DENSITY_FLOOR) / (1 - DENSITY_FLOOR)) ** ALPHA_GAMMA);
const colorAt = (z: number) => rampAt(t.seqFields, z) + Math.round(alphaAt(z) * 255).toString(16).padStart(2, "0");
// Raster cell centres above the floor, handed to MUI X as a scatter series coloured by relative density
const cells: { x: number; y: number; z: number; id: number }[] = [];
density.forEach((v, i) => {
  const z = v / peak;
  if (z > DENSITY_FLOOR) {
    cells.push({
      x: xMin + (((i % RASTER_COLS) + 0.5) / RASTER_COLS) * (xMax - xMin),
      y: yMax - ((Math.floor(i / RASTER_COLS) + 0.5) / rasterRows) * (yMax - yMin),
      z,
      id: i,
    });
  }
});
const cellRadius = (drawW / RASTER_COLS) * CELL_OVERLAP;
const COLORBAR_STOPS = Array.from({ length: 11 }, (_, k) => k / 10);

const subtitle = `n = ${points.length} points · Gaussian kernel density, bandwidth ${bandwidth.toFixed(1)} km · equal ground scale at ${meanLat.toFixed(1)}° N`;

const ringPath = (ring: number[][], xScale: (v: number) => number, yScale: (v: number) => number) =>
  `${ring.map(([lon, lat], i) => `${i === 0 ? "M" : "L"}${xScale(lon)},${yScale(lat)}`).join(" ")} Z`;

function MapLayers() {
  const xScale = useXScale() as unknown as (v: number) => number;
  const yScale = useYScale() as unknown as (v: number) => number;
  const { left, top, width, height } = useDrawingArea();
  const barX = left + width + 32;
  const barW = 22;
  return (
    <g>
      <defs>
        <clipPath id="map-clip">
          <rect x={left} y={top} width={width} height={height} />
        </clipPath>
        <linearGradient id="density-colorbar" x1="0" y1="1" x2="0" y2="0">
          {COLORBAR_STOPS.map((z) => (
            <stop key={z} offset={`${z * 100}%`} stopColor={rampAt(t.seqFields, z)} stopOpacity={alphaAt(z)} />
          ))}
        </linearGradient>
      </defs>
      {WATERS.map((ring, i) => (
        <path key={i} d={ringPath(ring, xScale, yScale)} fill={t.grid} clipPath="url(#map-clip)" />
      ))}
      <ChartsGrid vertical horizontal />
    </g>
  );
}

function MapMarks() {
  const xScale = useXScale() as unknown as (v: number) => number;
  const yScale = useYScale() as unknown as (v: number) => number;
  const { left, top, width, height } = useDrawingArea();
  const barX = left + width + 32;
  const barW = 22;
  return (
    <g>
      {WATERS.map((ring, i) => (
        <path key={i} d={ringPath(ring, xScale, yScale)} fill="none" stroke={t.inkSoft} strokeWidth={1.25} strokeLinejoin="round" clipPath="url(#map-clip)" />
      ))}
      {PLACES.filter((p) => p.lon > xMin && p.lon < xMax && p.lat > yMin && p.lat < yMax).map((p) => (
        <g key={p.name}>
          <circle cx={xScale(p.lon)} cy={yScale(p.lat)} r={3.5} fill={t.ink} />
          <circle cx={xScale(p.lon)} cy={yScale(p.lat)} r={40} fill="transparent" pointerEvents="all">
            <title>{`${p.name}: relative density ${relativeDensityAt(p.lon, p.lat).toFixed(2)} (peak = 1)`}</title>
          </circle>
          <text
            x={xScale(p.lon) + 8}
            y={yScale(p.lat)}
            dominantBaseline="central"
            fontSize={15}
            fontWeight={600}
            fill={t.ink}
            stroke={t.pageBg}
            strokeWidth={4}
            paintOrder="stroke"
          >
            {p.name}
          </text>
        </g>
      ))}
      <rect x={barX} y={top} width={barW} height={height} fill="url(#density-colorbar)" stroke={t.inkSoft} strokeWidth={1} />
      {COLORBAR_TICKS.map((tick) => {
        const ty = top + height * (1 - tick);
        return (
          <g key={tick}>
            <line x1={barX + barW} x2={barX + barW + 6} y1={ty} y2={ty} stroke={t.inkSoft} strokeWidth={1} />
            <text x={barX + barW + 10} y={ty} fontSize={14} fill={t.inkSoft} dominantBaseline="central">
              {tick.toFixed(2)}
            </text>
          </g>
        );
      })}
      <text
        x={barX + barW + 70}
        y={top + height / 2}
        fontSize={16}
        fill={t.ink}
        textAnchor="middle"
        transform={`rotate(-90, ${barX + barW + 70}, ${top + height / 2})`}
      >
        {DENSITY_LABEL}
      </text>
    </g>
  );
}

export default function Chart() {
  return (
    <Box sx={{ width: SIZE.width, height: SIZE.height, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: TITLE_H, pt: "20px", px: "24px", textAlign: "center", boxSizing: "border-box" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: t.inkSoft, mt: "6px" }}>{subtitle}</Typography>
      </Box>
      <ChartsContainer
        width={SIZE.width}
        height={SIZE.height - TITLE_H}
        series={[{ type: "scatter", data: cells, markerSize: cellRadius, zAxisId: "density" }]}
        zAxis={[{ id: "density", min: 0, max: 1, colorMap: { type: "continuous", min: 0, max: 1, color: colorAt } }]}
        skipAnimation
        margin={MARGIN}
        xAxis={[
          {
            scaleType: "linear",
            min: xMin,
            max: xMax,
            label: LONGITUDE,
            height: X_AXIS_H,
            tickNumber: 6,
            valueFormatter: (v: number) => `${Math.abs(v).toFixed(2)}°${v < 0 ? "W" : "E"}`,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            scaleType: "linear",
            min: yMin,
            max: yMax,
            label: LATITUDE,
            width: Y_AXIS_W,
            tickNumber: 6,
            valueFormatter: (v: number) => `${Math.abs(v).toFixed(2)}°${v < 0 ? "S" : "N"}`,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        sx={{
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeDasharray: "4 4" },
        }}
      >
        <MapLayers />
        <ScatterPlot />
        <MapMarks />
        <ChartsXAxis />
        <ChartsYAxis />
      </ChartsContainer>
    </Box>
  );
}
