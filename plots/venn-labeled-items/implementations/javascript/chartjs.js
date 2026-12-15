// anyplot.ai
// venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ITEM = "Item";  // role: item
const CIRCLE_A = "Hyped Online";  // role: circle_a
const CIRCLE_B = "Actually Useful";  // role: circle_b
const CIRCLE_C = "Secretly Beloved";  // role: circle_c

// Data: replace this block with your own records, one object per row
const data = [
  { [ITEM]: "NFTs",          [CIRCLE_A]: true,  [CIRCLE_B]: false, [CIRCLE_C]: false },
  { [ITEM]: "Metaverse",     [CIRCLE_A]: true,  [CIRCLE_B]: false, [CIRCLE_C]: false },
  { [ITEM]: "Spreadsheets",  [CIRCLE_A]: false, [CIRCLE_B]: true,  [CIRCLE_C]: false },
  { [ITEM]: "Google Maps",   [CIRCLE_A]: false, [CIRCLE_B]: true,  [CIRCLE_C]: false },
  { [ITEM]: "RSS Feeds",     [CIRCLE_A]: false, [CIRCLE_B]: false, [CIRCLE_C]: true  },
  { [ITEM]: "Fax Machines",  [CIRCLE_A]: false, [CIRCLE_B]: false, [CIRCLE_C]: true  },
  { [ITEM]: "ChatGPT",       [CIRCLE_A]: true,  [CIRCLE_B]: true,  [CIRCLE_C]: false },
  { [ITEM]: "Slack",         [CIRCLE_A]: true,  [CIRCLE_B]: true,  [CIRCLE_C]: false },
  { [ITEM]: "TikTok",        [CIRCLE_A]: true,  [CIRCLE_B]: false, [CIRCLE_C]: true  },
  { [ITEM]: "Vinyl Records", [CIRCLE_A]: true,  [CIRCLE_B]: false, [CIRCLE_C]: true  },
  { [ITEM]: "Wikipedia",     [CIRCLE_A]: false, [CIRCLE_B]: true,  [CIRCLE_C]: true  },
  { [ITEM]: "Duct Tape",     [CIRCLE_A]: false, [CIRCLE_B]: true,  [CIRCLE_C]: true  },
  { [ITEM]: "The Internet",  [CIRCLE_A]: true,  [CIRCLE_B]: true,  [CIRCLE_C]: true  },
  { [ITEM]: "Coffee",        [CIRCLE_A]: true,  [CIRCLE_B]: true,  [CIRCLE_C]: true  },
];

// Plot: reads only data and the constants above
const circleCols = [CIRCLE_A, CIRCLE_B, CIRCLE_C];
const circleColors = circleCols.map((_, i) => t.palette[i]);

// Group item labels by zone key ("A", "AB", "ABC", ...)
const byZone = {};
for (const d of data) {
  const key = circleCols.map((c, i) => (d[c] ? "ABC"[i] : "")).join("");
  if (key) (byZone[key] = byZone[key] || []).push(d[ITEM]);
}

// Chart units: circle radius 1, the plot area spans [-HALF, HALF] on both axes
const HALF = 1.95;
const D = 0.7;
const centers = [
  { x: -D * Math.cos(Math.PI / 6), y: D * 0.55 },
  { x: D * Math.cos(Math.PI / 6), y: D * 0.55 },
  { x: 0, y: -D * 0.8 },
];
// Label anchors per zone, each chosen with clearance from every circle outline
const anchors = {
  A: { x: -0.96, y: 0.71 },
  B: { x: 0.96, y: 0.71 },
  C: { x: 0, y: -1.02 },
  AB: { x: 0, y: 0.68 },
  AC: { x: -0.56, y: -0.3 },
  BC: { x: 0.56, y: -0.3 },
  ABC: { x: 0, y: 0.18 },
};
const LINE_GAP = 0.18;
const itemPoints = Object.entries(byZone).flatMap(([zone, names]) =>
  names.map((name, k) => ({
    x: anchors[zone].x,
    y: anchors[zone].y + ((names.length - 1) / 2 - k) * LINE_GAP,
    label: name,
  }))
);
// Category names sit outside each circle, on its outer side
const namePoints = [
  { x: -1.25, y: 1.62, label: CIRCLE_A },
  { x: 1.25, y: 1.62, label: CIRCLE_B },
  { x: 0, y: -1.75, label: CIRCLE_C },
];

// Square plot area under a header band, so one unit is the same length on both axes
const size = window.ANYPLOT_SIZE;
const topBand = size.height * 0.12;
const sidePad = (size.width - (size.height - topBand)) / 2;
const unitPx = (size.height - topBand) / (2 * HALF);

const circleDatasets = circleCols.map((name, i) => ({
  label: name,
  data: [centers[i]],
  pointRadius: unitPx,
  pointHoverRadius: unitPx,
  backgroundColor: `color-mix(in srgb, ${circleColors[i]} 21%, transparent)`,
  borderColor: `color-mix(in srgb, ${circleColors[i]} 60%, transparent)`,
  borderWidth: 3,
  clip: false,
}));
const textDatasets = [
  { label: "items", data: itemPoints, ink: () => t.inkSoft, em: 0.1 },
  { label: "names", data: namePoints, ink: (i) => circleColors[i], em: 0.13, bold: true },
].map((ds) => ({ ...ds, pointRadius: 0, pointHoverRadius: 0, showLine: false }));

// Writes each text point's label at the pixel position Chart.js gave the point
const pointLabels = {
  id: "pointLabels",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const px = unitPx;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    chart.data.datasets.forEach((ds, di) => {
      if (!ds.em) return;
      ctx.font = `${ds.bold ? "bold " : ""}${Math.round(ds.em * px)}px Georgia, serif`;
      chart.getDatasetMeta(di).data.forEach((pt, i) => {
        ctx.fillStyle = ds.ink(i);
        ctx.fillText(ds.data[i].label, pt.x, pt.y);
      });
    });
    const titleSize = Math.round(size.width * 0.0215);
    ctx.textBaseline = "top";
    ctx.font = `bold ${titleSize}px Georgia, serif`;
    ctx.fillStyle = t.ink;
    ctx.fillText("Tech Zeitgeist · venn-labeled-items · javascript · chartjs · anyplot.ai", chart.width / 2, size.height * 0.022);
    ctx.font = `italic ${Math.round(titleSize * 0.72)}px Georgia, serif`;
    ctx.fillStyle = t.inkSoft;
    ctx.fillText("Where does it live — hype, utility, or quiet devotion?", chart.width / 2, size.height * 0.022 + titleSize * 1.5);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...circleDatasets, ...textDatasets] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { autoPadding: false, padding: { top: topBand, left: sidePad, right: sidePad, bottom: 0 } },
    plugins: { legend: { display: false }, title: { display: false }, tooltip: { enabled: false } },
    scales: {
      x: { display: false, min: -HALF, max: HALF },
      y: { display: false, min: -HALF, max: HALF },
    },
  },
  plugins: [pointLabels],
});
