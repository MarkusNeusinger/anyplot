// anyplot.ai
// heatmap-annotated: Annotated Heatmap
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ACTUAL = "True Species"; // role: y
const PREDICTED = "Predicted Species"; // role: x
const COUNT = "Test images (of 100)"; // role: value

// Data: confusion matrix for a 6-class wildlife-camera species classifier.
// Each true species has 100 held-out test images; off-diagonal noise sits on
// visually or behaviourally similar pairs (Cat/Dog, Bird/Rabbit, Dog/Horse).
const classes = ["Cat", "Dog", "Bird", "Fish", "Rabbit", "Horse"];
const counts = [
  [86, 9, 1, 0, 3, 1],
  [11, 82, 0, 0, 2, 5],
  [1, 1, 93, 0, 3, 2],
  [0, 0, 1, 97, 0, 2],
  [4, 3, 2, 0, 87, 4],
  [2, 6, 0, 1, 3, 88],
];
const data = classes.flatMap((actual, r) =>
  classes.map((predicted, c) => ({ [ACTUAL]: actual, [PREDICTED]: predicted, [COUNT]: counts[r][c] })),
);

// Plot: reads only data and the constants above
const rows = [...new Set(data.map((d) => d[ACTUAL]))];
const cols = [...new Set(data.map((d) => d[PREDICTED]))];
const cell = (row, col) => data.find((d) => d[ACTUAL] === row && d[PREDICTED] === col)?.[COUNT] ?? null;
const values = data.map((d) => d[COUNT]).filter((v) => v != null);
const lo = Math.min(...values);
const hi = Math.max(...values);

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const fillOf = (v) => (v == null ? "transparent" : rampAt(t.seqFields, (v - lo) / (hi - lo)));

// WCAG relative luminance picks dark or light text per cell fill
const luminance = (hex) => {
  const [r, g, b] = [0, 1, 2].map((k) => {
    const s = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const textOn = (hex) => (luminance(hex) > 0.3 ? "#1A1A17" : "#F0EFE8");

const FONT_STACK = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

// Cells are stacked unit-width bars (one dataset per predicted column); this
// plugin only adds the count labels and the colorbar in the reserved padding.
const annotations = {
  id: "heatmap-annotations",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, width } = chart;
    const { right, top, bottom } = chartArea;

    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = `600 26px ${FONT_STACK}`;
    chart.data.datasets.forEach((ds, c) => {
      chart.getDatasetMeta(c).data.forEach((bar, r) => {
        const v = cell(rows[r], cols[c]);
        const { x, y } = bar.getCenterPoint();
        if (v == null) return;
        ctx.fillStyle = textOn(fillOf(v));
        ctx.fillText(String(v), x, y);
      });
    });
    ctx.restore();

    const cbLeft = right + 40;
    const cbW = 28;
    const cbH = bottom - top;
    const grad = ctx.createLinearGradient(0, bottom, 0, top);
    t.seqFields.forEach(([p, hex]) => grad.addColorStop(p, hex));
    ctx.fillStyle = grad;
    ctx.fillRect(cbLeft, top, cbW, cbH);

    ctx.save();
    ctx.font = `400 16px ${FONT_STACK}`;
    ctx.fillStyle = t.inkSoft;
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (const v of [0, 0.25, 0.5, 0.75, 1].map((f) => Math.round(lo + f * (hi - lo)))) {
      const y = bottom - ((v - lo) / (hi - lo)) * cbH;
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
const axisTicks = { color: t.inkSoft, font: { size: 18 } };

new Chart(canvas, {
  type: "bar",
  data: {
    labels: rows,
    datasets: cols.map((col, c) => ({
      label: col,
      data: rows.map(() => 1),
      backgroundColor: rows.map((row) => fillOf(cell(row, col))),
      // diagonal (correct predictions) outlined in ink, other cells separated by a page-colored gap
      borderColor: rows.map((row) => (row === col ? t.ink : t.pageBg)),
      borderWidth: rows.map((row) => (row === col ? 4 : 3)),
      borderRadius: 6,
      borderSkipped: false,
      barPercentage: 1,
      categoryPercentage: 1,
    })),
  },
  plugins: [annotations],
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 4, right: 190, bottom: 4, left: 4 } },
    plugins: {
      title: { display: true, text: TITLE, color: t.ink, font: { size: TITLE_FONT, weight: "500" }, padding: { top: 4, bottom: 22 } },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        stacked: true,
        min: 0,
        max: cols.length,
        afterBuildTicks: (axis) => {
          axis.ticks = cols.map((_, i) => ({ value: i + 0.5 }));
        },
        ticks: { ...axisTicks, autoSkip: false, callback: (v) => cols[Math.floor(v)] },
        title: { display: true, text: PREDICTED, color: t.ink, font: { size: 20 } },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        stacked: true,
        ticks: axisTicks,
        title: { display: true, text: ACTUAL, color: t.ink, font: { size: 20 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
