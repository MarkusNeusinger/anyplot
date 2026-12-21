// anyplot.ai
// map-tile-background: Map with Tile Background
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-21
//# anyplot-orientation: landscape
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { useXScale, useYScale } from "@mui/x-charts/hooks";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;
const DARK = window.ANYPLOT_THEME === "dark";

// Constants: the street-tile style (a light "voyager" look on the light page, a "dark matter" look on the dark page)
const TILE_STYLE = DARK
  ? { land: "#2B2B28", building: "#33332F", park: "#27352C", water: "#1B2D38", minor: "#3D3D38", major: "#57544C", casing: "#22221F" }
  : { land: "#F2EFE8", building: "#E3DED3", park: "#D3E6C6", water: "#A9D2DE", minor: "#FFFFFF", major: "#F7DFA4", casing: "#DCC690" };
const TILE_PX = 256; // slippy-map tile edge in CSS px at an integer zoom
const BLOCK_PX = 32; // street spacing in world pixels: one city block
const mercDeg = (lat: number) => (Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) * 180) / Math.PI;
const hash = (i: number, j: number, s: number) => {
  const v = Math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453;
  return v - Math.floor(v);
};
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Columns: set these to your data's column names
const LAT = "Latitude";  // role: lat
const LON = "Longitude";  // role: lon
const RENTALS = "Average daily rentals";  // role: value
const STATION = "Station";  // role: label

// Data: replace this block with your own records, one object per row
const makeLcg = (seed: number) => () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const rand = makeLcg(20261221);
const data = Array.from({ length: 72 }, (_, i) => {
  const r = Math.sqrt(rand());
  const a = rand() * 2 * Math.PI;
  const dLon = 0.046 * r * Math.cos(a);
  const dLat = 0.016 * r * Math.sin(a);
  const rentals = Math.round(35 + 265 * Math.exp(-3.2 * r * r) + 40 * (rand() - 0.5));
  return {
    [LAT]: Math.round((52.3705 + dLat) * 1e5) / 1e5,
    [LON]: Math.round((4.8955 + dLon) * 1e5) / 1e5,
    [RENTALS]: rentals,
    [STATION]: `Station ${String(i + 1).padStart(2, "0")}`,
  };
});

// Plot: reads only data and the constants above
const points = data.filter((d) => Number.isFinite(d[LAT]) && Number.isFinite(d[LON]));
const lons = points.map((d) => d[LON]);
const mercs = points.map((d) => mercDeg(d[LAT]));
const values = points.map((d) => d[RENTALS]).filter((v) => Number.isFinite(v));
// Colour domain padded to round ticks (step 1/2/5 × 10^n) so the key can be read between its ends
const rawSpan = Math.max(Math.max(...values) - Math.min(...values), 1e-9);
const mag = 10 ** Math.floor(Math.log10(rawSpan / 5));
const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => rawSpan / s <= 6) as number;
const vMin = Math.floor(Math.min(...values) / step) * step;
const vMax = Math.ceil(Math.max(...values) / step) * step;
const ticks = Array.from({ length: Math.round((vMax - vMin) / step) + 1 }, (_, i) => vMin + i * step);
const keyH = 380;

// Layout: title band on top, map on the left, colour key on the right
const titleBand = 84;
const legendBand = 230;
const pad = 22;
const mapW = SIZE.width - legendBand - 2 * pad;
const mapH = SIZE.height - titleBand - 2 * pad;

// Auto-fit: the largest integer zoom whose tiles still hold every point with a margin
const lonSpan = Math.max(Math.max(...lons) - Math.min(...lons), 1e-4);
const mercSpan = Math.max(Math.max(...mercs) - Math.min(...mercs), 1e-4);
const fitPxPerDeg = Math.min(mapW / (lonSpan * 1.15), mapH / (mercSpan * 1.15));
const zoom = Math.min(18, Math.max(1, Math.floor(Math.log2((fitPxPerDeg * 360) / TILE_PX))));
const k = (TILE_PX * 2 ** zoom) / 360; // CSS px per degree at this zoom
const cLon = (Math.max(...lons) + Math.min(...lons)) / 2;
const cMerc = (Math.max(...mercs) + Math.min(...mercs)) / 2;
const view = { lon0: cLon - mapW / 2 / k, lon1: cLon + mapW / 2 / k, m0: cMerc - mapH / 2 / k, m1: cMerc + mapH / 2 / k };
const X0 = (view.lon0 + 180) * k; // world-pixel origin of the view
const Y0 = (180 - view.m1) * k;

