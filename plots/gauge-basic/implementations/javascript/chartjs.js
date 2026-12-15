// anyplot.ai
// gauge-basic: Basic Gauge Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VALUE = "Customer Satisfaction Score";  // role: value
const MIN_VALUE = "Minimum";  // role: min_value
const MAX_VALUE = "Maximum";  // role: max_value
const THRESHOLDS = ["Threshold 1", "Threshold 2"];  // role: threshold_

// Data: replace this block with your own record, one object with the current value, the range and the zone boundaries
const data = [
  { [VALUE]: 72, [MIN_VALUE]: 0, [MAX_VALUE]: 100, [THRESHOLDS[0]]: 30, [THRESHOLDS[1]]: 70 },
];

// Plot: reads only data and the constants above
const row = data[0];
const value = row[VALUE];
const metricLabel = VALUE;
const minVal = row[MIN_VALUE];
const maxVal = row[MAX_VALUE];
const thresholds = THRESHOLDS.map((c) => row[c]).filter((v) => v != null);
const bounds = [minVal, ...thresholds, maxVal];
const zones = bounds.slice(1).map((hi, i) => ({ lo: bounds[i], hi }));

// Semantic color exception: red/amber/green = bad/caution/good (other zone counts fall back to the palette)
const SEMANTIC_COLORS = ["#AE3030", "#DDCC77", "#009E73"];
const zoneColors = zones.map((z, i) => (zones.length === 3 ? SEMANTIC_COLORS[i] : t.palette[i % t.palette.length]));

// Arc math: rotation:-90 moves the default start (top, -90°) to the left (-180°).
// The arc runs clockwise over the top from the minimum (left) to the maximum (right),
// so the angle for any fraction is PI + fraction * PI (canvas convention, radians).
function arcAngle(frac) {
  return Math.PI + frac * Math.PI;
}

// --- Needle Plugin ----------------------------------------------------------
const needlePlugin = {
  id: "needlePlugin",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const meta = chart.getDatasetMeta(0);
    const arc0 = meta.data[0];
    const { x, y, innerRadius, outerRadius } = arc0.getProps(
      ["x", "y", "innerRadius", "outerRadius"],
      true
    );

    const bandWidth = outerRadius - innerRadius;
    const fraction  = (value - minVal) / (maxVal - minVal);
    const needleAngle = arcAngle(fraction);
    const needleLen = outerRadius * 0.80;
    const hubR      = bandWidth * 0.36;
    const baseW     = hubR * 0.80;
    const perp      = needleAngle + Math.PI / 2;

    ctx.save();

    // --- Needle body ---
    ctx.beginPath();
    ctx.moveTo(x + baseW * Math.cos(perp),  y + baseW * Math.sin(perp));
    ctx.lineTo(x + needleLen * Math.cos(needleAngle), y + needleLen * Math.sin(needleAngle));
    ctx.lineTo(x - baseW * Math.cos(perp),  y - baseW * Math.sin(perp));
    ctx.closePath();
    ctx.fillStyle = t.ink;
    ctx.fill();

    // --- Hub circle ---
    ctx.beginPath();
    ctx.arc(x, y, hubR, 0, 2 * Math.PI);
    ctx.fillStyle = t.ink;
    ctx.fill();

    // --- Threshold tick marks ---
    for (const thresh of thresholds) {
      const tf = (thresh - minVal) / (maxVal - minVal);
      const ta = arcAngle(tf);
      const innerR = innerRadius - bandWidth * 0.08;
      const outerR = outerRadius + bandWidth * 0.08;
      ctx.beginPath();
      ctx.moveTo(x + innerR * Math.cos(ta), y + innerR * Math.sin(ta));
      ctx.lineTo(x + outerR * Math.cos(ta), y + outerR * Math.sin(ta));
      ctx.strokeStyle = t.pageBg;
      ctx.lineWidth = Math.max(2, bandWidth * 0.04);
      ctx.stroke();

      // Threshold label just outside the outer arc edge
      const labelR = outerRadius + bandWidth * 0.60;
      const lx = x + labelR * Math.cos(ta);
      const ly = y + labelR * Math.sin(ta);
      ctx.font = `${Math.round(outerRadius * 0.075)}px system-ui, sans-serif`;
      ctx.fillStyle = t.inkSoft;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(`${thresh}`, lx, ly);
    }

    // --- Scale end labels (minimum and maximum) under the two ends of the arc ---
    const endR = (innerRadius + outerRadius) / 2;
    ctx.font = `${Math.round(outerRadius * 0.075)}px system-ui, sans-serif`;
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.fillText(`${minVal}`, x - endR, y + bandWidth * 0.2);
    ctx.fillText(`${maxVal}`, x + endR, y + bandWidth * 0.2);

    // --- Prominent value display (centered below the hub) ---
    const valSize = Math.round(outerRadius * 0.22);
    ctx.font = `bold ${valSize}px system-ui, sans-serif`;
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "alphabetic";
    ctx.fillText(`${value}`, x, y + hubR + valSize * 1.15);

    // --- Metric label below value ---
    const lblSize = Math.round(outerRadius * 0.065);
    ctx.font = `${lblSize}px system-ui, sans-serif`;
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "top";
    ctx.fillText(metricLabel, x, y + hubR + valSize * 1.15 + lblSize * 1.1);

    ctx.restore();
  },
};

// --- Mount ------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ------------------------------------------------------------------
new Chart(canvas, {
  type: "doughnut",
  data: {
    labels: zones.map((z, i) => `${zones.length === 3 ? ["Poor", "Average", "Good"][i] : "Zone " + (i + 1)} (${z.lo}–${z.hi})`),
    datasets: [{
      data: zones.map((z) => z.hi - z.lo),
      backgroundColor: zoneColors,
      borderWidth: 0,
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    rotation: -90,
    circumference: 180,
    cutout: "62%",
    layout: {
      padding: { top: 20, bottom: 100, left: 120, right: 120 },
    },
    plugins: {
      title: {
        display: true,
        text: "gauge-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 24, bottom: 20 },
      },
      legend: {
        display: true,
        position: "bottom",
        labels: {
          color: t.inkSoft,
          font: { size: 16 },
          padding: 24,
          boxWidth: 18,
          boxHeight: 18,
        },
      },
      tooltip: { enabled: false },
    },
  },
  plugins: [needlePlugin],
});
