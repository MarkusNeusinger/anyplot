// anyplot.ai
// wordcloud-basic: Basic Word Cloud
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-04

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const muted = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
// Semantic colors: positive = brand green, negative = matte red, neutral = muted
const SENTIMENT_COLOR = { positive: t.palette[0], negative: t.palette[4], neutral: muted };

// Columns: set these to your data's column names
const WORD = "Word"; // role: word
const FREQUENCY = "Frequency"; // role: frequency
const SENTIMENT = "Sentiment"; // role: extra

// Data: term frequencies from a product-review survey, tagged by sentiment
const data = [
  { [WORD]: "reliable", [FREQUENCY]: 142, [SENTIMENT]: "positive" },
  { [WORD]: "expensive", [FREQUENCY]: 118, [SENTIMENT]: "negative" },
  { [WORD]: "intuitive", [FREQUENCY]: 104, [SENTIMENT]: "positive" },
  { [WORD]: "support", [FREQUENCY]: 96, [SENTIMENT]: "neutral" },
  { [WORD]: "battery", [FREQUENCY]: 90, [SENTIMENT]: "neutral" },
  { [WORD]: "sluggish", [FREQUENCY]: 84, [SENTIMENT]: "negative" },
  { [WORD]: "durable", [FREQUENCY]: 79, [SENTIMENT]: "positive" },
  { [WORD]: "shipping", [FREQUENCY]: 74, [SENTIMENT]: "negative" },
  { [WORD]: "design", [FREQUENCY]: 70, [SENTIMENT]: "positive" },
  { [WORD]: "setup", [FREQUENCY]: 66, [SENTIMENT]: "neutral" },
  { [WORD]: "value", [FREQUENCY]: 62, [SENTIMENT]: "positive" },
  { [WORD]: "noisy", [FREQUENCY]: 58, [SENTIMENT]: "negative" },
  { [WORD]: "warranty", [FREQUENCY]: 55, [SENTIMENT]: "neutral" },
  { [WORD]: "lightweight", [FREQUENCY]: 52, [SENTIMENT]: "positive" },
  { [WORD]: "confusing", [FREQUENCY]: 49, [SENTIMENT]: "negative" },
  { [WORD]: "responsive", [FREQUENCY]: 47, [SENTIMENT]: "positive" },
  { [WORD]: "packaging", [FREQUENCY]: 45, [SENTIMENT]: "neutral" },
  { [WORD]: "overpriced", [FREQUENCY]: 43, [SENTIMENT]: "negative" },
  { [WORD]: "sturdy", [FREQUENCY]: 41, [SENTIMENT]: "positive" },
  { [WORD]: "manual", [FREQUENCY]: 39, [SENTIMENT]: "neutral" },
  { [WORD]: "glitchy", [FREQUENCY]: 37, [SENTIMENT]: "negative" },
  { [WORD]: "comfortable", [FREQUENCY]: 35, [SENTIMENT]: "positive" },
  { [WORD]: "delayed", [FREQUENCY]: 33, [SENTIMENT]: "negative" },
  { [WORD]: "helpful", [FREQUENCY]: 32, [SENTIMENT]: "positive" },
  { [WORD]: "compact", [FREQUENCY]: 30, [SENTIMENT]: "positive" },
  { [WORD]: "pricey", [FREQUENCY]: 29, [SENTIMENT]: "negative" },
  { [WORD]: "smooth", [FREQUENCY]: 28, [SENTIMENT]: "positive" },
  { [WORD]: "outdated", [FREQUENCY]: 27, [SENTIMENT]: "negative" },
  { [WORD]: "friendly", [FREQUENCY]: 26, [SENTIMENT]: "positive" },
  { [WORD]: "return", [FREQUENCY]: 25, [SENTIMENT]: "neutral" },
  { [WORD]: "accurate", [FREQUENCY]: 24, [SENTIMENT]: "positive" },
  { [WORD]: "clunky", [FREQUENCY]: 23, [SENTIMENT]: "negative" },
  { [WORD]: "premium", [FREQUENCY]: 22, [SENTIMENT]: "positive" },
  { [WORD]: "delivery", [FREQUENCY]: 21, [SENTIMENT]: "neutral" },
  { [WORD]: "stylish", [FREQUENCY]: 20, [SENTIMENT]: "positive" },
  { [WORD]: "refund", [FREQUENCY]: 19, [SENTIMENT]: "negative" },
  { [WORD]: "efficient", [FREQUENCY]: 18, [SENTIMENT]: "positive" },
  { [WORD]: "instructions", [FREQUENCY]: 17, [SENTIMENT]: "neutral" },
  { [WORD]: "quiet", [FREQUENCY]: 16, [SENTIMENT]: "positive" },
  { [WORD]: "fragile", [FREQUENCY]: 15, [SENTIMENT]: "negative" },
];

