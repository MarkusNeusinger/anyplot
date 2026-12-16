// anyplot.ai
// chord-basic: Basic Chord Diagram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Origin";  // role: source
const TARGET = "Destination";  // role: target
const VALUE = "Migration (thousand/year)";  // role: value

// Data: migration flows between 6 continents, one directed flow per row
const data = [
  { [SOURCE]: "Africa", [TARGET]: "Asia", [VALUE]: 35 },
  { [SOURCE]: "Africa", [TARGET]: "Europe", [VALUE]: 92 },
  { [SOURCE]: "Africa", [TARGET]: "N. America", [VALUE]: 58 },
  { [SOURCE]: "Africa", [TARGET]: "S. America", [VALUE]: 11 },
  { [SOURCE]: "Africa", [TARGET]: "Oceania", [VALUE]: 8 },
  { [SOURCE]: "Asia", [TARGET]: "Africa", [VALUE]: 21 },
  { [SOURCE]: "Asia", [TARGET]: "Europe", [VALUE]: 124 },
  { [SOURCE]: "Asia", [TARGET]: "N. America", [VALUE]: 138 },
  { [SOURCE]: "Asia", [TARGET]: "S. America", [VALUE]: 16 },
  { [SOURCE]: "Asia", [TARGET]: "Oceania", [VALUE]: 46 },
  { [SOURCE]: "Europe", [TARGET]: "Africa", [VALUE]: 27 },
  { [SOURCE]: "Europe", [TARGET]: "Asia", [VALUE]: 54 },
  { [SOURCE]: "Europe", [TARGET]: "N. America", [VALUE]: 96 },
  { [SOURCE]: "Europe", [TARGET]: "S. America", [VALUE]: 31 },
  { [SOURCE]: "Europe", [TARGET]: "Oceania", [VALUE]: 34 },
  { [SOURCE]: "N. America", [TARGET]: "Africa", [VALUE]: 13 },
  { [SOURCE]: "N. America", [TARGET]: "Asia", [VALUE]: 41 },
  { [SOURCE]: "N. America", [TARGET]: "Europe", [VALUE]: 72 },
  { [SOURCE]: "N. America", [TARGET]: "S. America", [VALUE]: 52 },
  { [SOURCE]: "N. America", [TARGET]: "Oceania", [VALUE]: 11 },
  { [SOURCE]: "S. America", [TARGET]: "Africa", [VALUE]: 9 },
  { [SOURCE]: "S. America", [TARGET]: "Asia", [VALUE]: 17 },
  { [SOURCE]: "S. America", [TARGET]: "Europe", [VALUE]: 66 },
  { [SOURCE]: "S. America", [TARGET]: "N. America", [VALUE]: 84 },
  { [SOURCE]: "S. America", [TARGET]: "Oceania", [VALUE]: 6 },
  { [SOURCE]: "Oceania", [TARGET]: "Africa", [VALUE]: 4 },
  { [SOURCE]: "Oceania", [TARGET]: "Asia", [VALUE]: 29 },
  { [SOURCE]: "Oceania", [TARGET]: "Europe", [VALUE]: 23 },
  { [SOURCE]: "Oceania", [TARGET]: "N. America", [VALUE]: 15 },
  { [SOURCE]: "Oceania", [TARGET]: "S. America", [VALUE]: 5 },
];

// Plot: reads only data and the constants above
// Entities in order of appearance; flow[i][j] = directed flow from i to j.
const labels = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const flow = labels.map((a) =>
  labels.map((b) =>
    data.filter((d) => d[SOURCE] === a && d[TARGET] === b).reduce((s, d) => s + (d[VALUE] ?? 0), 0)
  )
);

// Each entity's arc length is proportional to its total outgoing flow, so the
// ring arcs and the ribbon slots tile the same angular budget.
const rowSum = flow.map((row) => row.reduce((a, b) => a + b, 0));
const total = rowSum.reduce((a, b) => a + b, 0);

// Each entity keeps a distinct Imprint colour (brand green leads at slot 0).
const entityColors = labels.map((_, i) => t.palette[i % t.palette.length]);

const PAGE_BG = t.pageBg;
const INK = t.ink;
const R_IN = 0.86;
const R_OUT = 1.0;
const GAP = 0.012; // angular gap between entity arcs (radians)

const hexToRgba = (hex, alpha) => {
  const h = hex.replace("#", "");
  return `rgba(${parseInt(h.slice(0, 2), 16)}, ${parseInt(h.slice(2, 4), 16)}, ${parseInt(h.slice(4, 6), 16)}, ${alpha})`;
};

// Points along a circle of radius r between two angles.
const arcPoints = (a0, a1, r) => {
  const steps = Math.max(2, Math.ceil(Math.abs(a1 - a0) * 40));
  return Array.from({ length: steps + 1 }, (_, k) => {
    const a = a0 + ((a1 - a0) * k) / steps;
    return { x: r * Math.cos(a), y: r * Math.sin(a) };
  });
};

// Quadratic Bezier through the centre between two points on the ring.
const bowPoints = (p, q) =>
  Array.from({ length: 31 }, (_, k) => {
    const u = k / 30;
    return { x: (1 - u) ** 2 * p.x + u * u * q.x, y: (1 - u) ** 2 * p.y + u * u * q.y };
  });

