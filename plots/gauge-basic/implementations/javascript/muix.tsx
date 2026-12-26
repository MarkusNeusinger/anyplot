// anyplot.ai
// gauge-basic: Basic Gauge Chart
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square

import { useRef, useState } from "react";
import {
  GaugeContainer,
  GaugeValueArc,
  useGaugeState,
} from "@mui/x-charts/Gauge";
import { Box, Typography } from "@mui/material";

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VALUE = "Battery charge (%)"; // role: value
const MIN_VALUE = "min_value"; // role: min_value
const MAX_VALUE = "max_value"; // role: max_value
const LIMITS = ["limit_1", "limit_2"]; // role: threshold_
const UNIT = "%"; // unit shown after every number
// Zone names from the lowest zone up, and the position of the good zone among them
const ZONE_NAMES = ["Critical", "Low", "Good"]; 
const GOOD_ZONE = 2; 

// Data: replace this block with your own records, one object per row
// Battery charge of a phone on a 0–100 scale; the limits 10 and 20 are the usual low-battery warnings.
const data = [
  { [VALUE]: 64, [MIN_VALUE]: 0, [MAX_VALUE]: 100, [LIMITS[0]]: 10, [LIMITS[1]]: 20 },
];

// Plot: reads only data and the constants above
const record = data[0];
const MEASURE = VALUE.replace(/\s*\(.*\)$/, "");
const reading = record[VALUE];
const VALUE_MIN = record[MIN_VALUE];
const VALUE_MAX = record[MAX_VALUE];
// The limits that are present split the scale into zones; none leaves one track
const limits = LIMITS.map((c) => record[c]).filter(Number.isFinite);
const bounds = [VALUE_MIN, ...limits, VALUE_MAX];
const zoneCount = bounds.length - 1;

// Good zone green; amber and red step away from it, so neighbors always differ
const goodIdx = Math.min(GOOD_ZONE, zoneCount - 1);
const otherNames = ZONE_NAMES.filter((_, k) => k !== GOOD_ZONE);
const zoneColor = (i: number) => {
  const dist = Math.abs(i - goodIdx);
  if (dist === 0) return t.palette[0];
  if (zoneCount === 2) return t.palette[4];
  return dist % 2 === 1 ? t.amber : t.palette[4];
};
const zoneName = (i: number) =>
  zoneCount === 1 ? null : i === goodIdx ? ZONE_NAMES[GOOD_ZONE] : (otherNames[i < goodIdx ? i : i - 1] ?? `Zone ${i + 1}`);
const zones = Array.from({ length: zoneCount }, (_, i) => ({
  name: zoneName(i),
  color: zoneCount === 1 ? t.inkSoft : zoneColor(i),
  opacity: zoneCount === 1 ? 0.35 : 1,
  lo: bounds[i],
  hi: bounds[i + 1],
}));

// Gauge arc geometry (degrees — MUI X convention)
const START_DEG = -120;
const END_DEG = 120;
const GAP_DEG = 1.6; // page-colored gap at each limit

// Scale labels at the arc ends and the zone boundaries
function ScaleLabels() {
  const { cx, cy, outerRadius, valueMin, valueMax, startAngle, endAngle } = useGaugeState();
  const labelR = outerRadius + 26;
  return (
    <g>
      {bounds.filter(Number.isFinite).map((tickVal) => {
        const angle = startAngle + ((tickVal - valueMin) / (valueMax - valueMin)) * (endAngle - startAngle);
        return (
          <text
            key={tickVal}
            x={cx + labelR * Math.sin(angle)}
            y={cy - labelR * Math.cos(angle)}
            textAnchor="middle"
            dominantBaseline="central"
            style={{ fontSize: 18, fontWeight: 500, fill: t.inkSoft, fontFamily: "Roboto, sans-serif" }}
          >
            {tickVal}
          </text>
        );
      })}
    </g>
  );
}

