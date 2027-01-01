// anyplot.ai
// bar-diverging-likert: Likert Scale Diverging Bar Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUESTION = "question"; // role: question
const STRONGLY_DISAGREE = "strongly_disagree"; // role: strongly_disagree
const DISAGREE = "disagree"; // role: disagree
const NEUTRAL = "neutral"; // role: neutral
const AGREE = "agree"; // role: agree
const STRONGLY_AGREE = "strongly_agree"; // role: strongly_agree

// Data
// Employee engagement survey, 8 items on a 5-point Likert scale (% of respondents).
const data = [
  { [QUESTION]: "I feel valued for my contributions", [STRONGLY_DISAGREE]: 3, [DISAGREE]: 7, [NEUTRAL]: 10, [AGREE]: 45, [STRONGLY_AGREE]: 35 },
  { [QUESTION]: "My manager gives me useful feedback", [STRONGLY_DISAGREE]: 4, [DISAGREE]: 10, [NEUTRAL]: 16, [AGREE]: 42, [STRONGLY_AGREE]: 28 },
  { [QUESTION]: "I have the tools I need to do my job well", [STRONGLY_DISAGREE]: 5, [DISAGREE]: 12, [NEUTRAL]: 13, [AGREE]: 40, [STRONGLY_AGREE]: 30 },
  { [QUESTION]: "Team collaboration works well", [STRONGLY_DISAGREE]: 6, [DISAGREE]: 14, [NEUTRAL]: 15, [AGREE]: 40, [STRONGLY_AGREE]: 25 },
  { [QUESTION]: "Leadership communicates a clear vision", [STRONGLY_DISAGREE]: 8, [DISAGREE]: 18, [NEUTRAL]: 20, [AGREE]: 36, [STRONGLY_AGREE]: 18 },
  { [QUESTION]: "I see a clear path for career growth here", [STRONGLY_DISAGREE]: 10, [DISAGREE]: 22, [NEUTRAL]: 23, [AGREE]: 30, [STRONGLY_AGREE]: 15 },
  { [QUESTION]: "I feel comfortable raising concerns", [STRONGLY_DISAGREE]: 12, [DISAGREE]: 25, [NEUTRAL]: 18, [AGREE]: 30, [STRONGLY_AGREE]: 15 },
  { [QUESTION]: "Work is fairly distributed across the team", [STRONGLY_DISAGREE]: 15, [DISAGREE]: 28, [NEUTRAL]: 20, [AGREE]: 25, [STRONGLY_AGREE]: 12 },
];

