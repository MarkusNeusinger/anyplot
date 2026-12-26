// anyplot.ai
// gauge-basic: Basic Gauge Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VALUE = "Carbon dioxide in a classroom (ppm)";  // role: value
const MIN_VALUE = "Minimum";  // role: min_value
const MAX_VALUE = "Maximum";  // role: max_value
const THRESHOLDS = ["Limit 1", "Limit 2"];  // role: threshold_
const ZONE_NAMES = ["Zone 1", "Zone 2", "Zone 3"];  // optional: one name per zone
const GOOD_ZONE = "Good zone";  // optional: the name of the zone that is good

// Data: replace this block with your own record, one object with the reading, the range, the limits and the zone names
// Limits of 1,000 and 2,000 ppm are the usual guide values for indoor air
const data = [
  {
    [VALUE]: 1450, [MIN_VALUE]: 400, [MAX_VALUE]: 3000,
    [THRESHOLDS[0]]: 1000, [THRESHOLDS[1]]: 2000,
    [ZONE_NAMES[0]]: "Fresh", [ZONE_NAMES[1]]: "Stuffy", [ZONE_NAMES[2]]: "Unacceptable",
    [GOOD_ZONE]: "Fresh",
  },
];

// Plot: reads only data and the constants above
const row = data[0];
const value = row[VALUE];
const minVal = row[MIN_VALUE];
const maxVal = row[MAX_VALUE];
const unit = VALUE.match(/\(([^)]+)\)\s*$/)?.[1] ?? "";
const num = (v) => (v == null ? "n/a" : v.toLocaleString("en-US"));
const bounds = [minVal, ...THRESHOLDS.map((c) => row[c]).filter((v) => v != null), maxVal];
const zones = bounds.slice(1).map((hi, i) => ({
  lo: bounds[i],
  hi,
  name: ZONE_NAMES[i] != null ? row[ZONE_NAMES[i]] ?? null : null,
}));
const goodIdx = zones.findIndex((z) => z.name != null && z.name === row[GOOD_ZONE]);
const rangeText = (z) => `${num(z.lo)} to ${num(z.hi)}${unit ? " " + unit : ""}`;

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= v));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (v - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Zone colors: one gray track without limits; with a good zone green there, amber next to it, red and then
// palette colors further out; without one, ordered steps of the blue end of the Imprint ramp
const BY_DISTANCE = ["#009E73", "#DDCC77", "#AE3030", t.palette[6], t.palette[2]];
const muted = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";
const zoneColors = zones.map((z, i) => {
  if (zones.length === 1) return muted;
  if (goodIdx >= 0) return BY_DISTANCE[Math.min(Math.abs(i - goodIdx), BY_DISTANCE.length - 1)];
  return rampAt(t.seqFields, 0.65 + (0.35 * i) / (zones.length - 1));
});

// Arc math: rotation:-90 moves the default start (top) to the left, so the arc runs clockwise
// over the top from the minimum to the maximum; the angle for a fraction is PI + fraction * PI.
const arcAngle = (frac) => Math.PI + Math.min(1, Math.max(0, frac)) * Math.PI;
const fontFamily = Chart.defaults.font.family;

// --- Needle plugin ----------------------------------------------------------
const needlePlugin = {
  id: "needlePlugin",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const { x, y, innerRadius, outerRadius } = chart.getDatasetMeta(0).data[0].getProps(
      ["x", "y", "innerRadius", "outerRadius"],
      true
    );
    const bandWidth = outerRadius - innerRadius;
    const needleAngle = arcAngle(((value ?? minVal) - minVal) / (maxVal - minVal));
    const needleLen = innerRadius + bandWidth * 0.7;
    const hubR = bandWidth * 0.16;
    const baseW = hubR * 0.6;
    const perp = needleAngle + Math.PI / 2;

    ctx.save();

    // Slim needle and hub with a page-colored edge
    ctx.beginPath();
    ctx.moveTo(x + baseW * Math.cos(perp), y + baseW * Math.sin(perp));
    ctx.lineTo(x + needleLen * Math.cos(needleAngle), y + needleLen * Math.sin(needleAngle));
    ctx.lineTo(x - baseW * Math.cos(perp), y - baseW * Math.sin(perp));
    ctx.closePath();
    ctx.lineJoin = "round";
    ctx.lineWidth = 6;
    ctx.strokeStyle = t.pageBg;
    ctx.fillStyle = t.ink;
    ctx.stroke();
    ctx.fill();
    ctx.beginPath();
    ctx.arc(x, y, hubR, 0, 2 * Math.PI);
    ctx.stroke();
    ctx.fill();

    // Limits just outside the outer arc edge
    ctx.font = `20px ${fontFamily}`;
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (const z of zones.slice(0, -1)) {
      const ta = arcAngle((z.hi - minVal) / (maxVal - minVal));
      const labelR = outerRadius + 34;
      ctx.fillText(num(z.hi), x + labelR * Math.cos(ta), y + labelR * Math.sin(ta));
    }

    // Scale ends under the two ends of the arc
    const endR = (innerRadius + outerRadius) / 2;
    ctx.textBaseline = "top";
    ctx.fillText(num(minVal), x - endR, y + hubR + 14);
    ctx.fillText(num(maxVal), x + endR, y + hubR + 14);

    // Reading and the measure's name, centered below the hub
    ctx.font = `bold 76px ${fontFamily}`;
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "alphabetic";
    ctx.fillText(num(value) + (unit ? " " + unit : ""), x, y + hubR + 100);
    ctx.font = `24px ${fontFamily}`;
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "top";
    ctx.fillText(VALUE, x, y + hubR + 116);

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
    labels: zones.map((z) => (z.name != null ? `${z.name}: ${rangeText(z)}` : rangeText(z))),
    datasets: [{
      data: zones.map((z) => z.hi - z.lo),
      backgroundColor: zoneColors,
      borderColor: t.pageBg,
      borderWidth: 4,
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
      padding: { top: 20, bottom: 30, left: 120, right: 120 },
    },
    plugins: {
      title: {
        display: true,
        text: "gauge-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 24, weight: "500" },
        padding: { top: 24, bottom: 20 },
      },
      legend: {
        display: true,
        position: "bottom",
        // A click on a key entry leaves the dial as it is
        onClick: () => {},
        // The title is blank space that keeps the key below the reading and the measure's name
        title: { display: true, text: " ", font: { size: 1 }, padding: { top: 190 } },
        labels: {
          color: t.inkSoft,
          font: { size: 22 },
          padding: 28,
          boxWidth: 22,
          boxHeight: 22,
        },
      },
      tooltip: {
        displayColors: false,
        padding: 16,
        titleFont: { size: 1 },
        titleMarginBottom: 0,
        bodyFont: { size: 30 },
        callbacks: {
          title: () => "",
          label: (item) => item.label,
        },
      },
    },
  },
  plugins: [needlePlugin],
});
