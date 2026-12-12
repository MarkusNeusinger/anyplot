// anyplot.ai
// polar-bar: Polar Bar Chart (Wind Rose)
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { useDrawingArea } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "polar-bar · javascript · muix · anyplot.ai";
const RING_COUNT = 4;
const WEDGE_GAP_RAD = 0.035;
const OUTER_PAD_PX = 64;
const LABEL_OFFSET_PX = 28;
const HEADER_HEIGHT = 64;
const FOOTER_HEIGHT = 56;

// Columns: set these to your data's column names
const DIRECTION = "Direction"; // role: direction
const SPEED_BIN = "Wind Speed"; // stacked speed class (optional extra column)
const COUNT = "Observations (obs)"; // role: frequency

// Data: replace this block with your own records
const data: Array<Record<string, string | number>> = [
  { [DIRECTION]: "N", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 18 },
  { [DIRECTION]: "NNE", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 15 },
  { [DIRECTION]: "NE", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 12 },
  { [DIRECTION]: "ENE", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 10 },
  { [DIRECTION]: "E", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 14 },
  { [DIRECTION]: "ESE", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 20 },
  { [DIRECTION]: "SE", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 25 },
  { [DIRECTION]: "SSE", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 30 },
  { [DIRECTION]: "S", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 35 },
  { [DIRECTION]: "SSW", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 40 },
  { [DIRECTION]: "SW", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 45 },
  { [DIRECTION]: "WSW", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 42 },
  { [DIRECTION]: "W", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 38 },
  { [DIRECTION]: "WNW", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 30 },
  { [DIRECTION]: "NW", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 24 },
  { [DIRECTION]: "NNW", [SPEED_BIN]: "Light (0–10 mph)", [COUNT]: 20 },

  { [DIRECTION]: "N", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 10 },
  { [DIRECTION]: "NNE", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 8 },
  { [DIRECTION]: "NE", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 6 },
  { [DIRECTION]: "ENE", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 5 },
  { [DIRECTION]: "E", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 8 },
  { [DIRECTION]: "ESE", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 14 },
  { [DIRECTION]: "SE", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 18 },
  { [DIRECTION]: "SSE", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 24 },
  { [DIRECTION]: "S", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 30 },
  { [DIRECTION]: "SSW", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 38 },
  { [DIRECTION]: "SW", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 46 },
  { [DIRECTION]: "WSW", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 40 },
  { [DIRECTION]: "W", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 32 },
  { [DIRECTION]: "WNW", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 22 },
  { [DIRECTION]: "NW", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 16 },
  { [DIRECTION]: "NNW", [SPEED_BIN]: "Moderate (10–20 mph)", [COUNT]: 12 },

  { [DIRECTION]: "N", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 2 },
  { [DIRECTION]: "NNE", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 1 },
  { [DIRECTION]: "NE", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 1 },
  { [DIRECTION]: "ENE", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 1 },
  { [DIRECTION]: "E", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 2 },
  { [DIRECTION]: "ESE", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 4 },
  { [DIRECTION]: "SE", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 6 },
  { [DIRECTION]: "SSE", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 10 },
  { [DIRECTION]: "S", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 14 },
  { [DIRECTION]: "SSW", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 20 },
  { [DIRECTION]: "SW", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 28 },
  { [DIRECTION]: "WSW", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 22 },
  { [DIRECTION]: "W", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 15 },
  { [DIRECTION]: "WNW", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 8 },
  { [DIRECTION]: "NW", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 4 },
  { [DIRECTION]: "NNW", [SPEED_BIN]: "Strong (20+ mph)", [COUNT]: 3 },
];

// Plot: reads only data and the constants above
const directions: string[] = [];
const speedBinLabels: string[] = [];
for (const row of data) {
  const dir = String(row[DIRECTION]);
  const bin = String(row[SPEED_BIN]);
  if (!directions.includes(dir)) directions.push(dir);
  if (!speedBinLabels.includes(bin)) speedBinLabels.push(bin);
}

// Ordered speed bins: evenly spaced steps of the Imprint marks ramp, with the theme's stops
const rampAt = (stops: [number, string][], v: number) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2]
      .map((k) =>
        Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f)
          .toString(16)
          .padStart(2, "0"),
      )
      .join("")
  );
};

