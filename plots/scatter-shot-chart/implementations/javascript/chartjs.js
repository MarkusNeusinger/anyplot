// anyplot.ai
// scatter-shot-chart: Basketball Shot Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants: NBA half-court geometry (feet), basket at (BX, BY), baseline at y = 0
const BX = 0;
const BACKBOARD_Y = 4;  // backboard sits 4 ft from the baseline
const BY = BACKBOARD_Y + 1.25;  // rim centre 1.25 ft in front of the backboard
const C3X = 22;
const TP_R = 23.75;
const FT_Y = BACKBOARD_Y + 15;  // free-throw line is 15 ft from the backboard
const C3Y = BY + Math.sqrt(TP_R * TP_R - C3X * C3X);
// Marker radius encodes shot type
const TYPE_RADIUS = { "free-throw": 4, "2-pointer": 5.5, "3-pointer": 7 };

// Columns: set these to your data's column names
const X = "x (ft)";  // role: x
const Y = "y (ft)";  // role: y
const MADE = "made";  // role: made
const SHOT_TYPE = "shot_type";  // role: shot_type

// Seeded LCG so the sample is the same on every render
let seed = 42;
const lcg = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 0x100000000;
};
const randn = (mean, std) => {
  const u1 = Math.max(lcg(), 1e-10);
  const u2 = lcg();
  return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: 350 }, () => {
  const z = lcg();
  let x, y, made, type;
  if (z < 0.07) {
    // Free throw, stacked at the line
    x = BX + randn(0, 0.25);
    y = FT_Y + randn(0, 0.25);
    made = lcg() < 0.78;
    type = "free-throw";
  } else if (z < 0.30) {
    // At the rim and in the paint
    // Upper half-plane only: no attempt comes from behind the backboard
    const d = lcg() * 7, a = lcg() * Math.PI;
    x = BX + d * Math.cos(a);
    y = BY + d * Math.sin(a);
    made = lcg() < 0.63;
    type = "2-pointer";
  } else if (z < 0.50) {
    // Corner three, left or right
    const side = z < 0.40 ? -1 : 1;
    x = side * (C3X + lcg() * 2.5);
    y = 0.5 + lcg() * 10;
    made = lcg() < 0.39;
    type = "3-pointer";
  } else if (z < 0.63) {
    // Above-the-break three
    const a = Math.PI * 0.10 + lcg() * Math.PI * 0.80;
    const d = TP_R + Math.abs(randn(0, 0.8));
    x = Math.max(-24.5, Math.min(24.5, BX + d * Math.cos(a)));
    y = Math.max(0.3, Math.min(32, BY + d * Math.sin(a)));
    made = lcg() < 0.35;
    type = "3-pointer";
  } else {
    // Mid-range, outside the paint
    let tries = 0, x2, y2;
    do {
      const a = Math.PI * 0.08 + lcg() * Math.PI * 0.84;
      const d = 9 + lcg() * 12;
      x2 = BX + d * Math.cos(a);
      y2 = BY + d * Math.sin(a);
      tries++;
    } while (tries < 20 && Math.abs(x2) < 8.5 && y2 < FT_Y + 1);
    x = Math.max(-24.5, Math.min(24.5, x2));
    y = Math.max(0.3, Math.min(32, y2));
    made = lcg() < 0.43;
    type = "2-pointer";
  }
  return { [X]: x, [Y]: y, [MADE]: made, [SHOT_TYPE]: type };
});

// Plot: reads only data and the constants above
const arcPts = (cx, cy, r, a0, a1, steps = 80) =>
  Array.from({ length: steps + 1 }, (_, i) => {
    const a = a0 + (a1 - a0) * (i / steps);
    return { x: cx + r * Math.cos(a), y: cy + r * Math.sin(a) };
  });

const courtLine = (pts, dash) => ({
  type: "line",
  data: pts,
  borderColor: t.inkSoft,
  borderWidth: 2,
  backgroundColor: "transparent",
  fill: false,
  pointRadius: 0,
  pointHoverRadius: 0,
  tension: 0,
  showLine: true,
  borderDash: dash,
  order: 0,
});