// One opaque pointer (needle + hub) with a page-colored edge, then the reading below it
function NeedleAndLabel() {
  const { cx, cy, outerRadius, valueMin, valueMax, startAngle, endAngle } = useGaugeState();
  // The pointer stops at the scale ends; the label keeps the true reading
  const known = Number.isFinite(reading);
  const share = known ? Math.min(1, Math.max(0, (reading - valueMin) / (valueMax - valueMin))) : 0;
  const angle = startAngle + share * (endAngle - startAngle);
  const needleLen = outerRadius * 0.82;
  const baseW = Math.max(4, outerRadius * 0.025);
  const tip = `${cx + needleLen * Math.sin(angle)},${cy - needleLen * Math.cos(angle)}`;
  const b1 = `${cx + baseW * Math.cos(angle)},${cy + baseW * Math.sin(angle)}`;
  const b2 = `${cx - baseW * Math.cos(angle)},${cy - baseW * Math.sin(angle)}`;
  const hubR = outerRadius * 0.055;
  const font = "Roboto, sans-serif";

  return (
    <g>
      {/* Edge layer first, fill layer on top: one pointer, no patch where the shapes overlap */}
      {known && <polygon points={`${tip} ${b1} ${b2}`} fill={t.pageBg} stroke={t.pageBg} strokeWidth={8} strokeLinejoin="round" />}
      <circle cx={cx} cy={cy} r={hubR} fill={t.pageBg} stroke={t.pageBg} strokeWidth={8} />
      {known && <polygon points={`${tip} ${b1} ${b2}`} fill={t.ink} />}
      <circle cx={cx} cy={cy} r={hubR} fill={t.ink} />
      <text
        x={cx}
        y={cy + outerRadius * 0.66}
        textAnchor="middle"
        dominantBaseline="middle"
        style={{ fontSize: outerRadius * 0.38, fontWeight: 700, fill: t.ink, fontFamily: font }}
      >
        {known ? `${reading}${UNIT}` : "–"}
      </text>
      <text
        x={cx}
        y={cy + outerRadius * 0.9}
        textAnchor="middle"
        dominantBaseline="middle"
        style={{ fontSize: 24, fill: t.inkSoft, fontFamily: font }}
      >
        {MEASURE}
      </text>
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const cx = width / 2;
  const cy = height * 0.49;
  const outerR = width * 0.39;
  const innerR = outerR * 0.62;

  const rootRef = useRef<HTMLDivElement>(null);
  const [hover, setHover] = useState<{ idx: number; x: number; y: number } | null>(null);

  const titleFontSize = Math.round(22 * (67 / 80));

  const degAt = (v: number) => START_DEG + ((v - VALUE_MIN) / (VALUE_MAX - VALUE_MIN)) * (END_DEG - START_DEG);
  const arc = { cx, cy, innerRadius: innerR, outerRadius: outerR, skipAnimation: true };
  const tipZone = hover === null ? null : zones[hover.idx];

  return (
    <Box
      ref={rootRef}
      sx={{ position: "relative", width, height, bgcolor: t.pageBg, overflow: "hidden" }}
      onMouseMove={(e) => {
        if (hover === null) return;
        const box = e.currentTarget.getBoundingClientRect();
        setHover({ ...hover, x: e.clientX - box.left, y: e.clientY - box.top });
      }}
    >
      <Typography
        sx={{
          position: "absolute",
          top: height * 0.04,
          left: 0,
          right: 0,
          color: t.ink,
          fontSize: titleFontSize,
          fontWeight: 600,
          letterSpacing: "0.01em",
          textAlign: "center",
          px: 2,
        }}
      >
        Battery charge · gauge-basic · javascript · muix · anyplot.ai
      </Typography>

      {/* One GaugeValueArc per zone, each spanning its limit interval */}
      {zones.map(({ name, lo, hi, color, opacity }, i) => (
        <Box key={`${name}-${lo}`} sx={{ position: "absolute", top: 0, left: 0, pointerEvents: "none" }}>
          <GaugeContainer
            width={width}
            height={height}
            value={hi}
            valueMin={lo}
            valueMax={hi}
            startAngle={degAt(lo) + (i === 0 ? 0 : GAP_DEG / 2)}
            endAngle={degAt(hi) - (i === zones.length - 1 ? 0 : GAP_DEG / 2)}
            {...arc}
          >
            <GaugeValueArc
              style={{ fill: color, fillOpacity: opacity, pointerEvents: "visiblePainted" }}
              onMouseEnter={(e: React.MouseEvent) => {
                const root = rootRef.current!.getBoundingClientRect();
                setHover({ idx: i, x: e.clientX - root.left, y: e.clientY - root.top });
              }}
              onMouseLeave={() => setHover(null)}
            />
          </GaugeContainer>
        </Box>
      ))}

      {/* Full-scale gauge: scale labels, pointer and reading */}
      <Box sx={{ position: "absolute", top: 0, left: 0, pointerEvents: "none" }}>
        <GaugeContainer
          width={width}
          height={height}
          value={reading}
          valueMin={VALUE_MIN}
          valueMax={VALUE_MAX}
          startAngle={START_DEG}
          endAngle={END_DEG}
          {...arc}
        >
          <ScaleLabels />
          <NeedleAndLabel />
        </GaugeContainer>
      </Box>

      {zoneCount > 1 && (
        <Box
          sx={{
            position: "absolute",
            bottom: height * 0.05,
            left: 0,
            right: 0,
            display: "flex",
            justifyContent: "center",
            gap: 4,
          }}
        >
          {zones.map(({ name, lo, hi, color }) => (
            <Box key={name} sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <Box sx={{ width: 16, height: 16, borderRadius: "3px", bgcolor: color, flexShrink: 0 }} />
              <Typography sx={{ color: t.inkSoft, fontSize: 17 }}>
                {name} ({lo}–{hi}
                {UNIT})
              </Typography>
            </Box>
          ))}
        </Box>
      )}

      {tipZone !== null && hover !== null && (
        <Box
          sx={{
            position: "absolute",
            left: Math.min(hover.x + 16, width - 340),
            top: hover.y + 16,
            px: 2,
            py: 1,
            bgcolor: t.elevatedBg,
            border: `1px solid ${t.grid}`,
            borderRadius: "6px",
            color: t.ink,
            fontSize: 28,
            fontWeight: 600,
            whiteSpace: "nowrap",
            pointerEvents: "none",
          }}
        >
          {tipZone.name ? `${tipZone.name}: ` : ""}
          {tipZone.lo} to {tipZone.hi}
          {UNIT}
        </Box>
      )}
    </Box>
  );
}