const speedBins = speedBinLabels.map((label, idx) => ({
  label,
  color: rampAt(t.seqMarks, speedBinLabels.length > 1 ? idx / (speedBinLabels.length - 1) : 0),
}));

const countUnitMatch = /\(([^)]+)\)/.exec(COUNT);
const countUnit = countUnitMatch ? countUnitMatch[1] : "";

const dirCount = directions.length;
const sectorHalfWidth = Math.PI / dirCount;

const directionStacks = directions.map((dir, i) => {
  const angle = (-90 + (i * 360) / dirCount) * (Math.PI / 180);
  let cumulative = 0;
  const segments = speedBins.map((bin) => {
    const match = data.find(
      (r) => String(r[DIRECTION]) === dir && String(r[SPEED_BIN]) === bin.label,
    );
    const val = match ? Number(match[COUNT]) : 0;
    const startVal = cumulative;
    cumulative += val;
    return {
      binLabel: bin.label,
      color: bin.color,
      startVal,
      endVal: cumulative,
    };
  });
  return { dir, index: i, angle, total: cumulative, segments };
});

const rawMaxTotal = Math.max(...directionStacks.map((d) => d.total));
const rawStep = rawMaxTotal / RING_COUNT;
const stepMag = 10 ** Math.floor(Math.log10(rawStep));
const stepNorm = rawStep / stepMag;
const niceStep = [1, 2, 3, 4, 5, 6, 8, 10].find((s) => stepNorm <= s) ?? 10;
const ringStep = niceStep * stepMag;
const ringDecimals = Math.max(0, -Math.floor(Math.log10(ringStep) + 1e-9));
const maxValue = ringStep * RING_COUNT;
const rings: number[] = [];
for (let k = 1; k <= RING_COUNT; k += 1) {
  rings.push(Number((k * ringStep).toFixed(ringDecimals)));
}

// Ring labels sit on the spoke of the shortest bar, so no label covers a bar
const quietStack = directionStacks.reduce((a, b) => (b.total < a.total ? b : a));

