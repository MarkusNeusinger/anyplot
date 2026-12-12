// anyplot.ai
// gauge-basic: Basic Gauge Chart
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square

import {
  GaugeContainer,
  GaugeValueArc,
  useGaugeState,
} from "@mui/x-charts/Gauge";
import { Box, Typography } from "@mui/material";

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VALUE = "value"; // role: value
const MIN_VALUE = "min_value"; // role: min_value
const MAX_VALUE = "max_value"; // role: max_value
const THRESHOLDS = ["Low threshold", "High threshold"]; // role: threshold_

// Data: replace this block with your own records, one object per row
// Customer satisfaction score on a 0–100 scale with zone thresholds at 30 and 70.
const data = [
  { [VALUE]: 72, [MIN_VALUE]: 0, [MAX_VALUE]: 100, [THRESHOLDS[0]]: 30, [THRESHOLDS[1]]: 70 },
];

// Plot: reads only data and the constants above
const record = data[0];
const score = record[VALUE];
const VALUE_MIN = record[MIN_VALUE];
const VALUE_MAX = record[MAX_VALUE];
// Only thresholds that are present split the scale into zones
const thresholds = THRESHOLDS.map((c) => record[c]).filter(Number.isFinite);
const bounds = [VALUE_MIN, ...thresholds, VALUE_MAX];

// Imprint semantic colors: red=poor, amber=fair, green=good
const COLOR_POOR = t.palette[4];
const COLOR_FAIR = t.amber;
const COLOR_GOOD = t.palette[0];
const ZONE_STYLES = [
  { label: "Needs Work", color: COLOR_POOR },
  { label: "Developing", color: COLOR_FAIR },
  { label: "Excellent", color: COLOR_GOOD },
];
// With one threshold only the poor and good zones remain
const zoneStyles = thresholds.length === 2 ? ZONE_STYLES : [ZONE_STYLES[0], ZONE_STYLES[2]].slice(0, bounds.length - 1);
const zones = zoneStyles.map((style, i) => ({ ...style, lo: bounds[i], hi: bounds[i + 1] }));

const scoreColor = (zones.find((z) => score < z.hi) ?? zones[zones.length - 1]).color;

// Gauge arc geometry (degrees — MUI X convention)
const START_DEG = -120;
const END_DEG = 120;
const GAP_DEG = 1.6; // page-colored gap at each threshold

// Scale labels at the arc ends and the zone boundaries
function ScaleLabels() {
  const { cx, cy, outerRadius, valueMin, valueMax, startAngle, endAngle } = useGaugeState();
  const ticks = bounds.filter(Number.isFinite);
  const labelR = outerRadius + 26;
  return (
    <g>
      {ticks.map((tickVal) => {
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

// Custom needle + score label rendered inside the gauge SVG
function NeedleAndLabel() {
  const { cx, cy, outerRadius, value, valueAngle } = useGaugeState();
  if (value === null || valueAngle === null) return null;
  const angleRad = valueAngle;
  const needleLen = outerRadius * 0.82;
  const tipX = cx + needleLen * Math.sin(angleRad);
  const tipY = cy - needleLen * Math.cos(angleRad);
  const perp = angleRad + Math.PI / 2;
  const baseW = Math.max(4, outerRadius * 0.025);
  const baseR = 0;
  const b1x = cx + baseR * Math.sin(angleRad) + baseW * Math.sin(perp);
  const b1y = cy - baseR * Math.cos(angleRad) - baseW * Math.cos(perp);
  const b2x = cx + baseR * Math.sin(angleRad) - baseW * Math.sin(perp);
  const b2y = cy - baseR * Math.cos(angleRad) + baseW * Math.cos(perp);

  return (
    <g>
      <polygon
        points={`${tipX},${tipY} ${b1x},${b1y} ${b2x},${b2y}`}
        fill={t.ink}
        opacity={0.88}
      />
      <circle cx={cx} cy={cy} r={outerRadius * 0.055} fill={t.ink} opacity={0.88} />
      <text
        x={cx}
        y={cy + outerRadius * 0.36}
        textAnchor="middle"
        dominantBaseline="middle"
        style={{
          fontSize: outerRadius * 0.38,
          fontWeight: 700,
          fill: scoreColor,
          fontFamily: "Roboto, sans-serif",
        }}
      >
        {value}
      </text>
      <text
        x={cx}
        y={cy + outerRadius * 0.6}
        textAnchor="middle"
        dominantBaseline="middle"
        style={{
          fontSize: 22,
          fill: t.inkSoft,
          fontFamily: "Roboto, sans-serif",
        }}
      >
        out of {VALUE_MAX}
      </text>
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const cx = width / 2;
  const cy = height * 0.52;
  const outerR = width * 0.39;
  const innerR = outerR * 0.62;

  const titleFontSize = Math.round(22 * (67 / 80));

  const degAt = (v: number) => START_DEG + ((v - VALUE_MIN) / (VALUE_MAX - VALUE_MIN)) * (END_DEG - START_DEG);
  const arc = { cx, cy, innerRadius: innerR, outerRadius: outerR, skipAnimation: true };

  return (
    <Box sx={{ position: "relative", width, height, bgcolor: t.pageBg, overflow: "hidden" }}>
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
        Customer Satisfaction Score · gauge-basic · javascript · muix · anyplot.ai
      </Typography>

      {/* One GaugeValueArc per zone, each spanning its threshold interval */}
      {zones.map(({ label, lo, hi, color }, i) => (
        <Box key={label} sx={{ position: "absolute", top: 0, left: 0 }}>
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
            <GaugeValueArc style={{ fill: color }} />
          </GaugeContainer>
        </Box>
      ))}

      {/* Full-scale gauge: scale labels, needle and value */}
      <Box sx={{ position: "absolute", top: 0, left: 0 }}>
        <GaugeContainer
          width={width}
          height={height}
          value={score}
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

      <Box
        sx={{
          position: "absolute",
          bottom: height * 0.07,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
          gap: 4,
        }}
      >
        {zones.map(({ label, lo, hi, color }) => (
          <Box key={label} sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            <Box sx={{ width: 16, height: 16, borderRadius: "3px", bgcolor: color, flexShrink: 0 }} />
            <Typography sx={{ color: t.inkSoft, fontSize: 17 }}>
              {label} ({lo}–{hi})
            </Typography>
          </Box>
        ))}
      </Box>
    </Box>
  );
}
