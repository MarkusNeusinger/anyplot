// anyplot.ai
// scatter-text: Scatter Plot with Text Labels Instead of Points
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "Semantic Dimension 1 (t-SNE)"; // role: x
const Y = "Semantic Dimension 2 (t-SNE)"; // role: y
const LABEL = "Word"; // role: label
const DOMAIN = "Topic"; // color grouping, not a spec role

// Data: replace this block with your own records, one object per row
// Deterministic t-SNE-style embedding; fixed-seed LCG because the browser has no seeded Math.random().
const clusters = [
  { domain: "Kitchen", center: [-7, 3], spread: 6, words: ["kettle", "whisk", "ladle", "oven", "sieve", "grater", "teapot", "apron", "spatula", "cutting board"] },
  { domain: "Garden", center: [6, 1], spread: 7, words: ["rake", "hose", "trowel", "hedge", "compost", "seedling", "greenhouse", "wheelbarrow", "sprinkler", "flowerpot"] },
  { domain: "Workshop", center: [1, -7], spread: 6, words: ["hammer", "chisel", "pliers", "sandpaper", "drill", "clamp", "wrench", "sawdust", "toolbox", "screwdriver"] },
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
// Chart.js has no text mark, so each point's pointStyle is its own word, pre-rendered
// at device resolution onto an offscreen canvas and shown as an image at CSS size.
const FONT_PX = 17;
const SCALE = window.devicePixelRatio || 1;
const wordImage = (word, color) => {
  const probe = document.createElement("canvas").getContext("2d");
  const font = `600 ${FONT_PX * SCALE}px sans-serif`;
  probe.font = font;
  const pad = 4 * SCALE;
  const off = document.createElement("canvas");
  off.width = Math.ceil(probe.measureText(word).width + 2 * pad);
  off.height = Math.ceil(FONT_PX * SCALE * 1.5);
  const c = off.getContext("2d");
  c.font = font;
  c.textAlign = "center";
  c.textBaseline = "middle";
  // Halo in the page background keeps text legible where labels crowd.
  c.lineJoin = "round";
  c.lineWidth = 3 * SCALE;
  c.strokeStyle = t.pageBg;
  c.strokeText(word, off.width / 2, off.height / 2);
  c.fillStyle = color;
  c.fillText(word, off.width / 2, off.height / 2);
  const img = document.createElement("img");
  img.src = off.toDataURL();
  img.width = off.width / SCALE;
  img.height = off.height / SCALE;
  return img;
};
const domains = [...new Set(data.map((d) => d[DOMAIN]))];
const datasets = domains.map((domain, i) => {
  const rows = data.filter((d) => d[DOMAIN] === domain);
  return {
    label: domain,
    data: rows.map((d) => ({ x: d[X], y: d[Y], label: d[LABEL] })),
    pointStyle: rows.map((d) => wordImage(d[LABEL], t.palette[i])),
    backgroundColor: t.palette[i],
    borderColor: t.palette[i],
    pointHitRadius: 14,
  };
});

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------------
const chart = new Chart(canvas, {
  type: "scatter",
  data: { datasets },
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
// The images decode asynchronously; the chart redraws once every word is ready.
const images = datasets.flatMap((ds) => ds.pointStyle);
Promise.all(images.map((img) => img.decode())).then(() => chart.update());
