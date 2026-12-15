// anyplot.ai
// venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
// Library: chartjs 4.4.7 | JavaScript 22.23.0
// Quality: pending | Created: 2026-06-25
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

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const vennPlugin = {
  id: "vennLabeled",
  afterDraw(chart) {
    const ctx = chart.ctx;
    const W = chart.width;
    const H = chart.height;

    // Background
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, W, H);

    // Layout geometry: equal circles on an equilateral-style triangle
    const cx = W * 0.5;
    const cy = H * 0.515;
    const r = Math.min(W, H) * 0.27;
    const d = r * 0.58;
    const A = { x: cx - d * Math.cos(Math.PI / 6), y: cy - d * 0.55 };
    const B = { x: cx + d * Math.cos(Math.PI / 6), y: cy - d * 0.55 };
    const C = { x: cx, y: cy + d * 0.8 };
    const ctrs = [A, B, C];

    // Semi-transparent fills, then outlines
    for (let i = 0; i < 3; i++) {
      ctx.save();
      ctx.globalAlpha = 0.21;
      ctx.beginPath();
      ctx.arc(ctrs[i].x, ctrs[i].y, r, 0, 2 * Math.PI);
      ctx.fillStyle = circleColors[i];
      ctx.fill();
      ctx.restore();
    }
    for (let i = 0; i < 3; i++) {
      ctx.save();
      ctx.globalAlpha = 0.6;
      ctx.beginPath();
      ctx.arc(ctrs[i].x, ctrs[i].y, r, 0, 2 * Math.PI);
      ctx.strokeStyle = circleColors[i];
      ctx.lineWidth = 3;
      ctx.stroke();
      ctx.restore();
    }

    // Zone anchor points, each inside its region
    const z = {
      A: { x: A.x - r * 0.5, y: A.y - r * 0.2 },
      B: { x: B.x + r * 0.5, y: B.y - r * 0.2 },
      C: { x: cx, y: C.y + r * 0.4 },
      AB: { x: cx, y: cy - d * 1.1 },
      AC: { x: cx - d * 0.75, y: cy + d * 0.3 },
      BC: { x: cx + d * 0.75, y: cy + d * 0.3 },
      ABC: { x: cx, y: cy },
    };

    // Category names outside each circle, on its outer side
    const catFontSize = Math.round(r * 0.13);
    ctx.font = `bold ${catFontSize}px Georgia, serif`;
    ctx.textBaseline = "middle";
    ctx.textAlign = "center";
    const catPos = [
      { x: A.x - r * 0.7, y: A.y - r * 1.0 },
      { x: B.x + r * 0.7, y: B.y - r * 1.0 },
      { x: cx, y: C.y + r * 1.05 },
    ];
    for (let i = 0; i < 3; i++) {
      ctx.fillStyle = circleColors[i];
      ctx.fillText(circleCols[i], catPos[i].x, catPos[i].y);
    }

    // Item labels inside each zone
    const itemFontSize = Math.round(r * 0.095);
    const lineH = itemFontSize * 1.65;
    ctx.font = `${itemFontSize}px Georgia, serif`;
    ctx.fillStyle = t.inkSoft;
    for (const [zone, labels] of Object.entries(byZone)) {
      const base = z[zone];
      if (!base) continue;
      const startY = base.y - ((labels.length - 1) * lineH) / 2;
      labels.forEach((label, i) => ctx.fillText(label, base.x, startY + i * lineH));
    }

    // Title and subtitle
    const titleText = "Tech Zeitgeist · venn-labeled-items · javascript · chartjs · anyplot.ai";
    const titleSize = Math.round(W * 0.0215);
    ctx.font = `bold ${titleSize}px Georgia, serif`;
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "top";
    ctx.fillText(titleText, W / 2, H * 0.022);

    const subtitleSize = Math.round(titleSize * 0.72);
    ctx.font = `italic ${subtitleSize}px Georgia, serif`;
    ctx.fillStyle = t.inkSoft;
    ctx.fillText("Where does it live — hype, utility, or quiet devotion?", W / 2, H * 0.022 + titleSize * 1.5);
  },
};

// Blank scatter chart as the canvas container; the plugin draws the Venn
new Chart(canvas, {
  type: "scatter",
  data: { datasets: [] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 0 },
    plugins: {
      legend: { display: false },
      title: { display: false },
    },
    scales: {
      x: { display: false },
      y: { display: false },
    },
  },
  plugins: [vennPlugin],
});
