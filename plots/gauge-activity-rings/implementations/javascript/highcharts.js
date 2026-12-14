// anyplot.ai
// gauge-activity-rings: Activity Rings Progress Chart
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const isDark = window.ANYPLOT_THEME === "dark";

// Columns: set these to your data's column names
const METRIC = "Metric"; // role: metric
const VALUE = "Value"; // role: value
const GOAL = "Goal"; // role: goal

// Data
// Daily fitness summary, outer ring first (Move), innermost last (Stand)
const data = [
  { [METRIC]: "Move", [VALUE]: 420, [GOAL]: 600 },
  { [METRIC]: "Exercise", [VALUE]: 25, [GOAL]: 30 },
  { [METRIC]: "Stand", [VALUE]: 9, [GOAL]: 12 },
];

// Plot
// Dark mode: low-opacity hue over near-black background disappears at 18% opacity;
// 25% keeps the track visible without overshadowing the progress arc.
const trackOpacity = isDark ? 0.25 : 0.18;

// Units shown in the legend, keyed by metric
const UNITS = { Move: "kcal", Exercise: "min", Stand: "hr" };

let rendererEls = [];

function clearEls() {
  rendererEls.forEach(el => { try { el.destroy(); } catch (_) {} });
  rendererEls = [];
}

function drawRings(chart) {
  clearEls();
  const ren = chart.renderer;
  const W = chart.chartWidth;
  const H = chart.chartHeight;
  const cx = W / 2;
  const plotTop = chart.plotTop;

  // Ring geometry — radius limited by canvas width
  const maxR = Math.round(Math.min(W * 0.265, (H - plotTop - 100) * 0.45));
  // Stroke shrinks with the ring count so the innermost radius stays positive
  const strokeW = Math.min(Math.round(maxR * 0.138), Math.floor(maxR / (1.3 * data.length)));
  const ringGap = Math.round(strokeW * 0.30);

  // Center the rings+legend block vertically between plotTop and the canvas bottom
  // so equal whitespace appears above and below the visual content.
  const ringVisH = 2 * (maxR + Math.round(strokeW * 0.5));
  const totalVisH = ringVisH + 28 + 36 + 24; // 28px gap + ~36px for two legend lines + bottom margin
  const topOffset = Math.max(0, (H - plotTop - totalVisH) / 2);
  const cy = plotTop + topOffset + maxR + Math.round(strokeW * 0.5);

  // Legend sits directly below the outermost ring
  const legY = cy + maxR + Math.round(strokeW * 0.5) + 28;

  data.forEach((d, i) => {
    const r = maxR - i * (strokeW + ringGap);
    // Clamp fraction to avoid degenerate full-circle arc edge case
    const frac = Math.min(d[VALUE] / d[GOAL], 0.9999);

    const startA = -Math.PI / 2; // 12 o'clock
    const endA = startA + frac * 2 * Math.PI;
    const x1 = cx + r * Math.cos(startA);
    const y1 = cy + r * Math.sin(startA);
    const x2 = cx + r * Math.cos(endA);
    const y2 = cy + r * Math.sin(endA);
    const largeArc = frac > 0.5 ? 1 : 0;

    // Faint background track (full circle)
    rendererEls.push(
      ren.circle(cx, cy, r).attr({
        fill: "none",
        stroke: t.palette[i],
        "stroke-width": strokeW,
        "stroke-opacity": trackOpacity,
        zIndex: 3,
      }).add()
    );

    // Progress arc with rounded end caps — the iconic activity-ring look
    rendererEls.push(
      ren.path(["M", x1, y1, "A", r, r, 0, largeArc, 1, x2, y2]).attr({
        fill: "none",
        stroke: t.palette[i],
        "stroke-width": strokeW,
        "stroke-linecap": "round",
        zIndex: 4,
      }).add()
    );
  });

  // Center label: primary metric (Move) percentage
  const movePct = Math.round((data[0][VALUE] / data[0][GOAL]) * 100);
  rendererEls.push(
    ren.text(movePct + "%", cx, cy + 14)
      .attr({ align: "center", zIndex: 5 })
      .css({ color: t.ink, fontSize: "46px", fontWeight: "700" })
      .add()
  );
  rendererEls.push(
    ren.text(data[0][METRIC] + " goal", cx, cy + 38)
      .attr({ align: "center", zIndex: 5 })
      .css({ color: t.inkSoft, fontSize: "14px" })
      .add()
  );

  // Legend: three columns, centered horizontally
  const ITEM_W = Math.min(180, (W - 40) / data.length);
  const legStartX = (W - data.length * ITEM_W) / 2;

  data.forEach((d, i) => {
    const lx = legStartX + i * ITEM_W;
    const pct = Math.round((d[VALUE] / d[GOAL]) * 100);

    rendererEls.push(
      ren.circle(lx + 8, legY + 7, 7).attr({ fill: t.palette[i], zIndex: 5 }).add()
    );
    rendererEls.push(
      ren.text(d[METRIC], lx + 22, legY)
        .attr({ align: "left", zIndex: 5 })
        .css({ color: t.inkSoft, fontSize: "14px", fontWeight: "600" })
        .add()
    );
    rendererEls.push(
      ren.text(d[VALUE] + "/" + d[GOAL] + (UNITS[d[METRIC]] ? " " + UNITS[d[METRIC]] : "") + "  ·  " + pct + "%", lx + 22, legY + 18)
        .attr({ align: "left", zIndex: 5 })
        .css({ color: t.inkSoft, fontSize: "14px" })
        .add()
    );
  });
}

// Plot--------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      render: function () { drawRings(this); },
    },
  },
  credits:  { enabled: false },
  colors:   t.palette,
  title: {
    text: "gauge-activity-rings · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Daily fitness goal completion",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});
