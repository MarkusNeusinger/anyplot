// anyplot.ai
// wordcloud-basic: Basic Word Cloud
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-04
//# anyplot-orientation: landscape

// Chart.js ships no native word-cloud chart type, and the chartjs-chart-wordcloud
// plugin is not installed in this runtime. This snippet reaches core Chart.js
// only: a chart-scoped custom plugin (a first-class, no-import Chart.js API,
// distinct from a chartjs-chart-* package) draws the words directly onto the
// chart's own canvas context inside afterDraw, using a deterministic Archimedean
// spiral for placement — the same placement idea community word-cloud plugins
// use internally, authored here without any external dependency.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const WORD = "Word"; // role: word
const FREQUENCY = "Frequency"; // role: frequency
const CATEGORY = "Theme";

// Data: replace this block with your own records, one object per row
// Term frequencies mined from a customer-feedback corpus, grouped into themes.
const data = [
  { [WORD]: "performance", [FREQUENCY]: 145, [CATEGORY]: "Performance" },
  { [WORD]: "usability", [FREQUENCY]: 96, [CATEGORY]: "Usability" },
  { [WORD]: "support", [FREQUENCY]: 130, [CATEGORY]: "Support" },
  { [WORD]: "pricing", [FREQUENCY]: 121, [CATEGORY]: "Pricing & Billing" },
  { [WORD]: "feature", [FREQUENCY]: 109, [CATEGORY]: "Features" },
  { [WORD]: "speed", [FREQUENCY]: 118, [CATEGORY]: "Performance" },
  { [WORD]: "interface", [FREQUENCY]: 102, [CATEGORY]: "Usability" },
  { [WORD]: "security", [FREQUENCY]: 95, [CATEGORY]: "Features" },
  { [WORD]: "response", [FREQUENCY]: 92, [CATEGORY]: "Support" },
  { [WORD]: "crash", [FREQUENCY]: 88, [CATEGORY]: "Performance" },
  { [WORD]: "integration", [FREQUENCY]: 87, [CATEGORY]: "Features" },
  { [WORD]: "ticket", [FREQUENCY]: 85, [CATEGORY]: "Support" },
  { [WORD]: "navigation", [FREQUENCY]: 84, [CATEGORY]: "Usability" },
  { [WORD]: "subscription", [FREQUENCY]: 79, [CATEGORY]: "Pricing & Billing" },
  { [WORD]: "latency", [FREQUENCY]: 76, [CATEGORY]: "Performance" },
  { [WORD]: "cost", [FREQUENCY]: 74, [CATEGORY]: "Pricing & Billing" },
  { [WORD]: "design", [FREQUENCY]: 73, [CATEGORY]: "Usability" },
  { [WORD]: "reliability", [FREQUENCY]: 71, [CATEGORY]: "Performance" },
  { [WORD]: "billing", [FREQUENCY]: 68, [CATEGORY]: "Pricing & Billing" },
  { [WORD]: "workflow", [FREQUENCY]: 67, [CATEGORY]: "Usability" },
  { [WORD]: "chat", [FREQUENCY]: 66, [CATEGORY]: "Support" },
  { [WORD]: "analytics", [FREQUENCY]: 65, [CATEGORY]: "Features" },
  { [WORD]: "mobile", [FREQUENCY]: 63, [CATEGORY]: "Features" },
  { [WORD]: "documentation", [FREQUENCY]: 61, [CATEGORY]: "Support" },
  { [WORD]: "onboarding", [FREQUENCY]: 58, [CATEGORY]: "Usability" },
  { [WORD]: "plan", [FREQUENCY]: 57, [CATEGORY]: "Pricing & Billing" },
  { [WORD]: "resolution", [FREQUENCY]: 54, [CATEGORY]: "Support" },
  { [WORD]: "uptime", [FREQUENCY]: 54, [CATEGORY]: "Performance" },
  { [WORD]: "dashboard", [FREQUENCY]: 52, [CATEGORY]: "Features" },
  { [WORD]: "search", [FREQUENCY]: 51, [CATEGORY]: "Features" },
  { [WORD]: "accessibility", [FREQUENCY]: 49, [CATEGORY]: "Usability" },
  { [WORD]: "helpdesk", [FREQUENCY]: 47, [CATEGORY]: "Support" },
  { [WORD]: "reporting", [FREQUENCY]: 48, [CATEGORY]: "Features" },
];

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[CATEGORY]))];

const FONT_FAMILY = "'Helvetica Neue', Helvetica, Arial, sans-serif";
const MIN_FONT_PX = 22;
const MAX_FONT_PX = 104;
const MIN_WEIGHT = 500;
const MAX_WEIGHT = 800;
const BOX_PAD = 6;
const AREA_MARGIN = 20;

