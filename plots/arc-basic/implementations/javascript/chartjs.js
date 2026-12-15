// anyplot.ai
// arc-basic: Basic Arc Diagram
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const WEIGHT = "weight"; // role: weights

// Data: dialogue exchanges between characters in a novel, one row per connection
const data = [
  { [SOURCE]: "Elena", [TARGET]: "Marcus", [WEIGHT]: 9 },
  { [SOURCE]: "Elena", [TARGET]: "Ines", [WEIGHT]: 4 },
  { [SOURCE]: "Marcus", [TARGET]: "Ines", [WEIGHT]: 6 },
  { [SOURCE]: "Marcus", [TARGET]: "Devon", [WEIGHT]: 3 },
  { [SOURCE]: "Ines", [TARGET]: "Devon", [WEIGHT]: 5 },
  { [SOURCE]: "Ines", [TARGET]: "Priya", [WEIGHT]: 2 },
  { [SOURCE]: "Devon", [TARGET]: "Priya", [WEIGHT]: 7 },
  { [SOURCE]: "Devon", [TARGET]: "Callum", [WEIGHT]: 2 },
  { [SOURCE]: "Priya", [TARGET]: "Callum", [WEIGHT]: 8 },
  { [SOURCE]: "Priya", [TARGET]: "Sara", [WEIGHT]: 3 },
  { [SOURCE]: "Callum", [TARGET]: "Sara", [WEIGHT]: 4 },
  { [SOURCE]: "Callum", [TARGET]: "Tobias", [WEIGHT]: 2 },
  { [SOURCE]: "Sara", [TARGET]: "Tobias", [WEIGHT]: 6 },
  { [SOURCE]: "Sara", [TARGET]: "Naomi", [WEIGHT]: 3 },
  { [SOURCE]: "Tobias", [TARGET]: "Naomi", [WEIGHT]: 5 },
  { [SOURCE]: "Tobias", [TARGET]: "Aiden", [WEIGHT]: 2 },
  { [SOURCE]: "Naomi", [TARGET]: "Aiden", [WEIGHT]: 4 },
  { [SOURCE]: "Naomi", [TARGET]: "Ruth", [WEIGHT]: 3 },
  { [SOURCE]: "Aiden", [TARGET]: "Ruth", [WEIGHT]: 7 },
  { [SOURCE]: "Aiden", [TARGET]: "Felix", [WEIGHT]: 2 },
  { [SOURCE]: "Ruth", [TARGET]: "Felix", [WEIGHT]: 5 },
  { [SOURCE]: "Ruth", [TARGET]: "Lena", [WEIGHT]: 3 },
  { [SOURCE]: "Felix", [TARGET]: "Lena", [WEIGHT]: 6 },
  { [SOURCE]: "Felix", [TARGET]: "Omar", [WEIGHT]: 2 },
  { [SOURCE]: "Lena", [TARGET]: "Omar", [WEIGHT]: 8 },
  { [SOURCE]: "Elena", [TARGET]: "Sara", [WEIGHT]: 3 },
  { [SOURCE]: "Marcus", [TARGET]: "Naomi", [WEIGHT]: 2 },
  { [SOURCE]: "Devon", [TARGET]: "Ruth", [WEIGHT]: 2 },
  { [SOURCE]: "Callum", [TARGET]: "Lena", [WEIGHT]: 3 },
  { [SOURCE]: "Ines", [TARGET]: "Omar", [WEIGHT]: 2 },
];

// Plot: reads only data and the constants above
// Nodes sit on the line in the order they first appear in the data
const linked = data.filter((d) => d[SOURCE] != null && d[TARGET] != null);
const nodes = [...new Set(linked.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const edges = linked.map((d) => ({
  a: nodes.indexOf(d[SOURCE]),
  b: nodes.indexOf(d[TARGET]),
  weight: d[WEIGHT],
}));

const weights = edges.map((e) => e.weight).filter((w) => Number.isFinite(w));
const maxWeight = Math.max(...weights);
const maxSpan = Math.max(1, ...edges.map((e) => Math.abs(e.a - e.b)));

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Custom plugin: draws the arcs between nodes
const arcDiagramPlugin = {
  id: "arcDiagram",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const baselineY = scales.y.getPixelForValue(0);
    const maxAvailable = baselineY - chartArea.top - 24;

    ctx.save();
    edges.forEach(({ a, b, weight }) => {
      const x1 = scales.x.getPixelForValue(a);
      const x2 = scales.x.getPixelForValue(b);
      const height = (Math.abs(a - b) / maxSpan) * maxAvailable;
      // A quadratic Bezier's apex sits halfway to the control point, so the
      // control point overshoots the desired peak by 2x.
      const norm = Number.isFinite(weight) ? weight / maxWeight : 0;

      ctx.beginPath();
      ctx.moveTo(x1, baselineY);
      ctx.quadraticCurveTo((x1 + x2) / 2, baselineY - height * 2, x2, baselineY);
      ctx.lineWidth = 2.0 + norm * 4.0;
      ctx.strokeStyle = rampAt(t.seqMarks, norm);
      ctx.globalAlpha = 0.45 + norm * 0.3;
      ctx.stroke();
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Characters",
        data: nodes.map((_, i) => ({ x: i, y: 0 })),
        backgroundColor: t.palette[0],
        borderColor: t.ink,
        borderWidth: 2,
        pointRadius: 10,
        pointHoverRadius: 10,
        order: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { top: 40, bottom: 10, left: 20, right: 20 },
    },
    plugins: {
      title: {
        display: true,
        text: "arc-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 24 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.6,
        max: nodes.length - 0.4,
        offset: false,
        grid: { display: false },
        border: { display: false },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 1,
          autoSkip: false,
          maxRotation: 45,
          minRotation: 45,
          callback: (value) => nodes[value] ?? "",
        },
      },
      y: {
        type: "linear",
        min: -0.08,
        max: 1,
        display: false,
      },
    },
  },
  plugins: [arcDiagramPlugin],
});
