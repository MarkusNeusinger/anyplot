// anyplot.ai
// stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const MONO = '"DejaVu Sans Mono", "Liberation Mono", Menlo, Consolas, monospace';

// Columns: set these to your data's column names
const INTENSITY = "Energy use intensity (kWh/m² per year)"; // role: value

// Data: replace this block with your own records, one object per row
// Annual heating and electricity use of 50 school buildings, per square metre of floor area
const data = [
  104.4, 88.1, 131.6, 72.3, 96.2, 117.4, 58.4, 101.3, 92.0, 124.9,
  83.6, 109.3, 66.1, 113.9, 98.4, 139.8, 77.2, 105.0, 94.8, 86.7,
  121.7, 102.6, 163.8, 79.5, 108.8, 91.4, 116.0, 74.9, 99.1, 128.2,
  84.2, 111.5, 95.5, 147.3, 69.8, 106.7, 88.9, 133.0, 81.0, 118.3,
  97.9, 103.2, 142.5, 93.3, 112.2, 126.5, 107.1, 114.6, 136.4, 123.1,
].map((v) => ({ [INTENSITY]: v }));

// Plot: reads only data and the constants above
const values = data.map((d) => d[INTENSITY]).filter(Number.isFinite);
const [lo, hi] = [Math.min(...values), Math.max(...values)];
// Leaf unit: the power of ten that keeps the display at no more than about 25 stems
const leafUnit = 10 ** Math.ceil(Math.log10((hi - lo || Math.abs(hi) || 1) / 250));
const decimals = Math.max(0, -Math.round(Math.log10(leafUnit)));

// Round each value to the leaf unit, then split it into stem and leaf
const split = values
  .map((v) => Math.round(v / leafUnit))
  .sort((a, b) => a - b)
  .map((n) => ({ stem: Math.floor(n / 10), leaf: n - Math.floor(n / 10) * 10 }));
const [minStem, maxStem] = [split[0].stem, split[split.length - 1].stem];
const stems = Array.from({ length: maxStem - minStem + 1 }, (_, i) => minStem + i);
const rows = stems.map((s) => split.filter((p) => p.stem === s).map((p) => p.leaf));
const maxLeaves = Math.max(...rows.map((r) => r.length));

// Leaves sit at x = 1, 2, 3 … beside their stem; the x range centres the display
const rowHeight = 720 / stems.length;
const digitSize = Math.min(46, rowHeight * 0.72);
const units = Math.max(maxLeaves + 8, 1480 / (digitSize * 0.9));
const xMin = -(units - maxLeaves) / 2 - 1;
const points = rows.flatMap((leaves, r) =>
  leaves.map((leaf, k) => ({ x: k + 1, y: stems[r], leaf, value: (stems[r] * 10 + leaf) * leafUnit })),
);

// Each leaf digit is drawn as a point style: an image of the digit, rendered at twice its size for the 2× page
const glyphs = Array.from({ length: 10 }, (_, digit) => {
  const w = Math.ceil(digitSize * 0.7);
  const h = Math.ceil(digitSize * 1.1);
  const c = document.createElement("canvas");
  [c.width, c.height] = [w * 2, h * 2];
  const ctx = c.getContext("2d");
  ctx.font = `600 ${digitSize * 2}px ${MONO}`;
  ctx.fillStyle = t.palette[0];
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(String(digit), w, h * 1.04);
  const img = new Image(w, h);
  img.src = c.toDataURL();
  return img;
});

const keyRow = rows.findIndex((r) => r.length > 0);
const keyStem = stems[keyRow];
const keyLeaf = rows[keyRow][0];
const keyText = `Key: ${keyStem} | ${keyLeaf} = ${((keyStem * 10 + keyLeaf) * leafUnit).toFixed(decimals)}`;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: INTENSITY,
        data: points,
        pointStyle: (c) => glyphs[c.raw.leaf],
        pointRadius: digitSize * 0.45,
        pointHoverRadius: digitSize * 0.45,
      },
      {
        type: "line",
        label: "divider",
        data: [
          { x: 0, y: minStem - 0.5 },
          { x: 0, y: maxStem + 0.5 },
        ],
        borderColor: t.ink,
        borderWidth: 3,
        pointRadius: 0,
        pointHoverRadius: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, bottom: 30, left: 40, right: 40 } },
    plugins: {
      title: {
        display: true,
        text: "stem-leaf-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 16, bottom: 6 },
      },
      subtitle: {
        display: true,
        text: `${INTENSITY}   ·   ${keyText}`,
        color: t.inkSoft,
        font: { size: 18 },
        padding: { bottom: 18 },
      },
      legend: { display: false },
      tooltip: {
        filter: (c) => c.datasetIndex === 0,
        callbacks: {
          title: () => INTENSITY,
          label: (c) => `${c.raw.y} | ${c.raw.leaf}  →  ${c.raw.value.toFixed(decimals)}`,
        },
      },
    },
    scales: {
      x: { type: "linear", display: false, min: xMin, max: xMin + units },
      y: {
        type: "linear",
        // Stems stand just left of the dividing line at x = 0
        position: { x: -0.4 },
        reverse: true,
        min: minStem - 0.5,
        max: maxStem + 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = stems.map((s) => ({ value: s }));
        },
        ticks: {
          color: t.ink,
          font: { family: MONO, size: digitSize, weight: "600" },
          callback: (v) => String(v),
        },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});

// The digit images decode asynchronously: draw again once they are ready, then signal the harness
Promise.all(glyphs.map((img) => img.decode())).then(() => {
  chart.update();
  window.__anyplotReady = true;
});
