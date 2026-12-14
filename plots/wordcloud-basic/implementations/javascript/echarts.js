// anyplot.ai
// wordcloud-basic: Basic Word Cloud
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;
const FONT_FAMILY =
  '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

// Columns: set these to your data's column names
const WORD = "Term";  // role: word
const FREQUENCY = "Mentions";  // role: frequency

// Data: term frequencies from a product-feedback survey; replace with your own records
const data = [
  { [WORD]: "performance", [FREQUENCY]: 132 },
  { [WORD]: "reliability", [FREQUENCY]: 118 },
  { [WORD]: "support", [FREQUENCY]: 104 },
  { [WORD]: "usability", [FREQUENCY]: 96 },
  { [WORD]: "pricing", [FREQUENCY]: 89 },
  { [WORD]: "integration", [FREQUENCY]: 82 },
  { [WORD]: "security", [FREQUENCY]: 76 },
  { [WORD]: "documentation", [FREQUENCY]: 71 },
  { [WORD]: "dashboard", [FREQUENCY]: 66 },
  { [WORD]: "onboarding", [FREQUENCY]: 61 },
  { [WORD]: "scalability", [FREQUENCY]: 57 },
  { [WORD]: "customization", [FREQUENCY]: 53 },
  { [WORD]: "analytics", [FREQUENCY]: 49 },
  { [WORD]: "automation", [FREQUENCY]: 46 },
  { [WORD]: "mobile", [FREQUENCY]: 43 },
  { [WORD]: "api", [FREQUENCY]: 40 },
  { [WORD]: "backup", [FREQUENCY]: 37 },
  { [WORD]: "collaboration", [FREQUENCY]: 35 },
  { [WORD]: "reporting", [FREQUENCY]: 33 },
  { [WORD]: "workflow", [FREQUENCY]: 31 },
  { [WORD]: "notifications", [FREQUENCY]: 29 },
  { [WORD]: "templates", [FREQUENCY]: 27 },
  { [WORD]: "permissions", [FREQUENCY]: 25 },
  { [WORD]: "search", [FREQUENCY]: 24 },
  { [WORD]: "accessibility", [FREQUENCY]: 22 },
  { [WORD]: "localization", [FREQUENCY]: 21 },
  { [WORD]: "compliance", [FREQUENCY]: 19 },
  { [WORD]: "encryption", [FREQUENCY]: 18 },
  { [WORD]: "latency", [FREQUENCY]: 17 },
  { [WORD]: "uptime", [FREQUENCY]: 16 },
  { [WORD]: "throughput", [FREQUENCY]: 15 },
  { [WORD]: "caching", [FREQUENCY]: 14 },
  { [WORD]: "widgets", [FREQUENCY]: 13 },
  { [WORD]: "plugins", [FREQUENCY]: 12 },
  { [WORD]: "shortcuts", [FREQUENCY]: 11 },
  { [WORD]: "export", [FREQUENCY]: 10 },
  { [WORD]: "import", [FREQUENCY]: 9 },
  { [WORD]: "sync", [FREQUENCY]: 8 },
];

// Plot: reads only data and the constants above
const FONT_MIN = 26;
const FONT_MAX = 100;
const PAD = 5; // breathing room between word boxes
const freqs = data.map((d) => d[FREQUENCY]);
const freqMin = Math.min(...freqs);
const freqMax = Math.max(...freqs);

const measureCtx = document.createElement("canvas").getContext("2d");

// Cube-root curve compresses the spread so rare words stay readable
function fontSizeFor(freq) {
  const ratio = freqMax > freqMin ? Math.cbrt((freq - freqMin) / (freqMax - freqMin)) : 1;
  return Math.round(FONT_MIN + (FONT_MAX - FONT_MIN) * ratio);
}

function measureWord(word, fontSize, weight) {
  measureCtx.font = `${weight} ${fontSize}px ${FONT_FAMILY}`;
  const m = measureCtx.measureText(word);
  const ascent = m.actualBoundingBoxAscent || fontSize * 0.8;
  const descent = m.actualBoundingBoxDescent || fontSize * 0.25;
  return { width: m.width, height: ascent + descent };
}

function boxesOverlap(a, b, pad) {
  return !(a.x1 + pad < b.x0 || b.x1 + pad < a.x0 || a.y1 + pad < b.y0 || b.y1 + pad < a.y0);
}

// Archimedean spiral layout: try the center, then spiral outward until the
// word's box clears every placed word and stays inside the cloud area.
function placeWords(words, area) {
  const placed = [];
  const cx = area.x0 + area.w / 2;
  const cy = area.y0 + area.h / 2;
  const STEPS_PER_RING = 48;
  const ANGLE_STEP = (2 * Math.PI) / STEPS_PER_RING;
  const RING_STEP = 6;
  const MAX_ATTEMPTS = 20000;
  for (const w of words) {
    let box = null;
    for (let attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
      const angle = attempt * ANGLE_STEP;
      const radius = RING_STEP * Math.floor(attempt / STEPS_PER_RING);
      const px = cx + radius * Math.cos(angle) - w.width / 2;
      const py = cy + radius * Math.sin(angle) - w.height / 2;
      const candidate = { x0: px, y0: py, x1: px + w.width, y1: py + w.height };
      const inBounds =
        candidate.x0 >= area.x0 &&
        candidate.y0 >= area.y0 &&
        candidate.x1 <= area.x0 + area.w &&
        candidate.y1 <= area.y0 + area.h;
      box = candidate;
      if (inBounds && !placed.some((p) => boxesOverlap(candidate, p, PAD))) break;
    }
    placed.push({ ...box, word: w });
  }
  return placed;
}

const cloudArea = { x0: 50, y0: 115, w: size.width - 100, h: size.height - 150 };
const sized = [...data]
  .sort((a, b) => b[FREQUENCY] - a[FREQUENCY])
  .map((d, rank) => {
    const fontSize = fontSizeFor(d[FREQUENCY]);
    const weight = rank < 6 ? 700 : 500;
    return { text: d[WORD], rank, fontSize, weight, ...measureWord(d[WORD], fontSize, weight) };
  });
const placed = placeWords(sized, cloudArea);

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "wordcloud-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  series: [
    {
      type: "custom",
      coordinateSystem: "none",
      data: placed,
      renderItem: (params, api) => {
        const p = placed[params.dataIndex];
        return {
          type: "text",
          x: p.x0,
          y: p.y0,
          style: {
            text: p.word.text,
            fontSize: p.word.fontSize,
            fontWeight: p.word.weight,
            fontFamily: FONT_FAMILY,
            fill: t.palette[p.word.rank % t.palette.length],
          },
        };
      },
    },
  ],
});
chart.on("finished", () => {
  window.__anyplotReady = true;
});
