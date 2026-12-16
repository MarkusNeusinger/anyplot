// anyplot.ai
// chord-basic: Basic Chord Diagram
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17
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
// doughnut arcs and the ribbon slots tile the same angular budget.
const rowSum = flow.map((row) => row.reduce((a, b) => a + b, 0));

// Each entity keeps a distinct Imprint colour (brand green leads at slot 0).
const entityColors = labels.map((_, i) => t.palette[i] ?? t.palette[i % t.palette.length]);

// Theme-adaptive chrome
const PAGE_BG = t.pageBg;
const INK = t.ink;

const hexToRgba = (hex, alpha) => {
  const h = hex.replace("#", "");
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

// Chart.js has no native chord type, but its core plugin API exposes the live
// canvas + the doughnut's computed arc geometry. We anchor each flow ribbon to
// the inner edge of the ring and bow it through the centre — ribbon end-width
// is proportional to the flow value, drawn largest-first so thin flows stay on
// top. Entity names are written outside the ring at each arc's midpoint.
const chordRibbons = {
  id: "chordRibbons",
  afterDatasetsDraw(chart) {
    const arcs = chart.getDatasetMeta(0).data;
    if (!arcs.length) return;

    const { x: cx, y: cy } = arcs[0].getProps(["x", "y"], true);
    const { innerRadius: innerR, outerRadius: outerR } = arcs[0].getProps(["innerRadius", "outerRadius"], true);
    const n = labels.length;

    // Angular interval [a0, a1] of every ordered slot (i -> j) inside arc i.
    const slot = arcs.map((arc, i) => {
      const { startAngle, endAngle } = arc.getProps(["startAngle", "endAngle"], true);
      const span = endAngle - startAngle;
      let acc = 0;
      return flow[i].map((w) => {
        const a0 = startAngle + (acc / rowSum[i]) * span;
        acc += w;
        const a1 = startAngle + (acc / rowSum[i]) * span;
        return [a0, a1];
      });
    });

    const pointAt = (angle, r) => [cx + r * Math.cos(angle), cy + r * Math.sin(angle)];

    // One ribbon per unordered pair, ordered by combined flow (big first).
    const pairs = [];
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        if (flow[i][j] + flow[j][i] === 0) continue;
        pairs.push([i, j, flow[i][j] + flow[j][i]]);
      }
    }
    pairs.sort((a, b) => b[2] - a[2]);

    const ctx = chart.ctx;
    ctx.save();
    ctx.lineJoin = "round";
    for (const [i, j] of pairs) {
      const [si0, si1] = slot[i][j]; // end resting on entity i
      const [sj0, sj1] = slot[j][i]; // end resting on entity j
      const [xi, yi] = pointAt(si0, innerR);

      ctx.beginPath();
      ctx.moveTo(xi, yi);
      ctx.arc(cx, cy, innerR, si0, si1);            // ride entity i's ring
      const [xj, yj] = pointAt(sj0, innerR);
      ctx.quadraticCurveTo(cx, cy, xj, yj);         // bow through the centre
      ctx.arc(cx, cy, innerR, sj0, sj1);            // ride entity j's ring
      ctx.quadraticCurveTo(cx, cy, xi, yi);         // bow back
      ctx.closePath();

      // Colour by the dominant direction's entity for a readable hierarchy.
      const dominant = flow[i][j] >= flow[j][i] ? i : j;
      ctx.fillStyle = hexToRgba(entityColors[dominant], 0.6);
      ctx.fill();
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = hexToRgba(entityColors[dominant], 0.9);
      ctx.stroke();
    }

    // Entity names just outside the ring, anchored away from the circle.
    ctx.fillStyle = INK;
    ctx.font = "600 20px sans-serif";
    arcs.forEach((arc, i) => {
      const { startAngle, endAngle } = arc.getProps(["startAngle", "endAngle"], true);
      const mid = (startAngle + endAngle) / 2;
      const [lx, ly] = pointAt(mid, outerR + 14);
      const c = Math.cos(mid);
      const s = Math.sin(mid);
      ctx.textAlign = c > 0.25 ? "left" : c < -0.25 ? "right" : "center";
      ctx.textBaseline = s > 0.6 ? "top" : s < -0.6 ? "bottom" : "middle";
      ctx.fillText(labels[i], lx, ly);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Doughnut ring of entities + chord ribbon plugin
new Chart(canvas, {
  type: "doughnut",
  data: {
    labels,
    datasets: [
      {
        label: "Total outgoing migration",
        data: rowSum,
        backgroundColor: entityColors,
        borderColor: PAGE_BG,
        borderWidth: 3,
        hoverOffset: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    cutout: "84%",
    layout: { padding: { left: 120, right: 120, top: 40, bottom: 44 } },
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
        callbacks: {
          label: (item) => `${item.label}: ${item.parsed} k outgoing`,
        },
      },
    },
  },
  plugins: [chordRibbons],
});
