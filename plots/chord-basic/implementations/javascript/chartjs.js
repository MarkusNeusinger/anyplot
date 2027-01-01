// anyplot.ai
// chord-basic: Basic Chord Diagram
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-16
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Origin";  // role: source
const TARGET = "Destination";  // role: target
const VALUE = "Bike trips (thousand/year)";  // role: value

// Data: bike trips between 6 city districts, one directed flow per row
const data = [
  { [SOURCE]: "Harbor", [TARGET]: "Old Town", [VALUE]: 35 },
  { [SOURCE]: "Harbor", [TARGET]: "Campus", [VALUE]: 92 },
  { [SOURCE]: "Harbor", [TARGET]: "Station", [VALUE]: 58 },
  { [SOURCE]: "Harbor", [TARGET]: "Market", [VALUE]: 11 },
  { [SOURCE]: "Harbor", [TARGET]: "Parkside", [VALUE]: 8 },
  { [SOURCE]: "Old Town", [TARGET]: "Harbor", [VALUE]: 21 },
  { [SOURCE]: "Old Town", [TARGET]: "Campus", [VALUE]: 124 },
  { [SOURCE]: "Old Town", [TARGET]: "Station", [VALUE]: 138 },
  { [SOURCE]: "Old Town", [TARGET]: "Market", [VALUE]: 16 },
  { [SOURCE]: "Old Town", [TARGET]: "Parkside", [VALUE]: 46 },
  { [SOURCE]: "Campus", [TARGET]: "Harbor", [VALUE]: 27 },
  { [SOURCE]: "Campus", [TARGET]: "Old Town", [VALUE]: 54 },
  { [SOURCE]: "Campus", [TARGET]: "Station", [VALUE]: 96 },
  { [SOURCE]: "Campus", [TARGET]: "Market", [VALUE]: 31 },
  { [SOURCE]: "Campus", [TARGET]: "Parkside", [VALUE]: 34 },
  { [SOURCE]: "Station", [TARGET]: "Harbor", [VALUE]: 13 },
  { [SOURCE]: "Station", [TARGET]: "Old Town", [VALUE]: 41 },
  { [SOURCE]: "Station", [TARGET]: "Campus", [VALUE]: 72 },
  { [SOURCE]: "Station", [TARGET]: "Market", [VALUE]: 52 },
  { [SOURCE]: "Station", [TARGET]: "Parkside", [VALUE]: 11 },
  { [SOURCE]: "Market", [TARGET]: "Harbor", [VALUE]: 9 },
  { [SOURCE]: "Market", [TARGET]: "Old Town", [VALUE]: 17 },
  { [SOURCE]: "Market", [TARGET]: "Campus", [VALUE]: 66 },
  { [SOURCE]: "Market", [TARGET]: "Station", [VALUE]: 84 },
  { [SOURCE]: "Market", [TARGET]: "Parkside", [VALUE]: 6 },
  { [SOURCE]: "Parkside", [TARGET]: "Harbor", [VALUE]: 4 },
  { [SOURCE]: "Parkside", [TARGET]: "Old Town", [VALUE]: 29 },
  { [SOURCE]: "Parkside", [TARGET]: "Campus", [VALUE]: 23 },
  { [SOURCE]: "Parkside", [TARGET]: "Station", [VALUE]: 15 },
  { [SOURCE]: "Parkside", [TARGET]: "Market", [VALUE]: 5 },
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
    tipLines: (dominant === i ? [[i, j], [j, i]] : [[j, i], [i, j]]).map(
      ([a, b]) => `${labels[a]} → ${labels[b]}: ${flow[a][b]} k`
    ),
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

// The polygons' points have no size, so hover finds the shape under the pointer
// by its outline. Chart.js draws the first dataset last, so the first hit in
// dataset order is the shape on top.
const insidePolygon = (pt, poly) => {
  let inside = false;
  for (let a = 0, b = poly.length - 1; a < poly.length; b = a++) {
    const crosses = poly[a].y > pt.y !== poly[b].y > pt.y;
    if (crosses && pt.x < ((poly[b].x - poly[a].x) * (pt.y - poly[a].y)) / (poly[b].y - poly[a].y) + poly[a].x) {
      inside = !inside;
    }
  }
  return inside;
};

Chart.Interaction.modes.outline = (chart, e) => {
  const pt = { x: chart.scales.x.getValueForPixel(e.x), y: chart.scales.y.getValueForPixel(e.y) };
  const hit = chart.data.datasets.findIndex((ds) => insidePolygon(pt, ds.data));
  return hit < 0 ? [] : [{ element: chart.getDatasetMeta(hit).data[0], datasetIndex: hit, index: 0 }];
};
Chart.Tooltip.positioners.pointer = (items, eventPosition) => eventPosition;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...ribbonDatasets, ...ringDatasets] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "outline", intersect: false },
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
        position: "pointer",
        callbacks: {
          title: () => "",
          label: (item) =>
            item.dataset.outgoing !== undefined
              ? `${item.dataset.label}: ${item.dataset.outgoing} k outgoing`
              : item.dataset.tipLines,
        },
      },
    },
  },
  plugins: [entityLabels],
});
