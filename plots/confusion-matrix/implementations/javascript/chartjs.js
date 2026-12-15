// anyplot.ai
// confusion-matrix: Confusion Matrix Heatmap
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
// Columns: set these to your data's column names
const TRUE_LABEL = "True Label"; // role: true_labels
const PREDICTED_LABEL = "Predicted Label"; // role: predicted_labels

// Data: wildlife camera-trap classifier, one row per test image (400 images)
const species = ["Deer", "Fox", "Rabbit", "Owl"];
const confusion = [
  [96, 4, 2, 1], // true: Deer
  [5, 91, 6, 3], // true: Fox
  [3, 7, 90, 5], // true: Rabbit
  [1, 4, 9, 93], // true: Owl
];
const data = confusion.flatMap((rowCounts, i) =>
  rowCounts.flatMap((n, j) =>
    Array.from({ length: n }, () => ({ [TRUE_LABEL]: species[i], [PREDICTED_LABEL]: species[j] })),
  ),
);

// Plot: reads only data and the constants above
const COUNT = "Samples";
const classNames = [...new Set([...data.map((d) => d[TRUE_LABEL]), ...data.map((d) => d[PREDICTED_LABEL])])];

// Count per (true, predicted) cell, plus row-normalized percentages (recall per true class)
// as a secondary annotation, covering the spec's normalization-options note.
const cells = classNames.flatMap((trueName, row) => {
  const rowTotal = data.filter((d) => d[TRUE_LABEL] === trueName).length;
  return classNames.map((predName, col) => {
    const count = data.filter((d) => d[TRUE_LABEL] === trueName && d[PREDICTED_LABEL] === predName).length;
    return { x: predName, y: trueName, row, col, count, pct: rowTotal ? (count / rowTotal) * 100 : 0 };
  });
});
const maxCount = Math.max(...cells.map((c) => c.count));

// Imprint sequential ramp for fields (cells fill the plot), low -> high count.
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const luminanceOf = (hex) => {
  const ch = (k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (0.299 * ch(0) + 0.587 * ch(1) + 0.114 * ch(2)) / 255;
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Cell geometry from the laid-out category axes: a square sized to one cell minus a gutter.
const GAP = 3;
const cellHalf = (chart) => {
  const { chartArea } = chart;
  if (!chartArea) return 0; // before the first layout
  const n = classNames.length;
  return Math.min((chartArea.right - chartArea.left) / n, (chartArea.bottom - chartArea.top) / n) / 2 - GAP;
};
const cellFill = (c) => rampAt(t.seqFields, c.count / maxCount);

// Plugin for what the dataset cannot carry: the count / recall text on each cell and the colorbar.
// The cells themselves are the scatter dataset's own square points.
const annotationPlugin = {
  id: "confusionAnnotations",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    chart.getDatasetMeta(0).data.forEach((point, i) => {
      const { count, pct } = cells[i];
      ctx.fillStyle = luminanceOf(cellFill(cells[i])) > 0.55 ? "#1A1A17" : "#F0EFE8";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.font = "600 30px sans-serif";
      ctx.fillText(String(count), point.x, point.y - 16);
      ctx.font = "500 18px sans-serif";
      ctx.fillText(`${pct.toFixed(1)}%`, point.x, point.y + 22);
    });
  },
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barX = chartArea.right + 50;
    const barWidth = 26;
    const { top, bottom } = chartArea;

    const gradient = ctx.createLinearGradient(0, bottom, 0, top);
    t.seqFields.forEach(([p, hex]) => gradient.addColorStop(p, hex));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, top, barWidth, bottom - top);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, top, barWidth, bottom - top);

    // Round ticks across the range, positioned on the same 0..maxCount scale as the cell colors
    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    const step = 20;
    for (let v = 0; v <= maxCount; v += step) {
      const y = bottom - (v / maxCount) * (bottom - top);
      ctx.fillRect(barX + barWidth, y - 0.5, 5, 1);
      ctx.fillText(String(v), barX + barWidth + 10, y);
    }

    ctx.save();
    ctx.translate(barX + barWidth + 54, (top + bottom) / 2);
    ctx.rotate(Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.fillText(`${COUNT} (count)`, 0, 0);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: COUNT,
        data: cells,
        pointStyle: "rect",
        // 'rect' points draw a square of half-side radius / sqrt(2)
        radius: (c) => cellHalf(c.chart) * Math.SQRT2,
        backgroundColor: cells.map(cellFill),
        borderColor: t.ink,
        borderWidth: cells.map((c) => (c.row === c.col ? 4 : 0)),
        hoverRadius: (c) => cellHalf(c.chart) * Math.SQRT2,
        hoverBorderWidth: cells.map((c) => (c.row === c.col ? 4 : 0)),
      },
    ],
  },
  plugins: [annotationPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 170, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "confusion-matrix · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
      },
      subtitle: {
        display: true,
        text: "Counts with row-normalized (recall) percentage below",
        color: t.inkSoft,
        font: { size: 14 },
        padding: { bottom: 10 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: (context) => {
            const { x, y, count } = context.raw;
            return `${TRUE_LABEL}: ${y}  ${PREDICTED_LABEL}: ${x}  ${COUNT}: ${count}`;
          },
        },
      },
    },
    scales: {
      x: {
        type: "category",
        labels: classNames,
        offset: true,
        title: { display: true, text: PREDICTED_LABEL, color: t.ink, font: { size: 16, weight: "500" } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        type: "category",
        labels: classNames,
        offset: true,
        title: { display: true, text: TRUE_LABEL, color: t.ink, font: { size: 16, weight: "500" } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
