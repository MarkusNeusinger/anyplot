// anyplot.ai
// heatmap-annotated: Annotated Heatmap
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TRUE_CLASS = "True Species"; // role: y
const PRED_CLASS = "Predicted Species"; // role: x
const COUNT = "Test images (of 100)"; // role: value

// Data: confusion matrix of a 6-class wildlife-camera species classifier. Each
// true species has 100 held-out test images; errors concentrate on similar
// pairs (Cat/Dog, Bird/Rabbit, Dog/Horse).
const classes = ["Cat", "Dog", "Bird", "Fish", "Rabbit", "Horse"];
const counts = [
  [86, 9, 1, 0, 3, 1],
  [11, 82, 0, 0, 2, 5],
  [1, 1, 93, 0, 3, 2],
  [0, 0, 1, 97, 0, 2],
  [4, 3, 2, 0, 87, 4],
  [2, 6, 0, 1, 3, 88],
];
const data = classes.flatMap((trueName, r) =>
  classes.map((predName, c) => ({ [TRUE_CLASS]: trueName, [PRED_CLASS]: predName, [COUNT]: counts[r][c] })),
);

// Plot: reads only data and the constants above
const rows = [...new Set(data.map((d) => d[TRUE_CLASS]))];
const cols = [...new Set(data.map((d) => d[PRED_CLASS]))];
const cell = (r, c) => data.find((d) => d[TRUE_CLASS] === rows[r] && d[PRED_CLASS] === cols[c])?.[COUNT] ?? null;
const vals = data.map((d) => d[COUNT]).filter((v) => v != null);
const lo = Math.min(...vals);
const hi = Math.max(...vals);
const share = (v) => (v - lo) / (hi - lo);

// imprint_seq fields stops of the active theme, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Count text: whichever of the two ink colors has the higher WCAG contrast
const luminance = (hex) => {
  const lin = [0, 1, 2].map((k) => {
    const s = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
};
const TEXT_DARK = "#1A1A17";
const TEXT_LIGHT = "#F0EFE8";
const contrast = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
const textFor = (fill) => {
  const l = luminance(fill);
  return contrast(l, luminance(TEXT_DARK)) >= contrast(l, luminance(TEXT_LIGHT)) ? TEXT_DARK : TEXT_LIGHT;
};

const FONT_STACK = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

// One stacked dataset per true species: each holds one unit-high cell per predicted species
const datasets = rows.map((name, r) => {
  const fills = cols.map((_, c) => rampAt(t.seqFields, share(cell(r, c))));
  return {
    label: name,
    data: cols.map(() => 1),
    backgroundColor: fills,
    borderColor: cols.map((_, c) => (c === r ? t.ink : t.pageBg)),
    borderWidth: 3,
    borderRadius: 6,
    borderSkipped: false,
    barPercentage: 1,
    categoryPercentage: 1,
  };
});

// Counts inside the cells and the color bar in the right-hand padding
const annotations = {
  id: "heatmap-annotations",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, width } = chart;
    const { right, top, bottom } = chartArea;

    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = `600 26px ${FONT_STACK}`;
    rows.forEach((_, r) => {
      chart.getDatasetMeta(r).data.forEach((bar, c) => {
        const { x, y } = bar.getCenterPoint();
        ctx.fillStyle = textFor(rampAt(t.seqFields, share(cell(r, c))));
        ctx.fillText(String(cell(r, c)), x, y);
      });
    });
    ctx.restore();

    const cbLeft = right + 40;
    const cbW = 28;
    const cbH = bottom - top;
    const grad = ctx.createLinearGradient(0, top, 0, bottom);
    t.seqFields.forEach(([p, hex]) => grad.addColorStop(1 - p, hex));
    ctx.fillStyle = grad;
    ctx.fillRect(cbLeft, top, cbW, cbH);

    ctx.save();
    ctx.font = `400 16px ${FONT_STACK}`;
    ctx.fillStyle = t.inkSoft;
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (const v of [0, 25, 50, 75, 100]) {
      const y = top + (1 - v / 100) * cbH;
      ctx.beginPath();
      ctx.moveTo(cbLeft + cbW, y);
      ctx.lineTo(cbLeft + cbW + 6, y);
      ctx.stroke();
      ctx.fillText(String(v), cbLeft + cbW + 12, y);
    }
    ctx.restore();

    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = `500 18px ${FONT_STACK}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.translate(width - 16, (top + bottom) / 2);
    ctx.rotate(Math.PI / 2);
    ctx.fillText(COUNT, 0, 0);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const TITLE = "Wildlife-camera Species Classifier · heatmap-annotated · javascript · chartjs · anyplot.ai";
const TITLE_FONT = TITLE.length > 67 ? Math.max(15, Math.round((22 * 67) / TITLE.length)) : 22;

const axis = (title) => ({
  ticks: { color: t.inkSoft, font: { size: 18 }, autoSkip: false },
  title: { display: true, text: title, color: t.ink, font: { size: 20 } },
  grid: { display: false },
  border: { display: false },
});

new Chart(canvas, {
  type: "bar",
  data: { labels: cols, datasets },
  plugins: [annotations],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 4, right: 190, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: TITLE,
        color: t.ink,
        font: { size: TITLE_FONT, weight: "500" },
        padding: { top: 4, bottom: 22 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { ...axis(PRED_CLASS), stacked: true },
      y: {
        ...axis(TRUE_CLASS),
        stacked: true,
        type: "linear",
        reverse: true,
        min: 0,
        max: rows.length,
        afterBuildTicks: (a) => {
          a.ticks = rows.map((_, i) => ({ value: i + 0.5 }));
        },
        ticks: { ...axis().ticks, callback: (v) => rows[Math.floor(v)] },
      },
    },
  },
});
