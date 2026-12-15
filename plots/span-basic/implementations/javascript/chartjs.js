// anyplot.ai
// span-basic: Basic Span Plot (Highlighted Region)
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Tiny fixed-seed LCG — the browser has no seeded RNG
function lcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Constants
const VERTICAL = "vertical"; // direction value for spans along the x-axis
const HORIZONTAL = "horizontal"; // direction value for spans along the y-axis

// Columns: set these to your data's column names
const START = "Start";  // role: start
const END = "End";  // role: end
const DIRECTION = "Direction";  // role: direction
const LABEL = "Label"; // text shown inside each span
const X_TITLE = "Date";
const Y_TITLE = "Index Value (Jan 2006 = 100)";

// Data: replace this block with your own span records, one object per row.
// Vertical spans are month positions on the x-axis, horizontal spans are index values.
const data = [
  { [START]: 24, [END]: 41, [DIRECTION]: "vertical", [LABEL]: "Financial Crisis" }, // Jan 2008 - Jun 2009
  { [START]: 67, [END]: 70, [DIRECTION]: "vertical", [LABEL]: "Debt-Ceiling Crisis" }, // Aug 2011 - Nov 2011
  { [START]: 70, [END]: 95, [DIRECTION]: "horizontal", [LABEL]: "Elevated Risk Zone (Index < 95)" },
];

// Plot: reads only data and the constants above
const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const START_YEAR = 2006;
const MONTHS = 84; // Jan 2006 - Dec 2012

// Underlying series: illustrative monthly equity index, drifting down inside the vertical spans
const verticalSpans = data.filter((d) => d[DIRECTION] === VERTICAL);
const horizontalSpans = data.filter((d) => d[DIRECTION] === HORIZONTAL);
const inAnySpan = (i) => verticalSpans.some((s) => i >= s[START] && i <= s[END]);
const rand = lcg(20260725);
const labels = [];
const indexValues = [];
let index = 100;
for (let i = 0; i < MONTHS; i++) {
  const year = START_YEAR + Math.floor(i / 12);
  labels.push(`${MONTH_NAMES[i % 12]} '${String(year).slice(2)}`);

  const drift = inAnySpan(i) ? -0.018 : 0.0075;
  const noise = (rand() - 0.5) * 0.05;
  index *= 1 + drift + noise;
  indexValues.push(Math.round(index * 100) / 100);
}

// --- Mount -------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Inline plugin: shade the crisis periods (vertical) and the risk-zone threshold
// (horizontal) behind the line, covering both `direction` values from the spec.
// Drawn in beforeDatasetsDraw so the line renders on top of the fills.
const spanHighlight = {
  id: "spanHighlight",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const xScale = scales.x;
    const yScale = scales.y;
    const step = xScale.getPixelForValue(1) - xScale.getPixelForValue(0);
    const half = step / 2;

    ctx.save();

    // Horizontal span first (full width, thin band) so the vertical spans stay
    // the visually dominant fill where the two overlap.
    const amberFill = hexToRgba(t.amber, 0.16);
    const amberEdge = hexToRgba(t.amber, 0.8);
    horizontalSpans.forEach((span) => {
      // Clamp to the plot area: the band's outer edge may fall outside the
      // auto-scaled axis range, but the fill must never bleed past the frame.
      const top = Math.max(chartArea.top, yScale.getPixelForValue(span[END]));
      const bottom = Math.min(chartArea.bottom, yScale.getPixelForValue(span[START]));

      ctx.fillStyle = amberFill;
      ctx.fillRect(chartArea.left, top, chartArea.right - chartArea.left, bottom - top);

      // Dashed edges distinguish the threshold band from the solid-edged crisis spans.
      ctx.strokeStyle = amberEdge;
      ctx.lineWidth = 1.5;
      ctx.setLineDash([6, 4]);
      ctx.beginPath();
      ctx.moveTo(chartArea.left, top);
      ctx.lineTo(chartArea.right, top);
      ctx.moveTo(chartArea.left, bottom);
      ctx.lineTo(chartArea.right, bottom);
      ctx.stroke();
      ctx.setLineDash([]);

      ctx.fillStyle = t.inkSoft;
      ctx.font = "600 13px sans-serif";
      ctx.textAlign = "right";
      ctx.textBaseline = "bottom";
      ctx.fillText(span[LABEL], chartArea.right - 10, bottom - 6);
    });

    // Vertical crisis spans, with a solid edge line at each boundary.
    const redFill = hexToRgba(t.palette[4], 0.22); // matte red — semantic anchor for a "bad" period
    const redEdge = hexToRgba(t.palette[4], 0.6);
    verticalSpans.forEach((span) => {
      const left = xScale.getPixelForValue(span[START]) - half;
      const right = xScale.getPixelForValue(span[END]) + half;

      ctx.fillStyle = redFill;
      ctx.fillRect(left, chartArea.top, right - left, chartArea.bottom - chartArea.top);

      ctx.strokeStyle = redEdge;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(left, chartArea.top);
      ctx.lineTo(left, chartArea.bottom);
      ctx.moveTo(right, chartArea.top);
      ctx.lineTo(right, chartArea.bottom);
      ctx.stroke();

      ctx.fillStyle = t.inkSoft;
      ctx.font = "600 13px sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "bottom"; // rotated 90°, the glyph body then extends to the right of the edge
      ctx.save();
      ctx.translate(left + 10, chartArea.top + 12);
      ctx.rotate(Math.PI / 2);
      ctx.fillText(span[LABEL], 0, 0);
      ctx.restore();
    });

    ctx.restore();
  },
};

// --- Chart -----------------------------------------------------------------
const title = "Equity Index · span-basic · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.round(27 * (title.length > 67 ? 67 / title.length : 1));

new Chart(canvas, {
  type: "line",
  plugins: [spanHighlight],
  data: {
    labels,
    datasets: [
      {
        label: "Equity Index",
        data: indexValues,
        borderColor: t.palette[0],
        backgroundColor: "transparent",
        borderWidth: 3,
        pointRadius: 0,
        tension: 0.15,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 32 } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: titleFontSize },
        padding: { top: 12, bottom: 16 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 12, autoSkip: true },
        grid: { display: false },
        title: { display: true, text: X_TITLE, color: t.ink, font: { size: 18 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: Y_TITLE, color: t.ink, font: { size: 18 } },
      },
    },
  },
});
