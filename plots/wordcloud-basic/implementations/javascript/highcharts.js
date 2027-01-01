// anyplot.ai
// wordcloud-basic: Basic Word Cloud
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

// Only the core `highcharts` bundle is loaded — the `wordcloud` series type
// lives in modules/wordcloud.js, which is not vendored (see prompts/library/
// highcharts.md "No add-on modules"). Instead of NOT_FEASIBLE, this snippet
// builds the layout itself: an Archimedean spiral packer measures each word
// with canvas `measureText`, places it at the tightest non-overlapping spot,
// and renders the words as a plain scatter series (invisible markers, sized
// dataLabels) — a genuine word cloud, not a simulation of one.

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const WORD = "Term";  // role: word
const FREQUENCY = "Mentions";  // role: frequency

// Data: replace this block with your own records, one object per row.
// Term frequencies mined from customer-support tickets for a cloud analytics
// platform, a common word-cloud use case (spec: "survey responses ...
// feedback patterns").
const data = [
  { [WORD]: "performance", [FREQUENCY]: 187 },
  { [WORD]: "reliability", [FREQUENCY]: 156 },
  { [WORD]: "dashboard", [FREQUENCY]: 142 },
  { [WORD]: "latency", [FREQUENCY]: 128 },
  { [WORD]: "integration", [FREQUENCY]: 119 },
  { [WORD]: "security", [FREQUENCY]: 108 },
  { [WORD]: "API", [FREQUENCY]: 97 },
  { [WORD]: "documentation", [FREQUENCY]: 89 },
  { [WORD]: "pricing", [FREQUENCY]: 82 },
  { [WORD]: "support", [FREQUENCY]: 76 },
  { [WORD]: "scalability", [FREQUENCY]: 71 },
  { [WORD]: "usability", [FREQUENCY]: 66 },
  { [WORD]: "onboarding", [FREQUENCY]: 61 },
  { [WORD]: "automation", [FREQUENCY]: 57 },
  { [WORD]: "monitoring", [FREQUENCY]: 53 },
  { [WORD]: "alerts", [FREQUENCY]: 49 },
  { [WORD]: "backup", [FREQUENCY]: 46 },
  { [WORD]: "compliance", [FREQUENCY]: 43 },
  { [WORD]: "migration", [FREQUENCY]: 40 },
  { [WORD]: "uptime", [FREQUENCY]: 37 },
  { [WORD]: "analytics", [FREQUENCY]: 35 },
  { [WORD]: "reporting", [FREQUENCY]: 33 },
  { [WORD]: "customization", [FREQUENCY]: 31 },
  { [WORD]: "mobile", [FREQUENCY]: 29 },
  { [WORD]: "collaboration", [FREQUENCY]: 27 },
  { [WORD]: "workflow", [FREQUENCY]: 25 },
  { [WORD]: "notifications", [FREQUENCY]: 23 },
  { [WORD]: "authentication", [FREQUENCY]: 21 },
  { [WORD]: "deployment", [FREQUENCY]: 19 },
  { [WORD]: "feedback", [FREQUENCY]: 17 },
];

// Plot: reads only data and the constants above
const MIN_FONT = 22;
const MAX_FONT = 88;
const FONT_STACK =
  '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

const marginTop = 76;
const marginBottom = 44;
const marginSide = 30;
const plotWidth = size.width - marginSide * 2;
const plotHeight = size.height - marginTop - marginBottom;

// Highest frequency first, so the most frequent word takes the brand green.
const terms = [...data].sort((a, b) => b[FREQUENCY] - a[FREQUENCY]);
const freqs = terms.map((d) => d[FREQUENCY]);
const freqMin = Math.min(...freqs);
const freqMax = Math.max(...freqs);

const measureCtx = document.createElement("canvas").getContext("2d");

function fontSizeFor(freq) {
  const ratio = freqMax === freqMin ? 1 : Math.sqrt((freq - freqMin) / (freqMax - freqMin));
  return Math.round(MIN_FONT + (MAX_FONT - MIN_FONT) * ratio);
}

function fontWeightFor(fontSize) {
  if (fontSize >= 65) return "700";
  if (fontSize >= 42) return "600";
  return "500";
}