// Arc angles: entity i spans a share of the full turn proportional to rowSum[i].
const turn = 2 * Math.PI - GAP * labels.length;
const arcStart = [];
labels.reduce((acc, _, i) => {
  arcStart[i] = acc;
  return acc + (rowSum[i] / total) * turn + GAP;
}, -Math.PI / 2);
const arcSpan = rowSum.map((s) => (s / total) * turn);

// Angular interval [a0, a1] of every ordered slot (i -> j) inside arc i.
const slot = labels.map((_, i) => {
  let acc = 0;
  return flow[i].map((w) => {
    const a0 = arcStart[i] + (acc / (rowSum[i] || 1)) * arcSpan[i];
    acc += w;
    return [a0, arcStart[i] + (acc / (rowSum[i] || 1)) * arcSpan[i]];
  });
});

// Ring: one filled annular-sector dataset per entity.
const ringDatasets = labels.map((name, i) => {
  const a0 = arcStart[i];
  const a1 = a0 + arcSpan[i];
  return {
    label: name,
    data: [...arcPoints(a0, a1, R_OUT), ...arcPoints(a1, a0, R_IN)],
    showLine: true,
    fill: "shape",
    pointRadius: 0,
    pointHoverRadius: 0,
    borderWidth: 3,
    borderColor: PAGE_BG,
    backgroundColor: entityColors[i],
    tension: 0,
    outgoing: rowSum[i],
  };
});

// Ribbons: one filled polygon per unordered pair, each end as wide as that
// direction's flow, coloured by the dominant direction. Chart.js draws the
// first dataset last, so listing the thin ribbons first keeps them on top.
const pairs = [];
for (let i = 0; i < labels.length; i++) {
  for (let j = i + 1; j < labels.length; j++) {
    if (flow[i][j] + flow[j][i] > 0) pairs.push([i, j]);
  }
}
pairs.sort((a, b) => flow[a[0]][a[1]] + flow[a[1]][a[0]] - (flow[b[0]][b[1]] + flow[b[1]][b[0]]));

const ribbonDatasets = pairs.map(([i, j]) => {
  const [si0, si1] = slot[i][j];
  const [sj0, sj1] = slot[j][i];
  const onI = arcPoints(si0, si1, R_IN);
  const onJ = arcPoints(sj0, sj1, R_IN);
  const dominant = flow[i][j] >= flow[j][i] ? i : j;
  return {
    label: `${labels[i]} \u2194 ${labels[j]}`,
    data: [...onI, ...bowPoints(onI[onI.length - 1], onJ[0]), ...onJ, ...bowPoints(onJ[onJ.length - 1], onI[0])],
    showLine: true,
    fill: "shape",
    pointRadius: 0,
    pointHoverRadius: 0,
    borderWidth: 1.5,
    borderColor: hexToRgba(entityColors[dominant], 0.9),
    backgroundColor: hexToRgba(entityColors[dominant], 0.6),
    tension: 0,
  };
});

// Entity names just outside the ring, anchored away from the circle.
const entityLabels = {
  id: "entityLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.fillStyle = INK;
    ctx.font = "600 20px sans-serif";
    labels.forEach((name, i) => {
      const mid = arcStart[i] + arcSpan[i] / 2;
      const c = Math.cos(mid);
      const s = Math.sin(mid);
      const lx = scales.x.getPixelForValue((R_OUT + 0.025) * c);
      const ly = scales.y.getPixelForValue((R_OUT + 0.025) * s);
      ctx.textAlign = c > 0.25 ? "left" : c < -0.25 ? "right" : "center";
      ctx.textBaseline = s > 0.6 ? "bottom" : s < -0.6 ? "top" : "middle";
      ctx.fillText(name, lx, ly);
    });
    ctx.restore();
  },
};

// Scatter axes only equal the unit circle when the plot area is square, so
// the horizontal padding takes up whatever the canvas has beyond its height.
const { width: W, height: H } = window.ANYPLOT_SIZE;
const PAD_Y_TOP = 90;
const PAD_Y_BOTTOM = 50;
const sidePad = Math.max(20, (W - (H - PAD_Y_TOP - PAD_Y_BOTTOM)) / 2);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...ribbonDatasets, ...ringDatasets] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: sidePad, right: sidePad, top: PAD_Y_TOP - 40, bottom: PAD_Y_BOTTOM } },
    scales: {
      x: { display: false, min: -1.12, max: 1.12 },
      y: { display: false, min: -1.12, max: 1.12 },
    },
    plugins: {
      title: {
        display: true,
        text: "chord-basic · javascript · chartjs · anyplot.ai",
        color: INK,
        font: { size: 22, weight: "600" },
        padding: { top: 4, bottom: 8 },
      },
      legend: { display: false },
      tooltip: {
        filter: (item) => item.dataset.outgoing !== undefined,
        callbacks: {
          label: (item) => `${item.dataset.label}: ${item.dataset.outgoing} k outgoing`,
        },
      },
    },
  },
  plugins: [entityLabels],
});