// Plot
const fontSize = d3
  .scaleSqrt()
  .domain(d3.extent(data, (d) => d[FREQUENCY]))
  .range([26, 80]);

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Cloud placement (Vogel/Fermat sunflower spiral + rectangle collision) --
const bounds = { xMin: 30, xMax: width - 30, yMin: 96, yMax: height - 76 };
const cx = (bounds.xMin + bounds.xMax) / 2;
const cy = (bounds.yMin + bounds.yMax) / 2;
const halfW = cx - bounds.xMin;
const halfH = cy - bounds.yMin;
const squash = halfH / halfW; // keep the elliptical search inside the rectangular bounds
const pad = 4;
const placedRects = [];

const overlaps = (r) =>
  placedRects.some((p) => !(r.x + r.w < p.x || r.x > p.x + p.w || r.y + r.h < p.y || r.y > p.y + p.h));

const GOLDEN_ANGLE = 2.399963;
const SPIRAL_STEP = 5;

const findSpot = (bw, bh) => {
  const maxRadius = Math.hypot(halfW, halfH) + Math.max(bw, bh);
  const maxSteps = Math.ceil((maxRadius / SPIRAL_STEP) ** 2);
  for (let step = 0; step < maxSteps; step++) {
    const angle = step * GOLDEN_ANGLE;
    const radius = SPIRAL_STEP * Math.sqrt(step);
    const x = cx + radius * Math.cos(angle);
    const y = cy + radius * Math.sin(angle) * squash;
    const rect = { x: x - bw / 2 - pad, y: y - bh / 2 - pad, w: bw + 2 * pad, h: bh + 2 * pad };
    if (rect.x < bounds.xMin || rect.x + rect.w > bounds.xMax) continue;
    if (rect.y < bounds.yMin || rect.y + rect.h > bounds.yMax) continue;
    if (!overlaps(rect)) return { x, y, rect };
  }
  return null;
};

// Largest (most frequent) terms placed first, near the center.
const ranked = [...data].sort((a, b) => b[FREQUENCY] - a[FREQUENCY]);

const cloud = svg.append("g");
const placed = [];
for (const d of ranked) {
  const label = cloud
    .append("text")
    .attr("font-size", `${fontSize(d[FREQUENCY])}px`)
    .attr("font-weight", d[FREQUENCY] >= fontSize.domain()[1] * 0.55 ? 700 : 500)
    .attr("text-anchor", "middle")
    .attr("dominant-baseline", "central")
    .attr("fill", SENTIMENT_COLOR[d[SENTIMENT]] ?? muted)
    .text(d[WORD]);

  const box = label.node().getBBox();
  const spot = findSpot(box.width, box.height);
  if (!spot) {
    label.remove();
    continue;
  }
  label.attr("x", spot.x).attr("y", spot.y);
  placedRects.push(spot.rect);
  placed.push({ label, x: spot.x, y: spot.y });
}

// Stretch the placed word mass outward from its own center so it fills more
// of the reserved bounds, scaling each axis independently and clamping so no
// rect crosses the original bounds. Because every rect scales from the same
// center by a factor >= 1, pairwise gaps only grow, so this never introduces
// a new overlap between previously non-overlapping words.
if (placed.length) {
  const minX = d3.min(placedRects, (r) => r.x);
  const maxX = d3.max(placedRects, (r) => r.x + r.w);
  const minY = d3.min(placedRects, (r) => r.y);
  const maxY = d3.max(placedRects, (r) => r.y + r.h);
  const bcx = (minX + maxX) / 2;
  const bcy = (minY + maxY) / 2;
  const halfBw = (maxX - minX) / 2;
  const halfBh = (maxY - minY) / 2;
  const sx = Math.max(1, Math.min((bounds.xMax - bcx) / halfBw, (bcx - bounds.xMin) / halfBw));
  const sy = Math.max(1, Math.min((bounds.yMax - bcy) / halfBh, (bcy - bounds.yMin) / halfBh));
  for (const p of placed) {
    p.label.attr("x", bcx + (p.x - bcx) * sx).attr("y", bcy + (p.y - bcy) * sy);
  }
}

// --- Title ---------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("wordcloud-basic · javascript · d3 · anyplot.ai");

// --- Legend: sentiment color key ------------------------------------------
const legendItems = [...new Set(data.map((d) => d[SENTIMENT]).filter((k) => k != null))].map((k) => ({
  label: String(k).charAt(0).toUpperCase() + String(k).slice(1),
  color: SENTIMENT_COLOR[k] ?? muted,
}));
const legend = svg
  .append("g")
  .attr("transform", `translate(${width / 2 - 170}, ${height - 34})`);
legendItems.forEach((item, i) => {
  const g = legend.append("g").attr("transform", `translate(${i * 130}, 0)`);
  g.append("rect").attr("width", 14).attr("height", 14).attr("rx", 3).attr("fill", item.color);
  g.append("text")
    .attr("x", 22)
    .attr("y", 11)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(item.label);
});