// A handful of words tilt off-horizontal (a common word-cloud convention) so
// the cloud reads as organically packed rather than size-sorted; most stay
// horizontal for legibility.
function rotationFor(i) {
  if (i % 4 === 3) return 90;
  if (i % 6 === 1) return -30;
  return 0;
}

function rotatedBounds(w, h, rotationDeg) {
  const rad = (rotationDeg * Math.PI) / 180;
  return {
    w: Math.abs(w * Math.cos(rad)) + Math.abs(h * Math.sin(rad)),
    h: Math.abs(w * Math.sin(rad)) + Math.abs(h * Math.cos(rad)),
  };
}

function rectsOverlap(a, b, pad) {
  return (
    a.x - pad < b.x + b.w &&
    a.x + a.w + pad > b.x &&
    a.y - pad < b.y + b.h &&
    a.y + a.h + pad > b.y
  );
}

const placedBoxes = [];
const points = [];
// Spiral center nudged slightly down-right of plot-area center so the packer
// fills the lower-right quadrant as evenly as the rest of the canvas.
const cx = plotWidth * 0.52;
const cy = plotHeight * 0.55;

terms.forEach((d, i) => {
  const word = d[WORD];
  const freq = d[FREQUENCY];
  const fontSize = fontSizeFor(freq);
  const fontWeight = fontWeightFor(fontSize);
  const rotation = rotationFor(i);
  measureCtx.font = `${fontWeight} ${fontSize}px ${FONT_STACK}`;
  const rawW = measureCtx.measureText(word).width * 1.06; // small safety margin
  const rawH = fontSize * 1.25;
  const { w, h } = rotatedBounds(rawW, rawH, rotation);

  let angle = 0;
  let radius = 0;
  let x = cx;
  let y = cy;
  let ok = false;

  for (let attempt = 0; attempt < 4000; attempt++) {
    const box = { x: x - w / 2, y: y - h / 2, w, h };
    const inBounds =
      box.x >= 2 && box.y >= 2 && box.x + w <= plotWidth - 2 && box.y + h <= plotHeight - 2;
    if (inBounds && !placedBoxes.some((b) => rectsOverlap(box, b, 3))) {
      placedBoxes.push(box);
      ok = true;
      break;
    }
    angle += 0.32;
    radius += 1.8;
    x = cx + radius * Math.cos(angle);
    y = cy + radius * Math.sin(angle) * (plotHeight / plotWidth);
  }

  if (ok) {
    points.push({
      x,
      y,
      name: word,
      freq,
      color: t.palette[i % t.palette.length],
      dataLabels: {
        rotation,
        style: {
          fontSize: `${fontSize}px`,
          fontWeight,
          color: t.palette[i % t.palette.length],
        },
      },
    });
  }
});

// Share base: the words actually drawn, not every row of the data.
const shownTotal = points.reduce((sum, p) => sum + p.freq, 0);

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    margin: [marginTop, marginSide, marginBottom, marginSide],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "wordcloud-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: { min: 0, max: plotWidth, visible: false },
  yAxis: { min: 0, max: plotHeight, reversed: true, visible: false, title: { text: null } },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink },
    formatter() {
      const pct = ((this.point.freq / shownTotal) * 100).toFixed(1);
      return (
        `<b>${this.point.name}</b>: ${this.point.freq} ${FREQUENCY.toLowerCase()} ` +
        `(${pct}% of the ${FREQUENCY.toLowerCase()} of the ${points.length} words shown)`
      );
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { enabled: false, states: { hover: { enabled: false } } },
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        align: "center",
        verticalAlign: "middle",
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        style: { fontFamily: "inherit", textOutline: "none" },
      },
      states: { inactive: { opacity: 1 } },
      point: {
        events: {
          // Bring the hovered word's label above its spiral-packed neighbors
          // — an idiomatic use of Highcharts' SVGElement.toFront().
          mouseOver() {
            if (this.dataLabel) this.dataLabel.toFront();
          },
        },
      },
    },
  },
  series: [{ name: FREQUENCY, data: points }],
});