// Three-point arc runs from the left corner over the top to the right corner
const tpA0 = Math.atan2(C3Y - BY, -C3X);
const tpA1 = Math.atan2(C3Y - BY, C3X);

const courtDatasets = [
  // Outer boundary
  courtLine([{ x: -25, y: 0 }, { x: 25, y: 0 }, { x: 25, y: 47 }, { x: -25, y: 47 }, { x: -25, y: 0 }]),
  // Paint sides and free-throw line
  courtLine([{ x: -8, y: 0 }, { x: -8, y: FT_Y }]),
  courtLine([{ x: 8, y: 0 }, { x: 8, y: FT_Y }]),
  courtLine([{ x: -8, y: FT_Y }, { x: 8, y: FT_Y }]),
  // Free-throw circle: solid half faces the court, dashed half sits in the key
  courtLine(arcPts(BX, FT_Y, 6, 0, Math.PI)),
  courtLine(arcPts(BX, FT_Y, 6, Math.PI, 2 * Math.PI), [5, 5]),
  // Three-point corner straights and arc
  courtLine([{ x: -C3X, y: 0 }, { x: -C3X, y: C3Y }]),
  courtLine([{ x: C3X, y: 0 }, { x: C3X, y: C3Y }]),
  courtLine(arcPts(BX, BY, TP_R, tpA0, tpA1)),
  // Restricted area arc, basket ring and backboard
  courtLine(arcPts(BX, BY, 4, 0, Math.PI)),
  courtLine(arcPts(BX, BY, 0.75, 0, 2 * Math.PI, 40)),
  courtLine([{ x: -3, y: BACKBOARD_Y }, { x: 3, y: BACKBOARD_Y }]),
];

const made = data.filter((d) => d[MADE]);
const missed = data.filter((d) => !d[MADE]);
const radiusOf = (d) => TYPE_RADIUS[d[SHOT_TYPE]] ?? 5.5;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: courtDatasets.concat([
      {
        label: "Made",
        data: made.map((d) => ({ x: d[X], y: d[Y], type: d[SHOT_TYPE] })),
        backgroundColor: t.palette[0] + "cc",
        borderColor: t.palette[0],
        borderWidth: 1,
        pointRadius: made.map(radiusOf),
        pointHoverRadius: made.map(radiusOf),
        pointStyle: "circle",
        order: 1,
      },
      {
        label: "Missed",
        data: missed.map((d) => ({ x: d[X], y: d[Y], type: d[SHOT_TYPE] })),
        backgroundColor: "transparent",
        borderColor: t.palette[4],
        borderWidth: 2,
        pointRadius: missed.map(radiusOf),
        pointHoverRadius: missed.map(radiusOf),
        pointStyle: "crossRot",
        order: 2,
      },
    ]),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "scatter-shot-chart · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 12, bottom: 8 },
      },
      tooltip: {
        filter: (item) => item.datasetIndex >= courtDatasets.length,
        callbacks: {
          title: () => "",
          label: (item) =>
            `${item.dataset.label} ${item.raw.type}, x ${item.raw.x.toFixed(1)} ft, y ${item.raw.y.toFixed(1)} ft`,
        },
      },
      legend: {
        display: true,
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          filter: (item) => item.datasetIndex >= courtDatasets.length,
        },
        title: {
          display: true,
          text: "Marker size: free throw < 2-pointer < 3-pointer",
          color: t.inkSoft,
          font: { size: 14 },
        },
      },
    },
    // y span 49.84 ft over the plot area's height equals 54 ft of x over its width: one foot is as long in both directions
    scales: {
      x: { type: "linear", min: -27, max: 27, display: false, grid: { display: false } },
      y: { type: "linear", min: -2, max: 47.84, display: false, grid: { display: false } },
    },
    layout: { padding: { top: 10, bottom: 20, left: 20, right: 20 } },
  },
  plugins: [{
    id: "background",
    beforeDraw: (chart) => {
      const ctx = chart.ctx;
      ctx.save();
      ctx.fillStyle = t.pageBg;
      ctx.fillRect(0, 0, chart.width, chart.height);
      ctx.restore();
    },
  }],
});
