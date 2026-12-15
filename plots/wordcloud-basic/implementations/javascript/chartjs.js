// anyplot.ai
// wordcloud-basic: Basic Word Cloud
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

// Chart.js ships no native word-cloud chart type, so the words ride on a core
// scatter chart: one dataset per category, one data point per word, placed by a
// deterministic Archimedean spiral. Each point's pointStyle is the word itself
// (an SVG image sized by frequency), so Chart.js draws the data points, the
// legend keys the categories, and the title is the core title plugin.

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

function layoutWords(area) {
  const ctx = document.createElement("canvas").getContext("2d");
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
    positioned.push({ ...entry, x: found.x, y: found.y, fontSize, weight, width: metrics.width });
  }

  return positioned;
}

// --- Chart ---------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const chart = new Chart(canvas, {
  type: "scatter",
  data: { datasets: categories.map((cat) => ({ label: cat, data: [], backgroundColor: categoryColor[cat], borderColor: categoryColor[cat], clip: false })) },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: AREA_MARGIN, right: AREA_MARGIN, bottom: AREA_MARGIN } },
    plugins: {
      title: {
        display: true,
        text: "wordcloud-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        position: "top",
        align: "start",
        labels: { color: t.ink, font: { size: 15, weight: 600 }, usePointStyle: true, pointStyle: "rect", boxWidth: 14, boxHeight: 14, padding: 26 },
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: { display: false, min: 0, grid: { display: false } },
      y: { display: false, min: 0, reverse: true, grid: { display: false } },
    },
  },
});

// The chart area (CSS px) is known after the first layout; the words are laid
// out inside it, each becomes a data point drawn as its own word image.
const { left, right, top, bottom } = chart.chartArea;
const areaW = right - left;
const areaH = bottom - top;
chart.options.scales.x.max = areaW;
chart.options.scales.y.max = areaH;

const placed = layoutWords({ left: AREA_MARGIN, right: areaW - AREA_MARGIN, top: AREA_MARGIN, bottom: areaH - AREA_MARGIN });
const wordImage = (w) => {
  const img = new Image();
  const h = Math.ceil(w.fontSize * 1.3);
  const wd = Math.ceil(w.width) + 4;
  const svg =
    `<svg xmlns="http://www.w3.org/2000/svg" width="${wd}" height="${h}"><text x="${wd / 2}" y="${h / 2}" ` +
    `text-anchor="middle" dominant-baseline="central" font-family="${FONT_FAMILY.replace(/'/g, "")}" ` +
    `font-size="${w.fontSize}" font-weight="${w.weight}" fill="${categoryColor[w[CATEGORY]]}">${w[WORD]}</text></svg>`;
  img.width = wd;
  img.height = h;
  img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  return img.decode().then(() => img);
};

Promise.all(placed.map(wordImage)).then((images) => {
  categories.forEach((cat, ci) => {
    const idx = placed.map((w, i) => i).filter((i) => placed[i][CATEGORY] === cat);
    const ds = chart.data.datasets[ci];
    ds.data = idx.map((i) => ({ x: placed[i].x, y: placed[i].y, word: placed[i][WORD] }));
    ds.pointStyle = idx.map((i) => images[i]);
  });
  chart.update();
});