// Street tiles keyed by world-pixel block indices, so blocks, streets and the river run seamlessly
// across tile edges; path coordinates are relative to the view origin (world pixels reach millions)
const iFrom = Math.floor(X0 / BLOCK_PX) - 1;
const iTo = Math.ceil((X0 + mapW) / BLOCK_PX) + 1;
const jFrom = Math.floor(Y0 / BLOCK_PX) - 1;
const jTo = Math.ceil((Y0 + mapH) / BLOCK_PX) + 1;
const riverY = (lx: number) => mapH * 0.66 + 70 * Math.sin((lx + X0) / 310) + 28 * Math.sin((lx + X0) / 113 + 1.3);
let parkPath = "";
let buildingPath = "";
let minorPath = "";
let majorPath = "";
for (let i = iFrom; i <= iTo; i++) {
  for (let j = jFrom; j <= jTo; j++) {
    const [wx, wy] = [i * BLOCK_PX - X0, j * BLOCK_PX - Y0];
    if (hash(Math.floor(i / 4), Math.floor(j / 3), 3) < 0.09) {
      parkPath += `M${wx} ${wy}h${BLOCK_PX}v${BLOCK_PX}h${-BLOCK_PX}Z`;
    } else {
      const n = hash(i, j, 2) < 0.35 ? 2 : 1;
      const w = (BLOCK_PX - 8) / n;
      for (let b = 0; b < n; b++) buildingPath += `M${wx + 4 + b * w} ${wy + 4}h${w - 2}v${BLOCK_PX - 8}h${2 - w}Z`;
    }
    const vertical = `M${wx} ${wy}v${BLOCK_PX}`;
    const horizontal = `M${wx} ${wy}h${BLOCK_PX}`;
    if (i % 4 === 0) majorPath += vertical;
    else if (hash(i, j, 0) > 0.18) minorPath += vertical;
    if (j % 4 === 0) majorPath += horizontal;
    else if (hash(i, j, 1) > 0.18) minorPath += horizontal;
  }
}
const riverPath = Array.from({ length: Math.ceil(mapW / 8) + 3 }, (_, s) => {
  const lx = s * 8 - 8;
  return `${s ? "L" : "M"}${lx} ${riverY(lx).toFixed(1)}`;
}).join("");
const avenuePath = `M-20 ${mapH * 0.08}L${mapW + 20} ${mapH * 0.92}`;

// Tile layer drawn through the chart's own scales, beneath the data markers
function TileLayer() {
  const xScale = useXScale();
  const yScale = useYScale();
  const sx = xScale(X0 / k - 180) as number;
  const sy = yScale(180 - Y0 / k) as number;
  const s = ((xScale(X0 / k - 179) as number) - sx) / k; // screen px per world px (1 at the fitted zoom)
  return (
    <g transform={`translate(${sx} ${sy}) scale(${s})`} pointerEvents="none">
      <rect width={mapW} height={mapH} fill={TILE_STYLE.land} />
      <path d={parkPath} fill={TILE_STYLE.park} />
      <path d={buildingPath} fill={TILE_STYLE.building} />
      <path d={minorPath} stroke={TILE_STYLE.minor} strokeWidth={3.5} strokeLinecap="square" fill="none" />
      <path d={riverPath} stroke={TILE_STYLE.water} strokeWidth={46} fill="none" strokeLinejoin="round" />
      <path d={majorPath + avenuePath} stroke={TILE_STYLE.casing} strokeWidth={8.5} strokeLinecap="square" fill="none" />
      <path d={majorPath + avenuePath} stroke={TILE_STYLE.major} strokeWidth={6} strokeLinecap="square" fill="none" />
    </g>
  );
}