function WindRoseOverlay() {
  const area = useDrawingArea();
  const cx = area.left + area.width / 2;
  const cy = area.top + area.height / 2;
  const half = Math.min(area.width, area.height) / 2;
  const radius = half - OUTER_PAD_PX;
  const labelRadius = radius + LABEL_OFFSET_PX;
  const pxPerUnit = radius / maxValue;

  return (
    <g>
      {rings.map((level) => (
        <circle
          key={`ring-${level}`}
          cx={cx}
          cy={cy}
          r={(level / maxValue) * radius}
          fill="none"
          stroke={t.grid}
          strokeWidth={level === maxValue ? 2 : 1}
          strokeOpacity={level === maxValue ? 1 : 0.65}
        />
      ))}

      {directionStacks.map((item) => {
        const isPrimary = item.index % 2 === 0;
        const ox = cx + radius * Math.cos(item.angle);
        const oy = cy + radius * Math.sin(item.angle);
        const lx = cx + labelRadius * Math.cos(item.angle);
        const ly = cy + labelRadius * Math.sin(item.angle);
        const cos = Math.cos(item.angle);
        const sin = Math.sin(item.angle);
        const anchor = cos > 0.25 ? "start" : cos < -0.25 ? "end" : "middle";
        const baseline = sin > 0.4 ? "hanging" : sin < -0.4 ? "auto" : "central";
        return (
          <g key={`spoke-${item.dir}`}>
            <line
              x1={cx}
              y1={cy}
              x2={ox}
              y2={oy}
              stroke={t.grid}
              strokeWidth={isPrimary ? 1.25 : 0.85}
              strokeOpacity={isPrimary ? 0.9 : 0.5}
            />
            <text
              x={lx}
              y={ly}
              fill={isPrimary ? t.ink : t.inkSoft}
              fontSize={isPrimary ? 16 : 14}
              fontWeight={isPrimary ? 600 : 500}
              textAnchor={anchor}
              dominantBaseline={baseline}
            >
              {item.dir}
            </text>
          </g>
        );
      })}

      {directionStacks.map((item) => {
        const a0 = item.angle - sectorHalfWidth + WEDGE_GAP_RAD;
        const a1 = item.angle + sectorHalfWidth - WEDGE_GAP_RAD;
        const cos0 = Math.cos(a0);
        const sin0 = Math.sin(a0);
        const cos1 = Math.cos(a1);
        const sin1 = Math.sin(a1);

        return item.segments.map((seg) => {
          const r0Px = seg.startVal * pxPerUnit;
          const r1Px = seg.endVal * pxPerUnit;
          if (r1Px <= r0Px) return null;
          const ox0 = cx + r1Px * cos0;
          const oy0 = cy + r1Px * sin0;
          const ox1 = cx + r1Px * cos1;
          const oy1 = cy + r1Px * sin1;
          let pathD = "";
          if (r0Px < 0.5) {
            pathD = `M ${cx},${cy} L ${ox0},${oy0} A ${r1Px} ${r1Px} 0 0 1 ${ox1},${oy1} Z`;
          } else {
            const ix0 = cx + r0Px * cos0;
            const iy0 = cy + r0Px * sin0;
            const ix1 = cx + r0Px * cos1;
            const iy1 = cy + r0Px * sin1;
            pathD =
              `M ${ix0},${iy0} L ${ox0},${oy0} ` +
              `A ${r1Px} ${r1Px} 0 0 1 ${ox1},${oy1} L ${ix1},${iy1} ` +
              `A ${r0Px} ${r0Px} 0 0 0 ${ix0},${iy0} Z`;
          }
          return (
            <path
              key={`wedge-${item.dir}-${seg.binLabel}`}
              d={pathD}
              fill={seg.color}
              stroke={t.pageBg}
              strokeWidth={2}
            />
          );
        });
      })}

      {rings.map((level) => {
        if (level <= quietStack.total) return null;
        const tx = cx + (level / maxValue) * radius * Math.cos(quietStack.angle);
        const ty = cy + (level / maxValue) * radius * Math.sin(quietStack.angle);
        const levelStr = level.toFixed(ringDecimals);
        const tickText = countUnit ? `${levelStr} ${countUnit}` : levelStr;
        const pillWidth = tickText.length * 8.5 + 14;
        // the outermost label moves inward so it stays clear of the rim labels
        const shift = level === maxValue ? pillWidth / 2 + 4 : 0;
        return (
          <g key={`tick-${level}`}>
            <rect
              x={tx - pillWidth / 2 - shift}
              y={ty - 11}
              width={pillWidth}
              height={22}
              rx={4}
              fill={t.pageBg}
            />
            <text
              x={tx - shift}
              y={ty}
              fill={t.inkSoft}
              fontSize={14}
              textAnchor="middle"
              dominantBaseline="central"
            >
              {tickText}
            </text>
          </g>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const size = window.ANYPLOT_SIZE;
  const chartHeight = size.height - HEADER_HEIGHT - FOOTER_HEIGHT;

  return (
    <div
      style={{
        width: size.width,
        height: size.height,
        backgroundColor: t.pageBg,
        display: "flex",
        flexDirection: "column",
        boxSizing: "border-box",
      }}
    >
      <div
        style={{
          height: HEADER_HEIGHT,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: 22,
          fontWeight: 700,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <ChartsContainer
        width={size.width}
        height={chartHeight}
        series={[]}
        xAxis={[{ position: "none" }]}
        yAxis={[{ position: "none" }]}
        margin={{ top: 16, bottom: 16, left: 24, right: 24 }}
        skipAnimation
      >
        <WindRoseOverlay />
      </ChartsContainer>
      <div
        style={{
          height: FOOTER_HEIGHT,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 36,
        }}
      >
        {speedBins.map((bin) => (
          <div
            key={`legend-${bin.label}`}
            style={{ display: "flex", alignItems: "center", gap: 10 }}
          >
            <span
              style={{
                width: 20,
                height: 20,
                borderRadius: 4,
                backgroundColor: bin.color,
                display: "inline-block",
              }}
            />
            <span style={{ fontSize: 15, color: t.ink, fontWeight: 500 }}>{bin.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
