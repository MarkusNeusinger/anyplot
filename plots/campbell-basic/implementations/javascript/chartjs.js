// anyplot.ai
// campbell-basic: Campbell Diagram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SPEED = "speed"; // role: speed
const MODE_COLUMNS = ["1st Bending", "2nd Bending", "1st Torsional", "Axial"]; // role: frequency_mode_
const ENGINE_ORDER = "engine_order"; // role: engine_order
const CRITICAL_SPEEDS = "Critical Speeds"; // role: critical_speeds

// Data: replace this block with your own records, one object per row
// Natural frequencies are linear in speed (mild gyroscopic stiffening or
// softening); engine orders are the integer multipliers of the excitation lines.
const data = Array.from({ length: 61 }, (_, i) => {
  const speed = i * 100;
  return {
    [SPEED]: speed,
    [MODE_COLUMNS[0]]: 25 + 0.0012 * speed,
    [MODE_COLUMNS[1]]: 62 - 0.0015 * speed,
    [MODE_COLUMNS[2]]: 85 + 0.0002 * speed,
    [MODE_COLUMNS[3]]: 112 + 0.0008 * speed,
    [ENGINE_ORDER]: i < 3 ? i + 1 : null,
  };
});

// Plot: reads only data and the constants above
const speeds = data.map((d) => d[SPEED]);
const SPEED_MAX = Math.max(...speeds);
const modeNames = MODE_COLUMNS;
const orderValues = data.map((d) => d[ENGINE_ORDER]).filter((v) => v != null);
const FREQ_MAX = Math.ceil((Math.max(...data.flatMap((d) => modeNames.map((m) => d[m]))) * 1.25) / 25) * 25;

// Each mode is linear in speed: recover its intercept and slope from the rows.
const modes = modeNames.map((name, i) => {
  const first = data[0];
  const last = data[data.length - 1];
  return {
    name,
    a: first[name],
    b: (last[name] - first[name]) / (last[SPEED] - first[SPEED]),
    color: t.palette[i],
  };
});

const dashes = [[3, 3], [10, 4], [14, 4, 2, 4]];

// Legend glyphs: a small canvas per engine order carrying its dash pattern.
const dashGlyph = (dash) => {
  const glyph = document.createElement("canvas");
  glyph.width = 20;
  glyph.height = 12;
  const g = glyph.getContext("2d");
  g.strokeStyle = t.ink;
  g.lineWidth = 3;
  g.setLineDash(dash.map((v) => v * 0.45));
  g.beginPath();
  g.moveTo(0, 6);
  g.lineTo(20, 6);
  g.stroke();
  return glyph;
};
const engineOrders = orderValues.map((order, i) => ({ order, dash: dashes[i % dashes.length] }));

// Critical speeds: exact intersection of an engine-order line
// (freq = order/60 * speed) with a mode's linear frequency curve
// (freq = a + b * speed), solved algebraically.
const criticalSpeeds = [];
engineOrders.forEach(({ order }) => {
  modes.forEach((mode) => {
    const slope = order / 60;
    if (slope === mode.b) return;
    const speed = mode.a / (slope - mode.b);
    if (speed > 0 && speed <= SPEED_MAX) {
      criticalSpeeds.push({ x: speed, y: slope * speed, mode: mode.name, order });
    }
  });
});
criticalSpeeds.sort((p1, p2) => p1.x - p2.x);

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Datasets ------------------------------------------------------------
const modeDatasets = modes.map((mode) => ({
  label: mode.name,
  data: data.map((d) => ({ x: d[SPEED], y: d[mode.name] })),
  borderColor: mode.color,
  backgroundColor: mode.color,
  borderWidth: 3.5,
  pointRadius: 0,
  tension: 0,
}));

const orderDatasets = engineOrders.map(({ order, dash }) => ({
  label: `${order}x Engine Order`,
  data: [
    { x: 0, y: 0 },
    { x: SPEED_MAX, y: (order * SPEED_MAX) / 60 },
  ],
  borderColor: t.ink,
  backgroundColor: t.ink,
  borderWidth: 2,
  borderDash: dash,
  pointRadius: 0,
  tension: 0,
}));

const criticalDataset = {
  label: CRITICAL_SPEEDS,
  data: criticalSpeeds,
  showLine: false,
  order: -1, // lowest order draws last, so the diamonds sit on top of every line
  pointStyle: "rectRot",
  pointRadius: 14,
  pointHoverRadius: 14,
  pointBorderWidth: 1.5,
  pointHoverBorderWidth: 1.5,
  hitRadius: 14,
  backgroundColor: t.palette[4],
  borderColor: t.ink,
  hoverBackgroundColor: t.palette[4],
  hoverBorderColor: t.ink,
};

// Draws "1x"/"2x"/"3x" labels directly on the engine-order lines, at the
// point where each line either reaches the right edge or exits the top of
// the plot area (order lines are steep enough that most exit through the
// top well before SPEED_MAX).
const orderLabelPlugin = {
  id: "orderLabelPlugin",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.font = "600 13px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    engineOrders.forEach(({ order }) => {
      const exitsTop = (FREQ_MAX * 60) / order < SPEED_MAX;
      if (exitsTop) {
        // Sit left of the line, level with the label's own height, so the stroke never crosses the text.
        const py = chartArea.top + 16;
        const lineX = scales.x.getPixelForValue((scales.y.getValueForPixel(py) * 60) / order);
        ctx.textAlign = "right";
        ctx.textBaseline = "middle";
        ctx.fillText(`${order}x`, lineX - 10, py);
      } else {
        const endY = (order / 60) * SPEED_MAX;
        ctx.textAlign = "right";
        ctx.textBaseline = "bottom";
        ctx.fillText(`${order}x`, chartArea.right - 4, scales.y.getPixelForValue(endY) - 6);
      }
    });
    ctx.restore();
  },
};

// --- Chart -----------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: { datasets: [...modeDatasets, ...orderDatasets, criticalDataset] },
  plugins: [orderLabelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      tooltip: {
        // Only the critical-speed diamonds carry a hover text.
        filter: (item) => item.dataset.label === CRITICAL_SPEEDS,
        callbacks: {
          title: (items) => (items.length ? `${items[0].raw.mode} × ${items[0].raw.order}x` : ""),
          label: (item) => [
            `Critical speed: ${Math.round(item.raw.x).toLocaleString("en-US")} RPM`,
            `Frequency: ${item.raw.y.toFixed(1)} Hz`,
          ],
        },
      },
      title: {
        display: true,
        text: "campbell-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 14 },
          usePointStyle: true,
          boxWidth: 20,
          padding: 16,
          // The marker dataset draws last through order -1; the legend keeps dataset order.
          sort: (a, b) => a.datasetIndex - b.datasetIndex,
          // Default generateLabels renders every series as a circle, so the
          // engine-order entries take a glyph that carries their dash pattern.
          generateLabels(chart) {
            const items = Chart.defaults.plugins.legend.labels.generateLabels.call(this, chart);
            items.forEach((item) => {
              const dataset = chart.data.datasets[item.datasetIndex];
              if (dataset.borderDash) item.pointStyle = dashGlyph(dataset.borderDash);
            });
            return items;
          },
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: SPEED_MAX,
        title: { display: true, text: "Rotational Speed (RPM)", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 1000 },
        grid: { color: t.grid },
      },
      y: {
        min: 0,
        max: FREQ_MAX,
        title: { display: true, text: "Natural Frequency (Hz)", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 25 },
        grid: { color: t.grid },
      },
    },
  },
});