const words = data.filter((d) => d[WORD] != null && Number.isFinite(d[FREQUENCY]));
const freqs = words.map((d) => d[FREQUENCY]);
const minFreq = Math.min(...freqs);
const maxFreq = Math.max(...freqs);

function scale(freq) {
  // sqrt scale keeps the size spread readable instead of letting the top
  // word dwarf everything else.
  const u = Math.sqrt((freq - minFreq) / (maxFreq - minFreq || 1));
  return {
    fontSize: MIN_FONT_PX + (MAX_FONT_PX - MIN_FONT_PX) * u,
    weight: Math.round(MIN_WEIGHT + (MAX_WEIGHT - MIN_WEIGHT) * u),
  };
}

const categoryColor = Object.fromEntries(categories.map((c, i) => [c, t.palette[i]]));

// Largest-first placement packs the spiral center with the most important
// words and lets smaller ones fill the remaining gaps.
const layoutQueue = words.slice().sort((a, b) => b[FREQUENCY] - a[FREQUENCY]);

function layoutWords(ctx, area) {
  const centerX = (area.left + area.right) / 2;
  const centerY = (area.top + area.bottom) / 2;
  const maxRadius = Math.hypot(area.right - area.left, area.bottom - area.top) / 2;
  const placed = [];
  const positioned = [];

  for (const entry of layoutQueue) {
    const { fontSize, weight } = scale(entry[FREQUENCY]);
    ctx.font = `${weight} ${fontSize}px ${FONT_FAMILY}`;
    const metrics = ctx.measureText(entry[WORD]);
    const boxW = metrics.width + BOX_PAD * 2;
    const boxH = fontSize + BOX_PAD * 2;

    let found = null;
    const angleStep = 0.35;
    const radiusStep = 2.0;
    for (let step = 0, angle = 0, radius = 0; radius < maxRadius; step++, angle += angleStep, radius = radiusStep * angle) {
      // Flatten the spiral vertically so it fills the wide landscape mount
      // instead of drifting into a tall, narrow column.
      const x = centerX + radius * Math.cos(angle);
      const y = centerY + radius * Math.sin(angle) * 0.62;
      const box = { left: x - boxW / 2, right: x + boxW / 2, top: y - boxH / 2, bottom: y + boxH / 2 };
      if (box.left < area.left || box.right > area.right || box.top < area.top || box.bottom > area.bottom) continue;
      const collides = (p) => p.left < box.right && p.right > box.left && p.top < box.bottom && p.bottom > box.top;
      if (!placed.some(collides)) {
        found = { x, y, box };
        break;
      }
    }

    if (!found) continue; // canvas full for this word's size; skip rather than overlap
    placed.push(found.box);
    positioned.push({ ...entry, x: found.x, y: found.y, fontSize, weight });
  }

  return positioned;
}

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Word-cloud draw plugin ---------------------------------------------------
const LEGEND_ROW_H = 44;

const wordCloudPlugin = {
  id: "wordCloud",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();

    // Category legend: colored swatch + label, one row under the title.
    ctx.font = `600 15px ${FONT_FAMILY}`;
    ctx.textBaseline = "middle";
    let lx = chartArea.left + AREA_MARGIN;
    const ly = chartArea.top + LEGEND_ROW_H / 2;
    for (const cat of categories) {
      const swatch = 14;
      ctx.fillStyle = categoryColor[cat];
      ctx.fillRect(lx, ly - swatch / 2, swatch, swatch);
      lx += swatch + 8;
      ctx.fillStyle = t.ink;
      ctx.textAlign = "left";
      ctx.fillText(cat, lx, ly + 1);
      lx += ctx.measureText(cat).width + 26;
    }

    // Word cloud fills the region below the legend row, inset by a margin so
    // words breathe away from the canvas frame instead of crowding the edges.
    const area = {
      left: chartArea.left + AREA_MARGIN,
      right: chartArea.right - AREA_MARGIN,
      top: chartArea.top + LEGEND_ROW_H + AREA_MARGIN,
      bottom: chartArea.bottom - AREA_MARGIN,
    };
    const placedWords = layoutWords(ctx, area);

    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (const w of placedWords) {
      ctx.font = `${w.weight} ${w.fontSize}px ${FONT_FAMILY}`;
      ctx.fillStyle = categoryColor[w[CATEGORY]];
      ctx.fillText(w[WORD], w.x, w.y);
    }

    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: { datasets: [{ data: [] }] },
  plugins: [wordCloudPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "wordcloud-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { display: false, min: 0, max: 1, grid: { display: false } },
      y: { display: false, min: 0, max: 1, grid: { display: false } },
    },
  },
});