export default function Chart() {
  return (
    <Box sx={{ width: SIZE.width, height: SIZE.height, display: "flex", flexDirection: "column", color: t.ink }}>
      <Box sx={{ height: titleBand, pt: 2, textAlign: "center" }}>
        <Typography sx={{ fontSize: 24, fontWeight: 600, color: t.ink, lineHeight: 1.3 }}>
          map-tile-background · javascript · muix · anyplot.ai
        </Typography>
        <Typography sx={{ fontSize: 16, color: t.inkSoft, mt: 0.5 }}>
          {`${points.length} bike-share stations on zoom-${zoom} street tiles · colour shows ${RENTALS.toLowerCase()}`}
        </Typography>
      </Box>
      <ChartsDataProvider
        width={mapW}
        height={mapH}
        margin={0}
        xAxis={[{ id: "lon", min: view.lon0, max: view.lon1, position: "none" }]}
        yAxis={[{ id: "merc", min: view.m0, max: view.m1, position: "none" }]}
        zAxis={[
          {
            id: "rentals",
            min: vMin,
            max: vMax,
            colorMap: { type: "continuous", min: vMin, max: vMax, color: (v: number) => rampAt(t.seqMarks, v) },
          },
        ]}
        series={[
          {
            type: "scatter",
            id: "stations",
            label: STATION,
            zAxisId: "rentals",
            markerSize: 9,
            data: points.map((d, i) => ({ id: i, x: d[LON], y: mercs[i], z: d[RENTALS] })),
            valueFormatter: (v, { dataIndex }) =>
              `${points[dataIndex][STATION]}: ${v?.z} (${points[dataIndex][LAT].toFixed(4)}, ${points[dataIndex][LON].toFixed(4)})`,
          },
        ]}
        skipAnimation
      >
        <Box sx={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", gap: 4, px: `${pad}px`, pb: `${pad}px` }}>
          <ChartsWrapper>
            <Box sx={{ position: "relative", width: mapW, height: mapH, outline: `1px solid ${t.grid}` }}>
              <ChartsSurface sx={{ "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 1.6 } }}>
                <TileLayer />
                <ScatterPlot />
              </ChartsSurface>
              <Box
                sx={{
                  position: "absolute",
                  right: 0,
                  bottom: 0,
                  px: 1.25,
                  py: 0.5,
                  bgcolor: DARK ? "rgba(26,26,23,0.82)" : "rgba(250,248,241,0.85)",
                  fontSize: 14,
                  color: t.inkSoft,
                }}
              >
                Map tiles: anyplot synthetic street tiles, generated offline (no provider data) · Stations: synthetic sample
              </Box>
            </Box>
            <ChartsTooltip />
          </ChartsWrapper>
          <Box sx={{ display: "flex", flexDirection: "column", alignItems: "flex-start", gap: 2, width: legendBand - 40 }}>
            <Typography sx={{ fontSize: 17, fontWeight: 600, color: t.ink, lineHeight: 1.3 }}>{RENTALS}</Typography>
            <Box sx={{ position: "relative" }}>
              <ContinuousColorLegend
                axisDirection="z"
                axisId="rentals"
                direction="vertical"
                thickness={22}
                labelPosition="end"
                minLabel=""
                maxLabel=""
                sx={{ height: keyH, m: 0 }}
              />
              {ticks.map((v) => (
                <Box
                  key={v}
                  sx={{
                    position: "absolute",
                    left: 22,
                    top: keyH * (1 - (v - vMin) / (vMax - vMin)),
                    transform: "translateY(-50%)",
                    display: "flex",
                    alignItems: "center",
                    gap: 0.75,
                    fontSize: 16,
                    lineHeight: 1,
                    color: t.inkSoft,
                  }}
                >
                  <Box sx={{ width: 6, height: "1.5px", bgcolor: t.inkSoft }} />
                  {v.toLocaleString()}
                </Box>
              ))}
            </Box>
          </Box>
        </Box>
      </ChartsDataProvider>
    </Box>
  );
}