// Plot
// Scale order, left to right; each level takes one step of the Imprint marks ramp
const LEVELS = [
  { key: STRONGLY_DISAGREE, text: "Strongly Disagree" },
  { key: DISAGREE, text: "Disagree" },
  { key: NEUTRAL, text: "Neutral" },
  { key: AGREE, text: "Agree" },
  { key: STRONGLY_AGREE, text: "Strongly Agree" },
];

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Ordered categories: five discrete steps of the diverging marks ramp (red pole
// = disagree, grey midpoint = neutral, blue pole = agree).
const COLOR = Object.fromEntries(
  LEVELS.map((lv, i) => [lv.key, rampAt(t.divMarks, i / (LEVELS.length - 1))]),
);

// Light or dark ink, whichever reads on the fill
function textColorFor(hex) {
  const lin = [1, 3, 5].map((k) => {
    const s = parseInt(hex.slice(k, k + 2), 16) / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  });
  const lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
  return lum > 0.4 ? "#1A1A17" : "#FAF8F1";
}

// Sort by net agreement: (agree + strongly agree) - (disagree + strongly disagree)
const net = (d) => d[AGREE] + d[STRONGLY_AGREE] - d[DISAGREE] - d[STRONGLY_DISAGREE];
const rows = [...data].sort((a, b) => net(b) - net(a));

function wrapLabel(text, maxLen) {
  const lines = [];
  let line = "";
  text.split(" ").forEach((word) => {
    const candidate = line ? `${line} ${word}` : word;
    if (candidate.length > maxLen && line) {
      lines.push(line);
      line = word;
    } else {
      line = candidate;
    }
  });
  if (line) lines.push(line);
  return lines;
}

const labels = rows.map((r) => wrapLabel(r[QUESTION], 28));
const LABEL_MIN_PCT = 6; // skip drawing labels on segments too small to hold text

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Diverging stack: neutral split in half around the center (negative half first),
// then disagree / agree, then the strong levels stacking outward.
const segment = (lv, sign, showLabels, extra = {}) => ({
  label: lv.text,
  data: rows.map((r) => sign * r[lv.key]),
  backgroundColor: COLOR[lv.key],
  stack: "likert",
  labelValues: rows.map((r) => r[lv.key]),
  labelColor: textColorFor(COLOR[lv.key]),
  showLabels,
  ...extra,
});
const [sd, d, n, a, sa] = LEVELS;
const datasets = [
  { ...segment(n, -0.5, false) },
  { ...segment(n, 0.5, true, { labelAtZero: true }) },
  segment(d, -1, true),
  segment(a, 1, true),
  segment(sd, -1, true),
  segment(sa, 1, true),
];

// Symmetric axis extent, rounded up to a friendly step
const extent = Math.max(
  ...rows.map((r) => r[STRONGLY_DISAGREE] + r[DISAGREE] + r[NEUTRAL] / 2),
  ...rows.map((r) => r[STRONGLY_AGREE] + r[AGREE] + r[NEUTRAL] / 2),
);
const axisMax = Math.ceil(extent / 20) * 20;

// Draw the percentage inside each segment that has room for it
const segmentLabels = {
  id: "segmentLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.font = "600 15px Arial, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    chart.data.datasets.forEach((dataset, datasetIndex) => {
      if (!dataset.showLabels) return;
      chart.getDatasetMeta(datasetIndex).data.forEach((bar, index) => {
        const pct = dataset.labelValues[index];
        if (pct < LABEL_MIN_PCT) return;
        const xCenter = dataset.labelAtZero
          ? chart.scales.x.getPixelForValue(0)
          : (bar.x + bar.base) / 2;
        if (dataset.labelAtZero) {
          // back the label with its own fill so the zero line does not cut the digits
          const half = ctx.measureText(`${pct}%`).width / 2 + 5;
          ctx.fillStyle = dataset.backgroundColor;
          ctx.fillRect(xCenter - half, bar.y - 11, half * 2, 22);
        }
        ctx.fillStyle = dataset.labelColor;
        ctx.fillText(`${pct}%`, xCenter, bar.y);
      });
    });
    ctx.restore();
  },
};

// Title (fontsize scales with title length)
const TITLE = "bar-diverging-likert · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.round(22 * (TITLE.length > 67 ? 67 / TITLE.length : 1));

new Chart(canvas, {
  type: "bar",
  data: { labels, datasets },
  plugins: [segmentLabels],
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 16, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: TITLE,
        color: t.ink,
        font: { size: titleFontSize, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        position: "bottom",
        // the legend is a key only: its entries map to no single dataset (neutral spans two)
        onClick: () => {},
        labels: {
          color: t.ink,
          font: { size: 15 },
          boxWidth: 18,
          padding: 20,
          generateLabels: () =>
            LEVELS.map((lv) => ({
              text: lv.text,
              fillStyle: COLOR[lv.key],
              strokeStyle: COLOR[lv.key],
              fontColor: t.ink,
            })),
        },
      },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        callbacks: {
          title: (items) => rows[items[0].dataIndex][QUESTION],
          label: (ctx) => `${ctx.dataset.label}: ${ctx.dataset.labelValues[ctx.dataIndex]}%`,
        },
      },
    },
    scales: {
      x: {
        stacked: true,
        min: -axisMax,
        max: axisMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `${Math.abs(value)}%`,
        },
        grid: {
          color: (ctx) => (ctx.tick.value === 0 ? t.ink : t.grid),
          lineWidth: (ctx) => (ctx.tick.value === 0 ? 2 : 1),
        },
        title: {
          display: true,
          text: "Share of Respondents",
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        stacked: true,
        categoryPercentage: 0.75,
        barPercentage: 0.9,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
