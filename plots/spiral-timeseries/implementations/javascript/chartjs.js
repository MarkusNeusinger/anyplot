// anyplot.ai
// spiral-timeseries: Spiral Time Series Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Constants
const PERIOD_DAYS = { year: 365, month: 30, week: 7 }; // days in one revolution per cycle period
const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const RIM_LABELS = { year: MONTH_NAMES }; // yearly spirals label months and cycle starts by calendar year
const DAY_MS = 86400000;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const TEMPERATURE = "Avg. temperature (°C)"; // role: value
const CYCLE = "Cycle period"; // role: cycle_period

// Data: replace this block with your own records, one object per row
// (daily average temperature over 3 years; dates are ISO strings, UTC)
const data = (() => {
  // Tiny fixed-seed LCG — the browser has no seeded Math.random().
  let seed = 20220101;
  const noise = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return (seed / 0x7fffffff) * 2 - 1; // [-1, 1]
  };
  const rows = [];
  for (let day = 0; day < 365 * 3; day++) {
    const seasonal = 12 - 10 * Math.cos((2 * Math.PI * (day % 365)) / 365);
    const warming = (day / 365) * 0.5; // gradual warming, +0.5°C per year
    rows.push({
      [DATE]: new Date(Date.UTC(2022, 0, 1) + day * DAY_MS).toISOString().slice(0, 10),
      [TEMPERATURE]: seasonal + warming + noise() * 0.8,
      [CYCLE]: "year",
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null && d[TEMPERATURE] != null);
const periodName = rows[0][CYCLE];
const periodDays = PERIOD_DAYS[periodName] ?? 365;
const startMs = Date.parse(rows[0][DATE]);
const startYear = new Date(startMs).getUTCFullYear();
const elapsed = rows.map((d) => (Date.parse(d[DATE]) - startMs) / DAY_MS / periodDays); // revolutions since the first row
const numCycles = Math.ceil(Math.max(...elapsed) + 1e-9);
const temperatures = rows.map((d) => d[TEMPERATURE]);
const minTemp = Math.min(...temperatures);
const maxTemp = Math.max(...temperatures);

// Subdivisions around one revolution, labeled on the rim: months for a yearly spiral
const subdivisions = RIM_LABELS[periodName] ?? Array.from({ length: 12 }, (_, i) => String(i + 1));
const cycleLabel = (k) => (periodName in RIM_LABELS ? String(startYear + k) : `#${k + 1}`);

// Archimedean spiral: r = R0 + RING * revolutions, theta = 2π * revolutions.
// Canvas y grows downward, so the -π/2 offset puts phase 0 (each cycle start)
// at the bottom of the chart, next to the first subdivision label.
const R0 = 14;
const RING = 20;
const maxR = R0 + RING * numCycles;
const spiralPoints = elapsed.map((e) => {
  const theta = 2 * Math.PI * e - Math.PI / 2;
  const r = R0 + RING * e;
  return { x: r * Math.cos(theta), y: r * Math.sin(theta) };
});

function circlePoints(r) {
  const pts = [];
  const STEPS = 180;
  for (let s = 0; s <= STEPS; s++) {
    const a = (2 * Math.PI * s) / STEPS;
    pts.push({ x: r * Math.cos(a), y: r * Math.sin(a) });
  }
  return pts;
}

// Concentric rings mark each cycle boundary (one per revolution, plus the start).
const cycleRingDatasets = [];
for (let k = 0; k <= numCycles; k++) {
  cycleRingDatasets.push({
    label: `cycle-boundary-${k}`,
    data: circlePoints(R0 + RING * k),
    borderColor: t.grid,
    borderWidth: 1,
    borderDash: [5, 5],
    pointRadius: 0,
    fill: false,
  });
}

// Subdivision spokes cut each revolution radially.
const labelR = maxR * 1.22;
const spokeAngle = (m) => (2 * Math.PI * m) / subdivisions.length - Math.PI / 2;
const spokeDatasets = subdivisions.map((_, m) => ({
  label: `spoke-${m}`,
  data: [
    { x: 0, y: 0 },
    { x: maxR * Math.cos(spokeAngle(m)), y: maxR * Math.sin(spokeAngle(m)) },
  ],
  borderColor: t.grid,
  borderWidth: 1,
  borderDash: [2, 4],
  pointRadius: 0,
  fill: false,
}));

// Color encodes value magnitude along the Imprint marks ramp (t.seqMarks stops, low to high)
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const valueColor = (v) => rampAt(t.seqMarks, (v - minTemp) / (maxTemp - minTemp));

const spiralDataset = {
  label: TEMPERATURE,
  data: spiralPoints,
  borderWidth: 3,
  pointRadius: 0,
  fill: false,
  tension: 0,
  segment: {
    borderColor: (ctx) => valueColor(temperatures[ctx.p1DataIndex]),
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Cartesian x/y scales have no "equal aspect" option; approximate it from the
// known CSS mount size minus the title bar the mandated title reserves.
const axisMax = labelR * 1.12;
const titleReservePx = 70;
const aspectComp = Math.max(0.75, (size.height - titleReservePx) / size.width);
const yAxisMax = axisMax * aspectComp;

// Custom plugin: rim labels, cycle-start labels and the color-bar legend,
// drawn with the canvas 2D API in the chart's pixel scale.
const spiralAnnotationsPlugin = {
  id: "spiralAnnotations",
  afterDraw(chart) {
    const { ctx, scales } = chart;
    const xScale = scales.x;
    const yScale = scales.y;
    ctx.save();

    // Subdivision labels around the outer ring.
    ctx.font = "600 20px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    subdivisions.forEach((name, m) => {
      const px = xScale.getPixelForValue(labelR * Math.cos(spokeAngle(m)));
      const py = yScale.getPixelForValue(labelR * Math.sin(spokeAngle(m)));
      ctx.fillText(name, px, py);
    });

    // Cycle-start labels, nudged off the cycle-start spoke.
    ctx.font = "600 22px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (let k = 0; k < numCycles; k++) {
      const r = R0 + RING * k + RING * 0.4;
      const angle = -Math.PI / 2 - 0.4;
      const px = xScale.getPixelForValue(r * Math.cos(angle));
      const py = yScale.getPixelForValue(r * Math.sin(angle));
      ctx.fillText(cycleLabel(k), px + 6, py);
    }

    // Color-bar legend in the empty corner outside the circular spiral.
    const barX = chart.chartArea.left + 24;
    const barY = chart.chartArea.bottom - 56;
    const barW = 220;
    const barH = 20;
    const gradient = ctx.createLinearGradient(barX, 0, barX + barW, 0);
    t.seqMarks.forEach(([p, c]) => gradient.addColorStop(p, c));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, barY, barW, barH);
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, barY, barW, barH);

    // Round ticks every 5°C across the data range, placed by their value on the bar
    ctx.font = "500 16px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.strokeStyle = t.inkSoft;
    ctx.textBaseline = "bottom";
    ctx.textAlign = "center";
    for (let v = Math.ceil(minTemp / 5) * 5; v <= maxTemp; v += 5) {
      const tx = barX + ((v - minTemp) / (maxTemp - minTemp)) * barW;
      ctx.beginPath();
      ctx.moveTo(tx, barY + barH);
      ctx.lineTo(tx, barY + barH + 5);
      ctx.stroke();
      ctx.fillText(String(v), tx, barY - 6);
    }
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.fillText(TEMPERATURE, barX, barY + barH + 10);

    ctx.restore();
  },
};

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [...cycleRingDatasets, ...spokeDatasets, spiralDataset],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 16 },
    plugins: {
      title: {
        display: true,
        text: "spiral-timeseries · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
      tooltip: {
        filter: (item) => item.dataset.label === TEMPERATURE,
        callbacks: {
          title: (items) => rows[items[0].dataIndex][DATE],
          label: (item) => `${temperatures[item.dataIndex].toFixed(1)}°C`,
        },
      },
    },
    scales: {
      x: { type: "linear", display: false, min: -axisMax, max: axisMax },
      y: { type: "linear", display: false, min: -yAxisMax, max: yAxisMax },
    },
  },
  plugins: [spiralAnnotationsPlugin],
});
