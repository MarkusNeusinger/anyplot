// anyplot.ai
// gauge-activity-rings: Activity Rings Progress Chart
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-23
//# anyplot-orientation: square

import {
  GaugeContainer,
  GaugeValueArc,
  GaugeReferenceArc,
} from "@mui/x-charts/Gauge";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;
const W = window.ANYPLOT_SIZE.width;  // 1200 CSS px (square mount)
const H = window.ANYPLOT_SIZE.height; // 1200 CSS px

// Higher opacity in dark mode so tracks remain visible against near-black
const trackOpacity = window.ANYPLOT_THEME === "dark" ? 0.28 : 0.18;

// Columns: set these to your data's column names
const METRIC = "Metric"; // role: metric
const VALUE = "Value"; // role: value
const GOAL = "Goal"; // role: goal
const UNIT = "Unit"; // role: extra

// Data: replace this block with your own records, one object per row (outer ring first)
const data = [
  { [METRIC]: "Move", [VALUE]: 420, [GOAL]: 600, [UNIT]: "kcal" },
  { [METRIC]: "Exercise", [VALUE]: 25, [GOAL]: 30, [UNIT]: "min" },
  { [METRIC]: "Stand", [VALUE]: 9, [GOAL]: 12, [UNIT]: "hr" },
];

// Plot: reads only data and the constants above
const rings = data.map((d, i) => ({
  label: d[METRIC],
  value: d[VALUE],
  goal: d[GOAL],
  unit: d[UNIT],
  color: t.palette[i],
}));

// Ring width and gap as % of maxRadius, laid out from the outer ring inwards
const RING_WIDTH = 12;
const RING_GAP = 4;
const OUTER_START = 72;
const RING_RADII = rings.map((_, i) => {
  const outer = OUTER_START - i * (RING_WIDTH + RING_GAP);
  return { inner: `${outer - RING_WIDTH}%`, outer: `${outer}%` };
});

// Identify the lagging ring (lowest percentage) for visual emphasis
const ringPcts = rings.map((r) => Math.round((r.value / r.goal) * 100));
const laggingIndex = ringPcts.indexOf(Math.min(...ringPcts));

export default function Chart() {
  return (
    <Box sx={{ position: "relative", width: W, height: H, bgcolor: t.pageBg }}>
      {/* Three concentric gauge rings stacked via absolute positioning */}
      {rings.map((ring, i) => {
        const pct = Math.min((ring.value / ring.goal) * 100, 100);
        return (
          <Box key={ring.label} sx={{ position: "absolute", inset: 0 }}>
            <GaugeContainer
              width={W}
              height={H}
              value={pct}
              valueMin={0}
              valueMax={100}
              startAngle={0}
              endAngle={360}
              innerRadius={RING_RADII[i].inner}
              outerRadius={RING_RADII[i].outer}
              cornerRadius="50%"
              skipAnimation
            >
              {/* Full-circle background track */}
              <GaugeReferenceArc style={{ fill: ring.color, opacity: trackOpacity }} />
              {/* Colored progress arc */}
              <GaugeValueArc style={{ fill: ring.color }} />
            </GaugeContainer>
          </Box>
        );
      })}

      {/* Title */}
      <Box
        sx={{
          position: "absolute",
          top: 28,
          left: 0,
          right: 0,
          textAlign: "center",
          pointerEvents: "none",
        }}
      >
        <Typography
          sx={{ color: t.inkSoft, fontSize: 22, fontWeight: 400, letterSpacing: "0.01em" }}
        >
          gauge-activity-rings · javascript · muix · anyplot.ai
        </Typography>
      </Box>

      {/* Center label — sits inside the innermost ring (< 28% radius = 168 px) */}
      <Box
        sx={{
          position: "absolute",
          top: "50%",
          left: "50%",
          transform: "translate(-50%, -50%)",
          textAlign: "center",
          pointerEvents: "none",
        }}
      >
        <Typography
          sx={{ color: t.ink, fontSize: 34, fontWeight: 700, lineHeight: 1.15 }}
        >
          Daily
        </Typography>
        <Typography
          sx={{ color: t.ink, fontSize: 34, fontWeight: 700, lineHeight: 1.15 }}
        >
          Activity
        </Typography>
        <Typography sx={{ color: t.inkSoft, fontSize: 16, mt: 0.75 }}>
          Jun 14, 2026
        </Typography>
      </Box>

      {/* Bottom legend: percentage + name + value/goal */}
      <Box
        sx={{
          position: "absolute",
          bottom: 52,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
          gap: "64px",
          pointerEvents: "none",
        }}
      >
        {rings.map((ring, i) => {
          const pct = ringPcts[i];
          const isLagging = i === laggingIndex;
          return (
            <Box key={ring.label} sx={{ textAlign: "center" }}>
              <Typography
                sx={{ color: ring.color, fontSize: 30, fontWeight: 800, lineHeight: 1 }}
              >
                {pct}%
              </Typography>
              <Typography
                sx={{ color: t.ink, fontSize: 18, fontWeight: 600, mt: 0.5 }}
              >
                {ring.label}
              </Typography>
              <Typography sx={{ color: t.inkSoft, fontSize: 14 }}>
                {ring.value} / {ring.goal} {ring.unit}
              </Typography>
              {isLagging && (
                <Typography sx={{ color: t.amber, fontSize: 13, fontWeight: 700, mt: 0.5 }}>
                  ↓ focus area
                </Typography>
              )}
            </Box>
          );
        })}
      </Box>
    </Box>
  );
}
