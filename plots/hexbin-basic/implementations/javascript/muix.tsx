// anyplot.ai
// hexbin-basic: Basic Hexbin Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square

import { ScatterChart } from "@mui/x-charts/ScatterChart";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants
const HEX_RADIUS_SHARE = 0.04; // hexagon radius as a share of the plotted half-width

// Columns: set these to your data's column names
const X = "Distance east of plaza (m)"; // role: x
const Y = "Distance north of plaza (m)"; // role: y

// Data: replace this block with your own records, one object per row
// Pedestrian GPS pings across a city district (three foot-traffic hotspots plus
// an ambient background cluster).
const data = (() => {
  function makeLcg(seed: number) {
    let state = seed >>> 0;
    return () => {
      state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
      return state / 4294967296;
    };
  }
  const rng = makeLcg(42);

  function gaussian() {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  }

  const domainLimit = 60;
  const clusters = [
    { cx: 0, cy: 6, sx: 9, sy: 8, weight: 0.42 }, // Central Plaza
    { cx: 34, cy: -24, sx: 7, sy: 10, weight: 0.28 }, // Transit Hub
    { cx: -31, cy: 21, sx: 11, sy: 6, weight: 0.22 }, // Waterfront Promenade
    { cx: 0, cy: 0, sx: 30, sy: 26, weight: 0.08 }, // Ambient foot traffic
  ];

  const pointCount = 30000;
  const rows: { [X]: number; [Y]: number }[] = [];
  let attempts = 0;
  while (rows.length < pointCount && attempts < pointCount * 4) {
    attempts += 1;
    const r = rng();
    let acc = 0;
    let cluster = clusters[clusters.length - 1];
    for (let c = 0; c < clusters.length; c += 1) {
      acc += clusters[c].weight;
      if (r <= acc) {
        cluster = clusters[c];
        break;
      }
    }
    const x = cluster.cx + gaussian() * cluster.sx;
    const y = cluster.cy + gaussian() * cluster.sy;
    if (Math.abs(x) > domainLimit || Math.abs(y) > domainLimit) continue;
    rows.push({ [X]: x, [Y]: y });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const DOMAIN = Math.ceil(
  data.reduce((m, d) => Math.max(m, Math.abs(d[X]), Math.abs(d[Y])), 0),
);
const HEX_RADIUS = DOMAIN * HEX_RADIUS_SHARE;
const hexDx = HEX_RADIUS * Math.sqrt(3);
const hexDy = HEX_RADIUS * 1.5;

// Hexagonal binning: count the points per pointy-top hex cell (id "col-row")
const countsById = new Map<string, number>();
data.forEach((row) => {
  // every point counts for the hexagon whose center is nearest (the rows above and below compete)
  let bestId = "";
  let bestDist = Infinity;
  const rowBase = Math.floor(row[Y] / hexDy);
  for (const pj of [rowBase, rowBase + 1]) {
    const offset = (pj & 1) / 2;
    const piBase = Math.floor(row[X] / hexDx - offset);
    for (const pi of [piBase, piBase + 1]) {
      const dist = (row[X] - (pi + offset) * hexDx) ** 2 + (row[Y] - pj * hexDy) ** 2;
      if (dist < bestDist) {
        bestDist = dist;
        bestId = `${pi}-${pj}`;
      }
    }
  }
  countsById.set(bestId, (countsById.get(bestId) ?? 0) + 1);
});
const binCountMax = Math.max(...countsById.values());
const binCountMin = Math.min(...countsById.values());

// Full hex grid over the domain, so empty cells show in a faint tint
const hexBinPoints: { id: string; x: number; y: number; z: number; isEmpty: boolean }[] = [];
for (let pj = Math.floor(-DOMAIN / hexDy) - 1; pj <= Math.ceil(DOMAIN / hexDy) + 1; pj += 1) {
  const offset = (pj & 1) / 2;
  for (let pi = Math.floor(-DOMAIN / hexDx - offset) - 1; pi <= Math.ceil(DOMAIN / hexDx - offset) + 1; pi += 1) {
    const cx = (pi + offset) * hexDx;
    const cy = pj * hexDy;
    if (Math.abs(cx) > DOMAIN + HEX_RADIUS || Math.abs(cy) > DOMAIN + HEX_RADIUS) continue;
    const count = countsById.get(`${pi}-${pj}`) ?? 0;
    hexBinPoints.push({ id: `${pi}-${pj}`, x: cx, y: cy, z: count || binCountMin, isEmpty: count === 0 });
  }
}

// Color on a log scale so both dense cores and sparse fringes remain distinct.
const colorDomainMin = Math.log1p(binCountMin);
const colorDomainMax = Math.log1p(binCountMax);

// Imprint sequential ramp (fields stops: coloured cells fill the plot), interpolated by position
function rampAt(stops: [number, string][], v: number) {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2]
      .map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0"))
      .join("")
  );
}

function logSequentialColor(ratio: number) {
  const count = binCountMin + ratio * (binCountMax - binCountMin);
  const logRatio = Math.min(
    1,
    Math.max(0, (Math.log1p(count) - colorDomainMin) / (colorDomainMax - colorDomainMin || 1)),
  );
  return rampAt(t.seqFields, logRatio);
}

// Color bar on the same log scale as the hexagons: round counts between min and max, plus the maximum
const logShare = (count: number) =>
  (Math.log1p(count) - colorDomainMin) / (colorDomainMax - colorDomainMin || 1);
const roundCounts = [1, 3, 10, 30, 100, 300, 1000, 3000, 10000].filter(
  (c) => c >= binCountMin && logShare(c) < logShare(binCountMax) - 0.06,
);
const barTicks = [...new Set([binCountMin, ...roundCounts, binCountMax])];
const barGradient = `linear-gradient(to right, ${Array.from({ length: 33 }, (_, k) => {
  const share = k / 32;
  return `${rampAt(t.seqFields, share)} ${share * 100}%`;
}).join(", ")})`;

function HexCell(props: any) {
  const { series, xScale, yScale, colorGetter, color } = props;
  const radiusX = Math.abs(xScale(HEX_RADIUS) - xScale(0));
  const radiusY = Math.abs(yScale(HEX_RADIUS) - yScale(0));

  const [xr0, xr1] = xScale.range();
  const [yr0, yr1] = yScale.range();
  const clipX = Math.min(xr0, xr1);
  const clipY = Math.min(yr0, yr1);
  const clipWidth = Math.abs(xr1 - xr0);
  const clipHeight = Math.abs(yr1 - yr0);

  return (
    <g clipPath="url(#hexbin-plot-clip)">
      <defs>
        <clipPath id="hexbin-plot-clip">
          <rect x={clipX} y={clipY} width={clipWidth} height={clipHeight} />
        </clipPath>
      </defs>
      {series.data.map((point: any, i: number) => {
        const ccx = xScale(point.x);
        const ccy = yScale(point.y);
        let d = "";
        for (let k = 0; k < 6; k += 1) {
          const angle = (k * Math.PI) / 3;
          const vx = ccx + Math.sin(angle) * radiusX;
          const vy = ccy - Math.cos(angle) * radiusY;
          d += `${k === 0 ? "M" : "L"}${vx},${vy}`;
        }
        return (
          <path
            key={point.id}
            d={`${d}Z`}
            fill={point.isEmpty ? t.seqFields[1][1] : colorGetter ? colorGetter(i) : color}
            fillOpacity={point.isEmpty ? 0.12 : 1}
            stroke={t.pageBg}
            strokeWidth={1}
          >
            <title>{point.isEmpty ? "No pings in this bin" : `${point.z} pings in this bin`}</title>
          </path>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const titleHeight = 70;
  const captionHeight = 84; // color bar, its tick labels and its caption

  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
      <Typography
        sx={{
          color: t.ink,
          fontSize: 26,
          fontWeight: 600,
          textAlign: "center",
          lineHeight: 1.2,
          pt: "18px",
          height: titleHeight,
          fontFamily: "inherit",
        }}
      >
        hexbin-basic · javascript · muix · anyplot.ai
      </Typography>
      <ScatterChart
        width={width}
        height={height - titleHeight - captionHeight}
        skipAnimation
        disableHitArea
        series={[
          {
            id: "hex-density",
            type: "scatter",
            data: hexBinPoints,
            label: "Ping count",
            zAxisId: "count",
          },
        ]}
        xAxis={[
          {
            height: 68,
            scaleType: "linear",
            min: -DOMAIN,
            max: DOMAIN,
            label: X,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            width: 88,
            scaleType: "linear",
            min: -DOMAIN,
            max: DOMAIN,
            label: Y,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        zAxis={[
          {
            id: "count",
            min: binCountMin,
            max: binCountMax,
            colorMap: {
              type: "continuous",
              min: binCountMin,
              max: binCountMax,
              color: logSequentialColor,
            },
          },
        ]}
        // right margin sized so the plot area is square: equal px per metre keeps hexagons regular
        margin={{ top: 30, right: 108, bottom: 24, left: 80 }}
        hideLegend
        slots={{ scatter: HexCell }}
        sx={{
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
        }}
      />
      <Box sx={{ height: captionHeight, width: "45%", alignSelf: "center" }}>
        <Box sx={{ height: 16, background: barGradient }} />
        <Box sx={{ position: "relative", height: 22 }}>
          {barTicks.map((c) => (
            <Box key={c}>
              <Box
                sx={{
                  position: "absolute",
                  left: `${logShare(c) * 100}%`,
                  top: 0,
                  width: "1px",
                  height: 5,
                  bgcolor: t.inkSoft,
                }}
              />
              <Typography
                sx={{
                  position: "absolute",
                  left: `${logShare(c) * 100}%`,
                  top: 5,
                  transform: "translateX(-50%)",
                  color: t.inkSoft,
                  fontSize: 14,
                  lineHeight: 1.3,
                  fontFamily: "inherit",
                }}
              >
                {c}
              </Typography>
            </Box>
          ))}
        </Box>
        <Typography
          sx={{
            textAlign: "center",
            color: t.inkSoft,
            fontSize: 14,
            lineHeight: 1.3,
            fontFamily: "inherit",
          }}
        >
          Ping count per bin (log scale)
        </Typography>
      </Box>
    </Box>
  );
}
