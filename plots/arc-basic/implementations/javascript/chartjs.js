// anyplot.ai
// arc-basic: Basic Arc Diagram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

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

// The same ramp color with an alpha, as a CSS color
const withAlpha = (hex, alpha) => {
  const ch = (k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
  return `rgba(${ch(0)}, ${ch(1)}, ${ch(2)}, ${alpha})`;
};
const arcStyle = (weight) => {
  const norm = Number.isFinite(weight) ? weight / maxWeight : 0;
  return { color: withAlpha(rampAt(t.seqMarks, norm), 0.45 + norm * 0.3), width: 2.0 + norm * 4.0 };
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// One line dataset per arc: a parabola over the span of its two nodes, whose apex height
// grows with the distance between them
const arcDatasets = edges.map(({ a, b, weight }) => {
  const height = (Math.abs(a - b) / maxSpan) * 0.9;
  const { color, width } = arcStyle(weight);
  return {
    type: "line",
    label: `${nodes[a]} – ${nodes[b]}`,
    data: Array.from({ length: 41 }, (_, i) => {
      const s = i / 40;
      return { x: a + (b - a) * s, y: 4 * height * s * (1 - s) };
    }),
    borderColor: color,
    borderWidth: width,
    pointRadius: 0,
    showLine: true,
    fill: false,
    tension: 0,
    order: 1,
  };
});

// Legend key for the weight encoding: three sample strokes with no points of their own
const keyWeights = [Math.min(...weights), Math.round((Math.min(...weights) + maxWeight) / 2), maxWeight];
const keyDatasets = keyWeights.map((w) => {
  const { color, width } = arcStyle(w);
  return { type: "line", label: `${w} exchanges`, data: [], borderColor: color, borderWidth: width, pointStyle: "line", isKey: true };
});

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
      ...arcDatasets,
      ...keyDatasets,
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { top: 10, bottom: 10, left: 20, right: 20 },
    },
    plugins: {
      title: {
        display: true,
        text: "arc-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 24 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          pointStyleWidth: 40,
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].isKey,
        },
        title: { display: true, text: "Dialogue exchanges", color: t.ink, font: { size: 16 } },
      },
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
});
