// anyplot.ai
// scatter-text: Scatter Plot with Text Labels Instead of Points
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "Semantic Dimension 1 (t-SNE)"; // role: x
const Y = "Semantic Dimension 2 (t-SNE)"; // role: y
const LABEL = "Language"; // role: label
const DOMAIN = "Domain"; // color grouping, not a spec role

// Data: replace this block with your own records, one object per row
// Deterministic t-SNE-style embedding; fixed-seed LCG because the browser has no seeded Math.random().
const clusters = [
  { domain: "Systems & Low-Level", center: [-7, 3], spread: 6, words: ["C", "C++", "Rust", "Go", "Zig", "Ada", "Fortran", "Assembly", "D", "Nim"] },
  { domain: "Scripting & Web", center: [6, 1], spread: 7, words: ["JavaScript", "TypeScript", "Python", "Ruby", "PHP", "Perl", "Lua", "Dart", "Elixir", "Swift"] },
  { domain: "Functional & Data", center: [1, -7], spread: 6, words: ["Haskell", "Scala", "Clojure", "F#", "Erlang", "OCaml", "Julia", "Elm", "Racket", "R"] },
];
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const data = clusters.flatMap((c) =>
  c.words.map((word) => {
    const x = c.center[0] + (rand() - 0.5) * c.spread;
    const y = c.center[1] + (rand() - 0.5) * c.spread;
    return { [DOMAIN]: c.domain, [LABEL]: word, [X]: x, [Y]: y };
  }),
);

// Plot: reads only data and the constants above
const domains = [...new Set(data.map((d) => d[DOMAIN]))];
const datasets = domains.map((domain, i) => ({
  label: domain,
  data: data.filter((d) => d[DOMAIN] === domain).map((d) => ({ x: d[X], y: d[Y], label: d[LABEL] })),
  backgroundColor: t.palette[i],
  borderColor: t.palette[i],
  pointRadius: 0,
  pointHoverRadius: 0,
  pointHitRadius: 14,
}));

// --- Plugin: draw each point as its text label instead of a marker ---------
const textLabelPlugin = {
  id: "textLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    chart.data.datasets.forEach((dataset, datasetIndex) => {
      const meta = chart.getDatasetMeta(datasetIndex);
      meta.data.forEach((point, index) => {
        const { x, y } = point.getProps(["x", "y"], true);
        const label = dataset.data[index].label;
        ctx.save();
        ctx.font = "600 15px sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        // Halo in the page background keeps text legible where labels crowd or cross gridlines.
        ctx.lineWidth = 3;
        ctx.strokeStyle = t.pageBg;
        ctx.strokeText(label, x, y);
        ctx.fillStyle = dataset.backgroundColor;
        ctx.fillText(label, x, y);
        ctx.restore();
      });
    });
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [textLabelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    plugins: {
      title: {
        display: true,
        text: "scatter-text · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 32, weight: "600" },
      },
      legend: {
        position: "top",
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 16, boxHeight: 16 },
      },
      tooltip: {
        callbacks: {
          label: (context) => context.raw.label,
        },
      },
    },
    scales: {
      // Numeric t-SNE coordinates carry no literal meaning, so ticks stay hidden;
      // going fully borderless (no grid, no axis line) avoids the four-sided box
      // a bare grid would draw and keeps focus on the text-label clusters.
      x: {
        title: { display: true, text: X, color: t.ink, font: { size: 16 } },
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        title: { display: true, text: Y, color: t.ink, font: { size: 16 } },
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
