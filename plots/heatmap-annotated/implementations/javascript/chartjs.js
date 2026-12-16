// anyplot.ai
// heatmap-annotated: Annotated Heatmap
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TRUE_SPECIES = "True Species"; // role: y
const PRED_SPECIES = "Predicted Species"; // role: x
const COUNT = "Test images"; // role: value

// Data: confusion matrix of a 6-class wildlife-camera species classifier. Each
// true species has 100 held-out test images; errors concentrate on similar
// pairs (Cat/Dog, Bird/Rabbit, Dog/Horse).
const species = ["Cat", "Dog", "Bird", "Fish", "Rabbit", "Horse"];
const counts = [
  [86, 9, 1, 0, 3, 1],
  [11, 82, 0, 0, 2, 5],
  [1, 1, 93, 0, 3, 2],
  [0, 0, 1, 97, 0, 2],
  [4, 3, 2, 0, 87, 4],
  [2, 6, 0, 1, 3, 88],
];
const data = species.flatMap((trueName, r) =>
  species.map((predName, c) => ({
    [TRUE_SPECIES]: trueName,
    [PRED_SPECIES]: predName,
    [COUNT]: counts[r][c],
  })),
);

// Plot: reads only data and the constants above
const rows = [...new Set(data.map((d) => d[TRUE_SPECIES]))];
const cols = [...new Set(data.map((d) => d[PRED_SPECIES]))];
const cellValue = (r, c) =>
  data.find((d) => d[TRUE_SPECIES] === r && d[PRED_SPECIES] === c)?.[COUNT] ?? null;

// Colour domain 0..SCALE_MAX shared by the cells and the colour bar: SCALE_MAX
// is the size of one row's test set (the largest row total in the data).
const SCALE_MAX = Math.max(
  ...rows.map((r) => cols.reduce((sum, c) => sum + (cellValue(r, c) ?? 0), 0)),
);

// Colour at v (0..1) along the theme's [position, hex] imprint_seq field stops
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2]
      .map((k) =>
        Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f)
          .toString(16)
          .padStart(2, "0"),
      )
      .join("")
  );
};
const fillAt = (value) => (value == null ? "transparent" : rampAt(t.seqFields, value / SCALE_MAX));

// WCAG relative luminance picks dark or light annotation text per cell fill
const luminance = (hex) => {
  const lin = [0, 1, 2].map((k) => {
    const s = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
};
const textOn = (hex) => (luminance(hex) > 0.4 ? "#1A1A17" : "#F0EFE8");

const FONT_STACK =
  '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

// One stacked unit-width bar segment per cell: a dataset per predicted species,
// a bar per true species. The page-coloured border cuts the gutters, and the
// correct-prediction diagonal gets an ink border.
const datasets = cols.map((c) => ({
  label: c,
  data: rows.map(() => 1),
  backgroundColor: rows.map((r) => fillAt(cellValue(r, c))),
  borderColor: rows.map((r) => (r === c ? t.ink : t.pageBg)),
  borderWidth: 4,
  borderRadius: 8,
  borderSkipped: false,
  categoryPercentage: 1,
  barPercentage: 1,
  stack: "cells",
}));

// Count in every cell, plus a colour bar in the reserved right-hand padding
const annotations = {
  id: "cell-counts-and-colorbar",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, width } = chart;
    const { right, top, bottom } = chartArea;

    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = `600 26px ${FONT_STACK}`;
    cols.forEach((c, ci) => {
      chart.getDatasetMeta(ci).data.forEach((bar, ri) => {
        const v = cellValue(rows[ri], c);
        if (v == null) return;
        ctx.fillStyle = textOn(fillAt(v));
        ctx.fillText(String(v), (bar.x + bar.base) / 2, bar.y);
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
    for (const f of [1, 0.75, 0.5, 0.25, 0]) {
      const y = top + (1 - f) * cbH;
      ctx.beginPath();
      ctx.moveTo(cbLeft + cbW, y);
      ctx.lineTo(cbLeft + cbW + 6, y);
      ctx.stroke();
      ctx.fillText(String(Math.round(f * SCALE_MAX)), cbLeft + cbW + 12, y);
    }
    ctx.restore();

    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = `500 18px ${FONT_STACK}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.translate(width - 16, (top + bottom) / 2);
    ctx.rotate(Math.PI / 2);
    ctx.fillText(`${COUNT} (of ${SCALE_MAX})`, 0, 0);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const TITLE =
  "Wildlife-camera Species Classifier · heatmap-annotated · javascript · chartjs · anyplot.ai";
const TITLE_FONT = TITLE.length > 67 ? Math.max(15, Math.round((22 * 67) / TITLE.length)) : 22;

new Chart(canvas, {
  type: "bar",
  data: { labels: rows, datasets },
  plugins: [annotations],
  options: {
    indexAxis: "y",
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
      x: {
        stacked: true,
        min: 0,
        max: cols.length,
        position: "bottom",
        afterBuildTicks: (axis) => {
          axis.ticks = cols.map((_, i) => ({ value: i + 0.5 }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 18 },
          autoSkip: false,
          callback: (v) => cols[Math.floor(v)],
        },
        title: { display: true, text: PRED_SPECIES, color: t.ink, font: { size: 20 } },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        stacked: true,
        ticks: { color: t.inkSoft, font: { size: 18 }, autoSkip: false },
        title: { display: true, text: TRUE_SPECIES, color: t.ink, font: { size: 20 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
