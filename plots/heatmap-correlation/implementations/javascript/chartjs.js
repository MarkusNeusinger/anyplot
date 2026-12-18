// anyplot.ai
// heatmap-correlation: Correlation Matrix Heatmap
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CORRELATION = "Correlation"; // role: correlation_matrix

// Data: replace this block with your own records, one object per matrix row.
// A square matrix: the keys are the variable names, and row i is the variable
// at position i, so the rows and columns share one order.
// Financial metrics tracked across a portfolio of companies (hand-authored,
// symmetric, diagonal = 1, values in [-1, 1]).
const variables = ["Revenue", "Profit Margin", "R&D Spend", "Debt Ratio", "Market Cap", "Volatility"];
const matrix = [
  [1.0, 0.42, 0.58, -0.15, 0.81, -0.35],
  [0.42, 1.0, 0.25, -0.48, 0.55, -0.52],
  [0.58, 0.25, 1.0, 0.1, 0.47, 0.18],
  [-0.15, -0.48, 0.1, 1.0, -0.3, 0.62],
  [0.81, 0.55, 0.47, -0.3, 1.0, -0.44],
  [-0.35, -0.52, 0.18, 0.62, -0.44, 1.0],
];
const data = matrix.map((row) => Object.fromEntries(variables.map((v, j) => [v, row[j]])));

// Plot: reads only data and the constants above
const names = Object.keys(data[0]);
const n = names.length;

// Lower triangle incl. diagonal only: the upper half repeats it (spec: "Consider masking").
const cells = data
  .flatMap((row, i) => names.map((c, j) => ({ x: j, y: i, v: row[c] })))
  .filter((c) => c.v != null && c.x <= c.y);

// Color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};
const rgbCss = (rgb) => `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
// Fixed -1..1 range: -1 → 0, 0 → 0.5 (midpoint), 1 → 1
const cellRgb = (v) => rampAt(t.divFields, (v + 1) / 2);
// Label contrast is judged against the cell fill, not the page theme
const labelColor = (rgb) => (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2] > 140 ? "#1A1A17" : "#F0EFE8");

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart.js has no matrix type: a scatter dataset carries the cells as square
// markers sized to the category grid; a plugin adds the values and the colorbar.
// (chartArea is unset during the first option resolve, so the marker is 0 until layout)
const cellSize = ({ chartArea: a }) => (a ? Math.min(a.right - a.left, a.bottom - a.top) / n : 0);

const heatmapPlugin = {
  id: "correlationHeatmap",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "600 20px sans-serif";
    for (const c of cells) {
      ctx.fillStyle = labelColor(cellRgb(c.v));
      ctx.fillText(c.v.toFixed(2), scales.x.getPixelForValue(c.x), scales.y.getPixelForValue(c.y));
    }

    // Colorbar, fixed -1..1 range, midpoint 0 labelled
    const barW = 34;
    const barX = chartArea.right + 70;
    const gradient = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
    [1, 0, -1].forEach((v, k) => gradient.addColorStop(k / 2, rgbCss(cellRgb(v))));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, chartArea.top, barW, chartArea.bottom - chartArea.top);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(barX, chartArea.top, barW, chartArea.bottom - chartArea.top);

    ctx.font = "16px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.fillText("1", barX + barW + 10, chartArea.top);
    ctx.fillText("0", barX + barW + 10, (chartArea.top + chartArea.bottom) / 2);
    ctx.fillText("-1", barX + barW + 10, chartArea.bottom);

    ctx.translate(barX + barW + 52, (chartArea.top + chartArea.bottom) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillStyle = t.ink;
    ctx.fillText(CORRELATION, 0, 0);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        data: cells.map((c) => ({ x: names[c.x], y: names[c.y] })),
        pointStyle: "rect",
        // rect markers are 2·√½·radius wide; sizing to the cell minus a thin page-colored gap
        radius: (ctx) => cellSize(ctx.chart) / 2 / Math.SQRT1_2,
        backgroundColor: cells.map((c) => rgbCss(cellRgb(c.v))),
        borderColor: t.pageBg,
        borderWidth: 2,
        hoverRadius: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 170, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "heatmap-correlation · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 24 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "category",
        labels: names,
        offset: true,
        position: "bottom",
        grid: { display: false, drawTicks: false },
        border: { display: false },
        ticks: { color: t.inkSoft, font: { size: 16 } },
      },
      y: {
        type: "category",
        labels: names,
        offset: true,
        grid: { display: false, drawTicks: false },
        border: { display: false },
        ticks: { color: t.inkSoft, font: { size: 16 } },
      },
    },
  },
  plugins: [heatmapPlugin],
});
